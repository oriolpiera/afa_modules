# AFA Apparel Shop

`afa_apparel_shop` adds a school-pickup checkout to the AFA website: it supports
card payments through Odoo's built-in Stripe provider, bank transfer and AFA's
own SEPA Core direct debit. It reserves stock for seven days on bank-transfer
orders, briefly while Stripe confirms a card payment, and without an expiry while
a SEPA direct debit waits for the next remittance. It uses Odoo product variants,
Inventory, the existing AFA member pricelists, the built-in Wire Transfer
provider, Stripe and `afa_sepa`. Orders are collected at the school using a
zero-cost pickup delivery method.

## Production setup

1. Install `afa_apparel_shop`, configure one warehouse on the website, and enable
   stock tracking for the apparel products. Set **Sell when Out-of-Stock** to
   off so customers cannot order a size that is unavailable. Set the warehouse's
   Delivery Orders reservation method to **At Confirmation**.
2. Create these products as goods with the **Size** attribute. Set the public
   price on the product and add a fixed-price rule for each product to the AFA
   member pricelist:

   - **Jaqueta Xandall NOU MODEL** — sizes 2, 4, 6, 8, 10, 12, S, M, L;
     member €30, non-member €35.
   - **Samarreta màniga curta** — sizes 3-4, 5-6, 7-8, 9-10, 11-12, S, M, L;
     member €12, non-member €15.
   - **Samarreta màniga llarga** — sizes 3-4, 5-6, 7-8, 9-10, 11-12, S, M, L;
     member €15, non-member €18.

   `afa_member_pricing` applies the member price to identified guardians whose
   family membership is active. Other customers see the non-member price. The
   prices and products in addon demo data are test fixtures; create the live
   catalog in the production database.
3. Enter the starting quantity for every size through **Inventory → Operations →
   Physical Inventory**. Future counts and corrections can be applied there as
   well. Inventory is tracked per variant, so each size has its own on-hand count.
4. Configure the Wire Transfer payment provider with the AFA bank details. Set
   its communication to the sales-order reference and tell families to include
   that reference in the transfer subject. Configure a zero-cost **Recollida a
   l'escola** delivery method for the website and tick **School Pickup (No
   Address)** on it, so checkout offers the delivery choice first and never
   asks for a delivery address when families collect at school.
5. Configure the Stripe payment provider for card payments:
   - Open **Website → Configuration → eCommerce → Payment Providers → Stripe**
     (or **Invoicing → Configuration → Online Payments → Payment Providers →
     Stripe**).
   - Paste the Stripe **Publishable Key** and **Secret Key** from the Stripe
     Dashboard. Use test keys (`pk_test_…` / `sk_test_…`) in a staging database
     and live keys in production. In production prefer a restricted API key with
     only the permissions the provider needs. Never commit these keys to this
     repository.
   - Keep **State** at **Test Mode** while using test keys; switch to
     **Enabled** with live keys. Leave **Published** on so the checkout offers
     the provider.
   - Check that the **Card** payment method is active. Enabling the provider
     activates Stripe's default payment methods.
   - With a public HTTPS base URL, click **Create Stripe Webhook** on the
     provider form. Odoo registers `/payment/stripe/webhook` and stores the
     webhook signing secret. On a local database without a public URL, forward
     webhooks with the Stripe CLI and paste the signing secret into **Webhook
     Signing Secret**. The webhook is required for Stripe to report asynchronous
     payment results (3-D Secure, delayed methods) to Odoo.
6. Under **Settings → AFA** (Order Notifications), set **Paid order email** to
   the internal address (or a comma-separated list) that must receive paid
   orders to prepare the delivery. Leave it empty to send nothing.
7. The module installs the **Domiciliació SEPA (AFA)** payment method and
   provider enabled and published. It only appears on the payment page for an
   identified family billing guardian with a usable SEPA Core mandate and an
   EUR order; all other customers keep card and bank transfer. The checkout
   asks the payer to accept the shop direct debit authorization. The provider
   uses the existing `afa_sepa` payment modes and creditor identifier, so no
   extra API credentials are needed. If the provider is disabled later, enable
   and publish it again from **Payment Providers**.

## Order and stock flow

- At checkout families first choose how to receive their order. A delivery
  method marked **School Pickup (No Address)** never asks for a delivery
  address: families see the pickup choice, confirm, and pay without providing
  street, city, or postal code. Orders selected for home delivery keep Odoo's
  normal address requirement. The payment page also hides the "Want an
  invoice?" billing-address prompt for pickup orders that do not need an
  address.

- At Wire Transfer checkout, Odoo places the order in **Quotation Sent**. This
  addon reserves the selected variants for seven days and shows the deadline on
  the sales order.
- At Stripe checkout, Odoo holds the selected variants for 30 minutes while the
  customer completes the card payment (including 3-D Secure). Stripe reports the
  final payment status through the webhook and return page; Odoo then confirms
  the order and reserves stock with its normal confirmation flow. If Stripe
  reports a failure or cancellation, the hold is released immediately so the
  customer can try again. An abandoned payment leaves the order unconfirmed and
  unpaid, and the expired hold is released by the scheduled cleanup.
- If a family switches the same order from Stripe checkout to bank transfer,
  the short card hold becomes the seven-day transfer reservation. Starting
  Stripe again does not shorten an existing transfer hold, and repeating a
  transfer payment does not extend it.
- At **Domiciliació SEPA (AFA)** checkout the payer must be the family's
  billing guardian with a valid SEPA Core mandate. The consent checkbox is sent
  with the transaction and validated on the server before the authorization
  timestamp and invoice are recorded. Odoo keeps the order in
  **Quotation Sent**, reserves its stock without an expiry until the remittance
  is uploaded, and creates and posts the customer invoice immediately with the
  resolved mandate. While that invoice is open, commercial changes to the order
  and its lines are refused so the invoice cannot become stale. The existing
  **Prepare SEPA Collections** wizard can select that invoice for the next
  `pain.008` remittance. A SEPA hold is never shortened by starting another
  payment method, and its reservation is not cancelled by the expired-reservation
  cron.
- When the SEPA debit order is marked **File Successfully Uploaded**, the
  invoice is reconciled and the linked webshop orders are confirmed, so the
  normal stock reservation and pickup flow starts. A returned SEPA debit
  reopens the invoice through `afa_sepa`; the order stays confirmed and the
  association decides how to recover the payment or the garment.
- The website and other sales-order confirmations account for active website
  reservations. This prevents another order from consuming held units while
  preserving Odoo's normal backorder flow when no web reservation conflicts.
  Concurrent checkouts cannot reserve the same remaining unit.
- After matching the bank transfer, staff confirm the sales order. Odoo then
  takes over with its normal stock delivery flow; the family collects the order
  at school.
- Once an order is paid, a scheduled action every 15 minutes emails the
  configured internal address with the order lines and a link to the order, so
  whoever prepares the pickup or the delivery gets the list without opening
  Odoo. Odoo 19 has no payment status on sales orders, so this addon treats an
  order as paid when every posted invoice of the order is settled; an order
  that is not invoiced yet is paid once its online transactions cover the
  total. Each order is notified once, tracked by **Paid Order Email Sent** on
  the order form.
- An hourly scheduled action cancels unpaid orders after their reservation
  deadline and releases their sizes. Expired orders cannot be confirmed.
- The seven-day reservation applies to the built-in Wire Transfer provider.
  Stripe direct card payments use the same reservation mechanism with a
  30-minute hold until the payment outcome is known, then Odoo's normal
  successful-payment and stock confirmation flow. SEPA direct debit uses a
  non-expiring reservation kind until the remittance is uploaded.

## Local tests

Use a new database name and inspect Odoo's test summary, not only the process exit
code:

```sh
docker compose -f compose.test.yaml run --rm -e AFA_EXPECT_DEMO=1 odoo -d afa_apparel_shop_fresh_example -i afa_family,afa_membership,afa_member_pricing,afa_apparel_shop --with-demo --test-enable --test-tags /afa_apparel_shop --stop-after-init --log-level=test --db_host=db --db_user=odoo --db_password=odoo
```
