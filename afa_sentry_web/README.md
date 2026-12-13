# AFA Sentry Web Frontend

Captures browser JavaScript/OWL errors and sends them to the
`afa-web-frontend` Sentry project. It complements the OCA `sentry` module
(server-side errors): that one only sees what reaches the backend, while
this addon covers what breaks on the client side (website forms, the
membership signup webform, the PWA attendance kiosk).

## How it works

A bootstrap is injected into `web.layout` that loads the Sentry Browser SDK
from the CDN (pinned version, updatable via parameter), runs `Sentry.init`
and replays errors that happened before the bundle loaded (a minimal
`error`/`unhandledrejection` queue). If `window.odoo.session_info` exists,
the user is attached to events.

Coverage: any page rendered with `web.layout`, `web.frontend_layout` or
`website.layout` — including the public site, the signup webform, the PWA
kiosk and the login/portal pages.

## Configuration

Everything goes through `ir.config_parameter`; without a DSN the module
changes nothing:

- `afa_sentry_web.dsn`: Sentry project DSN. Empty = disabled.
- `afa_sentry_web.environment`: environment tag on events (default `production`).
- `afa_sentry_web.release`: optional, deployed `afa_modules` SHA.
- `afa_sentry_web.traces_sample_rate`: trace sampling, default `0.1` (0 to disable).
- `afa_sentry_web.sdk_version`: pinned CDN bundle version (default `11.27.0`).

`sendDefaultPii` is enabled (team decision, same as on the backend);
privacy is handled with Data Scrubbing and retention settings in Sentry.
