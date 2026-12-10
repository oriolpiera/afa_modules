from odoo import _, api, fields, models
from odoo.exceptions import AccessError, ValidationError

_DELETE_SERVICE_INVOICE_TOKEN = object()


class AccountMove(models.Model):
    _inherit = 'account.move'

    afa_service_month = fields.Date(copy=False, readonly=True, index=True)
    afa_service_billing_type = fields.Selection(
        [
            ('service', 'Monthly Service'),
            ('extracurricular', 'Extracurricular Activities'),
            ('acollida', 'Acollida'),
        ],
        copy=False,
        readonly=True,
        index=True,
    )
    afa_service_family_id = fields.Many2one(
        'afa.family', copy=False, readonly=True, groups='afa_family.group_family_manager'
    )
    afa_service_charge_ids = fields.One2many('afa.service.charge', 'invoice_id', readonly=True)
    afa_service_sponsor_charge_ids = fields.One2many(
        'afa.service.charge',
        'sponsor_invoice_id',
        readonly=True,
        groups='afa_family.group_family_manager',
    )

    def init(self):
        self.env.cr.execute('DROP INDEX IF EXISTS afa_service_invoice_family_month_uniq')
        self.env.cr.execute('DROP INDEX IF EXISTS afa_service_invoice_group_uniq')
        self.env.cr.execute('DROP INDEX IF EXISTS afa_service_invoice_payer_group_uniq')
        self.env.cr.execute(
            "UPDATE account_move SET afa_service_billing_type = 'service' "
            'WHERE afa_service_family_id IS NOT NULL AND afa_service_billing_type IS NULL'
        )
        self.env.cr.execute(
            'CREATE UNIQUE INDEX IF NOT EXISTS afa_service_invoice_payer_group_uniq '
            'ON account_move '
            '(afa_service_family_id, afa_service_month, partner_id, journal_id, '
            "COALESCE(payment_mode_id, 0), COALESCE(afa_service_billing_type, '')) "
            "WHERE afa_service_family_id IS NOT NULL AND state != 'cancel'"
        )

    @api.model_create_multi
    def create(self, vals_list):
        if any(
            vals.get('afa_service_month') or vals.get('afa_service_family_id') for vals in vals_list
        ) and not self.env.context.get('_afa_generate_service_invoices'):
            raise AccessError(_('Generate service invoices from the monthly billing review.'))
        return super().create(vals_list)

    def write(self, vals):
        billed = self.filtered('afa_service_month')
        if (
            billed
            and {
                'partner_id',
                'afa_service_month',
                'afa_service_family_id',
                'afa_service_billing_type',
            }
            & vals.keys()
        ):
            raise ValidationError(
                _('A service invoice cannot change its payer or billing identity.')
            )
        if billed.filtered(lambda move: move.state != 'draft') and 'journal_id' in vals:
            raise ValidationError(_('Posted service invoices cannot change their journal.'))
        if 'payment_mode_id' in vals:
            self._afa_service_check_payment_mode_change(billed, vals['payment_mode_id'])
        if (
            vals.get('state')
            and vals['state'] != 'cancel'
            and billed.filtered(lambda move: move.state == 'cancel')
        ):
            raise ValidationError(
                _('Canceled service invoices cannot be reopened; regenerate them.')
            )
        result = super().write(vals)
        if vals.get('state') == 'cancel':
            charges = (
                billed.sudo().afa_service_charge_ids | billed.sudo().afa_service_sponsor_charge_ids
            )
            charges.with_context(_afa_cancel_service_invoice=True).write({'active': False})
        return result

    def _afa_service_check_payment_mode_change(self, billed, payment_mode_id):
        """Allow re-routing a posted service invoice to another payment mode.

        Use case: a direct debit came back and the family will pay by
        transfer instead of being debited again. Journals stay locked, and
        the swap is refused when the invoice is paid, its balance still
        lives in an active debit order, the mode belongs to another company,
        or it would collide with the billing group uniqueness index.
        """
        posted = billed.filtered(lambda move: move.state != 'draft')
        if not posted:
            return
        if posted.filtered(lambda move: move.state != 'posted'):
            raise ValidationError(_('Canceled service invoices cannot change their payment mode.'))
        mode = self.env['account.payment.mode'].browse(payment_mode_id or False)
        payment_lines = self.env.get('account.payment.line')
        for move in posted:
            if not move.amount_residual:
                raise ValidationError(
                    _('Fully paid service invoices cannot change their payment mode.')
                )
            if mode and mode.company_id != move.company_id:
                raise ValidationError(_('The payment mode must belong to the invoice company.'))
            if payment_lines is not None:
                receivables = move.line_ids.filtered(
                    lambda line: (
                        line.account_id.account_type == 'asset_receivable'
                        and line.amount_residual > 0
                        and not line.reconciled
                    )
                )
                domain = [
                    ('move_line_id', 'in', receivables.ids),
                    ('state', '!=', 'cancel'),
                ]
                if 'afa_returned' in payment_lines._fields:
                    domain.append(('afa_returned', '=', False))
                if receivables and payment_lines.sudo().search_count(domain):
                    raise ValidationError(
                        _(
                            'Service invoices with the remaining balance in an active debit '
                            'order cannot change their payment mode; wait for the return first.'
                        )
                    )
            family = move.sudo().afa_service_family_id
            if not family:
                continue
            conflict_domain = [
                ('afa_service_family_id', '=', family.id),
                ('afa_service_month', '=', move.afa_service_month),
                ('partner_id', '=', move.partner_id.id),
                ('journal_id', '=', move.journal_id.id),
                ('payment_mode_id', '=', mode.id if mode else False),
                ('state', '!=', 'cancel'),
                ('id', '!=', move.id),
            ]
            if move.afa_service_billing_type:
                conflict_domain.append(
                    ('afa_service_billing_type', '=', move.afa_service_billing_type)
                )
            if self.env['account.move'].sudo().search_count(conflict_domain):
                raise ValidationError(
                    _(
                        'Another service invoice for the same family and month already '
                        'uses that payment mode.'
                    )
                )

    def unlink(self):
        service_invoices = self.filtered('afa_service_month')
        if service_invoices.filtered(lambda invoice: invoice.state != 'draft'):
            raise ValidationError(_('Only draft service invoices can be deleted.'))
        charges = (
            service_invoices.sudo().afa_service_charge_ids
            | service_invoices.sudo().afa_service_sponsor_charge_ids
        )
        charges.with_context(_afa_cancel_service_invoice=True).write({'active': False})
        return super(
            AccountMove,
            self.with_context(_afa_delete_service_invoice=_DELETE_SERVICE_INVOICE_TOKEN),
        ).unlink()


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    afa_service_charge_ids = fields.One2many('afa.service.charge', 'invoice_line_id')
    afa_service_sponsor_charge_ids = fields.One2many(
        'afa.service.charge',
        'sponsor_invoice_line_id',
        groups='afa_family.group_family_manager',
    )

    def write(self, vals):
        changed = {'price_unit', 'quantity', 'product_id', 'discount', 'move_id'} & vals.keys()
        if changed and self.sudo().with_context(active_test=False).filtered(
            lambda line: line.afa_service_charge_ids or line.afa_service_sponsor_charge_ids
        ):
            raise ValidationError(
                _('A billed service charge cannot be changed. Cancel the invoice first.')
            )
        return super().write(vals)

    def unlink(self):
        protected_lines = (
            self.sudo()
            .with_context(active_test=False)
            .filtered(
                lambda line: line.afa_service_charge_ids or line.afa_service_sponsor_charge_ids
            )
        )
        if (
            protected_lines
            and self.env.context.get('_afa_delete_service_invoice')
            is not _DELETE_SERVICE_INVOICE_TOKEN
        ):
            raise ValidationError(
                _(
                    'A billed service charge cannot be deleted directly. Delete the draft '
                    'service invoice instead.'
                )
            )
        return super().unlink()
