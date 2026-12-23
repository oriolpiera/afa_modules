from datetime import date, timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError
from odoo.service.model import get_public_method
from odoo.tests.common import HttpCase

PRIMARY_IBAN = 'ES91 2100 0418 4502 0005 1332'
SECONDARY_IBAN = 'ES52 0182 2782 5688 3882 1868'
PORTAL_PASSWORD = 'portal-password'


class TestFamilyPortal(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        env['account.chart.template'].try_loading('generic_coa', env.company)
        cls.today = fields.Date.context_today(env.user)
        if cls.today.month >= 7:
            cls.period_start = date(cls.today.year, 7, 1)
            cls.period_end = date(cls.today.year + 1, 6, 30)
        else:
            cls.period_start = date(cls.today.year - 1, 7, 1)
            cls.period_end = date(cls.today.year, 6, 30)
        cls.month = cls.today.replace(day=1)
        cls.period_name = f'{cls.period_start.year}/{str(cls.period_end.year)[-2:]}'

        sale_journal = env['account.journal'].search(
            [('company_id', '=', env.company.id), ('type', '=', 'sale')], limit=1
        )
        inbound_method = env['account.payment.method'].search(
            [('payment_type', '=', 'inbound')], limit=1
        )
        payment_mode = env['account.payment.mode'].create(
            {
                'name': 'Portal Direct Debit',
                'company_id': env.company.id,
                'payment_method_id': inbound_method.id,
                'bank_account_link': 'variable',
            }
        )
        product = env['product.product'].create({'name': 'Portal Monthly Fee', 'list_price': 43.0})
        dues_product = env['product.product'].create(
            {'name': 'Portal Annual Dues', 'list_price': 35.0}
        )
        extra_product = env['product.product'].create(
            {'name': 'Portal Extra Child Dues', 'list_price': 10.0}
        )

        cls.period = env['afa.membership.period'].create(
            {
                'name': cls.period_name,
                'date_start': fields.Date.to_string(cls.period_start),
                'date_end': fields.Date.to_string(cls.period_end),
            }
        )
        cls.bank = env['res.bank'].create({'name': 'Banc de Prova'})
        cls.guardian = env['res.partner'].create(
            {
                'name': 'Aina Sol',
                'email': 'aina@example.cat',
                'phone': '+34600000001',
                'afa_family_role': 'guardian',
            }
        )
        cls.family = env['afa.family'].create(
            {
                'name': 'Família Sol',
                'billing_partner_id': cls.guardian.id,
                'manual_member': True,
            }
        )
        cls.other_guardian = env['res.partner'].create(
            {
                'name': 'Jordi Sol',
                'email': 'jordi@example.cat',
                'phone': '+34600000002',
                'afa_family_id': cls.family.id,
                'afa_family_role': 'guardian',
            }
        )
        cls.student = env['res.partner'].create(
            {
                'name': 'Laia Sol',
                'afa_family_id': cls.family.id,
                'afa_family_role': 'student',
            }
        )
        second_student = env['res.partner'].create(
            {
                'name': 'Ferran Sol',
                'afa_family_id': cls.family.id,
                'afa_family_role': 'student',
            }
        )
        cls.other_family = env['afa.family'].create(
            {
                'name': 'Família Puig',
                'billing_partner_id': env['res.partner']
                .create({'name': 'Núria Puig', 'afa_family_role': 'guardian'})
                .id,
            }
        )
        cls.membership = env['afa.membership'].create(
            {
                'family_id': cls.family.id,
                'period_id': cls.period.id,
                'dues_product_id': dues_product.id,
                'extra_child_product_id': extra_product.id,
            }
        )

        cls.service = env['afa.service'].create(
            {
                'name': 'Escacs',
                'period_id': cls.period.id,
                'date_start': fields.Date.to_string(cls.month),
                'date_end': fields.Date.to_string(cls.period_end),
                'product_id': product.id,
                'invoice_journal_id': sale_journal.id,
                'payment_mode_id': payment_mode.id,
                'member_price': 25.0,
                'nonmember_price': 35.0,
                'is_extracurricular': True,
                'enrollment_date_start': fields.Date.to_string(cls.month),
                'enrollment_date_end': fields.Date.to_string(cls.today),
            }
        )
        month_end = cls.month + timedelta(days=31)
        month_end = month_end.replace(day=1) - timedelta(days=1)
        join_window = env['afa.service.window'].create(
            {
                'service_id': cls.service.id,
                'kind': 'join',
                'date_start': fields.Date.to_string(cls.month),
                'date_end': fields.Date.to_string(month_end),
                'effective_month': fields.Date.to_string(cls.month),
            }
        )
        group = env['afa.service.group'].create({'service_id': cls.service.id, 'name': 'Grup A'})
        cls.subscription = env['afa.service.subscription'].create(
            {
                'student_id': cls.student.id,
                'service_id': cls.service.id,
                'join_window_id': join_window.id,
                'group_id': group.id,
            }
        )

        config = env['afa.acollida.config'].create(
            {
                'period_id': cls.period.id,
                'product_id': product.id,
                'invoice_journal_id': sale_journal.id,
                'payment_mode_id': payment_mode.id,
                'tranche1_member_price': 25.0,
                'tranche1_nonmember_price': 35.0,
            }
        )
        cls.acollida_charge = (
            env['afa.acollida.charge']
            .with_context(_afa_import_acollida_charges=True)
            .create(
                {
                    'config_id': config.id,
                    'student_id': cls.student.id,
                    'family_id': cls.family.id,
                    'month': fields.Date.to_string(cls.month),
                    'amount': 25.0,
                    'base_amount': 25.0,
                    'tranche': '1r',
                    'weekly_hours': '5',
                }
            )
        )
        # The second student is active for the additional-child dues supplement.
        cls.second_student = second_student

        cls.portal_group = env.ref('base.group_portal')
        cls.portal_user = env['res.users'].create(
            {
                'name': 'Aina Sol',
                'login': 'aina@example.cat',
                'email': 'aina@example.cat',
                'password': PORTAL_PASSWORD,
                'partner_id': cls.guardian.id,
                'group_ids': [(6, 0, cls.portal_group.ids)],
            }
        )
        cls.other_portal_user = env['res.users'].create(
            {
                'name': 'Jordi Sol',
                'login': 'jordi@example.cat',
                'email': 'jordi@example.cat',
                'password': PORTAL_PASSWORD,
                'partner_id': cls.other_guardian.id,
                'group_ids': [(6, 0, cls.portal_group.ids)],
            }
        )
        cls.unlinked_guardian = env['res.partner'].create(
            {'name': 'Sense Família', 'afa_family_role': 'guardian'}
        )
        cls.unlinked_portal_user = env['res.users'].create(
            {
                'name': 'Sense Família',
                'login': 'sense.familia@example.test',
                'email': 'sense.familia@example.test',
                'password': PORTAL_PASSWORD,
                'partner_id': cls.unlinked_guardian.id,
                'group_ids': [(6, 0, cls.portal_group.ids)],
            }
        )
        cls.primary_bank_account = cls._bank_account(cls.guardian, PRIMARY_IBAN)
        cls.secondary_bank_account = cls._bank_account(cls.guardian, SECONDARY_IBAN)
        cls.primary_mandate = cls._mandate(cls.primary_bank_account, 'PORTAL-1')
        cls.secondary_mandate = cls._mandate(cls.secondary_bank_account, 'PORTAL-2')
        env['afa.sepa.mandate.rule'].create(
            {
                'family_id': cls.family.id,
                'company_id': env.company.id,
                'purpose': 'default',
                'mandate_id': cls.primary_mandate.id,
            }
        )
        env['afa.sepa.mandate.rule'].create(
            {
                'family_id': cls.family.id,
                'company_id': env.company.id,
                'purpose': 'acollida',
                'mandate_id': cls.secondary_mandate.id,
            }
        )

    @classmethod
    def _bank_account(cls, partner, iban):
        account = cls.env['res.partner.bank'].create(
            {'partner_id': partner.id, 'acc_number': iban, 'bank_id': cls.bank.id}
        )
        account._compute_acc_type()
        return account

    @classmethod
    def _mandate(cls, bank_account, reference):
        return cls.env['account.banking.mandate'].create(
            {
                'format': 'sepa',
                'type': 'recurrent',
                'scheme': 'CORE',
                'signature_date': fields.Date.to_string(cls.today),
                'partner_bank_id': bank_account.id,
                'state': 'valid',
                'unique_mandate_reference': reference,
            }
        )

    def test_guardian_sees_summary_and_masked_accounts(self):
        summary = self.guardian.with_user(self.portal_user)._afa_family_portal_summary()

        self.assertTrue(summary['is_member'])
        self.assertEqual(summary['period_name'], self.period_name)
        self.assertEqual(summary['dues_price'], 45.0)
        self.assertEqual(len(summary['services']), 1)
        self.assertEqual(summary['services'][0]['student_name'], 'Laia Sol')
        self.assertEqual(summary['services'][0]['service_name'], 'Escacs')
        self.assertEqual(summary['services'][0]['group_name'], 'Grup A')
        self.assertEqual(summary['services'][0]['tariff_key'], 'member')
        self.assertEqual(summary['services'][0]['price'], 25.0)
        self.assertEqual(len(summary['acollida']), 1)
        self.assertEqual(summary['acollida'][0]['student_name'], 'Laia Sol')
        self.assertEqual(summary['acollida'][0]['weekly_hours'], '5')
        self.assertEqual(summary['acollida'][0]['tariff_key'], 'member')
        self.assertEqual(summary['acollida'][0]['price'], 25.0)
        billing = summary['billing']
        self.assertEqual(billing['name'], 'Aina Sol')
        self.assertEqual(billing['email'], 'aina@example.cat')
        self.assertEqual(billing['phone'], '+34600000001')
        accounts = {row['iban_mask']: row for row in billing['accounts']}
        self.assertEqual(set(accounts), {'****1332', '****1868'})
        self.assertEqual(accounts['****1332']['bank_name'], 'Banc de Prova')
        self.assertEqual(set(accounts['****1332']['concepts']), {'default', 'extracurricular'})
        self.assertEqual(accounts['****1868']['concepts'], ['acollida'])
        self.assertNotIn(PRIMARY_IBAN.replace(' ', ''), str(summary))
        self.assertNotIn(SECONDARY_IBAN.replace(' ', ''), str(summary))

        self.authenticate('aina@example.cat', PORTAL_PASSWORD)
        response = self.url_open('/my/home')
        self.assertEqual(response.status_code, 200)
        self.assertIn('id="afa_family_summary"', response.text)
        self.assertIn('Resum de la família', response.text)
        self.assertIn('Família Sol', response.text)
        self.assertIn(self.period_name, response.text)
        self.assertIn('Sòcia', response.text)
        self.assertIn('Quota anual', response.text)
        self.assertIn('Escacs', response.text)
        self.assertIn('Grup A', response.text)
        self.assertIn('Laia Sol', response.text)
        self.assertIn('Tarifa de soci/a', response.text)
        self.assertIn('Acollida', response.text)
        self.assertIn('5 h/setmana', response.text)
        self.assertIn('Aina Sol', response.text)
        self.assertIn('aina@example.cat', response.text)
        self.assertIn('+34600000001', response.text)
        self.assertIn('****1332', response.text)
        self.assertIn('****1868', response.text)
        self.assertIn('General', response.text)
        self.assertIn('Extraescolars', response.text)
        self.assertNotIn(PRIMARY_IBAN.replace(' ', ''), response.text)
        self.assertNotIn(SECONDARY_IBAN.replace(' ', ''), response.text)
        self.assertNotIn('Família Puig', response.text)
        self.assertNotIn('Núria Puig', response.text)

    def test_non_member_tariff_is_used(self):
        self.family.manual_member = False

        summary = self.guardian.with_user(self.portal_user)._afa_family_portal_summary()

        self.assertFalse(summary['is_member'])
        self.assertEqual(summary['services'][0]['tariff_key'], 'nonmember')
        self.assertEqual(summary['services'][0]['price'], 35.0)
        self.assertEqual(summary['acollida'][0]['tariff_key'], 'nonmember')
        self.assertEqual(summary['acollida'][0]['price'], 35.0)

        self.authenticate('aina@example.cat', PORTAL_PASSWORD)
        response = self.url_open('/my/home')
        self.assertEqual(response.status_code, 200)
        self.assertIn('No sòcia', response.text)
        self.assertIn('Tarifa de no soci/a', response.text)

    def test_extracurricular_scholarship_uses_member_tariff(self):
        self.family.manual_member = False
        sponsor = self.env['res.partner'].create(
            {'name': 'Consell Comarcal de Prova', 'is_company': True}
        )
        self.env['afa.extracurricular.aid'].create(
            {
                'family_id': self.family.id,
                'period_id': self.period.id,
                'sponsor_id': sponsor.id,
                'subsidy_percent': 40.0,
                'tariff_basis': 'member',
            }
        )

        summary = self.guardian.with_user(self.portal_user)._afa_family_portal_summary()

        self.assertEqual(summary['services'][0]['tariff_key'], 'member')
        self.assertEqual(summary['services'][0]['price'], 25.0)
        self.assertEqual(summary['acollida'][0]['tariff_key'], 'nonmember')
        self.assertEqual(summary['acollida'][0]['price'], 35.0)

        self.authenticate('aina@example.cat', PORTAL_PASSWORD)
        response = self.url_open('/my/home')
        self.assertEqual(response.status_code, 200)
        self.assertIn('No sòcia', response.text)
        self.assertIn('Tarifa de soci/a', response.text)
        self.assertIn('Tarifa de no soci/a', response.text)

    def test_acollida_without_weekly_hours_does_not_label_tranche_as_hours(self):
        self.env['afa.acollida.charge'].with_context(_afa_import_acollida_charges=True).create(
            {
                'config_id': self.acollida_charge.config_id.id,
                'student_id': self.second_student.id,
                'family_id': self.family.id,
                'month': fields.Date.to_string(self.month),
                'amount': 25.0,
                'base_amount': 25.0,
                'tranche': '1r',
                'weekly_hours': '',
            }
        )

        summary = self.guardian.with_user(self.portal_user)._afa_family_portal_summary()
        rows = {row['student_name']: row for row in summary['acollida']}
        self.assertEqual(rows['Laia Sol']['weekly_hours'], '5')
        self.assertEqual(rows['Ferran Sol']['weekly_hours'], '')

        self.authenticate('aina@example.cat', PORTAL_PASSWORD)
        response = self.url_open('/my/home')
        self.assertEqual(response.status_code, 200)
        self.assertIn('5 h/setmana', response.text)
        self.assertNotIn('1r h/setmana', response.text)

    def test_member_without_dues_link_shows_pending_payment(self):
        self.membership.unlink()

        summary = self.guardian.with_user(self.portal_user)._afa_family_portal_summary()

        self.assertTrue(summary['is_member'])
        self.assertFalse(summary['dues_display'])
        self.authenticate('aina@example.cat', PORTAL_PASSWORD)
        response = self.url_open('/my/home')
        self.assertEqual(response.status_code, 200)
        self.assertIn('Quota pendent de pagament.', response.text)
        self.assertNotIn('Sense quota configurada', response.text)

    def test_non_member_without_dues_link_does_not_show_pending_payment(self):
        self.membership.unlink()
        self.family.manual_member = False

        self.authenticate('aina@example.cat', PORTAL_PASSWORD)
        response = self.url_open('/my/home')
        self.assertEqual(response.status_code, 200)
        self.assertIn('No hi ha cap quota anual activa.', response.text)
        self.assertNotIn('Quota pendent de pagament.', response.text)

    def test_member_outside_school_year_shows_no_active_course_message(self):
        outside_date = date(self.period_end.year + 5, 1, 15)
        with patch('odoo.fields.Date.context_today', return_value=outside_date):
            summary = self.guardian.with_user(self.portal_user)._afa_family_portal_summary()
            self.assertFalse(summary['period_name'])
            self.assertTrue(summary['is_member'])
            self.authenticate('aina@example.cat', PORTAL_PASSWORD)
            response = self.url_open('/my/home')
        self.assertEqual(response.status_code, 200)
        self.assertIn('Fora de curs escolar.', response.text)
        self.assertNotIn('Quota pendent de pagament.', response.text)
        self.assertNotIn('No hi ha cap quota anual activa.', response.text)

    def test_non_billing_guardian_sees_summary(self):
        self.authenticate('jordi@example.cat', PORTAL_PASSWORD)
        response = self.url_open('/my/home')
        self.assertEqual(response.status_code, 200)
        self.assertIn('id="afa_family_summary"', response.text)
        self.assertIn('Família Sol', response.text)
        self.assertIn('****1332', response.text)
        self.assertIn('Aina Sol', response.text)

    def test_unlinked_or_student_portal_user_gets_no_summary(self):
        self.authenticate('sense.familia@example.test', PORTAL_PASSWORD)
        response = self.url_open('/my/home')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('id="afa_family_summary"', response.text)
        self.assertNotIn('Família Sol', response.text)
        self.assertFalse(
            self.unlinked_guardian.with_user(self.unlinked_portal_user)._afa_family_portal_summary()
        )
        self.assertFalse(self.student.with_user(self.portal_user)._afa_family_portal_summary())

    def test_summary_helpers_are_not_callable_over_rpc(self):
        for model, method in (
            ('res.partner', '_afa_family_portal_summary'),
            ('afa.family', '_afa_portal_summary'),
        ):
            with self.subTest(model=model, method=method), self.assertRaises(AccessError):
                get_public_method(self.env[model], method)
