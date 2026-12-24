/** @odoo-module **/

import { patch } from '@web/core/utils/patch';
import { PaymentForm } from '@payment/interactions/payment_form';

patch(PaymentForm.prototype, {
    /**
     * Send the AFA SEPA shop authorization checkbox value with the payment
     * transaction request. The server checks it before storing consent or
     * preparing the invoice.
     *
     * @override method from @payment/interactions/payment_form
     * @return {object}
     */
    _prepareTransactionRouteParams() {
        const transactionRouteParams = super._prepareTransactionRouteParams(...arguments);
        const checkedRadio = document.querySelector('input[name="o_payment_radio"]:checked');
        if (checkedRadio?.dataset.paymentMethodCode === 'afa_sepa_direct_debit') {
            const checkbox = document.getElementById('afa_sepa_shop_consent');
            transactionRouteParams.afa_sepa_shop_consent = Boolean(checkbox?.checked);
        }
        return transactionRouteParams;
    },
});

/**
 * Require the explicit authorization checkbox before the payment form submits
 * the AFA direct debit method. The server still validates the submitted value.
 */
document.addEventListener(
    'click',
    (event) => {
        const submitButton = event.target.closest('[name="o_payment_submit_button"]');
        if (!submitButton) {
            return;
        }
        const checkedRadio = document.querySelector('input[name="o_payment_radio"]:checked');
        if (
            !checkedRadio ||
            checkedRadio.dataset.paymentMethodCode !== 'afa_sepa_direct_debit'
        ) {
            return;
        }
        const checkbox = document.getElementById('afa_sepa_shop_consent');
        if (checkbox && !checkbox.checked) {
            event.preventDefault();
            event.stopImmediatePropagation();
            checkbox.reportValidity();
            checkbox.focus();
        }
    },
    true
);
