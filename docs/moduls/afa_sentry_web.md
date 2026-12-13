# Frontend web de Sentry de l'AFA (`afa_sentry_web`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_sentry_web/README.md), que es manté sincronitzat
> amb el codi.

Captura errors de JavaScript/OWL del navegador i els envia al projecte Sentry
`afa-web-frontend`. Complementa el mòdul `sentry` d'OCA (errors de servidor):
aquest només veu el que arriba al backend, mentre que aquest addon cobreix el
que trenca al costat del client (formularis del web, webform d'inscripció,
kiosk d'assistència PWA).

## Funcionament

S'injecta un bootstrap al `web.layout` que carrega el Browser SDK de Sentry
des del CDN (versió pinejada, actualitzable per paràmetre), inicialitza
`Sentry.init` i reenvia els errors ocorreguts abans que el bundle es carregui
(cua mínima d'`error`/`unhandledrejection`). Si `window.odoo.session_info`
existeix, hi associa l'usuari.

Cobertura: qualsevol pàgina renderitzada amb `web.layout`, `web.frontend_layout`
o `website.layout` — inclou el lloc públic, el webform, el kiosk PWA i les
pàgines de login/portal.

## Configuració

Tot passa per `ir.config_parameter`; sense DSN, el mòdul no canvia res:

- `afa_sentry_web.dsn`: DSN del projecte Sentry. Buit = desactivat.
- `afa_sentry_web.environment`: etiquetat d'entorn als events (default `production`).
- `afa_sentry_web.release`: opcional, SHA de `afa_modules` desplegat.
- `afa_sentry_web.traces_sample_rate`: mostra de traces, default `0.1` (0 per desactivar).
- `afa_sentry_web.sdk_version`: versió pinejada del bundle CDN (default `11.27.0`).

`sendDefaultPii` està activat (decisió d'equip, igual que al backend); la
privacitat es gestiona amb Data Scrubbing i retenció a Sentry.
