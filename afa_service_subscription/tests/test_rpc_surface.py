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
        # can. What keeps a portal user from withdrawing someone else's child is the ACL on
        # afa.service.leave, which grants nothing outside group_family_manager: if that button is
        # ever opened to portal users, the wizard needs a permission check of its own.
        self.assertTrue(
            callable(
                get_public_method(self.env['afa.service.subscription'], 'action_request_leave')
            )
        )
