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
