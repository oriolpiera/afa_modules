# AFA Family Portal

Adds a **Resum de la família** card to the external Odoo portal home
(`/my/home`). A guardian who signs in can see at a glance:

- whether the family is an AFA member for the current school year and the
  current annual dues tariff (`dues_product_id` plus the additional-child
  product for active students beyond the first);
- the monthly services and extracurricular activities active in the current
  month, per student and group, with the current member or non-member tariff;
- active Acollida charges for the current month, per student, with weekly hours
  and the current tariff for their hours tranche;
- the billing guardian's name, email and phone, and every active valid SEPA
  Core mandate with the purposes it covers (General, Acollida, Extraescolars)
  and a masked IBAN showing only the last four characters.

## Access and privacy

The card is only rendered for active portal users whose own contact is an AFA
guardian linked to an active family. Students, unlinked portal contacts and
other families never see it.

All values are computed server-side from `request.env.user.partner_id`; the
summary helpers are `@api.private` and cannot be called over RPC. The full IBAN
never reaches the QWeb template.

## Dependencies

`afa_family_portal` depends on `portal`, `afa_family`, `afa_membership`,
`afa_service_subscription`, `afa_acollida`, `afa_extracurricular` and
`afa_sepa`. Install those addons with their usual configuration; no extra
settings are required.

## Tests

Use a fresh database with the isolated Odoo 19 test stack from the repository
README:

```sh
docker compose -f compose.test.yaml run --rm odoo \
  -d afa_family_portal_test -i afa_family_portal \
  --test-enable --test-tags /afa_family_portal \
  --stop-after-init --log-level=test \
  --db_host=db --db_user=odoo --db_password=odoo
```

The HTTP tests authenticate as portal guardians, check membership and tariff
rendering, verify multiple masked SEPA accounts and concepts, and confirm that
another family's data and full IBANs are absent from the HTML.
