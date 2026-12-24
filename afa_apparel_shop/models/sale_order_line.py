from odoo import _, api, models
from odoo.exceptions import ValidationError

SEPA_LOCKED_LINE_FIELDS = frozenset(
    {
        'analytic_distribution',
        'company_id',
        'currency_id',
        'customer_lead',
        'discount',
        'display_type',
        'extra_tax_data',
        'is_downpayment',
        'name',
        'order_id',
        'price_unit',
        'product_id',
        'product_template_id',
        'product_uom_id',
        'product_uom_qty',
        'route_id',
        'sequence',
        'tax_id',
        'tax_ids',
    }
)


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    def _afa_check_sepa_shop_invoice_lock(self, fields=None):
        locked_message = _(
            'The webshop order cannot be changed while its SEPA invoice is pending '
            'collection. Cancel the invoice first.'
        )
        if fields is not None and not SEPA_LOCKED_LINE_FIELDS.intersection(fields):
            return
        if any(line.order_id._afa_sepa_shop_has_open_invoice() for line in self):
            raise ValidationError(locked_message)

    @api.model_create_multi
    def create(self, vals_list):
        order_ids = [vals.get('order_id') for vals in vals_list if vals.get('order_id')]
        if order_ids:
            orders = self.env['sale.order'].browse(order_ids)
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
