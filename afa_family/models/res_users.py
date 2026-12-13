from odoo import _, models
from odoo.exceptions import AccessError


class ResUsers(models.Model):
    _inherit = 'res.users'

    def _afa_require_family_manager(self, message=None):
        """Refuse an AFA management action for anyone outside the family managers.

        Odoo serves every public model method through /web/dataset/call_kw without consulting
        ir.model.access (odoo/service/model.py::get_public_method), and call_kw browses the ids the
        caller sends without an access check either, so a view button and a hand-written JSON-RPC
        request are the same door. The ACL protects read/write/create/unlink; a method that raises
        an invoice, unlinks calendar leaves or sends a message has to say for itself who may do it.

        The escape is the acting identity, not the environment flag. ``env.su`` would be wrong here:
        it is true for a sudo() chain that a portal user started, and true in a test
        environment where
        the point of the check is precisely to refuse. ``_is_admin()`` covers what genuinely needs a
        bypass — the system account running migrations, the administrator driving cron — while a
        privileged code path cannot lift an unprivileged caller.
        """
        if self._is_admin() or self.has_group('afa_family.group_family_manager'):
            return True
        raise AccessError(message or _('Only family managers may do this.'))
