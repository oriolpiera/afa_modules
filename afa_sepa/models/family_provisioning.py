"""Family provisioning: the single owner of the AFA family intake sequence.

Two intake flows create families in this repository: the initial load assistant in
``afa_family_import`` and the reviewed public form in ``afa_membership_webform``. Both call
:meth:`AfaFamily.afa_provision_family`, so the creation order, the concurrency locking and the
SEPA mandate policy have exactly one implementation.

The sequence is an invariant of the data model rather than a style choice: ``afa.family``
requires a billing guardian that is still unassigned, so the payer has to exist before the
family and every other member has to be linked after it. Creating a member before the payer is
linked, or the family before the payer exists, breaks that invariant.

Policy that belongs to this module:

* the ordering above, and the fact that one call provisions one family atomically;
* the advisory locks that serialise concurrent intake of the same family name or guardian ID;
* the SEPA mandate shape (Core, recurrent) and the state it is created with;
* the fields an intake may put on a contact.

Policy that stays with the caller:

* whether an intake is rejected, skipped, or reported per row (the load assistant skips family
  names that already exist, the web form creates the family even when the name is repeated);
* how the intake data was collected and validated.

The entry points are marked ``@api.private`` on purpose. Odoo serves every *public* model method
over RPC without checking access rights (``odoo.service.model.get_public_method``), and access to
``afa.family`` is limited to family managers by ``ir.model.access`` alone: a public provisioning
method would therefore be callable by any authenticated user, including a portal one, with
arguments of their own choosing. This seam is for addons to call, not for a browser.
"""

import re

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

# State a mandate is created with, by the kind of authorization evidence the intake carries.
# A signature collected on paper is usable immediately, so the mandate is created valid. An
# authorization ticked on the public web form still has to be accepted by the bank before it
# can collect, so it is created as a draft for a family manager to validate.
MANDATE_STATE_BY_EVIDENCE = {
    'wet_signature': 'valid',
    'electronic': 'draft',
}

# Intake keys that are not res.partner field values.
_INTAKE_KEYS = frozenset({'name', 'role', 'iban', 'bank_holder_name'})

# An identity searched with ``=ilike`` must not carry SQL LIKE wildcards.
_LIKE_WILDCARDS = re.compile(r'[%_\\]')


def normalize_guardian_id(value):
    """Return a guardian ID the way it is stored and matched: no spaces, uppercase."""
    return ''.join((value or '').split()).upper()


def normalize_iban(value):
    """Return an IBAN the way it is stored and matched: no spaces, uppercase."""
    return ''.join((value or '').split()).upper()


class AfaFamily(models.Model):
    _inherit = 'afa.family'

    @api.private
    @api.model
    def afa_lock_family_name(self, name):
        """Hold one family name until the transaction ends, so concurrent intake queues.

        Callers that have to inspect the name before provisioning (the load assistant checks
        whether the family already exists) take this lock first; :meth:`afa_existing_family`
        and :meth:`afa_provision_family` take it themselves, and the lock is re-entrant within
        a transaction.
        """
        self.env.cr.execute(
            'SELECT pg_advisory_xact_lock(hashtext(%s))', ['afa.family|' + (name or '')]
        )

    @api.private
    @api.model
    def afa_existing_family(self, name):
        """Return the family already provisioned under ``name``, archived included.

        The name is locked first, so the answer cannot go stale before the caller acts on it.
        """
        self.afa_lock_family_name(name)
        return self.with_context(active_test=False).search([('name', '=', name)], limit=1)

    @api.private
    @api.model
    def afa_provision_family(self, intake):
        """Provision one family from an intake spec and return it.

        ``intake`` is a dict::

            {
                'family_name': str,          # required
                'member': bool,              # membership intention
                'payer': person,             # required, see below
                'members': [person, ...],    # further guardians and students
                'mandate': {                 # optional, only for the payer
                    'evidence': 'wet_signature' | 'electronic',
                    'signature_date': date,
                    'company_id': int,       # defaults to the current company
                },
            }

        A *person* is a dict with ``name``, optional ``role`` (``guardian`` or ``student``; the
        payer is always a guardian), optional ``iban`` and ``bank_holder_name``, plus any plain
        ``res.partner`` column such as ``email``, ``phone``, ``street``, ``vat``,
        ``afa_course_id`` or a birthdate field added by another addon. Falsy values are dropped,
        so a caller does not have to clean its own rows; relational values are rejected.

        A guardian that carries a ``vat`` reuses the unassigned contact holding that ID instead
        of creating a duplicate. Anyone with an ``iban`` gets a bank account, reusing the one
        already on their contact. The mandate is created for the payer only, with the state
        ``MANDATE_STATE_BY_EVIDENCE`` maps its evidence to.

        Provisioning only guarantees that a guardian ID is safe to match on. Whether the ID has
        the shape the school expects (a DNI, say) is input validation and stays with the form.
        """
        family_name = (intake.get('family_name') or '').strip()
        if not family_name:
            raise UserError(_('A family needs a name.'))
        payer_spec = intake.get('payer') or {}

        self.afa_lock_family_name(family_name)
        payer = self._provision_guardian(payer_spec)
        family = self.create(
            {
                'name': family_name,
                'billing_partner_id': payer.id,
                'manual_member': bool(intake.get('member')),
            }
        )
        people = [(payer, payer_spec)]
        for member_spec in intake.get('members') or []:
            people.append((self._provision_member(family, member_spec), member_spec))

        payer_bank = self.env['res.partner.bank']
        for partner, spec in people:
            bank = self._provision_bank(partner, spec.get('iban'), spec.get('bank_holder_name'))
            if partner == payer:
                payer_bank = bank

        mandate_spec = intake.get('mandate')
        if mandate_spec:
            if not payer_bank:
                raise UserError(_('A SEPA mandate needs the billing guardian IBAN.'))
            self._provision_mandate(payer_bank, mandate_spec)
        return family

    # -- Steps of the sequence -------------------------------------------------

    @api.model
    def _provision_guardian(self, spec, family=None):
        """Return the guardian contact an intake asks for.

        A guardian with an ID reuses the contact carrying it, provided that contact is still
        unassigned; the payer is left unassigned on purpose, because ``afa.family`` only links
        its billing guardian once the family exists.
        """
        name = (spec.get('name') or '').strip()
        if not name:
            raise UserError(_('A family needs a billing guardian with a name.'))
        values = {'name': name, 'afa_family_role': 'guardian'}
        values.update(self._partner_values(spec))
        if family:
            values['afa_family_id'] = family.id
        Partner = self.env['res.partner']

        guardian_id = normalize_guardian_id(spec.get('vat'))
        if not guardian_id:
            return Partner.create(values)
        if _LIKE_WILDCARDS.search(guardian_id):
            raise ValidationError(_('Guardian IDs may contain only letters and numbers.'))
        # The ID is the identity intake matches contacts on; lock it so two applications for
        # the same ID cannot both claim the same free contact.
        self.env.cr.execute(
            'SELECT pg_advisory_xact_lock(hashtext(%s))', ['afa.guardian|' + guardian_id]
        )
        # The wildcard check above makes this a literal match.
        partner = Partner.sudo().search([('vat', '=ilike', guardian_id)], limit=2)
        if len(partner) > 1:
            raise UserError(_('More than one contact uses guardian ID %s.') % guardian_id)
        values['vat'] = guardian_id
        if not partner:
            return Partner.create(values)
        if partner.afa_family_id or partner.afa_family_role == 'student':
            raise UserError(
                _('Guardian ID %s already belongs to an assigned family contact.') % guardian_id
            )
        partner.write(values)
        return partner

    def _provision_member(self, family, spec):
        """Link one further guardian or student to an existing family."""
        role = spec.get('role') or 'guardian'
        if role not in ('guardian', 'student'):
            raise UserError(_('A family member is either a guardian or a student.'))
        if role == 'guardian':
            return self._provision_guardian(spec, family=family)
        name = (spec.get('name') or '').strip()
        if not name:
            raise UserError(_('A family member needs a name.'))
        values = self._partner_values(spec)
        values.update({'name': name, 'afa_family_role': 'student', 'afa_family_id': family.id})
        return self.env['res.partner'].create(values)

    @api.model
    def _provision_bank(self, partner, iban, holder_name=False):
        """Return the IBAN account of a member, creating it when the member has none yet."""
        account_number = normalize_iban(iban)
        if not account_number:
            return self.env['res.partner.bank']
        Bank = self.env['res.partner.bank']
        existing = partner.sudo().bank_ids.filtered(
            lambda account: normalize_iban(account.acc_number) == account_number
        )[:1]
        if existing:
            if holder_name:
                existing.write({'acc_holder_name': holder_name})
            return existing
        return Bank.sudo().create(
            {
                'acc_number': account_number,
                'partner_id': partner.id,
                'acc_holder_name': holder_name or False,
            }
        )

    @api.model
    def _provision_mandate(self, bank, spec):
        """Create the SEPA Core recurrent mandate the intake authorizes."""
        evidence = spec.get('evidence')
        state = MANDATE_STATE_BY_EVIDENCE.get(evidence)
        if not state:
            raise UserError(
                _('Unknown mandate evidence "%s". Use %s.')
                % (evidence, ' or '.join(sorted(MANDATE_STATE_BY_EVIDENCE)))
            )
        signature_date = spec.get('signature_date')
        if not signature_date:
            raise UserError(_('A SEPA mandate needs the date the authorization was signed.'))
        return (
            self.env['account.banking.mandate']
            .sudo()
            .create(
                {
                    'partner_bank_id': bank.id,
                    'company_id': spec.get('company_id') or self.env.company.id,
                    'format': 'sepa',
                    'type': 'recurrent',
                    'scheme': 'CORE',
                    'signature_date': fields.Date.to_date(signature_date),
                    'state': state,
                }
            )
        )

    def _partner_values(self, spec):
        """Keep the intake entries that are plain contact fields, and drop the empty ones.

        Unknown names and relational collections are refused rather than ignored: an intake
        describes the person standing in front of it, and a one2many or many2many value would be
        a command rewriting records the contact merely points at, under the elevated rights the
        guardian lookup needs.
        """
        columns = self.env['res.partner']._fields
        values = {}
        for key, value in spec.items():
            if key in _INTAKE_KEYS or not value:
                continue
            field = columns.get(key)
            if field is None or field.type in ('one2many', 'many2many', 'reference'):
                raise UserError(_('Family intake cannot set the contact field "%s".') % key)
            values[key] = value
        return values
