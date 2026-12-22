from datetime import timedelta

from odoo import models

BANK_TRANSFER_STOCK_RESERVATION = timedelta(days=7)
STRIPE_STOCK_RESERVATION = timedelta(minutes=30)


class PaymentTransaction(models.Model):
    _inherit = 'payment.transaction'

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
        return values

    def _set_error(self, state_message, extra_allowed_states=()):
        transactions = super()._set_error(
            state_message,
            extra_allowed_states=extra_allowed_states,
        )
        transactions._afa_release_stripe_stock_reservation()
        return transactions

    def _set_canceled(self, state_message=None, extra_allowed_states=()):
        transactions = super()._set_canceled(
            state_message,
            extra_allowed_states=extra_allowed_states,
        )
        transactions._afa_release_stripe_stock_reservation()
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
