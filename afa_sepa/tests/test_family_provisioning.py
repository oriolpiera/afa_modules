from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.service.model import get_public_method
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

IBAN = 'ES9121000418450200051332'
OTHER_IBAN = 'ES7921000813610123456789'


@tagged('post_install', '-at_install')
class TestFamilyProvisioning(TransactionCase):
    """The intake sequence, its locking and the mandate policy, through one interface."""

    def setUp(self):
        super().setUp()
        self.Family = self.env['afa.family']
        self.Mandate = self.env['account.banking.mandate']
        self.env.user.group_ids |= self.env.ref('afa_family.group_family_manager')
        self.signature_date = fields.Date.today()

    def _intake(self, **overrides):
        intake = {
            'family_name': 'Fam Bruc',
            'member': True,
            'payer': {
                'name': 'Una Bruc',
                'email': 'una@example.cat',
                'phone': '+34600000001',
                'iban': IBAN,
                'bank_holder_name': 'Una Bruc',
            },
            'members': [
                {'role': 'guardian', 'name': 'Dos Bruc', 'phone': '+34600000002'},
                {
                    'role': 'student',
                    'name': 'Tres Bruc',
                    'street': 'Carrer de l’Escola, 1',
                    'iban': OTHER_IBAN,
                },
            ],
            'mandate': {
                'evidence': 'wet_signature',
                'signature_date': self.signature_date,
            },
        }
        intake.update(overrides)
        return intake

    def _mandate(self, family):
        return self.Mandate.search(
            [('partner_bank_id', 'in', family.billing_partner_id.bank_ids.ids)]
        )

    def test_provisioning_runs_the_intake_in_order(self):
        family = self.Family.afa_provision_family(self._intake())

        self.assertEqual(family.name, 'Fam Bruc')
        self.assertTrue(family.manual_member)
        payer = family.billing_partner_id
        self.assertEqual(payer.name, 'Una Bruc')
        self.assertEqual(payer.afa_family_role, 'guardian')
        self.assertEqual(payer.afa_family_id, family)
        self.assertEqual(payer.email, 'una@example.cat')
        self.assertEqual(set(family.guardian_ids.mapped('name')), {'Una Bruc', 'Dos Bruc'})
        student = family.student_ids
        self.assertEqual(student.name, 'Tres Bruc')
        # Contact fields the provisioning module has never heard of still reach the partner.
        self.assertEqual(student.street, 'Carrer de l’Escola, 1')

    def test_every_person_with_an_iban_gets_exactly_one_account(self):
        family = self.Family.afa_provision_family(self._intake())

        payer_banks = family.billing_partner_id.bank_ids
        self.assertEqual(len(payer_banks), 1)
        # Odoo stores an IBAN in blocks of four, so comparisons ignore the spacing.
        self.assertEqual(''.join(payer_banks.acc_number.split()), IBAN)
        self.assertEqual(payer_banks.acc_holder_name, 'Una Bruc')
        student = family.student_ids
        self.assertEqual(len(student.bank_ids), 1)
        self.assertEqual(''.join(student.bank_ids.acc_number.split()), OTHER_IBAN)
        self.assertEqual(
            family.guardian_ids.filtered(lambda guardian: guardian.name == 'Dos Bruc').bank_ids.ids,
            [],
        )

    def test_paper_evidence_provisions_a_usable_mandate(self):
        family = self.Family.afa_provision_family(self._intake())
        mandate = self._mandate(family)

        self.assertEqual(len(mandate), 1)
        self.assertEqual(mandate.state, 'valid')
        self.assertEqual(mandate.format, 'sepa')
        self.assertEqual(mandate.type, 'recurrent')
        self.assertEqual(mandate.scheme, 'CORE')
        self.assertEqual(mandate.company_id, self.env.company)
        self.assertEqual(mandate.partner_id, family.billing_partner_id)
        self.assertEqual(mandate.signature_date, self.signature_date)

    def test_electronic_evidence_provisions_a_mandate_pending_bank_acceptance(self):
        intake = self._intake(
            mandate={'evidence': 'electronic', 'signature_date': self.signature_date}
        )
        family = self.Family.afa_provision_family(intake)

        self.assertEqual(self._mandate(family).state, 'draft')

    def test_no_mandate_is_provisioned_without_an_authorization(self):
        family = self.Family.afa_provision_family(self._intake(mandate=None))

        self.assertTrue(family.billing_partner_id.bank_ids)
        self.assertFalse(
            self.Mandate.search_count([('partner_id', '=', family.billing_partner_id.id)])
        )

    def test_a_mandate_needs_the_payer_account(self):
        intake = self._intake(payer={'name': 'Una Bruc'})

        with self.assertRaisesRegex(UserError, 'billing guardian IBAN'):
            self.Family.afa_provision_family(intake)

    def test_the_mandate_evidence_is_named_not_invented(self):
        intake = self._intake(
            mandate={'evidence': 'telepathy', 'signature_date': self.signature_date}
        )

        with self.assertRaisesRegex(UserError, 'Unknown mandate evidence'):
            self.Family.afa_provision_family(intake)

    def test_a_guardian_id_reuses_the_free_contact(self):
        guardian = self.env['res.partner'].create(
            {'name': 'Old Name', 'vat': 'dni1001', 'email': 'old@example.cat'}
        )
        self.env['res.partner.bank'].sudo().create(
            {'acc_number': IBAN.lower(), 'partner_id': guardian.id}
        )
        family = self.Family.afa_provision_family(
            self._intake(payer={'name': 'Una Bruc', 'vat': ' dni1001 ', 'iban': IBAN})
        )

        self.assertEqual(family.billing_partner_id, guardian)
        self.assertEqual(guardian.name, 'Una Bruc')
        self.assertEqual(guardian.vat, 'DNI1001')
        self.assertEqual(guardian.email, 'old@example.cat')
        # The account was already there, so only the holder name is corrected.
        self.assertEqual(len(guardian.bank_ids), 1)
        self.assertEqual(guardian.bank_ids.acc_holder_name, 'Una Bruc')
        self.assertEqual(self._mandate(family).state, 'valid')

    def test_a_guardian_id_already_in_a_family_is_refused(self):
        assigned = self.env['res.partner'].create(
            {'name': 'Taken', 'vat': 'DNI1001', 'afa_family_role': 'guardian'}
        )
        self.Family.create({'name': 'Fam Occupada', 'billing_partner_id': assigned.id})

        with self.assertRaisesRegex(UserError, 'already belongs to an assigned family'):
            self.Family.afa_provision_family(
                self._intake(payer={'name': 'Una Bruc', 'vat': 'DNI1001', 'iban': IBAN})
            )

    def test_like_wildcards_cannot_be_used_as_a_guardian_id(self):
        with self.assertRaises(ValidationError):
            self.Family.afa_provision_family(
                self._intake(payer={'name': 'Una Bruc', 'vat': 'DNI%', 'iban': IBAN})
            )

    def _holds_advisory_lock(self, key):
        """Whether this transaction holds the advisory lock named by hashtext() of ``key``.

        The lock is taken with a 32-bit key, so PostgreSQL reports it in pg_locks.objid and
        spends classid on the sign extension.
        """
        self.env.cr.execute(
            "SELECT 1 FROM pg_locks WHERE pid = pg_backend_pid() AND locktype = 'advisory' "
            'AND objid = hashtext(%s)::oid',
            [key],
        )
        return bool(self.env.cr.fetchone())

    def test_intake_holds_the_family_name(self):
        self.Family.afa_provision_family(self._intake())

        self.assertTrue(self._holds_advisory_lock('afa.family|Fam Bruc'))

    def test_intake_holds_the_guardian_id_it_matches_on(self):
        intake = self._intake(payer={'name': 'Una Bruc', 'vat': 'dni7007', 'iban': IBAN})
        self.Family.afa_provision_family(intake)

        # The ID is normalized before it is hashed, so the lock keys on the stored form.
        self.assertTrue(self._holds_advisory_lock('afa.guardian|DNI7007'))
        self.assertTrue(self._holds_advisory_lock('afa.family|Fam Bruc'))

    def test_the_seam_is_not_reachable_over_rpc(self):
        """Odoo serves public model methods without checking access rights."""
        for name in ('afa_provision_family', 'afa_existing_family', 'afa_lock_family_name'):
            with self.subTest(name=name), self.assertRaises(AccessError):
                get_public_method(self.Family, name)

    def test_an_intake_cannot_write_records_the_contact_only_points_at(self):
        for key in ('bank_ids', 'category_id', 'not_a_column'):
            intake = self._intake(mandate=None, payer={'name': 'Una Bruc', key: [(2, 1, 0)]})
            with self.subTest(key=key), self.assertRaises(UserError):
                self.Family.afa_provision_family(intake)

        self.assertFalse(self.env['res.partner'].search_count([('name', '=', 'Una Bruc')]))

    def test_existing_family_locks_the_name_before_answering(self):
        family = self.Family.afa_provision_family(self._intake())

        self.assertEqual(self.Family.afa_existing_family('Fam Bruc'), family)
        self.assertFalse(self.Family.afa_existing_family('Fam Inexistent'))

    def test_a_family_needs_a_name(self):
        with self.assertRaisesRegex(UserError, 'A family needs a name'):
            self.Family.afa_provision_family(self._intake(family_name='  '))

    def test_a_payer_needs_a_name(self):
        with self.assertRaisesRegex(UserError, 'billing guardian with a name'):
            self.Family.afa_provision_family(self._intake(payer={'iban': IBAN}, mandate=None))

    def test_a_member_is_guardian_or_student(self):
        with self.assertRaisesRegex(UserError, 'either a guardian or a student'):
            self.Family.afa_provision_family(
                self._intake(members=[{'role': 'grandparent', 'name': 'Àvia Bruc'}])
            )
