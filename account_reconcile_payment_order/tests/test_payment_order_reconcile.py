# Copyright 2026 Oriol Piera
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Payment order badge tests for the OCA bank reconciliation form.

The setup is self-contained (no afa_* records) so the module and its tests can
be lifted into OCA/account-reconcile as-is.
"""

from odoo import fields
from odoo.tests import Form, TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestPaymentOrderReconcile(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        company = cls.env['res.company'].create(
            {
                'name': 'Reconcile batch company',
                'currency_id': cls.env.ref('base.EUR').id,
            }
        )
        cls.env.user.write(
            {
                'company_ids': [(4, company.id)],
                'company_id': company.id,
            }
        )
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=[company.id]))
        cls.company = company
        cls.env['account.chart.template'].try_loading('generic_coa', company)
        cls.env.user.group_ids |= cls.env.ref('account.group_account_user')
        cls.env.user.group_ids |= cls.env.ref('account.group_account_manager')
        cls.env.user.group_ids |= cls.env.ref('account_payment_order.group_account_payment')

        def account(code, name, account_type, reconcile=False):
            return cls.env['account.account'].create(
                {
                    'name': name,
                    'code': code,
                    'account_type': account_type,
                    'reconcile': reconcile,
                    'company_ids': [(6, 0, company.ids)],
                }
            )

        cls.receivable_account = account(
            'RCP001', 'Test receivable', 'asset_receivable', reconcile=True
        )
        # A statement suspense account distinct from the payment (outstanding)
        # account, so injected counterparts never trip the widget's "can't
        # reconcile against suspense" guard.
        cls.suspense_account = account(
            'SUS001', 'Statement suspense', 'asset_current', reconcile=True
        )
        cls.outstanding_account = account(
            'OUT001', 'Outstanding receipts', 'asset_current', reconcile=True
        )
        cls.income_account = account('INC001', 'Test income', 'income')
        cls.partner = cls.env['res.partner'].create(
            {
                'name': 'Batch payer',
                'property_account_receivable_id': cls.receivable_account.id,
                'company_id': company.id,
            }
        )
        cls.journal = cls.env['account.journal'].create(
            {
                'name': 'Reconcile batch bank',
                'code': 'RCHB',
                'type': 'bank',
                'company_id': company.id,
                'suspense_account_id': cls.suspense_account.id,
                'default_account_id': cls.outstanding_account.id,
            }
        )
        cls.payment_method = cls.env.ref('account.account_payment_method_manual_in')
        cls.mode = cls.env['account.payment.mode'].create(
            {
                'name': 'Reconcile batch inbound',
                'company_id': company.id,
                'bank_account_link': 'fixed',
                'fixed_journal_id': cls.journal.id,
                'payment_method_id': cls.payment_method.id,
                'group_lines': False,
            }
        )
        cls.invoice_1 = cls._make_invoice(100.0, 'BATCH-INV-1')
        cls.invoice_2 = cls._make_invoice(50.0, 'BATCH-INV-2')

    @classmethod
    def _make_invoice(cls, amount, name):
        invoice = cls.env['account.move'].create(
            {
                'move_type': 'out_invoice',
                'partner_id': cls.partner.id,
                'ref': name,
                'invoice_line_ids': [
                    (
                        0,
                        0,
                        {
                            'name': name,
                            'account_id': cls.income_account.id,
                            'quantity': 1,
                            'price_unit': amount,
                        },
                    )
                ],
            }
        )
        invoice.action_post()
        return invoice

    @classmethod
    def _uploaded_order(cls, invoices):
        order = cls.env['account.payment.order'].create(
            {
                'payment_type': 'inbound',
                'payment_mode_id': cls.mode.id,
                'journal_id': cls.journal.id,
                'company_id': cls.company.id,
                'date_prefered': 'now',
            }
        )
        for invoice in invoices:
            receivable = invoice.line_ids.filtered(
                lambda line: (
                    line.account_id == cls.receivable_account
                    and not line.reconciled
                    and line.amount_residual > 0
                )
            )
            cls.env['account.payment.line'].create(receivable._prepare_payment_line_vals(order))
        order.draft2open()
        order.open2generated()
        order.generated2uploaded()
        return order

    def _statement_line(self, amount):
        return self.env['account.bank.statement.line'].create(
            {
                'journal_id': self.journal.id,
                'date': fields.Date.today(),
                'payment_ref': 'BATCH-STMT',
                'amount': amount,
            }
        )

    def setUp(self):
        super().setUp()
        self.order = self._uploaded_order(self.invoice_1 | self.invoice_2)
        self.order_total = self.order.total_company_currency
        self.pending_lines = self.env['account.move.line']
        for payment in self.order.payment_ids:
            self.pending_lines |= payment._seek_for_lines()[0]

    def test_payment_order_badge_injects_full_batch(self):
        """Selecting a badge adds every payment line of the order at once."""
        self.assertAlmostEqual(self.order_total, 150.0)
        self.assertEqual(len(self.order.payment_ids), 2)
        statement_line = self._statement_line(self.order_total)
        with Form(
            statement_line,
            view='account_reconcile_oca.bank_statement_line_form_reconcile_view',
        ) as form:
            self.assertFalse(form.can_reconcile)
            form.add_payment_order_id = self.order
            self.assertAlmostEqual(form.payment_order_pending_amount, 150.0, places=2)
            self.assertAlmostEqual(form.payment_order_difference, 0.0, places=2)
            self.assertTrue(form.can_reconcile)
        self.assertFalse(self.pending_lines.filtered('reconciled'))
        statement_line.reconcile_bank_line()
        self.assertTrue(self.pending_lines)
        self.assertTrue(all(self.pending_lines.mapped('reconciled')))

    def test_payment_order_badge_toggle_clears_batch(self):
        """Clearing the badge removes the rows the badge injected."""
        statement_line = self._statement_line(self.order_total)
        with Form(
            statement_line,
            view='account_reconcile_oca.bank_statement_line_form_reconcile_view',
        ) as form:
            form.add_payment_order_id = self.order
            self.assertTrue(form.can_reconcile)
            form.add_payment_order_id = self.env['account.payment.order']
            self.assertFalse(form.can_reconcile)
            rows = form.reconcile_data_info.get('data', [])
            self.assertFalse([r for r in rows if 'payment_order_id' in r])

    def test_payment_order_out_of_range_not_offered(self):
        """Orders whose total drifts beyond the tolerance are not candidates.

        Without this filter the widget would cap the last counterpart line to
        the statement amount and silently accept a partial batch payment.
        """
        statement_line = self._statement_line(self.order_total - 3.0)
        candidates = self.env['account.payment.order'].search(
            [
                ('state', '=', 'uploaded'),
                ('payment_type', '=', 'inbound'),
                ('company_id', '=', self.company.id),
                (
                    'total_company_currency',
                    '>=',
                    statement_line.payment_order_amount_floor,
                ),
                (
                    'total_company_currency',
                    '<=',
                    statement_line.payment_order_amount_ceiling,
                ),
            ]
        )
        self.assertNotIn(self.order, candidates)
