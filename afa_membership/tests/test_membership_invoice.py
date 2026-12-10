from datetime import date
from unittest.mock import patch

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestMembershipInvoice(TransactionCase):
    def setUp(self):
        super().setUp()
        self.env['account.chart.template'].try_loading('generic_coa', self.env.company)
        cash_account = self.env['account.account'].search(
            [('account_type', '=', 'asset_cash')], limit=1
        )
        self.cash_journal = self.env['account.journal'].create(
            {
                'name': 'Membership Test Cash',
                'code': 'AFAC',
                'type': 'cash',
                'default_account_id': cash_account.id,
            }
        )
        guardian = self.env['res.partner'].create(
            {'name': 'Dues Guardian', 'afa_family_role': 'guardian'}
        )
        self.family = self.env['afa.family'].create(
            {'name': 'Dues Family', 'billing_partner_id': guardian.id}
        )
        period = self.env['afa.membership.period'].create(
            {'name': '2026/27', 'date_start': '2026-07-01', 'date_end': '2027-06-30'}
        )
        self.link = self.env['afa.membership'].create(
            {'family_id': self.family.id, 'period_id': period.id}
        )
        self.product = self.env['product.product'].create(
            {'name': 'Family dues', 'list_price': 120.0}
        )

    def test_dues_invoice_is_bound_to_family_period_and_has_positive_product_line(self):
        invoice = self.link.action_create_dues_invoice(self.product)
        self.assertEqual(invoice.move_type, 'out_invoice')
        self.assertEqual(invoice.partner_id, self.family.billing_partner_id)
        self.assertEqual(invoice.afa_membership_id, self.link)
        self.assertEqual(self.link.invoice_id, invoice)
        self.assertEqual(invoice.invoice_line_ids.product_id, self.product)
        self.assertGreater(invoice.amount_total, 0)
        self.assertFalse(self.link.is_invoice_member_on(date(2026, 9, 1)))

    def test_invoice_recreation_and_zero_price_are_rejected(self):
        free_product = self.env['product.product'].create({'name': 'Free dues', 'list_price': 0})
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.link.action_create_dues_invoice(free_product)
        self.link.action_create_dues_invoice(self.product)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.link.action_create_dues_invoice(self.product)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.link.write({'invoice_id': False})

    def test_canceled_dues_invoice_can_be_replaced_without_losing_history(self):
        original = self.link.action_create_dues_invoice(self.product)
        original.button_cancel()
        replacement = self.link.action_create_dues_invoice(self.product)
        self.assertNotEqual(original, replacement)
        self.assertEqual(original.state, 'cancel')
        self.assertEqual(original.afa_membership_id, self.link)
        self.assertEqual(replacement.afa_membership_id, self.link)
        self.assertEqual(self.link.invoice_id, replacement)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            original.button_draft()

    def test_invoice_issuance_conflict_is_a_validation_error(self):
        # Another invoice has already claimed the link before the link's invoice_id is set.
        first = self.env['account.move'].create(
            {
                'move_type': 'out_invoice',
                'partner_id': self.family.billing_partner_id.id,
                'afa_membership_id': self.link.id,
                'invoice_line_ids': [
                    (0, 0, {'product_id': self.product.id, 'quantity': 1, 'price_unit': 120})
                ],
            }
        )
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.link.action_create_dues_invoice(self.product)
        self.assertTrue(first.exists())

    def test_configured_product_button_and_invoice_action(self):
        self.link.dues_product_id = self.product
        invoice = self.link.action_create_dues_invoice()
        action = self.link.action_open_dues_invoice()
        self.assertEqual(action['res_model'], 'account.move')
        self.assertEqual(action['res_id'], invoice.id)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            invoice.write({'afa_membership_id': False})
        self.assertFalse(invoice.copy().afa_membership_id)

    def _add_student(self, name, active=True):
        return self.env['res.partner'].create(
            {
                'name': name,
                'afa_family_id': self.family.id,
                'afa_family_role': 'student',
                'active': active,
            }
        )

    def test_single_active_student_charges_base_dues_only(self):
        self._add_student('Only Child')
        extra = self.env['product.product'].create({'name': 'Extra child', 'list_price': 40.0})
        self.link.extra_child_product_id = extra
        invoice = self.link.action_create_dues_invoice(self.product)
        self.assertEqual(len(invoice.invoice_line_ids), 1)
        self.assertEqual(invoice.invoice_line_ids.product_id, self.product)
        self.assertEqual(invoice.amount_untaxed, 120.0)

    def test_additional_active_students_add_surcharge_line(self):
        for index in (1, 2, 3):
            self._add_student(f'Child {index}')
        extra = self.env['product.product'].create({'name': 'Extra child', 'list_price': 40.0})
        self.link.extra_child_product_id = extra
        invoice = self.link.action_create_dues_invoice(self.product)
        self.assertEqual(self.link.student_count, 3)
        self.assertEqual(len(invoice.invoice_line_ids), 2)
        extra_line = invoice.invoice_line_ids.filtered(lambda line: line.product_id == extra)
        self.assertEqual(extra_line.quantity, 2.0)
        self.assertEqual(extra_line.price_unit, 40.0)
        self.assertEqual(invoice.amount_untaxed, 200.0)

    def test_graduated_archived_students_are_not_counted(self):
        self._add_student('Active Child')
        self._add_student('Graduate', active=False)
        extra = self.env['product.product'].create({'name': 'Extra child', 'list_price': 40.0})
        self.link.extra_child_product_id = extra
        self.assertEqual(self.link.student_count, 1)
        invoice = self.link.action_create_dues_invoice(self.product)
        self.assertEqual(len(invoice.invoice_line_ids), 1)
        self.assertEqual(invoice.amount_untaxed, 120.0)

    def test_promotion_archival_drops_the_counted_surcharge(self):
        # Mirrors the school promotion wizard: an already counted graduate is
        # archived in place after the count was read. No explicit cache
        # invalidation: the dependency itself must refresh the count.
        self._add_student('Staying Child')
        graduate = self._add_student('Sixth Grader')
        self.assertEqual(self.link.student_count, 2)
        graduate.write({'active': False})
        self.assertEqual(self.link.student_count, 1)
        extra = self.env['product.product'].create({'name': 'Extra child', 'list_price': 40.0})
        self.link.extra_child_product_id = extra
        invoice = self.link.action_create_dues_invoice(self.product)
        self.assertEqual(len(invoice.invoice_line_ids), 1)
        self.assertEqual(invoice.amount_untaxed, 120.0)

    def test_extra_children_require_configured_product(self):
        self._add_student('First Child')
        self._add_student('Second Child')
        self.assertEqual(self.link.student_count, 2)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.link.action_create_dues_invoice(self.product)

    def test_posted_invoice_requires_full_payment_and_period_bounds(self):
        invoice = self.link.action_create_dues_invoice(self.product)
        self.assertFalse(self.link.is_invoice_member_on(date(2026, 7, 1)))
        invoice.action_post()
        self.assertFalse(self.link.is_invoice_member_on(date(2026, 7, 1)))
        self._pay(invoice, 60)
        self.assertFalse(self.link.is_invoice_member_on(date(2026, 9, 1)))
        self._pay(invoice, invoice.amount_residual)
        self.assertEqual(invoice.payment_state, 'paid')
        for day in (date(2026, 7, 1), date(2026, 9, 1), date(2027, 6, 30)):
            self.assertTrue(self.link.is_invoice_member_on(day))
        for day in (date(2026, 6, 30), date(2027, 7, 1)):
            self.assertFalse(self.link.is_invoice_member_on(day))
        invoice.line_ids.filtered(
            lambda line: line.account_id.account_type == 'asset_receivable'
        ).remove_move_reconcile()
        self.assertNotEqual(invoice.payment_state, 'paid')
        self.assertFalse(self.link.is_invoice_member_on(date(2026, 9, 1)))

    def test_derived_link_state_tracks_payment_refund_and_archival(self):
        invoice = self.link.action_create_dues_invoice(self.product)
        with patch('odoo.fields.Date.context_today', return_value=date(2026, 9, 1)):
            self.assertEqual(self.link.state, 'pending')
            invoice.action_post()
            self.assertEqual(self.link.state, 'pending')
            self._pay(invoice, invoice.amount_residual)
            self.assertEqual(invoice.payment_state, 'paid')
            self.assertEqual(self.link.state, 'active')
            credit_note = invoice._reverse_moves(cancel=False)
            self.assertEqual(self.link.state, 'active')
            credit_note.action_post()
            self.assertEqual(invoice.payment_state, 'paid')
            self.assertEqual(self.link.state, 'pending')
            credit_note.button_draft()
            self.assertEqual(self.link.state, 'active')
            self.link.active = False
            self.assertEqual(self.link.state, 'canceled')
        for day, expected in (
            (date(2026, 6, 30), 'pending'),
            (date(2027, 6, 30), 'active'),
            (date(2027, 7, 1), 'expired'),
        ):
            self.link.active = True
            with patch('odoo.fields.Date.context_today', return_value=day):
                self.env.invalidate_all()
                self.assertEqual(self.link.state, expected)

    def test_family_manager_reads_paid_link_status_without_accounting_access(self):
        invoice = self.link.action_create_dues_invoice(self.product)
        invoice.action_post()
        self._pay(invoice, invoice.amount_residual)
        manager = self.env['res.users'].create(
            {
                'name': 'Link Status Manager',
                'login': 'membership-link-status-manager',
                'group_ids': [(6, 0, [self.env.ref('afa_family.group_family_manager').id])],
            }
        )
        self.assertFalse(invoice.with_user(manager).has_access('read'))
        with patch('odoo.fields.Date.context_today', return_value=date(2026, 9, 1)):
            self.env.invalidate_all()
            values = self.link.with_user(manager).read(['state', 'invoice_id'])[0]
            self.assertEqual(values['state'], 'active')
            self.assertEqual(values['invoice_id'][0], invoice.id)

    def test_paid_link_list_looks_up_credit_notes_once(self):
        other_guardian = self.env['res.partner'].create(
            {'name': 'Second Dues Guardian', 'afa_family_role': 'guardian'}
        )
        other_family = self.env['afa.family'].create(
            {'name': 'Second Dues Family', 'billing_partner_id': other_guardian.id}
        )
        other_link = self.env['afa.membership'].create(
            {'family_id': other_family.id, 'period_id': self.link.period_id.id}
        )
        for link in (self.link, other_link):
            invoice = link.action_create_dues_invoice(self.product)
            invoice.action_post()
            self._pay(invoice, invoice.amount_residual)

        model = type(self.env['account.move'])
        searches = []

        def track(method):
            def call(records, domain, *args, **kwargs):
                if any(
                    isinstance(term, tuple) and term[0] == 'reversed_entry_id' for term in domain
                ):
                    searches.append(domain)
                return method(records, domain, *args, **kwargs)

            return call

        with (
            patch.object(model, 'search', track(model.search)),
            patch.object(model, 'search_count', track(model.search_count)),
            patch('odoo.fields.Date.context_today', return_value=date(2026, 9, 1)),
        ):
            self.env.invalidate_all()
            values = (self.link | other_link).read(['state'])
        self.assertEqual([value['state'] for value in values], ['active', 'active'])
        self.assertEqual(len(searches), 1)

    def test_billing_guardian_snapshot_and_unrelated_invoice_do_not_qualify(self):
        invoice = self.link.action_create_dues_invoice(self.product)
        old_guardian = invoice.partner_id
        new_guardian = self.env['res.partner'].create(
            {
                'name': 'Later Guardian',
                'afa_family_id': self.family.id,
                'afa_family_role': 'guardian',
            }
        )
        self.family.billing_partner_id = new_guardian
        self.assertEqual(invoice.partner_id, old_guardian)
        self.assertEqual(invoice.afa_membership_id, self.link)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.link.write({'family_id': False})
        invoice.action_post()
        with self.assertRaises(ValidationError), self.cr.savepoint():
            invoice.write({'partner_id': new_guardian.id})
        unrelated = self.env['account.move'].create(
            {
                'move_type': 'out_invoice',
                'partner_id': new_guardian.id,
                'invoice_line_ids': [
                    (0, 0, {'product_id': self.product.id, 'quantity': 1, 'price_unit': 120})
                ],
            }
        )
        unrelated.action_post()
        self._pay(unrelated, unrelated.amount_residual)
        self.assertFalse(self.link.is_invoice_member_on(date(2026, 9, 1)))

    def test_draft_dues_invoice_keeps_original_billing_guardian(self):
        invoice = self.link.action_create_dues_invoice(self.product)
        guardian = self.env['res.partner'].create(
            {
                'name': 'Replacement Guardian',
                'afa_family_id': self.family.id,
                'afa_family_role': 'guardian',
            }
        )
        with self.assertRaises(ValidationError), self.cr.savepoint():
            invoice.write({'partner_id': guardian.id})
        self.assertEqual(invoice.partner_id, self.family.billing_partner_id)

    def test_accountant_can_edit_unrelated_invoice_partner(self):
        accountant = self.env['res.users'].create(
            {
                'name': 'Billing Accountant',
                'login': 'membership-billing-accountant',
                'group_ids': [(6, 0, [self.env.ref('account.group_account_invoice').id])],
            }
        )
        self.assertFalse(accountant.has_group('afa_family.group_family_manager'))
        other = self.env['res.partner'].create({'name': 'Ordinary Invoice Customer'})
        invoice = self.env['account.move'].create(
            {
                'move_type': 'out_invoice',
                'partner_id': self.family.billing_partner_id.id,
                'invoice_line_ids': [
                    (0, 0, {'product_id': self.product.id, 'quantity': 1, 'price_unit': 120})
                ],
            }
        )
        invoice.with_user(accountant).write({'partner_id': other.id})
        self.assertEqual(invoice.partner_id, other)

    def test_full_credit_note_reversal_removes_entitlement(self):
        invoice = self.link.action_create_dues_invoice(self.product)
        invoice.action_post()
        self._pay(invoice, invoice.amount_residual)
        self.assertTrue(self.link.is_invoice_member_on(date(2026, 9, 1)))
        credit_note = invoice._reverse_moves(cancel=True)
        self.assertEqual(credit_note.move_type, 'out_refund')
        self.assertNotEqual(invoice.payment_state, 'paid')
        self.assertFalse(self.link.is_invoice_member_on(date(2026, 9, 1)))

    def test_linked_credit_note_revokes_without_changing_paid_invoice(self):
        invoice = self.link.action_create_dues_invoice(self.product)
        invoice.action_post()
        self._pay(invoice, invoice.amount_residual)
        unrelated = self.env['account.move'].create(
            {
                'move_type': 'out_invoice',
                'partner_id': invoice.partner_id.id,
                'invoice_line_ids': [
                    (0, 0, {'product_id': self.product.id, 'quantity': 1, 'price_unit': 120})
                ],
            }
        )
        unrelated.action_post()
        unrelated_credit = unrelated._reverse_moves(cancel=False)
        self.assertEqual(unrelated_credit.reversed_entry_id, unrelated)
        unrelated_credit.action_post()
        self.assertEqual(invoice.payment_state, 'paid')
        self.assertTrue(self.link.is_invoice_member_on(date(2026, 9, 1)))

        credit_note = invoice._reverse_moves(cancel=False)
        self.assertEqual(credit_note.reversed_entry_id, invoice)
        self.assertFalse(credit_note.afa_membership_id)
        self.assertTrue(self.link.is_invoice_member_on(date(2026, 9, 1)))
        credit_note.action_post()
        self.assertEqual(invoice.payment_state, 'paid')
        self.assertFalse(self.link.is_invoice_member_on(date(2026, 9, 1)))
        credit_note.button_draft()
        self.assertTrue(self.link.is_invoice_member_on(date(2026, 9, 1)))
        credit_note.button_cancel()
        self.assertEqual(credit_note.state, 'cancel')
        self.assertTrue(self.link.is_invoice_member_on(date(2026, 9, 1)))

    def _pay(self, invoice, amount):
        register = (
            self.env['account.payment.register']
            .with_context(active_model='account.move', active_ids=invoice.ids)
            .create({'journal_id': self.cash_journal.id, 'amount': amount})
        )
        register.action_create_payments()
