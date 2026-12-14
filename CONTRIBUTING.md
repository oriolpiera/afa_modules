# Contribució i desenvolupament

Aquest document recull tota la part tècnica que abans era al README principal:
entorn local de proves, dades de demostració, CI i vistes prèvies. És la
referència per a qui vol modificar o ampliar els mòduls. La documentació per a
una AFA usuària és al [README](README.md) i a [docs/](docs/).

## Entorn local de proves (Odoo 19)

La pila de desenvolupament de `compose.test.yaml` arrenca PostgreSQL 18 i Odoo
19 amb els addons següents muntats des d'aquest checkout: `afa_family`,
`afa_account_reconcile`, `afa_membership`, `afa_member_pricing`, `afa_sepa`,
`afa_sepa_return_fee`, `account_reconcile_payment_order`, `afa_apparel_shop`, `afa_service_subscription`,
`afa_school_course`, `afa_extracurricular`, `afa_family_import`, `afa_acollida`,
`afa_attendance_kiosk_pwa` i `afa_website`, `afa_voting`. Requereix Docker
Engine i Compose. No afecta cap altra pila (p. ex. l'antiga d'Odoo 16).

### Dependències externes amb revisions fixades

Les proves i la CI fan servir exactament les mateixes revisions OCA. Per
preparar-les:

```sh
./tools/fetch-oca-deps.sh
```

Les revisions exactes d'aquestes còpies OCA són a [`deps.lock`](deps.lock): n'és
l'única font de veritat, compartida per `tools/fetch-oca-deps.sh`, la CI
(`odoo-tests.yml` i `preview.yml`), aquest document i el manual de producció. El
script clona cada repositori a la branca `19.0` i el deixa al commit fixat; amb
`--all` hi afegeix també els grups que només calen a producció.

Les còpies OCA estan ignorades per Git; la CI descarrega les mateixes
revisions. Per a muntatges de producció calen repositoris addicionals que es
detallen a [docs/instalacio.md](docs/instalacio.md). El mòdul `whatsapp_mail_messaging`
de Cybrosys és propietari i no es pot versionar ni descarregar
automàticament; `afa_whatsapp` només es pot provar localment si ja el teniu a
`.cybro-whatsapp/whatsapp_mail_messaging`.

### Arrencada i proves

Per provar el projecte com el veuria una AFA, useu `make demo`
([docs/provar.md](docs/provar.md)). Les comandes següents són per al cicle de
proves d'un sol addon, que és el que feu des d'aquí:

```sh
docker compose -f compose.test.yaml up -d db
docker compose -f compose.test.yaml run --rm odoo \
  -d afa_family_test -i afa_family \
  --test-enable --test-tags /afa_family \
  --stop-after-init --log-level=test \
  --db_host=db --db_user=odoo --db_password=odoo
docker compose -f compose.test.yaml up -d odoo
```

Obriu `http://127.0.0.1:8079` quan l'Odoo s'hagi arrencat. Per a nous cicles de
proves sobre la mateixa base de dades, canvieu `-i afa_family` per
`-u afa_family`. Atureu la pila amb `docker compose -f compose.test.yaml down`
(les dades de prova persisteixen als volumes).

Aquesta pila fa servir credencials locals de desenvolupament; no l'exposeu a la
xarxa. Entreu a l'Odoo amb `admin` / `admin` a la base de dades
`afa_family_test`. Els valors `odoo` / `odoo` del fitxer Compose autentiquen
l'Odoo davant de PostgreSQL, no són un compte web.

**Nota de migració PostgreSQL 16 → 18**: si vau fer servir aquesta pila amb
PostgreSQL 16, el clúster antic roman a l'arrel del volum però el 18 el cerca en
un subdirectori versionat i aquelles bases de dades ja no apareixen. Feu-ne una
còpia de seguretat o reinicialitzeu els volums amb
`docker compose -f compose.test.yaml down -v` i reinstal·leu.

## Dades de demostració i CI

`afa_family` defineix famílies i contactes ficticis a la llista `demo` del
manifest; `afa_extracurricular` afegeix un exemple de facturació del curs
actual. Els registres de demostració no es carreguen en instal·lacions normals.
Carregueu-los en una base de dades nova:

```sh
docker compose -f compose.test.yaml run --rm odoo \
  -d afa_addons_demo_example \
  -i afa_family,afa_account_reconcile,afa_membership,afa_member_pricing,afa_apparel_shop,afa_sepa,afa_sepa_return_fee,afa_service_subscription,afa_school_course,afa_extracurricular,afa_family_import,afa_acollida,afa_attendance_kiosk_pwa \
  --with-demo --stop-after-init --log-level=warn \
  --db_host=db --db_user=odoo --db_password=odoo
```

Utilitzeu una base de dades nova per a cada instal·lació de prova. El workflow
`.github/workflows/odoo-tests.yml` executa les proves compatibles amb demo en
una base de dades, i les proves de pertinença, SEPA, extraescolars i facturació
d'acollida en una altra sense fixtures de demo. El grup amb demo executa
explícitament `TestExtracurricularDemo` i evita la classe de transaccions
completa d'extraescolars contra registres de demo compartits. El workflow
s'executa en PRs contra `main` i pushes a `main` amb permisos de només lectura;
prova els addons AFA, no tot el conjunt d'Odoo. Com que Odoo pot registrar
falls de test i tornar un codi de sortida d'èxit, la CI també comprova el
resum de resultats i els marcadors d'expectativa. Els resultats locals no són
evidència remota de CI: comproveu l'estat d'Actions del vostre PR.

## Vistes prèvies dels Pull Requests

El workflow `.github/workflows/preview.yml` arrenca una vista prèvia
d'Odoo 19 d'un sol ús per a PRs del mateix repositori contra `main` que duguin
l'etiqueta `preview`. Fa servir la pila Compose de desenvolupament, instal·la
tots els addons AFA amb les dades de demostració declarades a
`afa_extracurricular`, configura un exemple de facturació del mes corrent i
exposa l'Odoo mitjançant un túnel temporal de Cloudflare. Romane disponible una
hora des que queda llest; els commits nous i el tancament del PR cancel·len
l'execució anterior. Afegir l'etiqueta `preview` a un PR obert l'arrenca a
l'instant. La URL apareix al resum de l'execució del workflow.

Abans d'activar el workflow, cal afegir un secret d'Actions anomenat
`AFA_PREVIEW_PASSWORD`. La passarel·la de la vista prèvia l'utilitza per a
autenticació bàsica HTTP (usuari `preview`); el login de l'Odoo és
`admin` / `admin`. Trieu una contrasenya forta d'una sola línia: els revisors
la necessiten per accedir-hi. Les vistes prèvies de PRs de fork no
s'executen perquè GitHub no passa els secrets del repositori a aquells
workflows. La URL del túnel és pública: la vista prèvia només pot contenir
dades sintètiques. No s'hi han d'introduir mai famílies, alumnes, pagaments ni
altres dades reals.

## Eines de manteniment

- `Makefile` — `make demo` (prova d'una sola comanda, [docs/provar.md](docs/provar.md)),
  `make stop`, `make reset`, `make logs` i `make deps`. Embolcalla
  `compose.test.yaml` sense redefinir-lo: la CI i les comandes de prova
  d'addon d'aquest document segueixen cridant `docker compose` directament.
- `tools/fetch-oca-deps.sh` — prepara les còpies OCA amb revisions fixades.
- `python3 tools/module_catalog.py` — genera un inventari de descripcions i
  dependències llegit dels `__manifest__.py`. El catàleg del README és una
  taula editorial en català; compareu-la amb l'inventari quan afegiu o canvieu
  un mòdul perquè les dependències no es desviïn.
- `python3 tools/check_rpc_surface.py` — llista els mètodes de model que Odoo exposa per
  RPC sense cap comprovació de permisos. `--json` dona una sortida estructurada i `--quiet`
  només els comptadors; surt amb codi distint de zero si troba fuites. `--self-test` comprova
  el propi classifier, per exemple que un comentari no compti mai com a comprovació de permisos.
  La regla és a la secció següent i a [AGENTS.md](AGENTS.md).

## Mètodes de model i RPC

Odoo resol qualsevol mètode de model **públic** a `/web/dataset/call_kw` sense consultar
`ir.model.access`, i construeix el conjunt de registres amb un `browse(ids)` nu: ni drets
d'accés ni regles de registre. Per tant, qualsevol persona autenticada —també una família des
del portal— pot cridar aquests mètodes amb els identificadors que vulgui.

- Un mètode que cap client crida és `@api.private`. Ser una interfície entre addons no és un
  motiu per deixar-lo públic: les crides de Python i les plantilles QWeb es resolen al
  servidor i el decorator no les afecta.
- Un mètode que un client sí que crida (un botó de vista o un component OWL) continua públic i
  s'ha de comprovar els permisos ell mateix: `has_group()`, `check_access_rights()`,
  `check_access_rule()` o una comparació d'empresa.
- Mai `@api.private` sobre una **reimplementació** d'un mètode de core, OCA o d'un proveïdor:
  `get_public_method()` recorre tot l'MRO i amagaria el nom també per al pare. Hi afegiu una
  comprovació dins del mètode.
- `sudo()` dins d'un mètode públic és la combinació perillosa: el mètode actua amb drets
  elevats sobre identificadors triats per qui crida.

## Eines operatives

Vegeu [Bank Statement Synchronization](ops/bank_sync/README.md) per a la
configuració externa, les comprovacions de només lectura, les execucions de
prova i les aplicacions amb salvaguardes. No commitueu mai el fitxer
d'entorn privat ni l'estat d'execució.

## Convencions

- Cada addon manté el seu `README.md` (o `README.rst`) amb abast, configuració
  i comandes de prova específiques.
- La documentació per a persones usuàries (README, `docs/`) és en català; el
  codi, els missatges de commit i la documentació tècnica dels addons romanen
  en anglès.
- `docs/moduls/<addon>.md` és la traducció en català, per a les AFA, del
  `README` tècnic de cada addon. L'original en anglès és la font de veritat;
  quan canviï un `README` d'addon, actualitzeu-ne en el mateix PR la versió
  catalana. `python3 tools/check_docs_ca.py` (a CI) verifica que cada addon en
  tingui pàgina, que enllaci al seu `README` i que cap enllaç quedi trencat.
- Les dades de demo han de ser sempre fictícies i declarades a la clau `demo` del
  manifest.
