from odoo import models


class AccountPaymentOrder(models.Model):
    _inherit = 'account.payment.order'

    def generated2uploaded(self):
        result = super().generated2uploaded()
        invoices = self.payment_line_ids.move_line_id.move_id
        orders = (
            self.env['sale.order']
            .sudo()
            .search(
                [
                    ('afa_sepa_shop_invoice_id', 'in', invoices.ids),
                    ('afa_sepa_shop_pending', '=', True),
                    ('state', 'in', ('draft', 'sent')),
                ]
            )
        )
        if orders:
            orders.action_confirm()
        return result
