from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase


class TestRpcSurface(TransactionCase):
    """The calendar buttons create and unlink resource leaves, so they name who may press them."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.period = cls.env['afa.membership.period'].create(
            {
                'name': 'Curs 2026-2027',
                'date_start': '2026-07-01',
                'date_end': '2027-06-30',
            }
        )
        cls.employee = cls.env['res.users'].create(
            {
                'name': 'AFA Calendar Staff',
                'login': 'afa_calendar_staff',
                'email': 'calendar@example.cat',
                'group_ids': [(6, 0, [cls.env.ref('base.group_user').id])],
            }
        )

    def test_a_non_manager_cannot_rebuild_the_non_teaching_days(self):
        with self.assertRaises(AccessError):
            self.env(user=self.employee, su=False)['afa.membership.period'].browse(
                self.period.id
            ).action_generate_non_teaching_days()

    def test_a_non_manager_cannot_clear_the_non_teaching_days(self):
        with self.assertRaises(AccessError):
            self.env(user=self.employee, su=False)['afa.membership.period'].browse(
                self.period.id
            ).action_clear_non_teaching_days()

    def test_the_guard_refuses_by_name_and_a_manager_gets_through(self):
        # The two tests above can be answered by ir.model.access alone. This one isolates the
        # guard: the same user, without any record read, is refused by the method's own wording,
        # and after joining the group the button works.
        refused = self.env(user=self.employee, su=False)['res.users'].browse(self.employee.id)
        with self.assertRaisesRegex(AccessError, 'configure the school calendar'):
            refused._afa_require_family_manager(
                'Only family managers can configure the school calendar.'
            )
        self.employee.write(
            {'group_ids': [(4, self.env.ref('afa_family.group_family_manager').id)]}
        )
        allowed = self.env(user=self.employee, su=False)['afa.membership.period'].browse(
            self.period.id
        )
        self.assertTrue(allowed.action_clear_non_teaching_days())
