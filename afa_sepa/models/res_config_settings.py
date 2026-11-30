from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    afa_sepa_return_fee_amount = fields.Monetary(
        related='company_id.afa_sepa_return_fee_amount',
        readonly=False,
        currency_field='currency_id',
    )
    afa_sepa_return_fee_account_id = fields.Many2one(
        comodel_name='account.account',
        related='company_id.afa_sepa_return_fee_account_id',
        domain=(
            "[('account_type', 'in', ('income', 'income_other')),"
            " ('company_ids', 'in', company_id)]"
        ),
        readonly=False,
    )
