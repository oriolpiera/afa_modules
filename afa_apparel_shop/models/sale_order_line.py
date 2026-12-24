from odoo import _, api, models
from odoo.exceptions import ValidationError

SEPA_ALLOWED_LINE_FIELDS = frozenset(
    {
        'amount_invoiced',
        'amount_to_invoice',
        'amount_to_invoice_at_date',
        'collapse_composition',
        'collapse_prices',
        'invoice_lines',
        'invoice_status',
        'is_product_archived',
        'price_reduce_taxexcl',
        'price_reduce_taxinc',
        'price_subtotal',
        'price_tax',
        'price_total',
        'product_uom_readonly',
        'product_updatable',
        'qty_delivered',
        'qty_delivered_at_date',
        'qty_invoiced',
        'qty_invoiced_at_date',
        'qty_invoiced_posted',
        'qty_to_invoice',
        'sale_line_warn_msg',
        'selected_combo_items',
        'untaxed_amount_invoiced',
        'untaxed_amount_to_invoice',
        'virtual_id',
    }
)


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    def _afa_check_sepa_shop_invoice_lock(self, fields=None):
        if fields is not None and not (set(fields) - SEPA_ALLOWED_LINE_FIELDS):
            return
        if any(line.order_id._afa_sepa_shop_has_open_invoice() for line in self):
            raise ValidationError(
                _(
                    'The webshop order cannot be changed while its SEPA invoice is pending '
                    'collection. Cancel the invoice first.'
                )
            )

    @api.model_create_multi
    def create(self, vals_list):
        orders = self.env['sale.order']
        for vals in vals_list:
            order_id = vals.get('order_id') or self.env.context.get('default_order_id')
            if isinstance(order_id, int):
                orders |= self.env['sale.order'].browse(order_id)
        if any(order._afa_sepa_shop_has_open_invoice() for order in orders):
            raise ValidationError(
                _(
                    'The webshop order cannot be changed while its SEPA invoice is pending '
                    'collection. Cancel the invoice first.'
                )
            )
        lines = super().create(vals_list)
        lines.mapped('order_id')._afa_check_active_web_stock_reservations()
        return lines

    def write(self, vals):
        self._afa_check_sepa_shop_invoice_lock(fields=vals)
        stock_fields = {'order_id', 'product_id', 'product_uom_id', 'product_uom_qty'}
        if not stock_fields.intersection(vals):
            return super().write(vals)

        previous_orders = self.mapped('order_id')
        result = super().write(vals)
        (previous_orders | self.mapped('order_id'))._afa_check_active_web_stock_reservations()
        return result

    def unlink(self):
        self._afa_check_sepa_shop_invoice_lock()
        return super().unlink()
