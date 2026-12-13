from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ResCompany(models.Model):
    _inherit = 'res.company'

    afa_sepa_return_fee_amount = fields.Monetary(
        string='SEPA Return Fee',
        currency_field='currency_id',
        default=4.0,
        help='Amount to recover for each returned AFA SEPA debit. Set to zero to disable.',
    )
    afa_sepa_return_fee_account_id = fields.Many2one(
        comodel_name='account.account',
        string='SEPA Return Fee Account',
        help=(
            'Income account used for the returned SEPA debit fee line. '
            'When unset, the income account of the SEPA Return Fee product is used.'
        ),
    )

    @api.constrains('afa_sepa_return_fee_account_id')
    def _check_afa_sepa_return_fee_account(self):
        for company in self:
            account = company.afa_sepa_return_fee_account_id
            if account and company not in account.sudo().company_ids:
                raise ValidationError(
                    _('The SEPA return fee account must belong to the company that uses it.')
                )

    @api.constrains('afa_sepa_return_fee_amount')
    def _check_afa_sepa_return_fee_amount(self):
        if any(company.afa_sepa_return_fee_amount < 0 for company in self):
            raise ValidationError(_('The SEPA return fee cannot be negative.'))

    def _afa_sepa_creditor_iban(self):
        """IBAN of the company's primary bank account, or an empty string.

        Mirrors ``_afa_whatsapp_iban``: the first registered account by
        sequence. The return-notification email uses it so each AFA advertises
        its own account for the manual transfer instead of a hard-coded one.
        """
        self.ensure_one()
        bank = self.partner_id.bank_ids.filtered(
            lambda account: account.acc_number and account.active
        )
        return bank.sorted('sequence')[:1].acc_number or ''
