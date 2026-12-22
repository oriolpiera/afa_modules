from datetime import timedelta
from unittest.mock import patch

from odoo import Command, fields
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase, tagged

from odoo.addons.afa_apparel_shop.models.payment_transaction import STRIPE_STOCK_RESERVATION
from odoo.addons.payment import utils as payment_utils


@tagged('post_install', '-at_install')
class TestAfaApparelStripePayment(TransactionCase):
    """Stripe card payments reserve stock while Odoo confirms the payment."""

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

    def _transaction_reference(self, order):
        prefix = order.name
        count = (
            self.env['payment.transaction']
            .sudo()
            .search_count([('reference', 'like', f'{prefix}%')])
        )
        return prefix if count == 0 else f'{prefix}-{count}'

    def _stripe_transaction(self, order):
        return self.env['payment.transaction'].create(
            {
                'provider_id': self.provider.id,
                'payment_method_id': self.card_method.id,
                'reference': self._transaction_reference(order),
                'amount': order.amount_total,
                'currency_id': order.currency_id.id,
                'partner_id': order.partner_id.id,
                'operation': 'online_direct',
                'sale_order_ids': [Command.set(order.ids)],
                'tokenize': False,
            }
        )

    def _wire_transfer_transaction(self, order):
        return self.env['payment.transaction'].create(
            {
                'provider_id': self.env.ref('payment.payment_provider_transfer').id,
                'payment_method_id': self.env.ref('payment_custom.payment_method_wire_transfer').id,
                'reference': self._transaction_reference(order),
                'amount': order.amount_total,
                'currency_id': order.currency_id.id,
                'partner_id': order.partner_id.id,
                'operation': 'online_direct',
                'sale_order_ids': [Command.set(order.ids)],
            }
        )

    def _start_stripe_payment(self, order):
        transaction = self._stripe_transaction(order)
        client_secret = f'pi_test_{transaction.id}_secret'

        def _mock_create_intent(_self):
            return {'client_secret': client_secret}

        with patch.object(
            type(self.env['payment.transaction']),
            '_stripe_create_intent',
            _mock_create_intent,
        ):
            values = transaction._get_processing_values()
        self.assertEqual(values['client_secret'], client_secret)
        return transaction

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

    def test_stripe_processing_reserves_stock_for_thirty_minutes(self):
        order = self._order()
        before = fields.Datetime.now()

        transaction = self._start_stripe_payment(order)

        expected_until = before + STRIPE_STOCK_RESERVATION
        self.assertAlmostEqual(
            (order.afa_stock_reserved_until - expected_until).total_seconds(),
            0,
            delta=2,
        )
        self.assertEqual(STRIPE_STOCK_RESERVATION, timedelta(minutes=30))
        self.assertEqual(order.afa_stock_reservation_kind, 'stripe')
        self.assertEqual(transaction.state, 'draft')
        self.assertEqual(self.website._get_product_available_qty(self.product), 0)

    def test_switching_stripe_order_to_bank_transfer_extends_hold_to_seven_days(self):
        order = self._order()
        self._start_stripe_payment(order)
        self.assertEqual(order.afa_stock_reservation_kind, 'stripe')
        transfer_transaction = self._wire_transfer_transaction(order)

        before = fields.Datetime.now()
        transfer_transaction._set_pending()

        expected_until = before + timedelta(days=7)
        self.assertAlmostEqual(
            (order.afa_stock_reserved_until - expected_until).total_seconds(),
            0,
            delta=2,
        )
        self.assertEqual(order.afa_stock_reservation_kind, 'bank_transfer')

    def test_repeated_bank_transfer_payment_does_not_extend_the_hold(self):
        order = self._order()
        self._wire_transfer_transaction(order)._set_pending()
        reserved_until = order.afa_stock_reserved_until

        self._wire_transfer_transaction(order)._set_pending()

        self.assertEqual(order.afa_stock_reserved_until, reserved_until)
        self.assertEqual(order.afa_stock_reservation_kind, 'bank_transfer')

    def test_stripe_reservation_blocks_bank_transfer_order(self):
        stripe_order = self._order()
        self._start_stripe_payment(stripe_order)
        transfer_order = self._order()
        transfer_transaction = self._wire_transfer_transaction(transfer_order)

        with self.assertRaises(ValidationError), self.cr.savepoint():
            transfer_transaction._set_pending()

        self.assertFalse(transfer_order.afa_stock_reserved_until)
        self.assertTrue(stripe_order._afa_has_active_web_stock_reservation())

    def test_bank_transfer_reservation_blocks_stripe_payment_start(self):
        transfer_order = self._order()
        self._wire_transfer_transaction(transfer_order)._set_pending()
        stripe_order = self._order()

        with self.assertRaises(ValidationError), self.cr.savepoint():
            self._start_stripe_payment(stripe_order)

        self.assertFalse(stripe_order.afa_stock_reserved_until)

    def test_pending_stripe_payment_keeps_stock_reservation(self):
        order = self._order()
        transaction = self._start_stripe_payment(order)

        transaction._process('stripe', self._stripe_payment_data(transaction, 'processing'))

        self.assertEqual(transaction.state, 'pending')
        self.assertTrue(order._afa_has_active_web_stock_reservation())

    def test_stripe_payment_success_confirms_order_and_notifies_once(self):
        order = self._order()
        transaction = self._start_stripe_payment(order)
        self.assertTrue(order._afa_has_active_web_stock_reservation())

        transaction._process('stripe', self._stripe_payment_data(transaction, 'succeeded'))
        self.assertEqual(transaction.state, 'done')

        transaction._post_process()

        self.assertEqual(order.state, 'sale')
        self.assertFalse(order._afa_has_active_web_stock_reservation())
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
        notices = self.env['mail.mail'].sudo().search([('subject', 'like', 'Comanda pagada')])
        self.assertEqual(len(notices), 1)

    def test_stripe_payment_failure_releases_reservation(self):
        order = self._order()
        transaction = self._start_stripe_payment(order)

        transaction._process(
            'stripe', self._stripe_payment_data(transaction, 'requires_payment_method')
        )

        self.assertEqual(transaction.state, 'error')
        self.assertEqual(order.state, 'draft')
        self.assertFalse(order.afa_stock_reserved_until)
        self.assertFalse(order.afa_stock_reservation_kind)
        self.assertFalse(order.afa_is_paid)
        self.assertEqual(self.website._get_product_available_qty(self.product), 1)
