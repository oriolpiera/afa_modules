from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestAfaSepaTemplateData(TransactionCase):
    def test_return_notification_template_is_noupdate(self):
        template_data = self.env['ir.model.data'].search(
            [
                ('module', '=', 'afa_sepa'),
                ('name', '=', 'mail_template_return_notification'),
            ],
            limit=1,
        )

        self.assertTrue(template_data)
        self.assertTrue(template_data.noupdate)

    def test_return_notification_template_is_company_dynamic(self):
        template = self.env.ref('afa_sepa.mail_template_return_notification')
        body = template.body_html
        self.assertNotIn('Bòbila', body)
        self.assertNotIn('ES81 2100 4816 7122 0001 8353', body)
        self.assertIn('object.creditor_iban', body)
        self.assertIn('object.creditor_name', body)
