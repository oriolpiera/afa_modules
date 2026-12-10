# AFA Invoice Receipts

Customer invoice PDFs keep Odoo's standard report action and email attachment,
but present posted invoices as receipts. They show one issue date and, if a
payment exists, its date. Other invoice, due, delivery, and tax dates/breakdowns
are omitted. This does not change the invoice's accounting or tax data.

The wording follows the invoice's payment intent. Invoices planned for SEPA
direct debit (a direct-debit payment mode, a mandate on the invoice, or no
payment mode at all) show debit instructions: for a valid SEPA Core mandate,
the PDF and email show the payer bank name (when configured) and a masked IBAN
with only its last four characters; without a usable mandate, they ask the
payer to provide bank details or transfer payment to the company bank account.

Invoices whose payment mode is not a direct debit, such as an incoming manual
transfer, always ask for a transfer with the invoice number as the reference,
even when the payer still has a valid SEPA mandate on file. The transfer IBAN
comes from the invoice when it points to a company bank account, otherwise
from the company's IBAN configured in Odoo.

Install or upgrade this addon together with its `afa_sepa` dependency. The
production company bank account must be configured in Odoo for transfer
instructions to include its IBAN.
