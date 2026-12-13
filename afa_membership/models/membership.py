from psycopg2 import IntegrityError

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class Membership(models.Model):
    _name = 'afa.membership'
    _description = 'AFA Family Period Link'

    _derived_link_fields = frozenset({'state', 'date_start', 'date_end'})

    family_id = fields.Many2one('afa.family', required=True, ondelete='restrict', index=True)
    period_id = fields.Many2one('afa.membership.period', required=True, ondelete='restrict')
    active = fields.Boolean(default=True)
    date_start = fields.Date(related='period_id.date_start', string='Valid From', readonly=True)
    date_end = fields.Date(related='period_id.date_end', string='Valid Through', readonly=True)
    state = fields.Selection(
        [
            ('pending', 'Pending'),
            ('active', 'Active'),
            ('expired', 'Expired'),
            ('canceled', 'Canceled'),
        ],
        compute='_compute_state',
        compute_sudo=True,
        string='Invoice Link Status',
        readonly=True,
    )
    invoice_id = fields.Many2one(
        'account.move',
        string='Dues Invoice',
        ondelete='restrict',
        copy=False,
        readonly=True,
    )
    returned_dues_invoice_id = fields.Many2one(
        'account.move',
        string='Returned Dues Invoice',
        ondelete='restrict',
        copy=False,
        readonly=True,
        groups='afa_family.group_family_manager',
    )
    invoice_state = fields.Selection(related='invoice_id.state', string='Dues Invoice Status')
    dues_product_id = fields.Many2one(
        'product.product',
        string='Dues Product',
        domain=[('sale_ok', '=', True)],
    )
    extra_child_product_id = fields.Many2one(
        'product.product',
        string='Additional Child Product',
        domain=[('sale_ok', '=', True)],
        help='Billed once per active student beyond the first in the family.',
    )
    student_count = fields.Integer(
        string='Active Students',
        compute='_compute_student_count',
        compute_sudo=True,
    )

    @api.depends('family_id.student_ids.active')
    def _compute_student_count(self):
        for link in self:
            link.student_count = len(link.family_id.student_ids.filtered('active'))

    def init(self):
        # The ORM overlap check gives a readable error; the index also protects
        # concurrent transactions that cannot see each other's uncommitted links.
        self.env.cr.execute(
            'CREATE UNIQUE INDEX IF NOT EXISTS afa_membership_active_family_period_uniq '
            'ON afa_membership (family_id, period_id) WHERE active'
        )

    @api.model_create_multi
    def create(self, vals_list):
        if any(self._derived_link_fields.intersection(vals) for vals in vals_list):
            raise ValidationError(_('Membership status and validity dates are calculated.'))
        if any('returned_dues_invoice_id' in vals for vals in vals_list):
            raise ValidationError(_('Returned dues history cannot be edited directly.'))
        if any(vals.get('invoice_id') for vals in vals_list):
            raise ValidationError(_('Create the dues invoice from the family-period link.'))
        try:
            with self.env.cr.savepoint():
                return super().create(vals_list)
        except IntegrityError as error:
            if error.diag.constraint_name != 'afa_membership_active_family_period_uniq':
                raise
            raise ValidationError(
                _('A family can have only one active link per school year.')
            ) from error

    def write(self, vals):
        if self._derived_link_fields.intersection(vals):
            raise ValidationError(_('Membership status and validity dates are calculated.'))
        if 'invoice_id' in vals and not self.env.context.get('_afa_link_dues_invoice'):
            raise ValidationError(_('Create the dues invoice from the family-period link.'))
        if 'returned_dues_invoice_id' in vals:
            raise ValidationError(_('Returned dues history cannot be edited directly.'))
        if {'family_id', 'period_id'} & vals.keys() and self.filtered('invoice_id'):
            raise ValidationError(_('A billed family-period link cannot be reassigned.'))
        try:
            with self.env.cr.savepoint():
                result = super().write(vals)
                self.flush_recordset(['family_id', 'period_id', 'active'])
                return result
        except IntegrityError as error:
            if error.diag.constraint_name != 'afa_membership_active_family_period_uniq':
                raise
            raise ValidationError(
                _('A family can have only one active link per school year.')
            ) from error

    def _check_billable_product(self, product):
        product.ensure_one()
        if product._name != 'product.product' or product.lst_price <= 0:
            raise ValidationError(_('Choose a billable product with a positive price.'))

    def action_create_dues_invoice(self, product=None):
        self.ensure_one()
        self.env.user._afa_require_family_manager(
            _('Only family managers can bill the annual dues.')
        )
        if not self.active or (self.invoice_id and self.invoice_id.state != 'cancel'):
            raise ValidationError(
                _('Only an active link without a current dues invoice can be invoiced.')
            )
        product = product or self.dues_product_id
        if not product:
            raise ValidationError(_('Choose a dues product before creating an invoice.'))
        self._check_billable_product(product)
        lines = [
            (
                0,
                0,
                {
                    'product_id': product.id,
                    'quantity': 1,
                    'price_unit': product.lst_price,
                },
            )
        ]
        # The amount is a snapshot taken here; later family changes never
        # reprice an issued dues invoice. Archived (graduated) students do not
        # count because the school promotion archives them.
        extra_students = self.student_count - 1
        if extra_students > 0:
            extra_product = self.extra_child_product_id
            if not extra_product:
                raise ValidationError(
                    _(
                        'Choose an additional-child product before invoicing a family with more '
                        'than one active student.'
                    )
                )
            self._check_billable_product(extra_product)
            lines.append(
                (
                    0,
                    0,
                    {
                        'product_id': extra_product.id,
                        'quantity': extra_students,
                        'price_unit': extra_product.lst_price,
                    },
                )
            )
        guardian = self.family_id.billing_partner_id
        try:
            with self.env.cr.savepoint():
                invoice = self.env['account.move'].create(
                    {
                        'move_type': 'out_invoice',
                        'partner_id': guardian.id,
                        'afa_membership_id': self.id,
                        'invoice_line_ids': lines,
                    }
                )
                if invoice.amount_total <= 0:
                    raise ValidationError(_('The dues invoice must have a positive amount.'))
                self.with_context(_afa_link_dues_invoice=True).write({'invoice_id': invoice.id})
        except IntegrityError as error:
            if error.diag.constraint_name != 'account_move_afa_membership_uniq':
                raise
            raise ValidationError(
                _('A dues invoice already exists for this family and school year.')
            ) from error
        return invoice

    def action_open_dues_invoice(self):
        self.ensure_one()
        if not self.invoice_id:
            raise ValidationError(_('This family-period link has no dues invoice.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Dues Invoice'),
            'res_model': 'account.move',
            'res_id': self.invoice_id.id,
            'view_mode': 'form',
        }

    def _record_returned_dues(self, invoice):
        self.ensure_one()
        invoice = invoice.sudo()
        if (
            invoice != self.invoice_id
            or invoice.afa_membership_id != self
            or invoice.move_type != 'out_invoice'
            or invoice.state == 'cancel'
        ):
            raise ValidationError(_('Only the linked dues invoice can be recorded as returned.'))
        return super(Membership, self.sudo()).write({'returned_dues_invoice_id': invoice.id})

    @api.private
    def is_invoice_member_on(self, check_date):
        self.ensure_one()
        return bool(self._invoice_member_links(check_date))

    def _membership_fee_revoked_links(self):
        candidates = self.filtered('invoice_id')
        if not candidates:
            return candidates
        invoice_ids = candidates.mapped('invoice_id').ids
        credited_invoice_ids = set(
            self.env['account.move']
            .sudo()
            .search(
                [
                    ('reversed_entry_id', 'in', invoice_ids),
                    ('move_type', '=', 'out_refund'),
                    ('state', '=', 'posted'),
                ]
            )
            .mapped('reversed_entry_id')
            .ids
        )
        return candidates.filtered(lambda link: link.invoice_id.id in credited_invoice_ids)

    def _invoice_member_links(self, check_date):
        # The caller has access to these family links; only their accounting
        # eligibility check needs elevated read access, not invoice edit access.
        candidates = self.sudo().filtered(
            lambda link: (
                link.active
                and link.period_id.date_start
                and link.period_id.date_end
                and link.period_id.date_start <= check_date <= link.period_id.date_end
                and link.invoice_id
                and link.invoice_id.afa_membership_id == link
                and link.invoice_id.partner_id
                and link.invoice_id.amount_total > 0
                and link.invoice_id.move_type == 'out_invoice'
                and link.invoice_id.state == 'posted'
                and link.invoice_id.payment_state == 'paid'
            )
        )
        if not candidates:
            return candidates
        # Odoo can keep an independently reversed invoice marked paid.
        # Look up all exact-invoice customer credit notes in one query per batch.
        credited_invoices = set(
            self.env['account.move']
            .sudo()
            .search(
                [
                    ('reversed_entry_id', 'in', candidates.mapped('invoice_id').ids),
                    ('move_type', '=', 'out_refund'),
                    ('state', '=', 'posted'),
                ]
            )
            .mapped('reversed_entry_id')
            .ids
        )
        return candidates.filtered(lambda link: link.invoice_id.id not in credited_invoices)

    @api.depends(
        'active',
        'period_id.date_start',
        'period_id.date_end',
        'invoice_id',
        'invoice_id.amount_total',
        'invoice_id.move_type',
        'invoice_id.state',
        'invoice_id.payment_state',
        'invoice_id.reversal_move_ids',
        'invoice_id.reversal_move_ids.state',
    )
    def _compute_state(self):
        today = fields.Date.context_today(self)
        eligible_ids = set(self._invoice_member_links(today).ids)
        for link in self:
            if not link.active:
                link.state = 'canceled'
            elif link.date_end and today > link.date_end:
                link.state = 'expired'
            elif link.id in eligible_ids:
                link.state = 'active'
            else:
                link.state = 'pending'

    @api.constrains('family_id', 'period_id', 'active')
    def _check_active_overlap(self):
        for link in self:
            if not link.active or not link.family_id or not link.period_id:
                continue
            period = link.period_id
            other_periods = self.env['afa.membership.period'].search(
                [
                    ('date_start', '<=', period.date_end),
                    ('date_end', '>=', period.date_start),
                ]
            )
            if self.search_count(
                [
                    ('id', '!=', link.id),
                    ('family_id', '=', link.family_id.id),
                    ('period_id', 'in', other_periods.ids),
                    ('active', '=', True),
                ]
            ):
                raise ValidationError(_('A family can have only one active link per school year.'))
