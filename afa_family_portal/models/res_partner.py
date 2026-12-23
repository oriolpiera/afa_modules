from odoo import api, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    @api.private
    def _afa_family_portal_summary(self):
        """Return the logged-in partner's family summary for the portal home.

        Server-side only: QWeb renders it for request.env.user.partner_id.
        Portal users cannot read the family fields through RPC, so the lookup
        is scoped to the authenticated partner before elevating access.
        """
        self.ensure_one()
        partner = self.sudo()
        family = partner.afa_family_id
        if (
            not partner.active
            or partner.afa_family_role != 'guardian'
            or not family
            or not family.active
        ):
            return False
        return family._afa_portal_summary()
