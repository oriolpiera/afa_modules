from odoo import api, models

# Tokens replaced inside the company WhatsApp template, e.g. "Hola %(nom)s".
AFA_WHATSAPP_PLACEHOLDERS = (
    'nom',
    'empresa',
    'numero',
    'import',
    'referencia',
    'data',
    'iban_empresa',
)


class ResCompany(models.Model):
    _inherit = 'res.company'

    @api.private
    def afa_whatsapp_message(self, values):
        """Fill the configured company WhatsApp template with record data.

        Only the known ``%(placeholder)s`` tokens listed in
        ``AFA_WHATSAPP_PLACEHOLDERS`` are replaced, so stray percent signs in
        the text are safe. Unknown tokens are left untouched. Returns ``None``
        when no template is configured so callers can fall back to the upstream
        default message.
        """
        self.ensure_one()
        template = (self.whatsapp_message or '').strip()
        if not template:
            return None
        message = template
        for key in AFA_WHATSAPP_PLACEHOLDERS:
            value = values.get(key)
            if value:
                message = message.replace(f'%({key})s', str(value))
        return message

    def _afa_whatsapp_iban(self):
        """First registered bank account number (IBAN) of the company, or empty."""
        self.ensure_one()
        bank = self.partner_id.bank_ids.filtered('acc_number').sorted('sequence')
        return bank[:1].acc_number or ''

    @api.private
    def afa_whatsapp_wizard_action(self, message, partner):
        """Open the Cybrosys send wizard pre-filled with ``message``."""
        self.ensure_one()
        view = self.env.ref('whatsapp_mail_messaging.whatsapp_send_message_view_form')
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'whatsapp.send.message',
            'views': [(view.id, 'form')],
            'view_id': view.id,
            'target': 'new',
            'context': {
                'default_message': message,
                'default_partner_id': partner.id,
                'default_mobile': partner.phone,
                'default_image_1920': partner.image_1920,
            },
        }
