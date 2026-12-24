/** @odoo-module **/

/**
 * Require the explicit SEPA shop authorization checkbox before submitting the
 * payment form with the AFA direct debit method. The server validates the
 * mandate again and records the acceptance timestamp on the order.
 */
const initializeSepaConsent = () => {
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
};

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeSepaConsent, { once: true });
} else {
    initializeSepaConsent();
}
