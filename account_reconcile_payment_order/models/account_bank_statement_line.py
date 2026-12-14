# Copyright 2026 Oriol Piera
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Payment order support for the OCA bank reconciliation widget.

A badge per pending payment order is offered in its own tab of the
reconciliation form. Selecting one injects every unreconciled payment line of
the batch as a counterpart of the bank statement line at once, so the
accountant validates the whole order instead of matching invoices one by one.
"""

from odoo import api, fields, models

# Orders whose generated total is not within this range of the statement line
# amount are hidden from the candidates.
PAYMENT_ORDER_AMOUNT_TOLERANCE = 0.01
# Key stored on injected data rows to be able to remove them again.
PAYMENT_ORDER_ROW_TAG = 'payment_order_id'


class AccountBankStatementLine(models.Model):
    _inherit = 'account.bank.statement.line'

    add_payment_order_id = fields.Many2one(
        comodel_name='account.payment.order',
        string='Pending order',
        store=False,
        default=False,
        prefetch=False,
        check_company=True,
        domain="""
        [('state', '=', 'uploaded'),
        ('payment_type', '=', payment_order_direction),
        ('company_id', '=', company_id),
        ('total_company_currency', '>=', payment_order_amount_floor),
        ('total_company_currency', '<=', payment_order_amount_ceiling)]
        """,
    )
    payment_order_direction = fields.Selection(
        selection=[('inbound', 'Inbound'), ('outbound', 'Outbound')],
        compute='_compute_payment_order_range',
    )
    payment_order_amount_floor = fields.Monetary(
        compute='_compute_payment_order_range',
        currency_field='currency_id',
    )
    payment_order_amount_ceiling = fields.Monetary(
        compute='_compute_payment_order_range',
        currency_field='currency_id',
    )
    payment_order_pending_amount = fields.Monetary(
        string='Order Unreconciled Total',
        compute='_compute_payment_order_summary',
        currency_field='currency_id',
    )
    payment_order_difference = fields.Monetary(
        string='Order Difference',
        compute='_compute_payment_order_summary',
        currency_field='currency_id',
    )

    @api.depends('amount', 'currency_id')
    def _compute_payment_order_range(self):
        for record in self:
            pending = abs(record.amount)
            record.payment_order_direction = 'inbound' if record.amount >= 0 else 'outbound'
            record.payment_order_amount_floor = max(pending - PAYMENT_ORDER_AMOUNT_TOLERANCE, 0.0)
            record.payment_order_amount_ceiling = pending + PAYMENT_ORDER_AMOUNT_TOLERANCE

    @api.depends('add_payment_order_id', 'amount')
    def _compute_payment_order_summary(self):
        for record in self:
            lines = record._payment_order_pending_lines(record.add_payment_order_id)
            record.payment_order_pending_amount = sum(lines.mapped('balance'))
            record.payment_order_difference = abs(record.amount) - abs(
                record.payment_order_pending_amount
            )

    def _payment_order_pending_lines(self, order):
        """Return the posted, unreconciled liquidity lines of a batch."""
        self.ensure_one()
        if not order or order.company_id != self.company_id:
            return self.env['account.move.line']
        lines = self.env['account.move.line']
        for payment in order.payment_ids:
            liquidity_lines = payment._seek_for_lines()[0]
            lines |= liquidity_lines.filtered(
                lambda line: (
                    not line.reconciled
                    and line.parent_state == 'posted'
                    and line.account_id.reconcile
                )
            )
        return lines

    @api.onchange('add_payment_order_id')
    def _onchange_add_payment_order_id(self):
        order = self.add_payment_order_id
        info = dict(self.reconcile_data_info or {})
        rows = info.get('data', [])
        if not order:
            # Badge clicked again: drop every row injected by an order.
            rows = [row for row in rows if PAYMENT_ORDER_ROW_TAG not in row]
        else:
            pending_lines = self._payment_order_pending_lines(order)
            if not pending_lines:
                self.add_payment_order_id = False
                return
            for line in pending_lines:
                self._add_account_move_line(line, keep_current=True)
            info = dict(self.reconcile_data_info or {})
            pending_ids = set(pending_lines.ids)
            rows = []
            for row in info.get('data', []):
                if pending_ids.intersection(row.get('counterpart_line_ids') or ()):
                    row = {**row, PAYMENT_ORDER_ROW_TAG: order.id}
                rows.append(row)
        new_info = self._recompute_suspense_line(
            rows,
            info.get('reconcile_auxiliary_id', 1),
            info.get('manual_reference'),
        )
        self.reconcile_data_info = new_info
        self.can_reconcile = new_info.get('can_reconcile', False)
