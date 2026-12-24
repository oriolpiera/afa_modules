from datetime import timedelta

from odoo import _, fields, models
from odoo.exceptions import ValidationError

BANK_TRANSFER_STOCK_RESERVATION = timedelta(days=7)
STRIPE_STOCK_RESERVATION = timedelta(minutes=30)


class PaymentTransaction(models.Model):
    _inherit = 'payment.transaction'

    afa_sepa_shop_consent = fields.Boolean(
        string='SEPA Shop Consent',
        copy=False,
        readonly=True,
        help='Whether the payer accepted the AFA SEPA direct debit authorization at checkout.',
    )

    def _afa_is_sepa_shop_transaction(self):
        self.ensure_one()
        return (
            self.provider_id.code == 'custom'
            and self.provider_id.custom_mode == 'sepa_direct_debit'
        )

    def _afa_validate_sepa_shop_transaction(self):
        self.ensure_one()
        orders = self.sale_order_ids.sudo()
        if len(orders) != 1:
            raise ValidationError(_('SEPA direct debit can only pay one webshop order.'))
        order = orders
        if not order.website_id or order.state not in ('draft', 'sent'):
            raise ValidationError(_('The webshop order is not eligible for SEPA direct debit.'))
        if self.partner_id != order.partner_invoice_id:
            raise ValidationError(_('The SEPA direct debit must be paid by the order payer.'))
        if self.company_id != order.company_id or self.currency_id != order.currency_id:
            raise ValidationError(_('The payment does not match the webshop order.'))
        if self.currency_id.compare_amounts(self.amount, order.amount_total) != 0:
            raise ValidationError(_('The payment amount does not match the webshop order.'))
        if not self.afa_sepa_shop_consent:
            raise ValidationError(_('The SEPA direct debit authorization must be accepted.'))
        mandate, error = order._afa_sepa_shop_resolve_mandate()
        if not mandate:
            raise ValidationError(error or _('The order payer has no valid SEPA Core mandate.'))
        return mandate

    def _set_pending(self, *, state_message=None, extra_allowed_states=()):
        pending_transactions = super()._set_pending(
            state_message=state_message,
            extra_allowed_states=extra_allowed_states,
        )
        wire_transfer_orders = pending_transactions.filtered(
            lambda transaction: (
                transaction.provider_id.code == 'custom'
                and transaction.provider_id.custom_mode == 'wire_transfer'
            )
        ).mapped('sale_order_ids')
        wire_transfer_orders.filtered(
            lambda order: order.website_id and order.state in ('draft', 'sent')
        ).sudo()._afa_reserve_web_stock(
            duration=BANK_TRANSFER_STOCK_RESERVATION,
            reservation_kind='bank_transfer',
        )

        sepa_transactions = pending_transactions.filtered(
            lambda transaction: transaction._afa_is_sepa_shop_transaction()
        )
        for transaction in sepa_transactions:
            mandate = transaction._afa_validate_sepa_shop_transaction()
            order = transaction.sale_order_ids.sudo()
            order.write(
                {
                    'afa_sepa_shop_pending': True,
                    'afa_sepa_shop_consent_at': fields.Datetime.now(),
                }
            )
            order._afa_reserve_web_stock(reservation_kind='sepa')
            order._afa_sepa_shop_prepare_invoice(mandate)
        return pending_transactions

    def _get_specific_processing_values(self, processing_values):
        values = super()._get_specific_processing_values(processing_values)
        if (
            self.provider_code == 'stripe'
            and self.operation == 'online_direct'
            and values.get('client_secret')
        ):
            self.sale_order_ids.sudo().filtered(
                lambda order: order.website_id and order.state in ('draft', 'sent')
            )._afa_reserve_web_stock(
                duration=STRIPE_STOCK_RESERVATION,
                reservation_kind='stripe',
            )
        if self._afa_is_sepa_shop_transaction():
            self._afa_validate_sepa_shop_transaction()
        return values

    def _set_error(self, state_message, extra_allowed_states=()):
        transactions = super()._set_error(
            state_message,
            extra_allowed_states=extra_allowed_states,
        )
        transactions._afa_release_stripe_stock_reservation()
        transactions._afa_release_sepa_shop_reservation()
        return transactions

    def _set_canceled(self, state_message=None, extra_allowed_states=()):
        transactions = super()._set_canceled(
            state_message,
            extra_allowed_states=extra_allowed_states,
        )
        transactions._afa_release_stripe_stock_reservation()
        transactions._afa_release_sepa_shop_reservation()
        return transactions

    def _afa_release_stripe_stock_reservation(self):
        stripe_transactions = self.filtered(
            lambda transaction: (
                transaction.provider_code == 'stripe' and transaction.operation == 'online_direct'
            )
        )
        orders = stripe_transactions.sale_order_ids.filtered(
            lambda order: order.website_id and order.state in ('draft', 'sent')
        )
        if not orders:
            return
        active_transactions = (
            self.env['payment.transaction']
            .sudo()
            .search(
                [
                    ('sale_order_ids', 'in', orders.ids),
                    ('state', 'in', ('draft', 'pending', 'authorized', 'done')),
                ]
            )
        )
        (orders - active_transactions.sale_order_ids)._afa_release_web_stock_reservation()

    def _afa_release_sepa_shop_reservation(self):
        sepa_transactions = self.filtered(
            lambda transaction: transaction._afa_is_sepa_shop_transaction()
        )
        orders = (
            sepa_transactions.mapped('sale_order_ids')
            .sudo()
            .filtered(
                lambda order: (
                    order.website_id
                    and order.afa_sepa_shop_pending
                    and order.state in ('draft', 'sent')
                    and not order.afa_sepa_shop_invoice_id
                )
            )
        )
        if not orders:
            return
        active_transactions = (
            self.env['payment.transaction']
            .sudo()
            .search(
                [
                    ('sale_order_ids', 'in', orders.ids),
                    ('state', 'in', ('draft', 'pending', 'authorized', 'done')),
                ]
            )
        )
        released = orders - active_transactions.sale_order_ids
        if released:
            released.sudo().write({'afa_sepa_shop_pending': False})
            released.sudo()._afa_release_web_stock_reservation()
