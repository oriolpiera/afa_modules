# Mòduls AFA per a Odoo Community

Conjunt de mòduls lliures per gestionar una AFA (Associació de Famílies
d'Alumnes) amb **Odoo 19 Community**: famílies i socis, quotes anuals,
acollida, activitats extraescolars, facturació, domiciliacions bancàries SEPA
i comunicació amb les famílies.

El projecte és a producció activa a l'AFA Escola La Bòbila: els 21 mòduls
d'aquest repositori es fan servir cada dia per gestionar l'associació. No és
un producte tancat ni una aplicació d'instal·lar-i-oblidar: cal una
infraestructura Odoo i algú que se'n faci càrrec (vegeu
[Instal·lació](docs/instalacio.md)).

## Què podeu gestionar?

- **[Famílies, tutors i alumnes](afa_family/README.md)** — un fitxer per
  família, rol de tutor o alumne, i un tutor de referència per a la facturació.
- **[Quotes i socis](afa_membership/README.md)** — curs escolar de juliol a
  juny, quota anual per família amb suplement per fill addicional, i estatus
  de sòcia que afecta tots els preus.
- **[Preus de sòcia](afa_member_pricing/README.md)** — tarifa de sòcia o no
  sòcia aplicada automàticament a les vendes i a la botiga web.
- **[Serveis mensuals](afa_service_subscription/README.md)** — inscripcions
  d'alumnes a serveis amb finestres d'alta i baixa, i factura mensual agrupada
  per família.
- **[Acollida](afa_acollida/README.md)** — importació del full de càlcul de
  quotes fixes mensuals i generació de factures per família.
- **[Activitats extraescolars](afa_extracurricular/README.md)** — activitats,
  grups amb horari setmanal, inscripcions, descomptes per sessions
  cancel·lades i beques del Consell Comarcal.
- **[Cursos escolars](afa_school_course/README.md)** — escala de cursos (i3 a
  4t d'ESO) amb promoció i graduació anual en bloc.
- **[Calendari escolar](afa_school_calendar/README.md)** — trimestres del curs
  i generació automàtica de dies no lectius.
- **[Cobraments SEPA](afa_sepa/README.md)** — remeses de dèbits directe SEPA
  Core (`pain.008`), importació de devolucions i suspensió de la
  condició de sòcia.
- **[Rebuts de factura](afa_invoice_receipt/README.md)** — factures presentades
  com a rebut amb instruccions de pagament (domiciliació o transferència).
- **[Conciliació bancària](afa_account_reconcile/README.md)** — el pagador de
  cada factura és sempre el tutor de pagament de la família.
- **[Alta inicial de famílies](afa_family_import/README.md)** — càrrega per
  CSV/Excel de famílies, IBAN i mandats SEPA per començar de zero.
- **[Formulari d'alta web](afa_membership_webform/README.md)** — peticions
  d'alta de sòcia des del lloc web amb revisió prèvia de la junta.
- **[Portal de famílies](afa_family_portal/README.md)** — resum de la família
  a `/my/home`: condició de soci/a, serveis i tarifes, i dades de cobrament
  amb l'IBAN emmascarat.
- **[Botiga de roba](afa_apparel_shop/README.md)** — samarretes i jaquetes amb
  transferència bancària o targeta amb Stripe, reserva d'estoc de set dies i
  recollida a l'escola.
- **[Votacions](afa_voting/README.md)** — votacions a les famílies amb enllaços
  privats i resultats agregats.
- **[Kiosc de presència](afa_attendance_kiosk_pwa/README.rst)**,
  **[monitoratge d'errors](afa_sentry_web/README.md)**,
  **[plantilles de WhatsApp](afa_whatsapp/README.md)** i
  **[lloc web de l'associació](afa_website/README.md)**: complements opcionals.

## Guies de procés

Els mòduls són eines; el que una junta d'AFA gestiona són processos. Aquestes
guies expliquen el cicle complet pas a pas i enllacen amb la documentació
tècnica de cada mòdul quan cal aprofundir:

1. [Posar en marxa una AFA](docs/guides/01-posar-en-marxa-una-afa.md)
2. [Preparar un curs escolar](docs/guides/02-preparar-un-curs-escolar.md)
3. [Gestionar els cobraments](docs/guides/03-gestionar-cobraments.md)
4. [Gestionar les activitats](docs/guides/04-gestionar-activitats.md)

## Provar-ho

Amb Docker podeu aixecar una instància de proves amb dades fictícies en uns
minuts. La guia completa és a [Provar el projecte](docs/provar.md); el resum:

```sh
git clone https://github.com/oriolpiera/afa_modules
cd afa_modules
make demo
```

`make demo` comprova que Docker i Compose hi són, baixa les dependències OCA amb
les revisions fixades, crea la base de dades `afa_demo` amb els 13 addons d'ús
diari i les dades fictícies, i arrenca l'Odoo. Quan acaba imprimeix l'URL, el nom
de la base de dades i l'avís de les credencials.

Obriu `http://127.0.0.1:8079`, trieu la base de dades `afa_demo` i entreu amb
`admin` / `admin`. És un entorn de proves amb credencials de desenvolupament:
no l'exposeu mai a la xarxa ni hi poseu dades reals. Repetir `make demo` no
esborra res; `make stop` atura la pila i `make reset` la destrueix per tornar a
començar. Si el vostre entorn no té `make`, [docs/provar.md](docs/provar.md)
conserva els passos manualment.

## Instal·lar-ho en producció

Per a una AFA que ja ha decidit fer servir els mòduls:
[Guia d'instal·lació](docs/instalacio.md) — infraestructura, HTTPS, correu,
còpies de seguretat i actualitzacions — i, molt important,
[Dades personals i menors](docs/dades-personals.md): el programari gestiona
dades de menors, famílies i comptes bancaris, i les responsabilitats legals
són de l'associació, no d'aquest repositori.

## Catàleg de mòduls

Els 21 mòduls són a la producció de l'AFA Escola La Bòbila. La classificació
agrupa els mòduls per funcionalitat i indica què necessita cadascun. Aquesta
taula es manté manualment; `python3 tools/module_catalog.py` genera un inventari
de les descripcions i dependències dels manifests (anglesa, sis columnes) per
contrastar-la i detectar desviacions.

### Nucli: famílies, socis i serveis

| Mòdul | Què fa | Dependències |
| --- | --- | --- |
| [afa_family](afa_family/README.md) | Famílies, tutors i alumnes amb tutor de pagament | `base`, `contacts`, `base_setup` |
| [afa_membership](afa_membership/README.md) | Curs escolar, quota anual per família i estatus de sòcia | `afa_family`, `account`, `product` |
| [afa_member_pricing](afa_member_pricing/README.md) | Llistes de preus de sòcia a vendes i web | `afa_membership`, `sale`, `website_sale` |
| [afa_service_subscription](afa_service_subscription/README.md) | Subscripcions mensuals de serveis i factura per família | `afa_membership`, `account_payment_mode` (OCA) |
| [afa_school_course](afa_school_course/README.md) | Escala de cursos i promoció anual | `afa_service_subscription` |
| [afa_school_calendar](afa_school_calendar/README.md) | Trimestres i dies no lectius automàtics | `afa_membership`, `resource` |

### Acollida i activitats

| Mòdul | Què fa | Dependències |
| --- | --- | --- |
| [afa_acollida](afa_acollida/README.md) | Importar i facturar quotes fixes d'acollida | `afa_service_subscription`, `afa_school_course` |
| [afa_extracurricular](afa_extracurricular/README.md) | Activitats, grups, horaris, beques | `afa_service_subscription`, `afa_school_course` |

### Gestió econòmica i cobraments

| Mòdul | Què fa | Dependències |
| --- | --- | --- |
| [afa_sepa](afa_sepa/README.md) | Remeses SEPA Core i devolucions | `afa_service_subscription`, `mail`, `account_banking_sepa_direct_debit` (OCA), `account_payment_return_import_iso20022` (OCA) |
| [afa_sepa_return_fee](afa_sepa_return_fee/README.md) | Recàrrec de devolució a la factura següent | `afa_sepa`, `afa_acollida`, `afa_extracurricular` |
| [afa_invoice_receipt](afa_invoice_receipt/README.md) | Factures en format rebut amb instruccions de pagament | `afa_sepa` |
| [afa_account_reconcile](afa_account_reconcile/README.md) | Conciliació bancària amb el tutor de pagament | `afa_family`, `account_statement_base` (OCA), `account_reconcile_oca` (OCA) |

### Dades i altes

| Mòdul | Què fa | Dependències |
| --- | --- | --- |
| [afa_family_import](afa_family_import/README.md) | Càrrega inicial CSV/Excel de famílies i mandats | `afa_family`, `afa_school_course`, `afa_sepa` |
| [afa_membership_webform](afa_membership_webform/README.md) | Formulari web d'alta de sòcia amb revisió | `afa_website`, `afa_family`, `afa_membership`, `afa_school_course`, `afa_sepa`, `website` |

### Botiga, web i comunicació

| Mòdul | Què fa | Dependències |
| --- | --- | --- |
| [afa_family_portal](afa_family_portal/README.md) | Resum de la família al portal extern amb tarifes i dades de cobrament emmascarades | `portal`, `afa_family`, `afa_membership`, `afa_service_subscription`, `afa_acollida`, `afa_extracurricular`, `afa_sepa` |
| [afa_apparel_shop](afa_apparel_shop/README.md) | Botiga de roba amb transferència, targeta amb Stripe i recollida a l'escola | `afa_member_pricing`, `payment_custom`, `payment_stripe`, `website_sale_stock` |
| [afa_website](afa_website/README.md) | Lloc web de l'AFA Escola La Bòbila; plantilla per adaptar | `website` |
| [afa_whatsapp](afa_whatsapp/README.md) | Plantilles de WhatsApp configurables | ⚠️ `whatsapp_mail_messaging` (Cybrosys, propietari) |

### Participació i operació

| Mòdul | Què fa | Dependències |
| --- | --- | --- |
| [afa_voting](afa_voting/README.md) | Votacions amb invitació privada i resultats agregats | `base`, `mail`, `website`, `afa_family` |
| [afa_attendance_kiosk_pwa](afa_attendance_kiosk_pwa/README.rst) | Kiosc de fitxatge com a PWA instal·lable | `hr_attendance` |
| [afa_sentry_web](afa_sentry_web/README.md) | Errors del navegador a Sentry | `web` |

### Notes d'adaptació

- **Específic d'una instal·lació**: `afa_website` conté el contingut i la marca
  de l'Escola La Bòbila; us serveix de plantilla, però l'haureu d'adaptar. El
  mateix cal revisar per a `afa_membership_webform`, que en depèn.
- **Dependència propietària**: `afa_whatsapp` requereix el mòdul de Cybrosys,
  que no és programari lliure i no és en aquest repositori.
- **Integració tècnica**: `afa_sentry_web` només té sentit si ja feu servir
  Sentry per al monitoratge.
- Les comandes de botiga (`afa_apparel_shop`), les votacions i el quiosc de
  presència són funcions que cada AFA ha de valorar si necessita.

## Requisits

- **Odoo 19 Community**. No es dona suport a altres versions.
- Aquest repositori (`afa_modules`) al `addons_path`.
- Per als cobraments i la conciliació, repositoris OCA 19.0 a les revisions
  fixades: `bank-payment`, `account-payment` i `account-reconcile` per al nucli
  de facturació; a producció també `bank-statement-import`, `l10n-spain`,
  `mis-builder`, `web` i `server-tools`. `tools/fetch-oca-deps.sh` prepara els
  tres primers per a les proves; [docs/instalacio.md](docs/instalacio.md)
  detalla la llista completa.
- PostgreSQL 18 (el de les proves), i a producció: domini propi, HTTPS amb
  Caddy, servidor de correu sortint i còpies de seguretat.

## Estat del projecte

- **Producció**: els 21 mòduls funcionen amb dades reals a l'AFA Escola La
  Bòbila.
- **Proves**: GitHub Actions executa els tests dels addons a cada Pull Request
  i a `main`, amb dues bases de dades (amb i sense dades de demostració).
- **Vista prèvia**: els PR amb l'etiqueta `preview` aixequen un Odoo temporal
  amb dades fictícies accessible per URL.
- **Limitacions conegudes**: només Odoo 19 Community; els menors no tenen un
  camp d'edat propi (els alumnes sempre es tracten com a dades protegides);
  la coherència del fitxer `pain.008` amb el banc s'ha de verificar amb
  l'entitat de cada AFA; les interfícies d'alguns mòduls només tenen
  traducció al català (`ca_ES`) o anglesa.
- **Llicència**: els vint-i-un mòduls i l'arxiu `LICENSE` de l'arrel són **AGPL-3.0**,
  així que la llicència declarada a cada `__manifest__.py` coincideix amb la del
  repositori. La integració de WhatsApp (`afa_whatsapp`) és **opcional** i depèn
  del mòdul propietari `whatsapp_mail_messaging` de Cybrosys, que no es
  distribueix ni es descarrega automàticament: cal auto-proveir-se'l (vegeu
  [`deps.lock`](deps.lock)).

## Contribuir

- Entorn de desenvolupament, proves i CI: [CONTRIBUTING.md](CONTRIBUTING.md).
- Cada mòdul documenta el seu abast, configuració i proves al `README` de la
  seva carpeta.
- Si voleu adaptar els mòduls a la vostra AFA, comenceu per les guies de
  procés i aplaneu el camí explicant on s'encalla la documentació: és la
  millor contribució possible ara mateix.
