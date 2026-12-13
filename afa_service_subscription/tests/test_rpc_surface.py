from odoo.exceptions import AccessError
from odoo.service.model import get_public_method
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestRpcSurface(TransactionCase):
    """The leave worker is called by the school promotion flow, not by a client (#145)."""

    def test_the_leave_worker_is_not_reachable_over_rpc(self):
        with self.assertRaises(AccessError):
            get_public_method(self.env['afa.service.subscription'], 'action_leave')

    def test_the_request_button_stays_reachable_for_the_client(self):
        # action_request_leave backs a view button, so it cannot be closed the way the worker
        # can. What keeps a portal user from withdrawing another family's child is now the guard on
        # the wizard that confirms it, not the ACL of a transient record.
        self.assertTrue(
            callable(
                get_public_method(self.env['afa.service.subscription'], 'action_request_leave')
            )
        )

    def test_a_non_manager_cannot_confirm_a_withdrawal(self):
        employee = self.env['res.users'].create(
            {
                'name': 'AFA Leave Non-manager',
                'login': 'afa_leave_non_manager',
                'email': 'leave@example.cat',
                'group_ids': [(6, 0, [self.env.ref('base.group_user').id])],
            }
        )

        caller = self.env(user=employee, su=False)['afa.service.leave']
        # The ACL on this transient and this addon's guard both refuse; the guard's own wording is
        # proven directly in afa_family/tests/test_res_users_access.py. See the same note in
        # afa_sepa/tests/test_rpc_surface.py.
        with self.assertRaises(AccessError):
            caller.browse(999999).action_confirm()
