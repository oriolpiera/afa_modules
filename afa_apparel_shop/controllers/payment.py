from odoo.addons.website_sale.controllers.payment import PaymentPortal as WebsiteSalePaymentPortal


class PaymentPortal(WebsiteSalePaymentPortal):
    @staticmethod
    def _validate_transaction_kwargs(kwargs, additional_allowed_keys=()):
        return WebsiteSalePaymentPortal._validate_transaction_kwargs(
            kwargs,
            additional_allowed_keys=(*additional_allowed_keys, 'afa_sepa_shop_consent'),
        )

    def _create_transaction(self, *args, **kwargs):
        sepa_consent = bool(kwargs.pop('afa_sepa_shop_consent', False))
        transaction = super()._create_transaction(*args, **kwargs)
        if (
            transaction.provider_id.code == 'custom'
            and transaction.provider_id.custom_mode == 'sepa_direct_debit'
        ):
            transaction.sudo().write({'afa_sepa_shop_consent': sepa_consent})
        return transaction
