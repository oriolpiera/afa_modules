from odoo import _, models
from odoo.exceptions import AccessError


class ResUsers(models.Model):
    _inherit = 'res.users'

    def _afa_require_accounting_manager(self, message=None):
        """Refuse a collections action for anyone outside the accounting managers.

        Same reason as afa_family's ``_afa_require_family_manager``: an OCA button and a direct
        /web/dataset/call_kw request go through the same unguarded door, and the ACL on
        ``payment.return`` says nothing about who may confirm a bank return. This mirrors what
        recording a return already requires in the afa_sepa guide.

        The escape is the acting identity, not ``env.su``: a sudo() chain started by an unprivileged
        caller keeps that caller's uid and must stay refused.
        """
        if self._is_admin() or self.has_group('account.group_account_manager'):
            return True
        raise AccessError(message or _('Only accounting managers may process payment returns.'))
