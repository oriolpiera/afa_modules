from psycopg2 import IntegrityError

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class AfaAcollidaConfig(models.Model):
    _name = 'afa.acollida.config'
    _description = 'AFA Acollida Billing Configuration'
    _order = 'period_id desc, id desc'

    name = fields.Char(related='period_id.name', store=True, readonly=True)
    period_id = fields.Many2one(
        'afa.membership.period', required=True, ondelete='restrict', index=True
    )
    product_id = fields.Many2one(
        'product.product', required=True, ondelete='restrict', domain=[('sale_ok', '=', True)]
    )
    invoice_journal_id = fields.Many2one(
        'account.journal',
        string='Invoice Journal',
        required=True,
        domain="[('type', '=', 'sale'), ('company_id', '=', company_id)]",
        check_company=True,
    )
    payment_mode_id = fields.Many2one(
        'account.payment.mode',
        string='Payment Mode',
        required=True,
        domain="[('payment_type', '=', 'inbound'), ('company_id', '=', company_id)]",
        check_company=True,
    )
    company_id = fields.Many2one(
        'res.company', required=True, default=lambda self: self.env.company
    )
    currency_id = fields.Many2one(related='company_id.currency_id')
    # Base monthly amount per hours tranche and membership status, used by the
    # fixed-fee importer to validate and adapt CSV amounts to the family's
    # effective membership. Defaults mirror the association's published
    # 2026-2027 prices; adjust per config each year.
    tranche1_member_price = fields.Monetary(
        currency_field='currency_id',
        default=25.0,
        string='Up to 5 h/week - Member',
        help='Monthly base amount for members using up to 5 hours per week.',
    )
    tranche1_nonmember_price = fields.Monetary(
        currency_field='currency_id',
        default=35.0,
        string='Up to 5 h/week - Non-member',
        help='Monthly base amount for non-members using up to 5 hours per week.',
    )
    tranche2_member_price = fields.Monetary(
        currency_field='currency_id',
        default=45.0,
        string='5 to 10 h/week - Member',
        help='Monthly base amount for members using more than 5 and up to 10 hours per week.',
    )
    tranche2_nonmember_price = fields.Monetary(
        currency_field='currency_id',
        default=60.0,
        string='5 to 10 h/week - Non-member',
        help=('Monthly base amount for non-members using more than 5 and up to 10 hours per week.'),
    )
    tranche3_member_price = fields.Monetary(
        currency_field='currency_id',
        default=65.0,
        string='10 to 15 h/week - Member',
        help='Monthly base amount for members using more than 10 and up to 15 hours per week.',
    )
    tranche3_nonmember_price = fields.Monetary(
        currency_field='currency_id',
        default=80.0,
        string='10 to 15 h/week - Non-member',
        help=(
            'Monthly base amount for non-members using more than 10 and up to 15 hours per week.'
        ),
    )
    tranche4_member_price = fields.Monetary(
        currency_field='currency_id',
        default=80.0,
        string='More than 15 h/week - Member',
        help='Monthly base amount for members using more than 15 hours per week.',
    )
    tranche4_nonmember_price = fields.Monetary(
        currency_field='currency_id',
        default=105.0,
        string='More than 15 h/week - Non-member',
        help='Monthly base amount for non-members using more than 15 hours per week.',
    )
    charge_ids = fields.One2many('afa.acollida.charge', 'config_id', readonly=True)

    _tariff_fields = (
        'tranche1_member_price',
        'tranche1_nonmember_price',
        'tranche2_member_price',
        'tranche2_nonmember_price',
        'tranche3_member_price',
        'tranche3_nonmember_price',
        'tranche4_member_price',
        'tranche4_nonmember_price',
    )

    def init(self):
        self.env.cr.execute(
            'CREATE UNIQUE INDEX IF NOT EXISTS afa_acollida_config_period_uniq '
            'ON afa_acollida_config (period_id)'
        )
        # Configurations created before the member/non-member tariff table
        # existed carry NULLs; seed them with the published defaults so the
        # importer keeps validating until the operator reviews the prices.
        for field_name in self._tariff_fields:
            self.env.cr.execute(
                f'UPDATE afa_acollida_config SET {field_name} = %s WHERE {field_name} IS NULL',
                [self._fields[field_name].default(self)],
            )

    @api.model_create_multi
    def create(self, vals_list):
        try:
            with self.env.cr.savepoint():
                return super().create(vals_list)
        except IntegrityError as error:
            if error.diag.constraint_name != 'afa_acollida_config_period_uniq':
                raise
            raise ValidationError(
                _('Only one Acollida configuration is allowed per school year.')
            ) from error

    def write(self, vals):
        if {'period_id', 'company_id'} & vals.keys() and self.env[
            'afa.acollida.charge'
        ].with_context(active_test=False).search_count([('config_id', 'in', self.ids)]):
            raise ValidationError(
                _('A configuration with imported charges cannot change school year or company.')
            )
        try:
            with self.env.cr.savepoint():
                result = super().write(vals)
                self.flush_recordset(['period_id'])
                return result
        except IntegrityError as error:
            if error.diag.constraint_name != 'afa_acollida_config_period_uniq':
                raise
            raise ValidationError(
                _('Only one Acollida configuration is allowed per school year.')
            ) from error

    @api.constrains(
        'period_id', 'product_id', 'invoice_journal_id', 'payment_mode_id', 'company_id'
    )
    def _check_configuration(self):
        for config in self:
            if self.search_count(
                [('id', '!=', config.id), ('period_id', '=', config.period_id.id)]
            ):
                raise ValidationError(
                    _('Only one Acollida configuration is allowed per school year.')
                )
            if config.product_id and (
                not config.product_id.sale_ok
                or config.product_id.company_id not in (config.company_id, self.env['res.company'])
            ):
                raise ValidationError(_('Choose a saleable product in the configuration company.'))
            if config.invoice_journal_id and (
                config.invoice_journal_id.type != 'sale'
                or config.invoice_journal_id.company_id != config.company_id
            ):
                raise ValidationError(_('Choose a sales journal in the configuration company.'))
            if config.payment_mode_id and (
                config.payment_mode_id.payment_type != 'inbound'
                or config.payment_mode_id.company_id != config.company_id
            ):
                raise ValidationError(
                    _('Choose an inbound payment mode in the configuration company.')
                )

    @api.private
    def tariff_price(self, tranche, member):
        """Base monthly amount for an hours tranche (1-4) by membership status."""
        self.ensure_one()
        if tranche not in (1, 2, 3, 4):
            return False
        field_name = f'tranche{tranche}_{"member" if member else "nonmember"}_price'
        return self[field_name] or False

    def unlink(self):
        if (
            self.env['afa.acollida.charge']
            .with_context(active_test=False)
            .search_count([('config_id', 'in', self.ids)])
        ):
            raise ValidationError(_('A configuration with imported charges cannot be deleted.'))
        return super().unlink()
