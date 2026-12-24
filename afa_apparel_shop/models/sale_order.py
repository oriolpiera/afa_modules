import logging
from collections import defaultdict

from odoo import Command, _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_compare

from .payment_transaction import BANK_TRANSFER_STOCK_RESERVATION

_logger = logging.getLogger(__name__)

SEPA_ALLOWED_ORDER_FIELDS = frozenset(
    {
        'afa_sepa_shop_consent_at',
        'afa_sepa_shop_invoice_id',
        'afa_sepa_shop_pending',
        'afa_stock_reservation_kind',
        'afa_stock_reserved_until',
        'date_order',
        'locked',
        'message_main_attachment_id',
        'reference',
        'state',
    }
)


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    afa_stock_reserved_until = fields.Datetime(
        string='Web Stock Reserved Until',
        copy=False,
        readonly=True,
        index=True,
        groups='sales_team.group_sale_salesman',
    )
    afa_stock_reservation_kind = fields.Selection(
        selection=[
            ('bank_transfer', 'Bank Transfer'),
            ('stripe', 'Stripe'),
            ('sepa', 'SEPA Direct Debit'),
        ],
        string='Web Stock Reservation Kind',
        copy=False,
        readonly=True,
        groups='sales_team.group_sale_salesman',
    )
    afa_sepa_shop_pending = fields.Boolean(
        string='Pending SEPA Collection',
        copy=False,
        readonly=True,
        index=True,
        help='The webshop order is waiting to be collected by an AFA SEPA direct debit.',
    )
    afa_sepa_shop_consent_at = fields.Datetime(
        string='SEPA Shop Consent At',
        copy=False,
        readonly=True,
        help='When the payer accepted the SEPA direct debit authorization for this order.',
    )
    afa_sepa_shop_invoice_id = fields.Many2one(
        'account.move',
        string='SEPA Shop Invoice',
        copy=False,
        readonly=True,
        help='Posted invoice created for this webshop order to collect it by SEPA direct debit.',
    )
    afa_paid_order_email_sent = fields.Boolean(
        string='Paid Order Email Sent',
        copy=False,
        readonly=True,
        help='The internal notice used to prepare the delivery has been sent for this order.',
    )
    afa_is_paid = fields.Boolean(
        string='Fully Paid',
        compute='_compute_afa_is_paid',
        store=True,
        help=(
            'Every posted invoice of the order is settled, or, while the order is not '
            'invoiced, its online transactions cover the total.'
        ),
    )

    @api.depends(
        'amount_total',
        'amount_paid',
        'transaction_ids.state',
        'order_line.invoice_lines.move_id.move_type',
        'order_line.invoice_lines.move_id.state',
        'order_line.invoice_lines.move_id.payment_state',
    )
    def _compute_afa_is_paid(self):
        """Set the paid flag the internal notice relies on.

        Odoo 19 has no payment status on sales orders, so an order counts as
        paid when every posted invoice of the order is settled. Orders paid
        online that are not invoiced yet are paid once their transactions
        cover the total.
        """
        for order in self:
            invoices = order.invoice_ids.filtered(
                lambda invoice: invoice.move_type == 'out_invoice' and invoice.state == 'posted'
            )
            if invoices:
                order.afa_is_paid = all(
                    invoice.payment_state in ('in_payment', 'paid') for invoice in invoices
                )
            else:
                order.afa_is_paid = bool(order.transaction_ids) and order._is_paid()

    def _afa_paid_order_email_to(self):
        self.ensure_one()
        return (self.company_id.afa_paid_order_email or '').strip()

    def _afa_send_paid_order_email(self):
        """Queue the internal paid-order notice and remember that it was sent."""
        notified = self.browse()
        for order in self.sudo():
            email_to = order._afa_paid_order_email_to()
            template = order._afa_paid_order_template()
            if not email_to or not template or order.afa_paid_order_email_sent:
                continue
            try:
                with order.env.cr.savepoint():
                    template.send_mail(
                        order.id,
                        force_send=False,
                        raise_exception=True,
                        email_values={'email_to': email_to},
                    )
            except Exception:
                _logger.exception('Could not send the paid order notice for %s', order.name)
                continue
            order.afa_paid_order_email_sent = True
            notified |= order
        return notified

    def _afa_paid_order_template(self):
        self.ensure_one()
        return self.env.ref('afa_apparel_shop.mail_template_paid_order', raise_if_not_found=False)

    @api.model
    def _cron_send_paid_order_notifications(self, limit=200):
        """Notify the internal address about webshop orders that got paid.

        Payment can land through the payment register, through bank-statement
        reconciliation, or through an online provider, so the stored paid flag
        is searched here instead of hooking a single code path. Keeping the
        flag in the domain also means unpaid orders can never crowd paid ones
        out of the batch.
        """
        companies = self.env['res.company'].sudo().search([('afa_paid_order_email', '!=', False)])
        if not companies:
            return self.browse()
        orders = self.sudo().search(
            [
                ('company_id', 'in', companies.ids),
                ('website_id', '!=', False),
                ('state', '=', 'sale'),
                ('afa_is_paid', '=', True),
                ('afa_paid_order_email_sent', '=', False),
            ],
            order='date_order, id',
            limit=limit,
        )
        return orders._afa_send_paid_order_email()

    @api.model
    def _afa_web_reserved_quantity(self, product, warehouse_id=False, exclude_order_ids=()):
        domain = [
            ('product_id', '=', product.id),
            ('order_id.website_id', '!=', False),
            ('order_id.state', 'in', ('draft', 'sent')),
            '|',
            ('order_id.afa_stock_reservation_kind', '=', 'sepa'),
            ('order_id.afa_stock_reserved_until', '>', fields.Datetime.now()),
        ]
        if warehouse_id:
            domain.append(('order_id.warehouse_id', '=', warehouse_id))
        if exclude_order_ids:
            domain.append(('order_id', 'not in', list(exclude_order_ids)))

        reserved_lines = self.env['sale.order.line'].sudo().search(domain)
        return sum(
            line.product_uom_id._compute_quantity(
                line.product_uom_qty,
                product.uom_id,
                round=False,
            )
            for line in reserved_lines
        )

    def _afa_has_active_web_stock_reservation(self):
        self.ensure_one()
        order = self.sudo()
        if not order.website_id or order.state not in ('draft', 'sent'):
            return False
        if order.afa_stock_reservation_kind == 'sepa':
            return True
        return bool(
            order.afa_stock_reserved_until
            and order.afa_stock_reserved_until > fields.Datetime.now()
        )

    def _afa_check_active_web_stock_reservations(self):
        active_orders = self.filtered(lambda order: order._afa_has_active_web_stock_reservation())
        active_orders.sudo()._afa_check_web_reserved_stock()

    def _afa_sepa_shop_has_open_invoice(self):
        self.ensure_one()
        invoice = self.sudo().afa_sepa_shop_invoice_id
        return bool(
            invoice
            and invoice.state == 'posted'
            and invoice.payment_state not in ('in_payment', 'paid')
        )

    def write(self, vals):
        if set(vals) - SEPA_ALLOWED_ORDER_FIELDS and any(
            order._afa_sepa_shop_has_open_invoice() for order in self
        ):
            raise ValidationError(
                _(
                    'The webshop order cannot be changed while its SEPA invoice is pending '
                    'collection. Cancel the invoice first.'
                )
            )
        active_orders = self.filtered(lambda order: order._afa_has_active_web_stock_reservation())
        if active_orders and {'company_id', 'website_id'} & vals.keys():
            raise ValidationError(
                _('The company and website cannot change while web stock is reserved.')
            )

        result = super().write(vals)
        if vals.get('state') in ('sale', 'cancel'):
            pending = self.sudo().filtered('afa_sepa_shop_pending')
            if pending:
                pending.write({'afa_sepa_shop_pending': False})
        if 'warehouse_id' in vals:
            self._afa_check_active_web_stock_reservations()
        return result

    def unlink(self):
        if any(order._afa_sepa_shop_has_open_invoice() for order in self):
            raise ValidationError(
                _(
                    'The webshop order cannot be deleted while its SEPA invoice is pending '
                    'collection. Cancel the invoice first.'
                )
            )
        return super().unlink()

    def _afa_uses_school_pickup(self):
        """Return whether the order will be collected at the school.

        Before a delivery method is chosen on the checkout page, orders whose
        available delivery methods include a school pickup are treated as
        pickup orders so that the delivery choice is shown first and no
        address is required to reach it.
        """
        self.ensure_one()
        if not self._has_deliverable_products():
            return False
        if self.carrier_id:
            return self.carrier_id.afa_school_pickup
        return bool(self._get_delivery_methods().filtered('afa_school_pickup'))

    def _needs_customer_address(self):
        # Pickup orders are collected at the school; no delivery address needed.
        if self._afa_uses_school_pickup():
            return False
        return super()._needs_customer_address()

    def _get_free_qty(self, product):
        free_qty = super()._get_free_qty(product)
        if not product.is_storable or product.allow_out_of_stock_order:
            return free_qty
        warehouse_id = self._get_shop_warehouse_id()
        reserved_qty = self.env['sale.order']._afa_web_reserved_quantity(
            product,
            warehouse_id=warehouse_id,
            exclude_order_ids=self.ids,
        )
        return max(free_qty - reserved_qty, 0)

    def _afa_lock_stock_products(self, products):
        products = products.sorted('id')
        if not products:
            return
        self.env.cr.execute(
            'SELECT id FROM product_product WHERE id = ANY(%s) ORDER BY id FOR UPDATE',
            [products.ids],
        )
        products.invalidate_recordset(['free_qty'])

    def _afa_check_web_reserved_stock(self, *, require_full_stock=True):
        requirements = defaultdict(float)
        products_by_key = {}
        for order in self:
            warehouse_id = order.warehouse_id.id
            for line in order.order_line.filtered(
                lambda order_line: (
                    order_line.product_id.is_storable
                    and not order_line.product_id.allow_out_of_stock_order
                    and order_line.product_uom_qty > 0
                )
            ):
                product = line.product_id
                key = (order.company_id.id, warehouse_id, product.id)
                requirements[key] += line.product_uom_id._compute_quantity(
                    line.product_uom_qty,
                    product.uom_id,
                    round=False,
                )
                products_by_key[key] = product

        self._afa_lock_stock_products(
            self.env['product.product'].browse([product.id for product in products_by_key.values()])
        )

        for (company_id, warehouse_id, product_id), required_qty in requirements.items():
            product = products_by_key[(company_id, warehouse_id, product_id)]
            company = self.env['res.company'].browse(company_id)
            free_qty = (
                product.with_company(company).with_context(warehouse_id=warehouse_id).free_qty
            )
            reserved_qty = self.env['sale.order']._afa_web_reserved_quantity(
                product,
                warehouse_id=warehouse_id,
                exclude_order_ids=self.ids,
            )
            available_qty = free_qty - reserved_qty
            stock_is_short = (
                float_compare(
                    available_qty,
                    required_qty,
                    precision_rounding=product.uom_id.rounding,
                )
                < 0
            )
            has_other_web_reservations = (
                float_compare(
                    reserved_qty,
                    0,
                    precision_rounding=product.uom_id.rounding,
                )
                > 0
            )
            if stock_is_short and (require_full_stock or has_other_web_reservations):
                raise ValidationError(
                    _(
                        'There is not enough available stock for %(product)s. '
                        'Available: %(available)s; requested: %(requested)s.',
                        product=product.display_name,
                        available=max(available_qty, 0),
                        requested=required_qty,
                    )
                )

    def _afa_sepa_shop_resolve_mandate(self):
        """Return the SEPA mandate that can collect this webshop order.

        Only the family's billing guardian can authorize the debit; the order
        invoice must also be addressed to that same payer.
        """
        self.ensure_one()
        empty = self.env['account.banking.mandate']
        if not self.website_id or self.state not in ('draft', 'sent'):
            return empty, _('The webshop order cannot be paid by SEPA direct debit.')
        if self.currency_id.name != 'EUR' or self.amount_total <= 0:
            return empty, _('SEPA direct debit requires a positive EUR order.')
        partner = self.partner_invoice_id
        family = partner.sudo().afa_family_id
        if not family or family.billing_partner_id.id != partner.id:
            return empty, _(
                'SEPA direct debit is only available to the billing guardian of an AFA family.'
            )
        return family.sudo()._afa_sepa_resolve_mandate(partner.sudo(), self.company_id, {'default'})

    def _afa_sepa_shop_prepare_invoice(self, mandate):
        """Create and post the receivable invoice for a pending SEPA order.

        The order must stay unconfirmed until its remittance is sent, so the
        invoice is built directly from the quotation lines rather than through
        ``_create_invoices`` (which only invoices confirmed orders).
        """
        self.ensure_one()
        existing = self.sudo().afa_sepa_shop_invoice_id
        if existing and existing.state != 'cancel':
            return existing
        if not self.website_id or self.state not in ('draft', 'sent'):
            raise ValidationError(_('The webshop order is not awaiting SEPA collection.'))
        order = self.sudo().with_company(self.company_id)
        invoice_vals = order._prepare_invoice()
        invoice_vals.update(
            {
                'invoice_date': fields.Date.context_today(self),
                'mandate_id': mandate.id,
                'invoice_line_ids': [
                    Command.create(line._prepare_invoice_line(quantity=line.product_uom_qty))
                    for line in order.order_line
                    if not line.display_type and line.product_uom_qty > 0
                ],
            }
        )
        if not invoice_vals['invoice_line_ids']:
            raise ValidationError(_('The webshop order has no invoiceable lines.'))
        invoice = (
            self.env['account.move']
            .sudo()
            .with_company(self.company_id)
            .with_context(default_move_type='out_invoice')
            .create(invoice_vals)
        )
        invoice.action_post()
        order.write({'afa_sepa_shop_invoice_id': invoice.id})
        return invoice

    def _afa_reserve_web_stock(self, duration=None, reservation_kind='bank_transfer'):
        reservation_duration = duration or BANK_TRANSFER_STOCK_RESERVATION
        now = fields.Datetime.now()
        for order in self:
            if not order.website_id or order.state not in ('draft', 'sent'):
                continue
            if order.afa_stock_reservation_kind == 'sepa':
                order._afa_check_web_reserved_stock()
                continue
            if order.afa_stock_reserved_until:
                if order.afa_stock_reserved_until <= now:
                    raise ValidationError(_('The website stock reservation has expired.'))
                order._afa_check_web_reserved_stock()
                if reservation_kind == 'sepa':
                    order.write(
                        {
                            'afa_stock_reserved_until': False,
                            'afa_stock_reservation_kind': 'sepa',
                        }
                    )
                elif (
                    reservation_kind == 'bank_transfer'
                    and order.afa_stock_reservation_kind == 'stripe'
                ):
                    order.write(
                        {
                            'afa_stock_reserved_until': now + reservation_duration,
                            'afa_stock_reservation_kind': reservation_kind,
                        }
                    )
                continue

            order._afa_check_web_reserved_stock()
            order.write(
                {
                    'afa_stock_reserved_until': (
                        False if reservation_kind == 'sepa' else now + reservation_duration
                    ),
                    'afa_stock_reservation_kind': reservation_kind,
                }
            )

    def _afa_release_web_stock_reservation(self):
        self.filtered(
            lambda order: order.website_id and order.state in ('draft', 'sent')
        ).sudo().write(
            {
                'afa_stock_reserved_until': False,
                'afa_stock_reservation_kind': False,
            }
        )

    def action_confirm(self):
        now = fields.Datetime.now()
        expired_orders = self.filtered(
            lambda order: (
                order.website_id
                and order.state in ('draft', 'sent')
                and order.afa_stock_reserved_until
                and order.afa_stock_reserved_until <= now
            )
        )
        if expired_orders:
            raise ValidationError(
                _('The website stock reservation expired; this order cannot be confirmed.')
            )
        return super().action_confirm()

    def _action_confirm(self):
        self._afa_check_web_reserved_stock(require_full_stock=False)
        return super()._action_confirm()

    @api.model
    def _cron_cancel_expired_web_stock_reservations(self):
        expired_orders = self.sudo().search(
            [
                ('afa_stock_reserved_until', '<=', fields.Datetime.now()),
                ('state', 'in', ('draft', 'sent')),
                ('website_id', '!=', False),
            ],
            order='afa_stock_reserved_until, id',
            limit=500,
        )
        for order in expired_orders:
            order.message_post(body=_('Canceled because the website stock reservation expired.'))
            order.action_cancel()
