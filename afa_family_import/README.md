# Initial family load

Install `afa_family_import` after the family, school course and SEPA addons. It
adds **AFA → Data Import → Load Families**, a family-manager-only
assistant that creates complete families from a CSV or Excel file for the AFA's
initial school-year load.

Download the CSV template from the assistant and fill one **row per person**, keeping the
rows of a family together under the same `family_name`:

| Column | Meaning |
| --- | --- |
| `family_name` | Family name; rows sharing it become one family. |
| `role` | `guardian` or `student`. |
| `is_billing` | `true` on the guardian who pays the dues. |
| `membership_intent` | Optional `true` or `false` on the billing guardian's row; blank means `false`. |
| `name` | Person name. |
| `email`, `phone` | Contact data, optional. |
| `course` | Course name for students; the course must already exist. |
| `iban` | IBAN of that person, optional. |
| `mandate_date` | SEPA signature date, `YYYY-MM-DD`, for the billing guardian. |

Headers are matched ignoring case and spaces, and a column that appears twice is refused
rather than silently overwritten. The `membership_intent` column is optional, so older files
remain valid. Enter it only on the billing guardian row; other rows must leave it blank. Each
new family is provisioned through the shared intake sequence in
[`afa_sepa`](../afa_sepa/README.md#family-provisioning): billing guardian first, then the
family linked to it with the selected membership intention, then the remaining guardians and
students with their course, then a bank account for every row carrying an IBAN and, for the
billing guardian, a SEPA Core recurrent mandate. The mandate is created **valid**, because the
`mandate_date` column carries the date the paper authorization was signed — unlike the public
form, whose mandate starts as a draft.

The **Load File** button only validates and previews: every rejected row shows the reason
and nothing is written yet. A family needs at least one guardian and at most one billing
guardian; a family with a single guardian and no marker automatically designates it. A
student must carry a course and only students may carry one, IBANs are checked with the
ISO 13616 mod-97 checksum and a mandate date cannot be in the future. Uncheck **Create SEPA
Mandates** to store IBANs without generating mandates.

**Confirm Import** creates each family in its own savepoint: a family that fails is rolled
back and reported while the rest still imports. The assistant stays open whenever at least
one family failed, so the reasons stay on screen; it only closes once every family is in.
A family whose name already exists, including archived families, is skipped, so re-running
the same file never duplicates families, people, bank accounts or mandates. Two assistants
confirming the same family name at the same time are serialised, so neither can create it
twice.
