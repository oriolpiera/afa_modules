# Account Reconcile Payment Order

Bridge between [OCA `account_payment_order`](https://github.com/OCA/bank-payment)
and the [OCA bank reconciliation widget
`account_reconcile_oca`](https://github.com/OCA/account-reconcile).

The reconciliation form of a bank statement line proposes open journal items
one by one, which is tedious when the bank settles an entire payment order
(remesa) in one line. This addon adds a **Payment Orders** tab with one badge
per pending order whose unreconciled total matches the statement line amount.
Selecting a badge injects all payment lines of that order as counterparts at
once; the accountant then validates the whole batch with the widget's normal
*Validate* button. Clicking the selected badge again removes the injected rows.

## Usage

1. Reconcile a bank statement line as usual (journal dashboard → reconcile).
2. Open the **Payment Orders** tab.
3. Click the badge of the matching order: its payment lines appear as
   counterparts and the difference (statement line minus order, negative when
   the bank settled less) is displayed.
4. Validate.

## Configuration

None. Orders are offered when they are in state *File Uploaded*, belong to the
statement line's company, run in the same direction (collections for deposits,
payments for withdrawals) and their total is within 0.01 of the statement line
amount.

## Known issues / Roadmap

- Matching is done against the order's generated total. If the bank settled
  a partial amount (fees, split settlement), the order badge does not appear
  and counterparts must be added through the Reconcile tab.
- Clearing a badge removes every row tagged as injected by an order, including
  counterparts matching the same payment lines that were added manually.
- Upstream target: `OCA/account-reconcile`. This repository keeps the module
  under its production naming; translations flow through the client's
  repository until the module is merged upstream.
