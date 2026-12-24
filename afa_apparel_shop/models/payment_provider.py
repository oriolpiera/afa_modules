from odoo import fields, models


class PaymentProvider(models.Model):
    _inherit = 'payment.provider'

    custom_mode = fields.Selection(
        selection_add=[('sepa_direct_debit', 'AFA SEPA Direct Debit')],
    )

    def _get_default_payment_method_codes(self):
        if self.code == 'custom' and self.custom_mode == 'sepa_direct_debit':
            return {'afa_sepa_direct_debit'}
        return super()._get_default_payment_method_codes()

    def _get_compatible_providers(
        self,
        company_id,
        partner_id,
        amount,
        currency_id=None,
        force_tokenization=False,
        is_express_checkout=False,
        is_validation=False,
        report=None,
        **kwargs,
    ):
        providers = super()._get_compatible_providers(
            company_id,
            partner_id,
            amount,
            currency_id=currency_id,
            force_tokenization=force_tokenization,
            is_express_checkout=is_express_checkout,
            is_validation=is_validation,
            report=report,
            **kwargs,
        )
        sepa_provider = self.env.ref(
            'afa_apparel_shop.payment_provider_afa_sepa', raise_if_not_found=False
        )
        if not sepa_provider or sepa_provider not in providers:
            return providers

        eligible = False
        sale_order_id = kwargs.get('sale_order_id')
        if (
            not is_validation
            and not force_tokenization
            and not is_express_checkout
            and not self.env.user._is_public()
            and sale_order_id
        ):
            order = self.env['sale.order'].sudo().browse(int(sale_order_id)).exists()
            if (
                order
                and order.website_id
                and order.state in ('draft', 'sent')
                and order.partner_invoice_id.id == partner_id
                and order._afa_sepa_shop_resolve_mandate()[0]
            ):
                eligible = True
        if not eligible:
            providers -= sepa_provider
        return providers
