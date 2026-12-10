from datetime import date

from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase
from odoo.tools import format_date

TEMPLATE = (
    'Hola %(nom)s, aquí tens %(numero)s per import %(import)s de %(empresa)s. '
    'Referència de pagament: %(referencia)s.'
)


class TestWhatsAppTemplate(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.env.user.write({'group_ids': [(4, cls.env.ref('base.group_multi_currency').id)]})
        cls.journal = cls.env['account.journal'].create(
            {'name': 'Sales WH Test', 'type': 'sale', 'code': 'WHSA'}
        )
        cls.partner = cls.env['res.partner'].create(
            {'name': 'Marta Puig', 'phone': '+34 600 111 222'}
        )
        cls.other_partner = cls.env['res.partner'].create(
            {'name': 'Jordi Ferrer', 'phone': '+34 600 333 444'}
        )
        cls.invoice = cls.env['account.move'].create(
            {
                'move_type': 'out_invoice',
                'partner_id': cls.partner.id,
                'journal_id': cls.journal.id,
            }
        )
        cls.invoice2 = cls.env['account.move'].create(
            {
                'move_type': 'out_invoice',
                'partner_id': cls.partner.id,
                'journal_id': cls.journal.id,
            }
        )
        cls.other_invoice = cls.env['account.move'].create(
            {
                'move_type': 'out_invoice',
                'partner_id': cls.other_partner.id,
                'journal_id': cls.journal.id,
            }
        )
        cls.order = cls.env['sale.order'].create({'partner_id': cls.partner.id})
        cls.order2 = cls.env['sale.order'].create({'partner_id': cls.partner.id})
        cls.other_order = cls.env['sale.order'].create({'partner_id': cls.other_partner.id})
        # Draft moves have no number yet; give them explicit ones for assertions.
        cls.invoice.name = 'FT/2026/0001'
        cls.invoice2.name = 'FT/2026/0002'
        cls.other_invoice.name = 'FT/2026/0003'
        cls.iban = cls.env['res.partner.bank'].create(
            {
                'acc_number': 'ES76 2100 0412 3412 3456 7890',
                'partner_id': cls.company.partner_id.id,
            }
        )

    def _set_template(self, text):
        self.company.whatsapp_message = text

    def test_invoice_uses_template_placeholders(self):
        self._set_template(TEMPLATE)
        action = self.invoice.action_send_whatsapp()
        message = action['context']['default_message']
        self.assertIn('Marta Puig', message)
        self.assertIn(self.invoice.name, message)
        self.assertNotIn('%(', message)
        self.assertEqual(action['res_model'], 'whatsapp.send.message')

    def test_sale_order_uses_template_placeholders(self):
        self._set_template(TEMPLATE)
        action = self.order.action_send_whatsapp()
        message = action['context']['default_message']
        self.assertIn('Marta Puig', message)
        self.assertIn(self.order.name, message)
        self.assertNotIn('%(', message)

    def test_empty_template_falls_back_to_upstream(self):
        self._set_template(False)
        action = self.invoice.action_send_whatsapp()
        self.assertIn('Please remit payment', action['context']['default_message'])

    def test_stray_percent_sign_is_safe(self):
        self._set_template('Descompte del 20% per a %(nom)s, gràcies pel %(numero)s.')
        action = self.invoice.action_send_whatsapp()
        message = action['context']['default_message']
        self.assertIn('20%', message)
        self.assertIn('Marta Puig', message)

    def test_unknown_token_left_untouched(self):
        self._set_template('Hola %(nom)s, %(secret)s')
        message = self.invoice.action_send_whatsapp()['context']['default_message']
        self.assertIn('%(secret)s', message)

    def test_date_and_iban_placeholders(self):
        self._set_template(
            'Hola %(nom)s, aquí tens la factura %(numero)s de %(import)s amb data %(data)s '
            'que està pendent de pagament.\n'
            "Pots fer l'ingrés al compte de l'%(empresa)s %(iban_empresa)s "
            'amb el següent concepte? %(numero)s.\nMoltes gràcies.'
        )
        message = self.invoice.action_send_whatsapp()['context']['default_message']
        self.assertIn('2100', message)
        self.assertRegex(message, r'\d{1,2}[/-]\d{1,2}[/-]\d{4}')
        self.assertNotIn('%(', message)

    def test_missing_iban_leaves_token(self):
        self.iban.acc_number = False
        self._set_template('Ingressa a %(iban_empresa)s si us plau.')
        message = self.invoice.action_send_whatsapp()['context']['default_message']
        self.assertIn('%(iban_empresa)s', message)

    def test_multi_invoice_joins_numbers(self):
        self._set_template('Hola %(nom)s, les teves factures: %(numero)s.')
        action = (
            self.env['account.move']
            .with_context(active_ids=[self.invoice.id, self.invoice2.id])
            .action_whatsapp_multi()
        )
        message = action['context']['default_message']
        self.assertIn(self.invoice.name, message)
        self.assertIn(self.invoice2.name, message)

    def test_multi_invoice_different_partners_raises(self):
        self._set_template(TEMPLATE)
        with self.assertRaises(UserError):
            (
                self.env['account.move']
                .with_context(active_ids=[self.invoice.id, self.other_invoice.id])
                .action_whatsapp_multi()
            )

    def test_multi_invoice_mixed_currency_raises(self):
        other_currency = self.env.ref('base.GBP')
        self.assertNotEqual(other_currency, self.company.currency_id)
        other_journal = self.env['account.journal'].create(
            {
                'name': 'Sales GBP WH Test',
                'type': 'sale',
                'code': 'WHSU',
                'currency_id': other_currency.id,
            }
        )
        invoice_other = self.env['account.move'].create(
            {
                'move_type': 'out_invoice',
                'partner_id': self.partner.id,
                'journal_id': other_journal.id,
            }
        )
        self.assertEqual(invoice_other.currency_id, other_currency)
        self.assertEqual(self.invoice.currency_id, self.company.currency_id)
        with self.assertRaises(UserError):
            (
                self.env['account.move']
                .with_context(active_ids=[self.invoice.id, invoice_other.id])
                .action_whatsapp_multi()
            )

    def test_multi_order_mixed_company_raises(self):
        other_company = self.env['res.company'].create({'name': 'Segona Empresa SL'})
        order = self.env['sale.order'].create(
            {'partner_id': self.partner.id, 'company_id': other_company.id}
        )
        with self.assertRaises(UserError):
            (
                self.env['sale.order']
                .with_context(active_ids=[self.order.id, order.id])
                .action_whatsapp_multi()
            )

    def test_data_prefers_invoice_date(self):
        self.invoice.invoice_date = date(2026, 1, 5)
        self.invoice.date = date(2026, 2, 10)
        self._set_template('Data: %(data)s')
        message = self.invoice.action_send_whatsapp()['context']['default_message']
        self.assertIn(format_date(self.env, date(2026, 1, 5)), message)
        self.assertNotIn(format_date(self.env, date(2026, 2, 10)), message)

    def test_multi_order_joins_numbers(self):
        self._set_template('Hola %(nom)s, les teves comandes: %(numero)s.')
        action = (
            self.env['sale.order']
            .with_context(active_ids=[self.order.id, self.order2.id])
            .action_whatsapp_multi()
        )
        self.assertIn(self.order.name, action['context']['default_message'])
        self.assertIn(self.order2.name, action['context']['default_message'])

    def test_multi_order_different_partners_raises(self):
        self._set_template(TEMPLATE)
        with self.assertRaises(UserError):
            (
                self.env['sale.order']
                .with_context(active_ids=[self.order.id, self.other_order.id])
                .action_whatsapp_multi()
            )
