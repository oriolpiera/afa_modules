import re

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

_IBAN_COUNTRY_LENGTHS = {'ES': 24}
_IBAN_RE = re.compile(r'^[A-Z0-9]+$')
_GUARDIAN_ID_RE = re.compile(r'^[A-Z0-9]{1,32}$')


def _valid_iban(value):
    iban = ''.join((value or '').split()).upper()
    if not 15 <= len(iban) <= 34 or not _IBAN_RE.fullmatch(iban):
        return False
    expected_length = _IBAN_COUNTRY_LENGTHS.get(iban[:2])
    if expected_length and len(iban) != expected_length:
        return False
    rearranged = iban[4:] + iban[:4]
    digits = ''.join(char if char.isdigit() else str(ord(char) - 55) for char in rearranged)
    return int(digits) % 97 == 1


def _normalize_guardian_id(value):
    return ''.join((value or '').split()).upper()


def _valid_guardian_id(value):
    return bool(_GUARDIAN_ID_RE.fullmatch(_normalize_guardian_id(value)))


class AfaMembershipApplication(models.Model):
    _name = 'afa.membership.application'
    _description = 'AFA Membership Application'
    _order = 'create_date desc, id desc'

    name = fields.Char(required=True, default=lambda self: _('New membership application'))
    family_name = fields.Char(required=True, groups='afa_family.group_family_manager')
    state = fields.Selection(
        [
            ('pending', 'Pending Review'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        default='pending',
        required=True,
        readonly=True,
        index=True,
    )
    company_id = fields.Many2one(
        'res.company', required=True, default=lambda self: self.env.company, readonly=True
    )
    guardian1_name = fields.Char(required=True, groups='afa_family.group_family_manager')
    guardian1_vat = fields.Char(required=True, groups='afa_family.group_family_manager')
    guardian1_email = fields.Char(required=True, groups='afa_family.group_family_manager')
    guardian1_phone = fields.Char(required=True, groups='afa_family.group_family_manager')
    guardian2_name = fields.Char(groups='afa_family.group_family_manager')
    guardian2_vat = fields.Char(groups='afa_family.group_family_manager')
    guardian2_email = fields.Char(groups='afa_family.group_family_manager')
    guardian2_phone = fields.Char(groups='afa_family.group_family_manager')
    address = fields.Text(groups='afa_family.group_family_manager')
    bank_account_holder_name = fields.Char(groups='afa_family.group_family_manager')
    student_ids = fields.One2many(
        'afa.membership.application.student',
        'application_id',
        string='Students',
        groups='afa_family.group_family_manager',
    )
    wants_membership = fields.Boolean(groups='afa_family.group_family_manager')
    iban = fields.Char(groups='afa_family.group_family_manager')
    mandate_accepted = fields.Boolean(groups='afa_family.group_family_manager')
    mandate_accepted_at = fields.Datetime(readonly=True, groups='afa_family.group_family_manager')
    mandate_terms_version = fields.Char(readonly=True, groups='afa_family.group_family_manager')
    rejection_reason = fields.Text(groups='afa_family.group_family_manager')
    family_id = fields.Many2one(
        'afa.family', readonly=True, ondelete='restrict', groups='afa_family.group_family_manager'
    )
    reviewed_by_id = fields.Many2one(
        'res.users', readonly=True, groups='afa_family.group_family_manager'
    )
    reviewed_at = fields.Datetime(readonly=True, groups='afa_family.group_family_manager')

    @api.constrains(
        'guardian1_name',
        'guardian1_vat',
        'guardian1_email',
        'guardian1_phone',
        'guardian2_name',
        'guardian2_vat',
        'guardian2_email',
        'guardian2_phone',
        'address',
        'bank_account_holder_name',
        'wants_membership',
        'iban',
        'mandate_accepted',
        'mandate_accepted_at',
        'student_ids',
    )
    def _check_application(self):
        for application in self:
            if not application.guardian1_name or not application.guardian1_vat:
                raise ValidationError(_('The first guardian name and ID are required.'))
            if not _valid_guardian_id(application.guardian1_vat):
                raise ValidationError(_('Enter a valid first guardian ID.'))
            has_second_guardian_data = any(
                (
                    application.guardian2_name,
                    application.guardian2_vat,
                    application.guardian2_email,
                    application.guardian2_phone,
                )
            )
            if has_second_guardian_data and not (
                application.guardian2_name and application.guardian2_vat
            ):
                raise ValidationError(
                    _('The second guardian name and ID must be provided together.')
                )
            if application.guardian2_vat and not _valid_guardian_id(application.guardian2_vat):
                raise ValidationError(_('Enter a valid second guardian ID.'))
            for email in (application.guardian1_email, application.guardian2_email):
                if email and ('@' not in email or len(email) > 254):
                    raise ValidationError(_('Enter a valid guardian email address.'))
            if (
                not application.guardian1_email
                or not application.guardian1_phone
                or len(application.guardian1_phone) > 200
                or len(application.guardian2_phone or '') > 200
            ):
                raise ValidationError(_('The first guardian email and phone are required.'))
            if not application.student_ids:
                raise ValidationError(_('Add at least one student.'))
            if application.wants_membership and not application.mandate_accepted:
                raise ValidationError(_('Accept the SEPA direct debit authorization.'))
            if application.mandate_accepted:
                if not application.bank_account_holder_name:
                    raise ValidationError(_('Enter the bank account holder name.'))
                if not _valid_iban(application.iban):
                    raise ValidationError(_('Enter a valid IBAN for membership payments.'))
                if not application.mandate_accepted_at:
                    raise ValidationError(_('Accept the SEPA direct debit authorization.'))

    def _check_manager(self):
        if not self.env.su and not self.env.user.has_group('afa_family.group_family_manager'):
            raise AccessError(_('Only family managers can review membership applications.'))

    def action_approve(self):
        self.ensure_one()
        self._check_manager()
        self._lock_for_review()
        if self.state != 'pending':
            raise UserError(_('Only pending applications can be approved.'))

        family = self.env['afa.family'].afa_provision_family(self._intake())
        self.write(
            {
                'state': 'approved',
                'family_id': family.id,
                'reviewed_by_id': self.env.user.id,
                'reviewed_at': fields.Datetime.now(),
            }
        )
        return {
            'type': 'ir.actions.act_window',
            'name': _('Family'),
            'res_model': 'afa.family',
            'res_id': family.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def _intake(self):
        """Turn the application into a provisioning intake spec.

        The name falls back to the first guardian because the public form does not ask for a
        family name; a family created from a load always carries the name of its file rows.
        """
        members = [{'role': 'guardian', **self._guardian(2)}] if self.guardian2_name else []
        members += [
            {
                'role': 'student',
                'name': student.name,
                'afa_birthdate': student.birthday,
                'afa_course_id': student.course_id.id,
            }
            for student in self.student_ids
        ]
        return {
            'family_name': self.family_name or _('Família de %s') % self.guardian1_name,
            'member': self.wants_membership,
            'payer': {
                'iban': self.iban,
                'bank_holder_name': self.bank_account_holder_name,
                **self._guardian(1, street=self.address),
            },
            'members': members,
            'mandate': self._mandate(),
        }

    def _guardian(self, position, **extra):
        """Read one guardian's contact fields out of the flat application columns."""
        values = {
            key: getattr(self, f'guardian{position}_{key}')
            for key in ('name', 'vat', 'email', 'phone')
        }
        values.update(extra)
        return values

    def _mandate(self):
        if not self.mandate_accepted:
            return None
        # The public form records an electronic authorization the bank has not accepted yet, so
        # the mandate is provisioned as a draft for a family manager to validate.
        return {
            'evidence': 'electronic',
            'signature_date': self.mandate_accepted_at.date(),
            'company_id': self.company_id.id,
        }

    def action_reject(self):
        self.ensure_one()
        self._check_manager()
        self._lock_for_review()
        if self.state != 'pending':
            raise UserError(_('Only pending applications can be rejected.'))
        self.write(
            {
                'state': 'rejected',
                'reviewed_by_id': self.env.user.id,
                'reviewed_at': fields.Datetime.now(),
            }
        )
        return True

    def _lock_for_review(self):
        self.env.cr.execute(
            'SELECT id FROM afa_membership_application WHERE id = %s FOR UPDATE',
            [self.id],
        )
        self.invalidate_recordset(['state'])


class AfaMembershipApplicationStudent(models.Model):
    _name = 'afa.membership.application.student'
    _description = 'AFA Membership Application Student'
    _order = 'id'

    application_id = fields.Many2one(
        'afa.membership.application', required=True, ondelete='cascade', index=True
    )
    name = fields.Char(required=True, groups='afa_family.group_family_manager')
    birthday = fields.Date(required=True, groups='afa_family.group_family_manager')
    course_id = fields.Many2one(
        'afa.school.course', required=True, groups='afa_family.group_family_manager'
    )

    @api.constrains('name', 'birthday', 'course_id')
    def _check_student(self):
        for student in self:
            if not student.name or not student.birthday or not student.course_id:
                raise ValidationError(_('Student name, birth date and course are required.'))
            if student.birthday > fields.Date.context_today(student):
                raise ValidationError(_('A student birth date cannot be in the future.'))
