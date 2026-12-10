from odoo import _, fields, models
from odoo.exceptions import UserError
from odoo.tools import format_date


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _afa_whatsapp_template_values(self, orders=None):
        """Placeholder values for the WhatsApp template of these orders."""
        self.ensure_one()
        records = orders or self
        company = records.company_id[0]
        partner = records[0].partner_id
        currency = records[0].currency_id
        order_date = (self.date_order or fields.Datetime.now()).date()
        return {
            'nom': partner.display_name,
            'empresa': company.name,
            'numero': ', '.join(n for n in records.mapped('name') if n),
            'import': currency.format(sum(records.mapped('amount_total'))),
            'referencia': self.name,
            'data': format_date(self.env, order_date),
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
                    'It appears that you have selected orders from multiple'
                    ' customers. Please select orders from a single customer.'
                )
            )
        if len(records.mapped('currency_id')) > 1:
            raise UserError(
                _(
                    'The selected orders use different currencies. Please select'
                    ' orders that share a single currency.'
                )
            )
        if len(records.mapped('company_id')) > 1:
            raise UserError(
                _(
                    'The selected orders belong to different companies. Please'
                    ' select orders from a single company.'
                )
            )
        template_values = records[0]._afa_whatsapp_template_values(orders=records)
        message = records[0].company_id.afa_whatsapp_message(template_values)
        if not message:
            return super().action_whatsapp_multi()
        return records[0].company_id.afa_whatsapp_wizard_action(message, partners)
