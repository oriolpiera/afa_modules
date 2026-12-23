# Instal·lació en producció

Guia per a una AFA que ja ha decidit utilitzar els mòduls. El contracte tècnic
exacte (comandes, fitxers i rutes) és a
[`deploy/production/README.md`](../deploy/production/README.md); aquest document
n'explica el context i les decisions prèvies.

⚠️ Abans de començar, llegiu [Dades personals i menors](dades-personals.md).
Aquesta instal·lació gestiona dades de menors i comptes bancaris i requereix
una persona responsable tècnic.

## Què necessiteu decidir abans

1. **On s'hostatjarà**: un VPS propi (el de referència és OVH, ~10-20 €/mes) o
   un hosting Odoo que accepti addons propis. El projecte està provat amb
   Docker Compose en un VPS amb Ubuntu, Docker Engine, PostgreSQL 18, Odoo
   19 Community i Caddy com a proxy invers amb HTTPS automàtic.
2. **Qui se'n fa càrrec**: actualitzacions, còpies de seguretat, correu i
   recuperació d'emergència. Si és una persona de l'associació, que tingui un
   pla de relleu.
3. **Nom de domini propi** (`afala vostra.cat`), apuntant al servidor.
4. **Dades econòmiques de l'associació**: comptes bancaris, identificació de
   creditor SEPA (obligatori per domiciliar), política de recàrrecs per
   devolució i productes/iva de quotes, acollida i activitats amb el seu
   assessor.

## Què s'instal·la

- **Nucli de gestió** (16 addons a la inicialització): famílies, socis, preus,
  subscripcions, cursos, calendari, acollida, extraescolars, SEPA, recàrrecs,
  conciliació, importació, formulari d'alta, portal de famílies, kiosc i Sentry. La comanda
  `initialize` de `deploy/production/compose.yaml` els instal·la sense dades de
  demostració. Els **rebuts de factura** (`afa_invoice_receipt`) s'instal·len
  amb `-i` quan es vol el format de rebut als PDF.
- **Web i botiga** (opcional): `afa_website` (plantilla de l'Escola La Bòbila
  que cal personalitzar), `afa_apparel_shop`, `afa_voting`.
- **Dependències externes amb revisions fixades**: les revisions exactes (branca
  i commit) de cada còpia OCA (`bank-payment`, `account-payment`,
  `account-reconcile`, `bank-statement-import`, `l10n-spain`, `web`,
  `mis-builder` i `server-tools`, aquest darrer per al mòdul `sentry`) són a
  [`deps.lock`](../deps.lock): n'és l'única font de veritat, compartida per
  `tools/fetch-oca-deps.sh`, la CI i aquest manual. La integració de
  WhatsApp (`whatsapp_mail_messaging` de Cybrosys) és **propietària i opcional**:
  no es distribueix ni es baixa sola; sense aquest xec no instal·leu
  `afa_whatsapp`.
- **Reporting opcional**: `mis_builder` + `l10n_es_mis_report` per a comptes
  anuals, i `ops/bank_sync` per importar extractes (CFGS/N43) en mode
  només-lectura amb aplicacions cauteloses.

## Quina versió instal·lar

- **Llicència**: tots els mòduls són **AGPL-3.0** (vegeu `LICENSE` i
  `__manifest__.py`).
- **Fixeu una versió**: desplegueu sempre un *tag* de les
  [releases](../../releases), no `main` a l'atzar. El *checkout* del tag i les
  revisions d'`deps.lock` junts defineixen exactament què s'instal·la, de manera
  que dues instal·lacions del mateix *tag* queden idèntiques.
- **Actualitzar**: baixeu el nou *tag*, ajuntiu les còpies OCA noves si
  `deps.lock` ha canviat, i apliqueu `-u <addons>` seguint el flux de
  [`deploy/production/README.md`](../deploy/production/README.md) (primer una
  còpia de seguretat verificada). La diferència entre `--init` (instal·lació
  nova) i `-u` (actualització) també hi és documentada.

## Passos resum (detall a deploy/production)

1. Provisionar el servidor i obrir només SSH, HTTP i HTTPS al tallafocs. Mai no
   cal publicar els ports de PostgreSQL ni d'Odoo.
2. Col·locar el checkout net del repositori, les còpies OCA amb les revisions
   fixades, `compose.yaml`, `Caddyfile` i `odoo.conf` a `/opt/afa`.
3. Crear el fitxer `.env` (mode `0600`) amb el domini i les contrasenyes
   aleatòries: `POSTGRES_PASSWORD`, `ODOO_MASTER_PASSWORD`,
   `ODOO_LOGIN_PASSWORD`. No van a Git ni a còpies de seguretat públiques.
4. `docker compose config -q && docker compose pull && docker compose up -d db`
5. `docker compose --profile initialize run --rm initialize` — crea la base de
   dades `afa_prod` **sense dades de demostració**.
6. Definir la contrasenya d'`admin` des del `.env` protegit (script
   `set_admin_password.py`) abans de fer públic el servei web.
7. `docker compose up -d` — arrenca l'aplicació i el proxy; Caddy demana i
   renova el certificat TLS.
8. Verificar `https://<domini>/web/login` des de fora del servidor.

## Després d'instal·lar

- Configureu l'empresa, el diari de vendes, els impostos i el compte
  creditor SEPA. Després, seguiu la
  [Guia 1: posar en marxa una AFA](guides/01-posar-en-marxa-una-afa.md).
- **Correu sortint**: configureu un servidor SMTP amb el domini de l'associació
  (SPF/DKIM) sense ell no funcionen el formulari d'alta, els avisos de
  devolució, les votacions ni les comandes de la botiga.
- **Còpies de seguretat**: la pila de referència fa còpies diàries locals a
  `/opt/afa/backups`. Duplica-les fora del servidor (Object Storage, un altre
  VPS) és responsabilitat de l'administrador: una còpia al mateix disc no serveix
  davant d'una pèrdua del servidor o d'un rescat.
- **Actualitzacions**: cada desplegament és un checkout net del commit de `main`
  provat per la CI, seguit d'una actualització `-u <addons>` en una finestra de
  manteniment, sempre amb còpia de seguretat verificada abans. El flux complet, a
  `deploy/production/README.md`.

## Què NO cobreix aquesta guia

El compliment legal (RGPD, LOPDGDD, LSSI) no es deriva del programari:
consulteu [Dades personals i menors](dades-personals.md). La configuració del
conveni amb el vostre banc (versió `pain.008` acceptada, creditor ID,
terminis de presentació) s'ha de validar amb l'entitat abans del primer cobrament
real.
