from odoo import _
from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase


class TestAccessHelpers(TransactionCase):
    """The shared guard behind the AFA buttons that create, unlink or send."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.staff = cls._user('afa_access_staff', ['base.group_user'])
        cls.portal = cls._user('afa_access_portal', ['base.group_portal'])
        cls.manager = cls._user(
            'afa_access_manager', ['base.group_user', 'afa_family.group_family_manager']
        )

    @classmethod
    def _user(cls, login, groups):
        return cls.env['res.users'].create(
            {
                'name': f'AFA {login}',
                'login': login,
                'email': f'{login}@example.cat',
                'group_ids': [(6, 0, [cls.env.ref(group).id for group in groups])],
            }
        )

    def _as(self, user, **kwargs):
        # A remote caller browses records in its own environment, so the test needs one too.
        return self.env(user=user, **kwargs)

    def test_staff_outside_the_group_is_refused(self):
        for user in (self.staff, self.portal):
            with self.subTest(login=user.login), self.assertRaises(AccessError):
                self._as(user)['res.users'].browse(user.id)._afa_require_family_manager()

    def test_a_family_manager_passes(self):
        caller = self._as(self.manager)['res.users'].browse(self.manager.id)
        self.assertTrue(caller._afa_require_family_manager())

    def test_the_calling_method_keeps_its_own_wording(self):
        caller = self._as(self.staff)['res.users'].browse(self.staff.id)
        with self.assertRaisesRegex(AccessError, 'bill the annual dues'):
            caller._afa_require_family_manager(_('Only family managers can bill the annual dues.'))

    def test_sudo_does_not_lift_the_check_for_an_unprivileged_caller(self):
        # This is why the escape is the acting identity and not env.su: a sudo() chain keeps the
        # caller's uid, and a portal user must stay refused however the code is wrapped.
        caller = self._as(self.portal, su=True)['res.users'].browse(self.portal.id)
        self.assertTrue(caller.env.su)
        with self.assertRaises(AccessError):
            caller._afa_require_family_manager()

    def test_the_instance_admin_is_not_locked_out(self):
        # Cron and migrations run as the administrator or the system account; a guard that refused
        # them would break scheduled invoicing rather than protect anyone.
        admin = self.env(user=self.env.ref('base.user_admin'))['res.users'].browse(
            self.env.ref('base.user_admin').id
        )
        self.assertTrue(admin._afa_require_family_manager())
