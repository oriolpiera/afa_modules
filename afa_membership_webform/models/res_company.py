from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    afa_mandate_terms_version = fields.Char(
        string='Mandate Terms Version',
        default='2026-11',
        help=(
            'Version label stamped on the SEPA mandate consent recorded through the '
            'membership web form. Bump it whenever the mandate/legal texts change so '
            'each application stores the terms version the family actually accepted.'
        ),
    )
