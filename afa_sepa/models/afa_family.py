from odoo import _, fields, models
from odoo.exceptions import AccessError


class AfaFamily(models.Model):
    _inherit = 'afa.family'

    sepa_mandate_rule_ids = fields.One2many(
        'afa.sepa.mandate.rule', 'family_id', string='SEPA Mandate Assignments'
    )

    def _afa_sepa_resolve_mandate(self, partner, company, purposes, linked_mandate=None):
        """Return the usable SEPA Core mandate for a payer and billing purposes.

        Shared by invoice collection and webshop checkouts so both resolve the
        family's mandate assignments the same way. Returns ``(mandate, error)``.
        """
        self.ensure_one()

        def usable(mandate):
            return (
                mandate.partner_id == partner
                and mandate.company_id == company
                and mandate.state == 'valid'
                and mandate.format == 'sepa'
                and mandate.scheme == 'CORE'
                and mandate.signature_date
                and mandate.signature_date <= fields.Date.context_today(self)
                and mandate.partner_bank_id.partner_id == partner
                and mandate.partner_bank_id.acc_type == 'iban'
                and not (mandate.type == 'oneoff' and mandate.last_debit_date)
            )

        mandates = self.env['account.banking.mandate'].search(
            [
                ('partner_id', '=', partner.id),
                ('company_id', '=', company.id),
                ('state', '=', 'valid'),
            ]
        )
        usable_mandates = mandates.filtered(usable)
        family_rules = self.sepa_mandate_rule_ids.filtered(lambda rule: rule.company_id == company)
        selected = self.env['account.banking.mandate']
        linked = linked_mandate or self.env['account.banking.mandate']

        for purpose in purposes:
            rules = family_rules.filtered(
                lambda rule, current_purpose=purpose: rule.purpose == current_purpose
            )
            if not rules and purpose != 'default':
                rules = family_rules.filtered(lambda rule: rule.purpose == 'default')
            if rules:
                mandate = rules.mandate_id
                if mandate not in usable_mandates:
                    return self.env['account.banking.mandate'], _(
                        'The assigned SEPA mandate for this billing type is no longer valid.'
                    )
            elif len(usable_mandates) == 1 and not family_rules:
                mandate = usable_mandates
            elif usable_mandates:
                linked_mandates = linked.filtered(usable)
                if linked_mandates and not family_rules:
                    mandate = linked_mandates[:1]
                    selected |= mandate
                    continue
                if len(usable_mandates) == 1:
                    return self.env['account.banking.mandate'], _(
                        'No default SEPA mandate is assigned for this billing type.'
                    )
                return self.env['account.banking.mandate'], _(
                    'Multiple valid SEPA mandates exist; configure a default and any '
                    'service-specific assignments.'
                )
            else:
                return self.env['account.banking.mandate'], _(
                    'No valid SEPA Core mandate with an IBAN owned by the invoice payer.'
                )
            selected |= mandate

        if len(selected) != 1:
            return self.env['account.banking.mandate'], _(
                'This invoice includes billing types assigned to different SEPA mandates; '
                'split the invoice before collection.'
            )
        return selected, False

    def action_open_afa_sepa_lines(self):
        self.ensure_one()
        if not self.env.user.has_group('afa_family.group_family_manager') or not (
            self.env.user.has_group('account_payment_order.group_account_payment')
        ):
            raise AccessError(_('AFA collections require family and payment-order access.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('AFA Debit Lines'),
            'res_model': 'account.payment.line',
            'view_mode': 'list,form',
            'domain': [('afa_family_id', '=', self.id)],
            'context': {'list_view_ref': 'afa_sepa.view_afa_sepa_line_list'},
        }
