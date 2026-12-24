from odoo import Command, fields
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase, tagged

from odoo.addons.afa_apparel_shop.controllers.payment import PaymentPortal
from odoo.addons.website_sale.tests.common import MockRequest


@tagged('post_install', '-at_install')
class TestAfaApparelSepaPayment(TransactionCase):
    """SEPA direct debit checkout reserves stock until the remittance is uploaded."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        eur = cls.env.ref('base.EUR')
        eur.active = True
        cls.company.write(
            {
                'sepa_creditor_identifier': 'FR78ZZZ424242',
            }
        )
        cls.env.user.group_ids |= cls.env.ref('afa_family.group_family_manager')
        cls.env.user.group_ids |= cls.env.ref('account.group_account_user')
        cls.env.user.group_ids |= cls.env.ref('account_payment_order.group_account_payment')
        cls.env.user.group_ids |= cls.env.ref('account.group_account_manager')

        cls.website = cls.env['website'].search([('company_id', '=', cls.company.id)], limit=1)
        cls.warehouse = cls.env['stock.warehouse'].search(
            [('company_id', '=', cls.company.id)], limit=1
        )
        cls.eur_pricelist = cls.env['product.pricelist'].create(
            {
                'name': 'AFA SEPA Shop EUR',
                'currency_id': eur.id,
                'company_id': cls.company.id,
            }
        )
        cls.product = cls.env['product.product'].create(
            {
                'name': 'AFA SEPA Test Tracksuit',
                'is_storable': True,
                'allow_out_of_stock_order': False,
                'list_price': 35,
            }
        )
        cls.env['stock.quant']._update_available_quantity(
            cls.product, cls.warehouse.lot_stock_id, 1
        )
        cls.provider = cls.env.ref('afa_apparel_shop.payment_provider_afa_sepa')
        cls.method = cls.env.ref('afa_apparel_shop.payment_method_afa_sepa_direct_debit')
        cls.provider.write({'state': 'enabled', 'is_published': True})

        receivable = cls.env['account.account'].search(
            [('account_type', '=', 'asset_receivable')], limit=1
        )
        if not receivable:
            raise AssertionError('The test company needs a receivable account.')
        cls.guardian = cls.env['res.partner'].create(
            {
                'name': 'AFA SEPA Shop Guardian',
                'email': 'sepa.shop.guardian@example.invalid',
                'afa_family_role': 'guardian',
                'property_account_receivable_id': receivable.id,
            }
        )
        cls.family = cls.env['afa.family'].create(
            {
                'name': 'AFA SEPA Shop Family',
                'billing_partner_id': cls.guardian.id,
            }
        )
        cls.bank = cls.env['res.bank'].create({'name': 'SEPA Shop Bank', 'bic': 'PSSTFRPPXXX'})
        cls.payer_bank = cls.env['res.partner.bank'].create(
            {
                'partner_id': cls.guardian.id,
                'acc_number': 'FR76 3000 6000 0112 3456 7890 189',
                'bank_id': cls.bank.id,
            }
        )
        cls.payer_bank._compute_acc_type()
        cls.mandate = cls.env['account.banking.mandate'].create(
            {
                'format': 'sepa',
                'type': 'recurrent',
                'scheme': 'CORE',
                'signature_date': fields.Date.today(),
                'partner_bank_id': cls.payer_bank.id,
                'state': 'valid',
                'unique_mandate_reference': 'AFA-SHOP-TEST-01',
            }
        )
        creditor_bank = cls.env['res.partner.bank'].create(
            {
                'partner_id': cls.company.partner_id.id,
                'acc_number': 'ES52 0182 2782 5688 3882 1868',
                'bank_id': cls.bank.id,
            }
        )
        creditor_bank._compute_acc_type()
        cls.outstanding = cls.env['account.account'].create(
            {
                'name': 'AFA SEPA Shop outstanding',
                'code': 'SHOP01',
                'account_type': 'asset_current',
                'reconcile': True,
            }
        )
        sepa_method = cls.env.ref('account_banking_sepa_direct_debit.sepa_direct_debit')
        cls.journal = cls.env['account.journal'].create(
            {
                'name': 'AFA SEPA Shop Bank',
                'code': 'SHOPB',
                'type': 'bank',
                'bank_account_id': creditor_bank.id,
                'suspense_account_id': cls.outstanding.id,
                'inbound_payment_method_line_ids': [
                    Command.create(
                        {
                            'payment_method_id': sepa_method.id,
                            'payment_account_id': cls.outstanding.id,
                        }
                    )
                ],
            }
        )
        cls.mode = cls.env['account.payment.mode'].create(
            {
                'name': 'AFA SEPA Shop Core',
                'bank_account_link': 'fixed',
                'fixed_journal_id': cls.journal.id,
                'payment_method_id': sepa_method.id,
                'group_lines': False,
            }
        )

    def _order(self, partner=None, qty=1):
        partner = partner or self.guardian
        order = self.env['sale.order'].create(
            {
                'partner_id': partner.id,
                'partner_invoice_id': partner.id,
                'pricelist_id': self.eur_pricelist.id,
                'website_id': self.website.id,
                'warehouse_id': self.warehouse.id,
                'order_line': [
                    Command.create(
                        {
                            'product_id': self.product.id,
                            'product_uom_qty': qty,
                            'price_unit': 35,
                        }
                    )
                ],
            }
        )
        order.currency_id.active = True
        return order

    def _transaction(
        self, order, *, partner=None, amount=None, method=None, provider=None, consent=True
    ):
        prefix = order.name
        count = (
            self.env['payment.transaction']
            .sudo()
            .search_count([('reference', 'like', f'{prefix}%')])
        )
        reference = prefix if count == 0 else f'{prefix}-{count}'
        return self.env['payment.transaction'].create(
            {
                'provider_id': (provider or self.provider).id,
                'payment_method_id': (method or self.method).id,
                'reference': reference,
                'amount': order.amount_total if amount is None else amount,
                'currency_id': order.currency_id.id,
                'partner_id': (partner or order.partner_id).id,
                'operation': 'online_direct',
                'sale_order_ids': [Command.set(order.ids)],
                'afa_sepa_shop_consent': consent,
            }
        )

    def _compatible_providers(self, order, partner=None):
        partner = partner or order.partner_id
        return (
            self.env['payment.provider']
            .sudo()
            ._get_compatible_providers(
                self.company.id,
                partner.id,
                order.amount_total,
                currency_id=order.currency_id.id,
                sale_order_id=order.id,
            )
        )

    def _prepare_wizard(self, invoice):
        wizard = self.env['afa.sepa.wizard'].create(
            {
                'invoice_ids': [Command.set(invoice.ids)],
                'payment_mode_id': self.mode.id,
                'journal_id': self.journal.id,
            }
        )
        wizard.action_preview()
        return wizard

    def test_provider_is_offered_only_to_billing_guardian_with_valid_mandate(self):
        order = self._order()
        self.assertIn(self.provider, self._compatible_providers(order))

        other = self.env['res.partner'].create({'name': 'No family customer'})
        other_order = self._order(partner=other)
        self.assertNotIn(self.provider, self._compatible_providers(other_order, other))

        other_guardian = self.env['res.partner'].create(
            {
                'name': 'Second family guardian',
                'afa_family_role': 'guardian',
                'afa_family_id': self.family.id,
            }
        )
        guardian_order = self._order(partner=other_guardian)
        self.assertNotIn(self.provider, self._compatible_providers(guardian_order, other_guardian))

        self.mandate.state = 'cancel'
        self.assertNotIn(self.provider, self._compatible_providers(order))

    def test_sepa_pending_creates_posted_invoice_and_non_expiring_hold(self):
        order = self._order()
        transaction = self._transaction(order)

        transaction._set_pending()

        self.assertEqual(transaction.state, 'pending')
        self.assertTrue(order.afa_sepa_shop_pending)
        self.assertTrue(order.afa_sepa_shop_consent_at)
        invoice = order.afa_sepa_shop_invoice_id
        self.assertTrue(invoice)
        self.assertEqual(invoice.state, 'posted')
        self.assertEqual(invoice.partner_id, self.guardian)
        self.assertEqual(invoice.mandate_id, self.mandate)
        self.assertEqual(invoice.amount_total, order.amount_total)
        self.assertEqual(invoice.currency_id, order.currency_id)
        self.assertIn(invoice, order.invoice_ids)
        self.assertEqual(order.state, 'draft')
        self.assertEqual(order.afa_stock_reservation_kind, 'sepa')
        self.assertFalse(order.afa_stock_reserved_until)
        self.assertTrue(order._afa_has_active_web_stock_reservation())
        self.assertEqual(self.website._get_product_available_qty(self.product), 0)

        self.env['sale.order']._cron_cancel_expired_web_stock_reservations()

        self.assertNotEqual(order.state, 'cancel')
        self.assertTrue(order.afa_sepa_shop_pending)
        self.assertEqual(self.website._get_product_available_qty(self.product), 0)

    def test_sepa_rejects_customer_without_usable_mandate(self):
        self.mandate.state = 'cancel'
        order = self._order()
        transaction = self._transaction(order)

        with self.assertRaises(ValidationError), self.cr.savepoint():
            transaction._set_pending()

        order.invalidate_recordset()
        self.assertFalse(order.afa_sepa_shop_pending)
        self.assertFalse(order.afa_sepa_shop_invoice_id)
        self.assertFalse(order.afa_stock_reservation_kind)
        self.assertEqual(self.website._get_product_available_qty(self.product), 1)

    def test_sepa_rejects_without_server_consent(self):
        order = self._order()
        transaction = self._transaction(order, consent=False)

        with (
            self.assertRaisesRegex(ValidationError, 'authorization must be accepted'),
            self.cr.savepoint(),
        ):
            transaction._set_pending()

        order.invalidate_recordset()
        self.assertFalse(order.afa_sepa_shop_pending)
        self.assertFalse(order.afa_sepa_shop_consent_at)
        self.assertFalse(order.afa_sepa_shop_invoice_id)
        self.assertFalse(order.afa_stock_reservation_kind)
        self.assertEqual(self.website._get_product_available_qty(self.product), 1)

    def test_sepa_open_invoice_locks_order_and_line_changes(self):
        order = self._order()
        self._transaction(order)._set_pending()
        line = order.order_line.ensure_one()
        invoice = order.afa_sepa_shop_invoice_id

        with self.assertRaisesRegex(ValidationError, 'SEPA invoice'), self.cr.savepoint():
            line.write({'price_unit': 99})
        with self.assertRaisesRegex(ValidationError, 'SEPA invoice'), self.cr.savepoint():
            line.write({'technical_price_unit': 99})
        with self.assertRaisesRegex(ValidationError, 'SEPA invoice'), self.cr.savepoint():
            line.write({'tax_ids': [Command.clear()]})
        with self.assertRaisesRegex(ValidationError, 'SEPA invoice'), self.cr.savepoint():
            order.write(
                {
                    'order_line': [
                        Command.create(
                            {
                                'product_id': self.product.id,
                                'product_uom_qty': 1,
                                'price_unit': 35,
                            }
                        )
                    ]
                }
            )
        with self.assertRaisesRegex(ValidationError, 'SEPA invoice'), self.cr.savepoint():
            self.env['sale.order.line'].create(
                {
                    'order_id': order.id,
                    'product_id': self.product.id,
                    'product_uom_qty': 1,
                    'price_unit': 35,
                }
            )
        with self.assertRaisesRegex(ValidationError, 'SEPA invoice'), self.cr.savepoint():
            self.env['sale.order.line'].with_context(default_order_id=order.id).create(
                {
                    'product_id': self.product.id,
                    'product_uom_qty': 1,
                    'price_unit': 35,
                }
            )
        with self.assertRaisesRegex(ValidationError, 'SEPA invoice'), self.cr.savepoint():
            line.unlink()
        with self.assertRaisesRegex(ValidationError, 'SEPA invoice'), self.cr.savepoint():
            order.unlink()
        self.assertEqual(line.price_unit, 35)
        self.assertEqual(order.amount_total, invoice.amount_total)

    def test_payment_controller_forwards_consent_flag(self):
        order = self._order()
        PaymentPortal._validate_transaction_kwargs({'afa_sepa_shop_consent': True})
        with MockRequest(self.env, website=self.website):
            transaction = PaymentPortal()._create_transaction(
                provider_id=self.provider.id,
                payment_method_id=self.method.id,
                token_id=None,
                amount=order.amount_total,
                currency_id=order.currency_id.id,
                partner_id=self.guardian.id,
                flow='redirect',
                tokenization_requested=False,
                landing_route='/shop/payment/validate',
                reference_prefix=order.name,
                custom_create_values={'sale_order_ids': [Command.set(order.ids)]},
                afa_sepa_shop_consent=True,
                sale_order_id=order.id,
            )
        self.assertTrue(transaction.afa_sepa_shop_consent)
        self.assertEqual(transaction.sale_order_ids, order)

    def test_remittance_upload_confirms_order(self):
        order = self._order()
        transaction = self._transaction(order)
        transaction._set_pending()
        order.action_quotation_sent()
        invoice = order.afa_sepa_shop_invoice_id

        wizard = self._prepare_wizard(invoice)
        self.assertTrue(wizard.line_ids.eligible, wizard.line_ids.reason)
        action = wizard.action_prepare()
        self.assertEqual(action['res_model'], 'account.payment.order')
        debit_order = self.env['account.payment.order'].browse(action['res_id'])
        line = debit_order.payment_line_ids.ensure_one()
        self.assertEqual(line.move_line_id.move_id, invoice)
        self.assertEqual(line.mandate_id, self.mandate)
        self.assertEqual(line.partner_id, self.guardian)
        self.assertEqual(order.state, 'sent')
        self.assertTrue(order.afa_sepa_shop_pending)

        debit_order.draft2open()
        debit_order.open2generated()
        debit_order.generated2uploaded()

        self.assertEqual(order.state, 'sale')
        self.assertFalse(order.afa_sepa_shop_pending)
        self.assertIn(invoice.payment_state, ('paid', 'in_payment'))
        self.assertTrue(order.afa_is_paid)
        self.assertEqual(order.invoice_ids, invoice)
        self.assertEqual(self.website._get_product_available_qty(self.product), 0)

    def test_sepa_hold_blocks_other_checkout(self):
        transfer_order = self._order()
        transfer_transaction = self._transaction(
            transfer_order,
            method=self.env.ref('payment_custom.payment_method_wire_transfer'),
            provider=self.env.ref('payment.payment_provider_transfer'),
        )
        transfer_transaction._set_pending()
        self.assertEqual(transfer_order.afa_stock_reservation_kind, 'bank_transfer')
        self.assertTrue(transfer_order.afa_stock_reserved_until)

        sepa_order = self._order()
        sepa_transaction = self._transaction(sepa_order)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            sepa_transaction._set_pending()

        self.assertTrue(transfer_order._afa_has_active_web_stock_reservation())
        self.assertEqual(self.website._get_product_available_qty(self.product), 0)

    def test_starting_another_payment_does_not_shorten_sepa_hold(self):
        order = self._order()
        self._transaction(order)._set_pending()
        self.assertEqual(order.afa_stock_reservation_kind, 'sepa')
        self.assertFalse(order.afa_stock_reserved_until)

        self._transaction(
            order,
            method=self.env.ref('payment_custom.payment_method_wire_transfer'),
            provider=self.env.ref('payment.payment_provider_transfer'),
        )._set_pending()

        self.assertEqual(order.afa_stock_reservation_kind, 'sepa')
        self.assertFalse(order.afa_stock_reserved_until)
        self.assertTrue(order._afa_has_active_web_stock_reservation())
