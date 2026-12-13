# Production deployment

This stack runs Odoo 19 Community, PostgreSQL 18, Caddy-managed HTTPS, and daily
local backups, and reports server-side errors to Sentry. It is separate from
`compose.test.yaml` and must not use its development credentials.

## Server layout

The Compose file is installed as `/opt/afa/compose.yaml`; paths in it expect:

- `/opt/afa/afa_modules`: a clean checkout of the intended `afa_modules` branch.
- OCA 19.0 checkouts, each at the pinned revision recorded in
  [`deps.lock`](../../deps.lock) — the single source of truth for every external
  dependency (shared with `tools/fetch-oca-deps.sh` and the CI workflows). Fetch
  the `--all` tier from a dev checkout and copy the directories, or clone each
  repo at the `commit` listed in `deps.lock`:
  - `/opt/afa/.oca-bank-payment`: OCA/bank-payment (SEPA payment order/mandate).
  - `/opt/afa/.oca-account-payment`: OCA/account-payment (payment returns).
  - `/opt/afa/.oca-account-reconcile`: OCA/account-reconcile (`account_reconcile_oca`,
    `account_statement_base`).
  - `/opt/afa/.oca-bank-statement-import`: OCA/bank-statement-import (extract imports).
  - `/opt/afa/.oca-l10n-spain`: OCA/l10n-spain (`l10n_es_account_statement_import_n43`).
  - `/opt/afa/.oca-web`: OCA/web.
  - `/opt/afa/.oca-mis-builder`: OCA/mis-builder (`mis_builder`).
  - `/opt/afa/.oca-server-tools`: OCA/server-tools (provides the `sentry` module).
- `/opt/afa/.cybro-whatsapp`: vendorized checkout of the proprietary Cybrosys
  `whatsapp_mail_messaging`, patched locally and therefore intentionally not
  in Git (see `.gitignore`). `afa_whatsapp` depends on it, so the mount must
  stay in sync with production; refresh the copy manually when the vendor
  ships updates. The integration is **optional**: without it, leave the mount
  empty and do not install `afa_whatsapp`.
- `/opt/afa/Caddyfile`, `/opt/afa/odoo.conf`, and `/opt/afa/.env`.
- `/opt/afa/backups`: private local backup directory.
- `/opt/afa/python-libs`: pip target directory holding the `sentry-sdk`
  package. It is mounted read-only at `/mnt/python-libs` and added to
  `PYTHONPATH` by the Compose file.

The `.env` file contains `DOMAIN` and random `POSTGRES_PASSWORD`,
`ODOO_MASTER_PASSWORD`, and `ODOO_LOGIN_PASSWORD` values and must be mode
`0600`. Set `DOMAIN` to the hostname pointed at this server. The Odoo config
holds the database and master passwords; keep it root-owned and readable only
by the Odoo container's group. Its `addons_path` must include
`/mnt/oca-payment`, `/mnt/oca-account-payment`, `/mnt/oca-reconcile`,
`/mnt/oca-import`, `/mnt/oca-spain`, `/mnt/oca-mis-builder`, `/mnt/oca-web`,
`/mnt/cybro-whatsapp`, and `/mnt/oca-server-tools`, matching the Compose
mounts. Neither file belongs in Git or a backup shared publicly.

## Initial startup

1. Install Docker Engine and Compose, then allow inbound SSH, HTTP, and HTTPS in
   the host/provider firewalls. Do not publish PostgreSQL or Odoo's ports.
2. Ensure the Caddy hostname resolves to this server and place the Compose file,
   Caddyfile, repository checkout, and pinned OCA checkout in the paths above.
3. Set the production hostname in `DOMAIN`, generate the three secrets, write
   the protected `.env` and `odoo.conf`, and validate the configuration:

   ```sh
   cd /opt/afa
   docker compose config -q
   docker compose pull
   docker compose up -d db
   docker compose --profile initialize run --rm initialize
   ```

   The initializer installs all fifteen AFA addons and the `mis_builder` and
   `l10n_es_mis_report` reporting modules without demo data into the new
   `afa_prod` database. Set the initial Odoo `admin` password from the protected
   `.env` before making the web service public:

   ```sh
   set -a && . ./.env && set +a
   docker compose run --rm --no-deps -e ODOO_LOGIN_PASSWORD odoo \
     odoo shell --config=/etc/odoo/odoo.conf \
     </opt/afa/set_admin_password.py
   ```
4. Start the application and reverse proxy:

   ```sh
   docker compose up -d
   ```

   Caddy obtains and renews the TLS certificate automatically. Verify
   `https://<hostname>/web/login` and the certificate from outside the server.

## Sentry error monitoring

Server-side errors are reported to the `afa_modules` Sentry project via the OCA
`sentry` module, loaded as a server-wide module so it intercepts all Odoo
logging at WARNING level and above in any database. The DSN lives only in the
server's `odoo.conf`, never in Git.

1. Fetch the pinned OCA/server-tools checkout and install `sentry-sdk` into
   the mounted `python-libs` directory (version pinned to the range declared
   in the `sentry` module manifest). The install runs in a one-off container
   with a writable bind mount; the long-lived services keep the directory
   mounted read-only, so do not replace the `:ro` mount with this one:

   ```sh
   cd /opt/afa
   SHA=$(python3 -c "import json;print(next(d['commit'] for d in json.load(open('afa_modules/deps.lock'))['dependencies'] if d['name']=='server-tools'))")
   git clone --depth 1 --branch 19.0 https://github.com/OCA/server-tools .oca-server-tools
   git -C .oca-server-tools fetch --depth 1 origin "$SHA"
   git -C .oca-server-tools checkout FETCH_HEAD
   mkdir -p python-libs
   docker run --rm --user 0:0 -v "$PWD/python-libs:/mnt/python-libs" \
     --entrypoint pip3 odoo:19.0 install --target /mnt/python-libs \
     "sentry-sdk==2.22.0" packaging
   ```

   `packaging` is required too: Odoo parses the `sentry` manifest's version
   specifier (`sentry_sdk>=2.0.0,<=2.22.0`) with it, and the official image
   does not ship it, so `-i sentry` fails without it.

   The image defaults to `USER odoo`, so `--user 0:0` is what lets this
   one-off write into the bind mount; `--target` still creates world-readable
   files (755/644) that the runtime's unprivileged `odoo` user can import
   over the read-only mount. `--entrypoint pip3` bypasses the Odoo wrapper
   script, and using the same image as the stack keeps the interpreter
   version aligned.

2. Add to `/opt/afa/odoo.conf` (the DSN comes from Sentry → project
   `afa_modules` → Settings → Client Keys):

   ```ini
   server_wide_modules = web,phone_validation,sentry

   [sentry]
   sentry_dsn = https://<key>@o<org-id>.ingest.sentry.io/<project-id>
   sentry_enabled = true
   sentry_logging_level = warn
   sentry_exclude_loggers = werkzeug,odoo.tests.common,py.warnings
   sentry_ignore_exceptions = odoo.exceptions.AccessDenied,
       odoo.exceptions.AccessError,odoo.exceptions.MissingError,
       odoo.exceptions.RedirectWarning,odoo.exceptions.UserError,
       odoo.exceptions.ValidationError,odoo.exceptions.except_orm
   sentry_include_context = true
   sentry_environment = production
   sentry_startup_message = true
   sentry_send_default_pii = true
   ```

   `sentry_send_default_pii = true` is an explicit team decision: events
   include the affected user and IP address, and local variables stay enabled
   (`with_locals` defaults to true) so stack frames show record values.
   Manage the exposure on the Sentry side with Data Scrubbing and a short
   event retention period for the organization.

3. Recreate the service so the new mounts, `PYTHONPATH`, and config apply:

   ```sh
   docker compose up -d odoo
   ```

4. Install the module in the database: in Apps, clear the Apps filter and
   search for `sentry`, then install it.

5. Verify: with `sentry_startup_message = true`, restarting Odoo sends a
   startup event. To test error capture end to end:

   ```sh
   echo 'import logging; logging.getLogger("sentry_smoke").error("sentry smoke test")' \
     | docker compose run --rm --no-deps -T odoo odoo shell --config=/etc/odoo/odoo.conf -d afa_prod
   ```

Notes:

- `PYTHONPATH` entries take precedence over the image's `site-packages`, so
  any dependency `pip --target` pulls into `/mnt/python-libs` shadows the
  version bundled in `odoo:19.0`. The exact `sentry-sdk==2.22.0` pin keeps
  that surface deterministic; re-check `ls python-libs` after upgrades.
- A missing or failing server-wide module does not stop Odoo; it logs
  `Failed to load server-wide module` and keeps serving. If events stop
  arriving, check `docker compose logs odoo | grep -i sentry` first.
- Per-request transaction tracing is currently limited on Odoo 18/19
  (OCA/server-tools issue #3376: no scope is created per HTTP request). The
  reliable value is log-based error capture plus `sentry_include_context`
  request/user data.
- Optional: set `sentry_release = <deployed afa_modules SHA>` in the
  `[sentry]` section at each deploy, and link the Sentry GitHub app to
  `oriolpiera/afa_modules`, to get suspect-commit attribution.

### Frontend (browser) errors

`afa_website`, `afa_membership_webform`, and `afa_attendance_kiosk_pwa` render
pages through `web.layout` / `website.layout`. The server-side `sentry` module
cannot see client-side JavaScript or OWL errors, so a separate Browser-JavaScript
Sentry project (`afa-web-frontend`) covers them via the `afa_sentry_web` addon.

The addon is a template-only module: it injects a bootstrap into `web.layout`
that loads the Sentry Browser SDK from the CDN, buffers pre-SDK `error` and
`unhandledrejection` events, then reports them (plus console errors, via
`captureConsoleIntegration`). It depends only on `web` and is part of the
fresh-database `--init` list. On the existing `afa_prod` database, install it
first — the parameters do nothing without the module — following the backup
gate, then set it up:

```sh
docker compose stop odoo
docker compose run --rm --no-deps odoo --config=/etc/odoo/odoo.conf \
  -d afa_prod -i afa_sentry_web --stop-after-init --workers=0 --max-cron-threads=1
docker compose up -d odoo
```

Enable it purely with `ir.config_parameter` values;
with no DSN set it renders nothing:

```sql
-- Settings > Technical > System Parameters (or via odoo shell)
-- afa_sentry_web.dsn          = https://<key>@o<org-id>.ingest.de.sentry.io/<project-id>
-- afa_sentry_web.environment  = production            (optional)
-- afa_sentry_web.release      = <deployed afa_modules SHA>  (optional)
-- afa_sentry_web.traces_sample_rate = 0.1             (optional)
-- afa_sentry_web.sdk_version  = 11.27.0               (pin the CDN bundle)
```

Like the backend, `sendDefaultPii` is on: browser events include the logged-in
`session_info` user and IP. Control exposure with Sentry-side Data Scrubbing and
retention. The DSN is public (client-side) so it is safe in the rendered HTML,
but keep it out of Git; set it only through the database parameters.

## Backups and operations

The backup service writes a PostgreSQL custom-format dump and a filestore
archive once per day, retains 14 days, and stores files under `/opt/afa/backups`
with owner-only access. These copies are on the same VPS and are not a substitute
for encrypted off-site backups. Regularly copy them to separate storage and test
restoration before importing real family or accounting data.

Inspect status and logs with `docker compose ps` and `docker compose logs`. Before
updating Odoo or addons, take and verify a backup, deploy a reviewed `main`
revision and its matching pinned OCA dependencies, then run the required module
upgrades before restarting the web service.

## Install Spanish financial report templates on an existing database

After deploying the pinned `.oca-mis-builder` checkout and Compose changes,
ensure `/mnt/oca-mis-builder` is present in the production `addons_path`.
Follow the backup and clean-checkout gates in the production runbook, then stop
Odoo and install the reporting modules on `afa_prod`:

```sh
docker compose stop odoo
docker compose run --rm --no-deps odoo --config=/etc/odoo/odoo.conf \
  -d afa_prod -i mis_builder,l10n_es_mis_report \
  --stop-after-init --workers=0 --max-cron-threads=1
docker compose up -d odoo
```

Do not run the initializer against an existing production database. The
Spanish templates are available under Accounting > Reporting > MIS after
installation; create a report and select the appropriate Spanish P&L template.

The Apps filter in Odoo only shows addons marked as applications. To install
OCA technical modules that do not set `application = True`, clear that filter
and search by the module's technical name.

## OCA web addons

The production stack mounts the pinned OCA/web 19.0 checkout at
`/mnt/oca-web`. To install `web_responsive`, update the Apps list and install
the technical module; its dependencies (`web`, `web_tour`, and `mail`) are part
of the standard Odoo installation.
