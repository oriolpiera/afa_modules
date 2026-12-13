from odoo.exceptions import AccessError
from odoo.service.model import get_public_method
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

# Return processing runs inside the collection and return flows, never from a client (#145).
PRIVATE_SEAMS = (
    ('afa.sepa.return.fee', 'register_return'),
    ('afa.sepa.return.fee', 'invoice_pending_fees'),
    ('afa.sepa.return.notification', 'queue_for_return'),
)


@tagged('post_install', '-at_install')
class TestRpcSurface(TransactionCase):
    """Each of these reads or writes other people's records through sudo()."""

    def test_return_processing_is_not_reachable_over_rpc(self):
        for model, method in PRIVATE_SEAMS:
            with self.subTest(model=model, method=method), self.assertRaises(AccessError):
                get_public_method(self.env[model], method)

    def test_an_accountant_is_needed_to_process_a_payment_return(self):
        employee = self.env['res.users'].create(
            {
                'name': 'AFA Return Non-manager',
                'login': 'afa_return_non_manager',
                'email': 'returns@example.cat',
                'group_ids': [(6, 0, [self.env.ref('base.group_user').id])],
            }
        )
        record = self.env(user=employee, su=False)['payment.return']

        for method in ('action_confirm', 'action_cancel', 'action_draft'):
            # The lower-case wording is the guard's own message; an ACL refusal would name the
            # model instead, so this asserts the guard fires rather than some incidental denial.
            with self.subTest(method=method), self.assertRaisesRegex(AccessError, 'payment return'):
                getattr(record.browse(999999), method)()

    def test_the_return_buttons_stay_reachable_for_the_client(self):
        # These are view buttons, so they stay callable over RPC and guard themselves instead. If
        # someone later marks them private, the accounting staff loses the buttons without a test.
        for method in ('action_confirm', 'action_cancel', 'action_draft'):
            with self.subTest(method=method):
                self.assertTrue(get_public_method(self.env['payment.return'], method))
