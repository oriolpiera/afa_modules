from odoo.exceptions import AccessError
from odoo.service.model import call_kw, get_public_method
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

# Seam methods this addon exposes to other addons but to no client (issue #145).
PRIVATE_SEAMS = (
    ('afa.family', 'is_member_on'),
    ('afa.membership', 'is_invoice_member_on'),
)


@tagged('post_install', '-at_install')
class TestRpcSurface(TransactionCase):
    """Odoo serves any public model method over RPC, so our seams have not to be public."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        guardian = cls.env['res.partner'].create(
            {'name': 'AFA RPC Guardian', 'afa_family_role': 'guardian'}
        )
        cls.family = cls.env['afa.family'].create(
            {'name': 'Fam RPC', 'billing_partner_id': guardian.id}
        )
        cls.portal = cls.env['res.users'].create(
            {
                'name': 'AFA RPC Portal Probe',
                'login': 'afa_rpc_portal_probe',
                'email': 'probe@example.cat',
                'group_ids': [(6, 0, [cls.env.ref('base.group_portal').id])],
            }
        )

    def test_membership_seams_are_not_reachable_over_rpc(self):
        for model, method in PRIVATE_SEAMS:
            with self.subTest(model=model, method=method), self.assertRaises(AccessError):
                get_public_method(self.env[model], method)

    def test_a_portal_user_cannot_read_another_family_membership(self):
        # call_kw takes ids from the request and browses them without an access check, so the
        # only thing standing between a portal user and this answer is the method's visibility.
        with self.assertRaises(AccessError):
            call_kw(
                self.env['afa.family'].with_user(self.portal),
                'is_member_on',
                [[self.family.id], '2026-09-01'],
                {},
            )

    def test_membership_still_works_for_python_callers(self):
        self.assertTrue(callable(self.family.is_member_on))
        self.assertIn(self.family.is_member_on('2026-09-01'), (True, False))

    def test_a_portal_parent_cannot_bill_the_annual_dues(self):
        period = self.env['afa.membership.period'].create(
            {
                'name': 'Curs 2026-2027',
                'date_start': '2026-07-01',
                'date_end': '2027-06-30',
            }
        )
        link = self.env['afa.membership'].create(
            {'family_id': self.family.id, 'period_id': period.id}
        )

        portal = self.env(user=self.portal, su=False)['afa.membership']

        # The wording proves it is the guard refusing, not the ACL on afa.membership: a remote
        # caller browses ids inside its own environment and reaches the method body either way.
        with self.assertRaisesRegex(AccessError, 'bill the annual dues'):
            portal.browse(link.id).action_create_dues_invoice()
        with self.assertRaisesRegex(AccessError, 'bill the annual dues'):
            portal.browse(999999).action_create_dues_invoice()
