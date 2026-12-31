import html
import re
from unittest.mock import patch

from odoo import fields
from odoo.tests.common import TransactionCase
from odoo.tools import format_date


class TestInvoiceReceipt(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['account.chart.template'].try_loading('generic_coa', cls.env.company)
        cls.sales_journal = cls.env['account.journal'].search(
            [('type', '=', 'sale'), ('company_id', '=', cls.env.company.id)], limit=1
        )
        cash_account = cls.env['account.account'].search(
            [('account_type', '=', 'asset_cash')], limit=1
        )
        cls.cash_journal = cls.env['account.journal'].create(
            {
                'name': 'Receipt Test Cash',
                'code': 'RCPX',
                'type': 'cash',
                'default_account_id': cash_account.id,
            }
        )
        cls.bank = cls.env['res.bank'].create({'name': 'Receipt Test Bank'})
        cls.partner = cls.env['res.partner'].create({'name': 'Receipt Payer'})
        cls.company_bank = cls.env['res.partner.bank'].create(
            {
                'partner_id': cls.env.company.partner_id.id,
                'acc_number': 'ES9121000418450200051332',
                'bank_id': cls.bank.id,
            }
        )
        cls.payer_bank = cls.env['res.partner.bank'].create(
            {
                'partner_id': cls.partner.id,
                'acc_number': 'ES52 0182 2782 5688 3882 1868',
                'bank_id': cls.bank.id,
            }
        )
        cls.invoice = cls.env['account.move'].create(
            {
                'move_type': 'out_invoice',
                'journal_id': cls.sales_journal.id,
                'partner_id': cls.partner.id,
                'partner_bank_id': cls.company_bank.id,
                'invoice_line_ids': [
                    (0, 0, {'name': 'Family dues', 'quantity': 1, 'price_unit': 120})
                ],
            }
        )

    def _payment_mode(self, name, method_ref):
        return self.env['account.payment.mode'].create(
            {
                'name': name,
                'bank_account_link': 'variable',
                'payment_method_id': self.env.ref(method_ref).id,
            }
        )

    def _render_receipt_email(self, invoice):
        template = self.env.ref('afa_invoice_receipt.email_template_edi_receipt')
        return template._render_field('body_html', invoice.ids)[invoice.id]

    def test_sepa_direct_debit_mode_email_announces_debit(self):
        self.env['account.banking.mandate'].create(
            {
                'format': 'sepa',
                'type': 'recurrent',
                'scheme': 'CORE',
                'signature_date': fields.Date.today(),
                'partner_bank_id': self.payer_bank.id,
                'state': 'valid',
                'unique_mandate_reference': 'RECEIPT-MODE-DD-01',
            }
        )
        payment_mode = self._payment_mode(
            'Receipt debit mode test', 'account_banking_sepa_direct_debit.sepa_direct_debit'
        )
        self.invoice.write({'payment_mode_id': payment_mode.id})

        self.assertTrue(self.invoice.afa_receipt_direct_debit)
        self.assertEqual(self.invoice.afa_receipt_payer_iban, '****1868')
        body = self._render_receipt_email(self.invoice)
        self.assertIn("Girarem l'import al compte bancari", body)
        self.assertIn('****1868', body)

    def test_manual_transfer_mode_email_asks_for_transfer_not_debit(self):
        self.env['account.banking.mandate'].create(
            {
                'format': 'sepa',
                'type': 'recurrent',
                'scheme': 'CORE',
                'signature_date': fields.Date.today(),
                'partner_bank_id': self.payer_bank.id,
                'state': 'valid',
                'unique_mandate_reference': 'RECEIPT-MODE-TRANSFER-01',
            }
        )
        payment_mode = self._payment_mode(
            'Receipt transfer mode test', 'account.account_payment_method_manual_in'
        )
        self.invoice.write({'payment_mode_id': payment_mode.id, 'partner_bank_id': False})

        self.assertFalse(self.invoice.afa_receipt_direct_debit)
        self.assertFalse(self.invoice.afa_receipt_payer_iban)
        self.assertEqual(self.invoice.afa_receipt_transfer_iban, self.company_bank.acc_number)
        body = self._render_receipt_email(self.invoice)
        self.assertIn('Per pagar, feu una transferència a', body)
        self.assertIn(self.company_bank.acc_number, body)
        self.assertNotIn('Girarem', body)
        self.assertNotIn('No tenim un compte bancari on girar-vos el rebut', body)

    def test_manual_transfer_mode_report_asks_for_transfer(self):
        payment_mode = self._payment_mode(
            'Receipt transfer report test', 'account.account_payment_method_manual_in'
        )
        self.invoice.write({'payment_mode_id': payment_mode.id, 'partner_bank_id': False})

        report = self.env.ref('account.account_invoices')
        rendered, _content_type = report._render_qweb_html(
            'account.account_invoices', self.invoice.ids
        )
        text = html.unescape(re.sub(r'<[^>]+>', ' ', rendered.decode()))

        self.assertIn('Per pagar, feu una transferència', text)
        self.assertIn(self.company_bank.acc_number, text)
        self.assertNotIn('No tenim un compte bancari on girar-vos el rebut', text)

    def test_manual_transfer_mode_without_company_bank_asks_to_contact(self):
        payment_mode = self._payment_mode(
            'Receipt transfer no-bank test', 'account.account_payment_method_manual_in'
        )
        self.invoice.write({'payment_mode_id': payment_mode.id, 'partner_bank_id': False})
        self.company_bank.active = False

        self.assertFalse(self.invoice.afa_receipt_transfer_iban)
        body = self._render_receipt_email(self.invoice)
        self.assertIn('contacteu-nos i us enviarem les dades del compte', body)
        self.assertNotIn('Girarem', body)

    def test_receipt_transfer_iban_follows_company_bank_updates(self):
        payment_mode = self._payment_mode(
            'Receipt transfer refresh test', 'account.account_payment_method_manual_in'
        )
        self.invoice.write({'payment_mode_id': payment_mode.id, 'partner_bank_id': False})
        self.assertEqual(self.invoice.afa_receipt_transfer_iban, self.company_bank.acc_number)

        self.company_bank.acc_number = 'ES6621000418401234567891'
        self.assertEqual(self.invoice.afa_receipt_transfer_iban, self.company_bank.acc_number)
        self.assertIn('ES66', self.invoice.afa_receipt_transfer_iban)

        self.company_bank.active = False
        self.assertFalse(self.invoice.afa_receipt_transfer_iban)

    def test_valid_mandate_exposes_masked_payer_account_and_bank(self):
        mandate = self.env['account.banking.mandate'].create(
            {
                'format': 'sepa',
                'type': 'recurrent',
                'scheme': 'CORE',
                'signature_date': fields.Date.today(),
                'partner_bank_id': self.payer_bank.id,
                'state': 'valid',
                'unique_mandate_reference': 'RECEIPT-TEST-01',
            }
        )

        self.invoice._compute_afa_receipt_bank_details()

        self.assertEqual(self.invoice._afa_receipt_get_mandate(), mandate)
        self.assertEqual(self.invoice.afa_receipt_payer_iban, '****1868')
        self.assertEqual(self.invoice.afa_receipt_payer_bank, 'Receipt Test Bank')
        self.assertFalse(self.invoice.afa_receipt_transfer_iban)

    def test_missing_valid_mandate_uses_company_transfer_account(self):
        self.invoice._compute_afa_receipt_bank_details()

        self.assertFalse(self.invoice.afa_receipt_payer_iban)
        self.assertFalse(self.invoice.afa_receipt_payer_bank)
        self.assertEqual(self.invoice.afa_receipt_transfer_iban, self.company_bank.acc_number)

    def test_customer_invoice_uses_receipt_email_template(self):
        template = self.invoice._get_mail_template()

        self.assertEqual(template, self.env.ref('afa_invoice_receipt.email_template_edi_receipt'))

    def test_receipt_hides_payment_mode_full_iban_and_labels_masked_iban(self):
        mandate = self.env['account.banking.mandate'].create(
            {
                'format': 'sepa',
                'type': 'recurrent',
                'scheme': 'CORE',
                'signature_date': fields.Date.today(),
                'partner_bank_id': self.payer_bank.id,
                'state': 'valid',
                'unique_mandate_reference': 'RECEIPT-FULL-IBAN-01',
            }
        )
        payment_mode = self.env['account.payment.mode'].create(
            {
                'name': 'Receipt full-bank test',
                'bank_account_link': 'variable',
                'payment_method_id': self.env.ref('account.account_payment_method_manual_in').id,
                'show_bank_account': 'full',
            }
        )
        self.invoice.write(
            {
                'payment_mode_id': payment_mode.id,
                'partner_bank_id': self.payer_bank.id,
                'mandate_id': mandate.id,
            }
        )

        report = self.env.ref('account.account_invoices')
        rendered, _content_type = report._render_qweb_html(
            'account.account_invoices', self.invoice.ids
        )

        self.assertNotIn(self.payer_bank.acc_number, rendered.decode())
        self.assertIn('****1868', rendered.decode())
        self.assertIn('IBAN:', rendered.decode())

    def test_residual_label_xpath_survives_translation(self):
        base_view = self.env.ref('account.report_invoice_document')
        original_arch = base_view.arch_db
        self.assertIn('<td>Amount Due</td>', original_arch)
        translated_arch = original_arch.replace('<td>Amount Due</td>', '<td>Import pendent</td>', 1)

        with self.cr.savepoint():
            base_view.write({'arch_db': translated_arch})
            try:
                report = self.env.ref('account.account_invoices')
                rendered, _content_type = report._render_qweb_html(
                    'account.account_invoices', self.invoice.ids
                )
            finally:
                base_view.write({'arch_db': original_arch})

        text = html.unescape(re.sub(r'<[^>]+>', ' ', rendered.decode()))
        self.assertIn('Data del rebut', text)
        self.assertIn('Total del rebut', text)

    def test_customer_report_hides_tax_breakdown_and_shows_transfer_guidance(self):
        self.env.company.vat = 'ES12345678'
        self.partner.vat = 'ES87654321'
        tax = self.env['account.tax'].search(
            [('type_tax_use', '=', 'sale'), ('amount', '>', 0)], limit=1
        )
        if tax:
            self.invoice.invoice_line_ids.tax_ids = [(6, 0, tax.ids)]

        report = self.env.ref('account.account_invoices')
        html, _content_type = report._render_qweb_html('account.account_invoices', self.invoice.ids)
        rendered = html.decode()

        self.assertIn('No tenim un compte bancari on girar-vos el rebut.', rendered)
        self.assertIn(self.company_bank.acc_number, rendered)
        self.assertNotIn('Untaxed Amount', rendered)
        self.assertNotIn('Taxes', rendered)
        self.assertNotIn('ES87654321', rendered)

    def test_receipt_report_shows_only_receipt_date_and_has_no_invoice_wording(self):
        self.invoice.invoice_date = fields.Date.from_string('2026-10-03')
        self.invoice.invoice_date_due = fields.Date.from_string('2026-10-31')
        self.invoice.delivery_date = fields.Date.from_string('2026-09-30')
        self.invoice.taxable_supply_date = fields.Date.from_string('2026-09-29')

        report = self.env.ref('account.account_invoices')
        rendered, _content_type = report._render_qweb_html(
            'account.account_invoices', self.invoice.ids
        )
        text = html.unescape(re.sub(r'<[^>]+>', ' ', rendered.decode()))

        self.assertIn('Data del rebut', text)
        self.assertIn(format_date(self.env, self.invoice.invoice_date), text)
        self.assertNotIn(format_date(self.env, self.invoice.invoice_date_due), text)
        self.assertNotIn(format_date(self.env, self.invoice.delivery_date), text)
        self.assertNotIn(format_date(self.env, self.invoice.taxable_supply_date), text)
        self.assertNotRegex(text, r'\b(invoice|factura)\b')

    def test_receipt_report_shows_payment_date(self):
        payment_date = fields.Date.from_string('2026-11-01')

        def compute_payment_widget(moves):
            for move in moves:
                move.invoice_payments_widget = {
                    'content': [
                        {
                            'date': payment_date,
                            'is_refund': False,
                            'is_exchange': False,
                            'amount': 120,
                            'currency_id': move.currency_id.id,
                        }
                    ]
                }

        with patch.object(
            type(self.invoice),
            '_compute_payments_widget_reconciled_info',
            compute_payment_widget,
        ):
            self.invoice.invalidate_recordset(['invoice_payments_widget'])
            report = self.env.ref('account.account_invoices')
            rendered, _content_type = report._render_qweb_html(
                'account.account_invoices', self.invoice.ids
            )

        text = html.unescape(re.sub(r'<[^>]+>', ' ', rendered.decode()))
        self.assertIn('Data de pagament', text)
        self.assertIn(format_date(self.env, payment_date), text)

    def _render_in_payment_receipt_email(self):
        bank_account = self.env['account.account'].create(
            {
                'name': 'Receipt Test Bank Account',
                'code': 'RCBANK',
                'account_type': 'asset_cash',
            }
        )
        outstanding_account = self.env['account.account'].create(
            {
                'name': 'Receipt Test Outstanding',
                'code': 'RCPOUT',
                'account_type': 'asset_current',
                'reconcile': True,
            }
        )
        bank_journal = self.env['account.journal'].create(
            {
                'name': 'Receipt Test Bank Journal',
                'code': 'RCBQ',
                'type': 'bank',
                'default_account_id': bank_account.id,
            }
        )
        bank_journal.inbound_payment_method_line_ids.write(
            {'payment_account_id': outstanding_account.id}
        )
        self.invoice.action_post()
        # The community account module always resolves in_payment to paid when
        # the payment is not yet matched with a bank statement; production
        # installs the accountant module that enables the in_payment state.
        with patch.object(
            type(self.invoice), '_get_invoice_in_payment_state', return_value='in_payment'
        ):
            self.env['account.payment.register'].with_context(
                active_model='account.move', active_ids=self.invoice.ids
            ).create(
                {'journal_id': bank_journal.id, 'payment_date': fields.Date.today()}
            ).action_create_payments()
            self.invoice.invalidate_recordset(['payment_state'])
            self.assertEqual(self.invoice.payment_state, 'in_payment')
            return self._render_receipt_email(self.invoice)

    def test_in_payment_receipt_announces_bank_collection(self):
        self.env['account.banking.mandate'].create(
            {
                'format': 'sepa',
                'type': 'recurrent',
                'scheme': 'CORE',
                'signature_date': fields.Date.today(),
                'partner_bank_id': self.payer_bank.id,
                'state': 'valid',
                'unique_mandate_reference': 'RECEIPT-IN-PAYMENT-01',
            }
        )
        body = self._render_in_payment_receipt_email()

        self.assertTrue(self.invoice.afa_receipt_direct_debit)
        self.assertIn('Hem girat la factura al banc, i se us cobrarà', body)
        self.assertIn('al compte <strong>****1868</strong>', body)
        self.assertNotIn('Consta com a pagat.', body)

    def test_in_payment_transfer_receipt_does_not_announce_bank_charge(self):
        payment_mode = self._payment_mode(
            'Receipt in-payment transfer test', 'account.account_payment_method_manual_in'
        )
        self.invoice.write({'payment_mode_id': payment_mode.id})
        body = self._render_in_payment_receipt_email()

        self.assertFalse(self.invoice.afa_receipt_direct_debit)
        self.assertIn('Hem registrat el pagament, que està pendent de confirmació bancària.', body)
        self.assertNotIn('Hem girat la factura al banc', body)
        self.assertNotIn('Consta com a pagat.', body)

    def test_paid_receipt_does_not_show_transfer_instructions(self):
        self.invoice.action_post()
        payment_register = (
            self.env['account.payment.register']
            .with_context(active_model='account.move', active_ids=self.invoice.ids)
            .create(
                {
                    'journal_id': self.cash_journal.id,
                    'payment_date': fields.Date.today(),
                }
            )
        )
        payment_register.action_create_payments()

        self.assertEqual(self.invoice.payment_state, 'paid')
        self.assertEqual(self.invoice.amount_residual, 0)
        report = self.env.ref('account.account_invoices')
        rendered, _content_type = report._render_qweb_html(
            'account.account_invoices', self.invoice.ids
        )
        text = html.unescape(re.sub(r'<[^>]+>', ' ', rendered.decode()))

        self.assertNotIn('No tenim un compte bancari on girar-vos el rebut.', text)
        self.assertNotIn(self.company_bank.acc_number, text)
        body = self._render_receipt_email(self.invoice)
        self.assertIn('Consta com a pagat.', body)
        self.assertNotIn('Hem girat la factura al banc', body)
