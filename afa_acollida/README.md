# Acollida fixed fees

Import the AFA's existing fixed-fee spreadsheet into Odoo, then review and invoice
the imported amount for each student and month. Odoo keeps the imported amount;
it only adapts rows that clearly apply the wrong member/non-member tariff.

## Quick path

1. Install `afa_acollida` and give operators the **AFA Family Manager** group.
2. Under **AFA → Configuration → Acollida Billing Setup**, create one
   configuration for the school year. Select its school-year period, saleable
   Acollida product, sales journal, inbound payment mode, and company. Set the
   monthly base price per hours tranche for members and non-members (2026-2027
   defaults: up to 5 h €25/€35, 5-10 h €45/€60, 10-15 h €65/€80, more than
   15 h €80/€105); the importer validates workbook amounts against these
   values and the three-week tariff (75% of the base).
3. Open **Import Fixed Fees**, select the configuration, upload the current `.xlsx`
   workbook or a UTF-8 `.csv`, and preview it. Confirm once row errors are resolved.
4. Under **AFA → Billing Runs → Acollida Monthly Billing**, select the
   first day of a month, refresh the preview, and generate draft invoices.

## Workbook fields

The importer expects one row per student with these columns:

| Column | Use |
| --- | --- |
| `Alumne` | Student name, matched with the course below. |
| `PARE` | Displayed for review; Odoo's configured family billing guardian remains the payer. |
| `Curs` | School course used to disambiguate students with the same name. |
| `TRAM`, `HORES/SETMANA` | Imported tariff details. Weekly hours also select the price tranche in the membership check below. |
| `IMPORT/MES` | Base tariff reference the workbook author assumed (see the configured member and non-member prices). |
| `SETEMBRE` through `JUNY` | Final monthly amounts to invoice. A blank cell creates no charge. |

Headers are case- and accent-insensitive. XLSX cells may contain numbers or
currency-formatted values; CSV accepts localized amounts such as `24,00 €` and
common comma, semicolon, or tab separators. Weekly-hour values such as `3.45` and
`5:00` are interpreted as hours and minutes for consistency checks.

The monthly cells are authoritative. Odoo displays a non-blocking warning when
hours, tranche, base amount, or a monthly amount do not agree with the expected
tariff values. The operator may still confirm those rows. Missing or ambiguous
students, invalid amounts, duplicate rows, and conflicts with an amount already
imported for the same student/month must be resolved before confirming.

## Membership check

The workbook is usually priced from a member list kept outside Odoo, so the
preview also checks each family's membership in Odoo for the imported month.
When a row uses the tariff table for the other status — member prices for a
family that is not a member, or the reverse — the wizard adapts the fee to the
correct prices, scaling a three-week fee to 75% of the corrected base, and
records a reviewable warning. Amounts that match no tariff are never
rewritten; they only warn. The **Member in Odoo** column in the preview shows
the membership that was applied.

## Billing and history

- Imported charges are stored by school-year configuration, student, and month.
- Reimporting an unchanged amount skips it; it never creates a duplicate charge.
- Draft invoices are grouped by family, month, journal, and payment mode, matching
  the existing monthly service invoice grouping. Acollida and other monthly-service
  charges can share the same draft family invoice.
- When `afa_sepa_return_fee` is installed, pending AFA direct-debit return fees are
  added as separate untaxed lines to the next eligible family invoice.
- Invoices are generated as drafts for normal accounting review and posting.
- The invoice date is the day the draft is generated; the accounting date is the
  last day of the billed month.
- Canceling an invoice preserves its charge history and deactivates those charges.
  Reimport the workbook to create replacement charges for a canceled month.

This addon covers fixed users only. Sporadic attendance and collection are out of
scope. `.xls` files are not supported; save the workbook as `.xlsx` or export it as
UTF-8 CSV.

Run the Odoo 19 test stack as described in the repository README, including
`afa_acollida` in the installation list and `/afa_acollida` in `--test-tags`.
