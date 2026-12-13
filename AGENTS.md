# Repository instructions for agents

## Odoo model methods are a security boundary

Odoo exposes **every public model method over RPC without checking access rights**.
`odoo/service/model.py` is unambiguous about this:

```python
def get_public_method(model, name):
    # "Accessible methods are public (in the sense that python defined it:
    # not prefixed with '_') and are not decorated with @api.private."
    if name.startswith('_') or name in _UNSAFE_ATTRIBUTES:
        raise AccessError(...)


def call_kw(model, name, args, kwargs):
    ids, args = args[0], args[1:]
    recs = model.browse(ids)  # no check_access_rights, no record rules
```

So `ir.model.access` protects `read`, `write`, `create` and `unlink` — and nothing else. Any other
public method on any model is callable by any authenticated user, including a portal parent, with
record ids of their choosing.

Rules for new or changed model methods:

1. **A method no client calls is `@api.private`.** Being an addon-to-addon interface is not a reason
   to leave it public: Python callers, including QWeb templates rendered on the server, are
   unaffected by the decorator.
2. **A method a client does call stays public and checks permissions itself** — `has_group(...)`,
   `check_access_rights(...)`, `check_access_rule(...)`, or a company match. View buttons and OWL
   components reach methods through the same unguarded path. Use the shared guard rather than a new
   inline check: `self.env.user._afa_require_family_manager(message)` from `afa_family`, or
   `_afa_require_accounting_manager(message)` from `afa_sepa`. The message is part of the API because
   users see it. Both let through the instance administrator and the system account — the identities
   that run cron and migrations — and deliberately **not** anything carrying `env.su`: a `sudo()`
   chain keeps the original caller's uid, so an unprivileged caller stays refused however the code is
   wrapped. Do not write a new check against `env.su` for this reason.

   A method that only returns an `act_window` or a URL, or whose whole effect is `super()` over
   ACL-checked CRUD, does not need a guard: the caller still cannot read or write anything the ACL
   refuses. Guard the ones that reach `sudo()` or `cr.execute()`.
3. **Never put `@api.private` on an override** of a core, OCA or vendor method. `get_public_method`
   walks the whole MRO, so marking the override hides the name for the parent as well and can break
   views owned by other modules. Add a guard instead.
4. **`sudo()` inside a public method is the dangerous combination**: the method acts with elevated
   rights on ids the caller picks. If both are present, one of them has to go.
5. Record-returning methods are not exempt, but read the mechanism precisely: in Odoo 19 a plain field
   read by a caller who lacks access raises (`fetch → check_access('read')`), so an unprivileged caller
   of `afa.family.is_member_on()` gets `AccessError`, not an answer. The exposure is a method that
   reads or writes through `sudo()` or `cr.execute()` — there the wall is gone, and the caller's ids
   drive it. That is what makes `sudo()` inside a public method the combination to eliminate (rule 4),
   and why `@api.private` still matters for methods that should never be reachable at all: it does not
   depend on a field happening to be restricted today.

## Verify

```sh
python3 tools/check_rpc_surface.py          # exit 1 when a leak is found
python3 tools/check_rpc_surface.py --self-test  # the classifier itself
python3 tools/check_rpc_surface.py --json   # machine-readable
```

The scanner cannot see permission checks that live in a helper the method calls, so its output is a
review list, not a verdict. For anything that touches another family's data, add a test that calls
the method through `odoo.service.model.get_public_method` as a portal user: `@api.private` makes it
raise `AccessError`, which is the regression guard against a decorator being dropped later.

Addon tests run in Docker (see `CONTRIBUTING.md`); `ruff check` and `ruff format --check` must be
clean.

## Renaming tests breaks CI

`.github/workflows/odoo-tests.yml` asserts literal log markers such as
`Starting TestFamilyImport.test_import_creates_family_guardians_students_bank_and_mandate`. Renaming
a test class or method in `afa_family_import`, `afa_membership_webform`, `afa_sepa`, `afa_membership`
or `afa_voting` fails the pipeline even when the suite is green. Update the workflow in the same
commit.

## This repository is often edited by more than one agent at a time

Stage explicit paths, never `git add -A`: another session's work may be sitting in the same working
tree. Verify a claim about the tree with `git status` and `git ls-remote` before acting on it or
repeating it.
