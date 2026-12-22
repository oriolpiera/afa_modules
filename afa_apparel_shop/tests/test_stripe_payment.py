from odoo import Command
from odoo.tests.common import TransactionCase, tagged

from odoo.addons.payment import utils as payment_utils


@tagged('post_install', '-at_install')
class TestAfaApparelStripePayment(TransactionCase):
    """Stripe card payments use Odoo's standard webshop confirmation flow."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env['website'].search([('company_id', '=', cls.env.company.id)], limit=1)
        cls.warehouse = cls.env['stock.warehouse'].search(
            [('company_id', '=', cls.env.company.id)], limit=1
        )
        cls.product = cls.env['product.product'].create(
            {
                'name': 'AFA Stripe Test Tracksuit',
                'is_storable': True,
                'allow_out_of_stock_order': False,
                'list_price': 35,
            }
        )
        cls.env['stock.quant']._update_available_quantity(
            cls.product, cls.warehouse.lot_stock_id, 1
        )
        cls.partner = cls.env['res.partner'].create(
            {
                'name': 'AFA Stripe Customer',
                'email': 'stripe.customer@example.invalid',
            }
        )
        cls.provider = cls.env.ref('payment.payment_provider_stripe')
        cls.provider.write(
            {
                'state': 'test',
                'is_published': True,
                'stripe_publishable_key': 'pk_test_afa_dummy',
                'stripe_secret_key': 'sk_test_afa_dummy',
            }
        )
        cls.card_method = cls.env.ref('payment.payment_method_card')
        cls.company = cls.env.company
        cls.company.afa_paid_order_email = 'botiga@example.invalid'

    def _order(self):
        order = self.env['sale.order'].create(
            {
                'partner_id': self.partner.id,
                'website_id': self.website.id,
                'warehouse_id': self.warehouse.id,
                'order_line': [
                    Command.create(
                        {
                            'product_id': self.product.id,
                            'product_uom_qty': 1,
                            'price_unit': 35,
                        }
                    )
                ],
            }
        )
        # Webshop pricelists are in EUR while demo databases keep every other
        # currency archived, which would block posting the payment move.
        order.currency_id.active = True
        return order

    def _stripe_transaction(self, order):
        return self.env['payment.transaction'].create(
            {
                'provider_id': self.provider.id,
                'payment_method_id': self.card_method.id,
                'reference': order.name,
                'amount': order.amount_total,
                'currency_id': order.currency_id.id,
                'partner_id': order.partner_id.id,
                'operation': 'online_direct',
                'sale_order_ids': [Command.set(order.ids)],
                'tokenize': False,
            }
        )

    def _stripe_payment_data(self, transaction, status):
        return {
            'reference': transaction.reference,
            'payment_intent': {
                'id': f'pi_test_{transaction.id}',
                'amount': payment_utils.to_minor_currency_units(
                    transaction.amount, transaction.currency_id
                ),
                'currency': transaction.currency_id.name.lower(),
                'status': status,
                'description': transaction.reference,
            },
            'payment_method': {
                'type': 'card',
                'card': {'brand': 'visa'},
            },
        }

    def test_stripe_is_offered_on_the_webshop(self):
        order = self._order()
        public_env = self.env(user=self.env.ref('base.public_user'))
        providers = (
            public_env['payment.provider']
            .sudo()
            ._get_compatible_providers(
                self.company.id,
                self.partner.id,
                order.amount_total,
                order.currency_id.id,
            )
        )

        self.assertIn(self.provider, providers)
        self.assertIn(self.card_method, self.provider.payment_method_ids.filtered('active'))

    def test_pending_stripe_payment_does_not_start_bank_transfer_reservation(self):
        order = self._order()
        transaction = self._stripe_transaction(order)

        transaction._process('stripe', self._stripe_payment_data(transaction, 'processing'))

        self.assertEqual(transaction.state, 'pending')
        self.assertFalse(order.afa_stock_reserved_until)

    def test_stripe_payment_success_confirms_order_and_notifies_once(self):
        order = self._order()
        transaction = self._stripe_transaction(order)

        transaction._process('stripe', self._stripe_payment_data(transaction, 'succeeded'))
        self.assertEqual(transaction.state, 'done')

        transaction._post_process()

        self.assertEqual(order.state, 'sale')
        self.assertFalse(order.afa_stock_reserved_until)
        self.assertEqual(
            self.env['stock.quant']._get_available_quantity(
                self.product, self.warehouse.lot_stock_id
            ),
            0,
        )
        self.assertTrue(order.afa_is_paid)

        self.env['sale.order']._cron_send_paid_order_notifications()
        notices = self.env['mail.mail'].sudo().search([('subject', 'like', 'Comanda pagada')])
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices.email_to, 'botiga@example.invalid')
        self.assertTrue(order.afa_paid_order_email_sent)

        self.env['sale.order']._cron_send_paid_order_notifications()
        self.assertEqual(len(notices), 1)

    def test_stripe_payment_failure_leaves_order_unpaid_and_unconfirmed(self):
        order = self._order()
        transaction = self._stripe_transaction(order)

        transaction._process(
            'stripe', self._stripe_payment_data(transaction, 'requires_payment_method')
        )

        self.assertEqual(transaction.state, 'error')
        self.assertEqual(order.state, 'draft')
        self.assertFalse(order.afa_stock_reserved_until)
        self.assertFalse(order.afa_is_paid)
