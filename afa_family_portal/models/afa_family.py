import re

from odoo import api, fields, models
from odoo.tools.misc import format_amount

from odoo.addons.afa_acollida.wizard.file_format import parse_hours

_PORTAL_PURPOSES = ('default', 'acollida', 'extracurricular')


class AfaFamily(models.Model):
    _inherit = 'afa.family'

    @api.private
    def _afa_portal_summary(self):
        """Build the family summary shown to guardians on /my/home.

        Everything is resolved server-side from the authenticated guardian's
        own family. The returned dictionary only carries masked bank data.
        """
        self.ensure_one()
        family = self.sudo()
        env = family.env
        today = fields.Date.context_today(family)
        month = today.replace(day=1)
        period = (
            env['afa.membership.period']
            .sudo()
            .search([('date_start', '<=', today), ('date_end', '>=', today)], limit=1)
        )
        dues_price, dues_display = family._afa_portal_dues_tariff(period)
        billing_partner = family.billing_partner_id.sudo()
        return {
            'family_name': family.name or '',
            'is_member': bool(family.is_member_on(today)),
            'period_name': period.name or '',
            'dues_price': dues_price,
            'dues_display': dues_display,
            'services': family._afa_portal_monthly_services(month),
            'acollida': family._afa_portal_acollida_charges(month),
            'billing': {
                'name': billing_partner.name or '',
                'email': billing_partner.email or '',
                'phone': billing_partner.phone or billing_partner.mobile or '',
                'accounts': family._afa_portal_debit_accounts(billing_partner, today),
            },
        }

    @api.private
    def _afa_portal_dues_tariff(self, period):
        """Current annual dues tariff for the family, or (False, False)."""
        if not period:
            return False, False
        link = (
            self.env['afa.membership']
            .sudo()
            .search(
                [
                    ('family_id', '=', self.id),
                    ('period_id', '=', period.id),
                    ('active', '=', True),
                ],
                limit=1,
            )
        )
        if not link:
            return False, False
        if link.dues_product_id:
            product = link.dues_product_id.sudo()
            total = product.lst_price
            extra_children = max(len(self.student_ids.filtered('active')) - 1, 0)
            if extra_children:
                extra_product = link.extra_child_product_id.sudo()
                if not extra_product:
                    return False, False
                total += extra_children * extra_product.lst_price
            currency = product.currency_id or self.env.company.currency_id
            return total, format_amount(self.env, total, currency)
        invoice = link.invoice_id
        if invoice and invoice.state != 'cancel' and invoice.amount_total > 0:
            return invoice.amount_total, format_amount(
                self.env, invoice.amount_total, invoice.currency_id
            )
        return False, False

    @api.private
    def _afa_portal_monthly_services(self, month):
        """Active monthly services and extracurriculars for the given month."""

        member = bool(self.is_member_on(month))
        subscriptions = (
            self.env['afa.service.subscription']
            .sudo()
            .search(
                [
                    ('family_id', '=', self.id),
                    ('start_month', '<=', month),
                    '|',
                    ('end_month', '=', False),
                    ('end_month', '>', month),
                    ('service_id.date_start', '<=', month),
                    ('service_id.date_end', '>=', month),
                ]
            )
        )
        aid_by_period = {
            aid.period_id.id: aid
            for aid in self.env['afa.extracurricular.aid']
            .sudo()
            .search([('family_id', '=', self.id)])
        }
        rows = []
        for subscription in subscriptions.sorted(
            key=lambda sub: (
                (sub.student_id.name or '').lower(),
                (sub.service_id.name or '').lower(),
                sub.id,
            )
        ):
            service = subscription.service_id
            tariff_key = 'member' if member else 'nonmember'
            price = service.member_price if member else service.nonmember_price
            aid = aid_by_period.get(service.period_id.id) if service.is_extracurricular else None
            if aid and aid.tariff_basis == 'member':
                price = service.member_price
                tariff_key = 'member'
            currency = service.currency_id or self.env.company.currency_id
            rows.append(
                {
                    'student_name': subscription.student_id.name or '',
                    'service_name': service.name or '',
                    'group_name': subscription.group_id.name or '',
                    'tariff_key': tariff_key,
                    'price': price,
                    'price_display': format_amount(self.env, price, currency),
                }
            )
        return rows

    @api.private
    def _afa_portal_acollida_charges(self, month):
        """Active Acollida charges for the given month with their tranche tariff."""

        member = bool(self.is_member_on(month))
        charges = (
            self.env['afa.acollida.charge']
            .sudo()
            .search(
                [
                    ('family_id', '=', self.id),
                    ('month', '=', month),
                    ('active', '=', True),
                ]
            )
        )
        rows = []
        for charge in charges.sorted(
            key=lambda charge: (
                (charge.student_id.name or '').lower(),
                charge.id,
            )
        ):
            hours_text = (charge.weekly_hours or '').strip()
            tariff = False
            if hours_text:
                try:
                    hours = parse_hours(hours_text)
                except (TypeError, ValueError):
                    hours = None
                if hours is not None:
                    if hours <= 5:
                        tranche = 1
                    elif hours <= 10:
                        tranche = 2
                    elif hours <= 15:
                        tranche = 3
                    else:
                        tranche = 4
                    tariff = charge.config_id.tariff_price(tranche, member)
            if tariff is False:
                tariff = charge.base_amount or charge.amount
            currency = charge.currency_id or self.env.company.currency_id
            rows.append(
                {
                    'student_name': charge.student_id.name or '',
                    'weekly_hours': hours_text or charge.tranche or '',
                    'tariff_key': 'member' if member else 'nonmember',
                    'price': tariff,
                    'price_display': format_amount(self.env, tariff, currency),
                }
            )
        return rows

    @api.private
    def _afa_portal_debit_accounts(self, billing_partner, today):
        """Usable SEPA mandates with the purposes they cover and a masked IBAN."""

        if not billing_partner:
            return []
        mandates = (
            self.env['account.banking.mandate']
            .sudo()
            .search(
                [
                    ('partner_id', '=', billing_partner.id),
                    ('state', '=', 'valid'),
                ]
            )
        )

        def usable(mandate):
            return bool(
                mandate.partner_id == billing_partner
                and mandate.format == 'sepa'
                and mandate.scheme == 'CORE'
                and mandate.signature_date
                and mandate.signature_date <= today
                and mandate.partner_bank_id.partner_id == billing_partner
                and mandate.partner_bank_id.acc_type == 'iban'
                and not (mandate.type == 'oneoff' and mandate.last_debit_date)
            )

        usable_mandates = mandates.filtered(usable)
        rules = self.env['afa.sepa.mandate.rule'].sudo().search([('family_id', '=', self.id)])
        concepts_by_mandate = {}
        companies = usable_mandates.mapped('company_id') | rules.mapped('company_id')
        for company in companies:
            company_usable = usable_mandates.filtered(
                lambda mandate, company=company: mandate.company_id == company
            )
            company_rules = rules.filtered(lambda rule, company=company: rule.company_id == company)
            for purpose in _PORTAL_PURPOSES:
                purpose_rules = company_rules.filtered(
                    lambda rule, purpose=purpose: rule.purpose == purpose
                )
                if not purpose_rules and purpose != 'default':
                    purpose_rules = company_rules.filtered(lambda rule: rule.purpose == 'default')
                if purpose_rules:
                    mandate = purpose_rules[:1].mandate_id
                    if mandate not in company_usable:
                        mandate = None
                elif len(company_usable) == 1 and not company_rules:
                    mandate = company_usable
                else:
                    mandate = None
                if mandate:
                    entry = concepts_by_mandate.setdefault(
                        mandate.id, {'mandate': mandate, 'concepts': []}
                    )
                    if purpose not in entry['concepts']:
                        entry['concepts'].append(purpose)
        # Active mandates that no purpose rule resolves stay visible without
        # a concept instead of disappearing from the family's summary.
        for mandate in usable_mandates:
            concepts_by_mandate.setdefault(mandate.id, {'mandate': mandate, 'concepts': []})
        accounts = []
        for entry in concepts_by_mandate.values():
            account = entry['mandate'].partner_bank_id
            iban = re.sub(r'\s+', '', account.acc_number or '')
            accounts.append(
                {
                    'bank_name': account.bank_id.name or '',
                    'iban_mask': ('****' + iban[-4:]) if iban else '****',
                    'concepts': entry['concepts'],
                }
            )
        accounts.sort(key=lambda row: (row['bank_name'].lower(), row['iban_mask']))
        return accounts
