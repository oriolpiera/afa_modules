from odoo import _, fields, models
from odoo.exceptions import UserError
from odoo.tools import format_date


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _afa_whatsapp_template_values(self, moves=None):
        """Placeholder values for the WhatsApp template of these moves."""
        self.ensure_one()
        records = moves or self
        company = records.company_id[0]
        partner = records[0].partner_id
        currency = records[0].currency_id
        move_date = self.invoice_date or self.date or fields.Date.context_today(self)
        return {
            'nom': partner.display_name,
            'empresa': company.name,
            'numero': '\n'.join(n for n in records.mapped('name') if n),
            'import': currency.format(sum(records.mapped('amount_total'))),
            'referencia': self.payment_reference or self.name or '',
            'data': format_date(self.env, move_date),
            'iban_empresa': company._afa_whatsapp_iban(),
        }

    def action_send_whatsapp(self):
        self.ensure_one()
        message = self.company_id.afa_whatsapp_message(self._afa_whatsapp_template_values())
        if not message:
            return super().action_send_whatsapp()
        return self.company_id.afa_whatsapp_wizard_action(message, self.partner_id)

    def action_whatsapp_multi(self):
        records = self.browse(self.env.context.get('active_ids'))
        partners = records.mapped('partner_id')
        if len(partners) > 1:
            raise UserError(
                _(
                    'It appears that you have selected invoices from multiple'
                    ' customers. Please select invoices from a single customer.'
                )
            )
        if len(records.mapped('currency_id')) > 1:
            raise UserError(
                _(
                    'The selected invoices use different currencies. Please select'
                    ' invoices that share a single currency.'
                )
            )
        if len(records.mapped('company_id')) > 1:
            raise UserError(
                _(
                    'The selected invoices belong to different companies. Please'
                    ' select invoices from a single company.'
                )
            )
        template_values = records[0]._afa_whatsapp_template_values(moves=records)
        message = records[0].company_id.afa_whatsapp_message(template_values)
        if not message:
            return super().action_whatsapp_multi()
        return records[0].company_id.afa_whatsapp_wizard_action(message, partners)
