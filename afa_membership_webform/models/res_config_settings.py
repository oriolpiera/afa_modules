from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    afa_mandate_terms_version = fields.Char(
        related='company_id.afa_mandate_terms_version', readonly=False
    )
