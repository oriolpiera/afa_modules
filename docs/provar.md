# Provar el projecte

Aquesta guia és per a una AFA que vol **conèixer** el programari abans de
decidir-se. No és una instal·lació de producció: fa servir credencials de
desenvolupament i les dades són fictícies.

Hi ha tres camins segons quina sigui la vostra situació:

| Opció | Per a qui | On |
| --- | --- | --- |
| Prova local | Algú amb Docker al seu ordinador que vol experimentar | Aquesta pàgina |
| Instal·lació | Una AFA que ja ha decidit fer servir els mòduls | [instalacio.md](instalacio.md) |
| Desenvolupament | Qui vol modificar o ampliar els mòduls | [../CONTRIBUTING.md](../CONTRIBUTING.md) |

## Prova local en una comanda

Requisits: Docker Engine, Compose i `make`, i prou disc per a un parell de
contenidors.

```sh
git clone https://github.com/oriolpiera/afa_modules
cd afa_modules
make demo
```

`make demo` fa tot el procés:

1. comprova que Docker i Compose hi són;
2. baixa les còpies OCA amb les revisions fixades amb
   [`tools/fetch-oca-deps.sh`](../tools/fetch-oca-deps.sh), o reutilitza les que ja hi són;
3. arrenca PostgreSQL i, si no existeix, crea la base de dades `afa_demo` amb els
   13 addons d'ús diari i les dades fictícies (famílies Cedar i Maple,
   activitat d'escacs, facturació del curs actual);
4. arrenca l'Odoo i espera que respongui.

Quan acaba imprimeix el que necessiteu per entrar-hi:

- URL: `http://127.0.0.1:8079`
- Base de dades: `afa_demo`
- Usuari: `admin` / `admin`

El primer cop triga uns minuts, perquè descarrega les imatges i instal·la els
mòduls. Repetir `make demo` no esborra res: si `afa_demo` ja té els addons
instal·lats la reutilitza i només s'assegura que l'Odoo està arrencat. Si troba
una base de dades a mig crear per una instal·lació anterior interrompuda, us diu
quines opcions teniu i no toca res.

Quatre ordres més per a la pila de proves:

| Comanda | Què fa |
| --- | --- |
| `make stop` | atura la pila; les dades persisteixen als volums |
| `make reset` | destrueix els volums per començar de zero (demana confirmació) |
| `make logs` | mostra les darreres 50 línies de l'Odoo |
| `make deps` | baixa les còpies OCA que falten o les torna a la revisió fixada |

Aquesta pila és compartida: `make reset` elimina **totes** les bases de dades del
volum, no només `afa_demo`, i `make stop` atura també els contenidors que
[CONTRIBUTING.md](../CONTRIBUTING.md) fa servir per provar mòduls individuals. Si
voleu una demo sense tocar la resta, poseu-hi un nom propi:
`make demo DB=afa_demo_2`. Si canvieu el port a `compose.test.yaml`,
digueu-l'hi també: `make demo URL=http://127.0.0.1:9000`.

### Sense `make`

Els mateixos passos, un per un:

```sh
git clone https://github.com/oriolpiera/afa_modules
cd afa_modules
./tools/fetch-oca-deps.sh
docker compose -f compose.test.yaml up -d db
```

Creeu una base de dades de demostració amb les dades fictícies (famílies Cedar
i Maple, activitat d'escacs, facturació del curs actual):

```sh
docker compose -f compose.test.yaml run --rm odoo \
  -d afa_demo \
  -i afa_family,afa_membership,afa_member_pricing,afa_service_subscription,afa_school_course,afa_school_calendar,afa_extracurricular,afa_acollida,afa_sepa,afa_sepa_return_fee,afa_invoice_receipt,afa_account_reconcile,afa_family_import \
  --with-demo --stop-after-init --log-level=warn \
  --db_host=db --db_user=odoo --db_password=odoo
```

Arrenqueu l'Odoo i entreu-hi:

```sh
docker compose -f compose.test.yaml up -d odoo
```

- URL: `http://127.0.0.1:8079`
- Base de dades: `afa_demo`
- Usuari: `admin` / `admin`

Atureu la pila amb `docker compose -f compose.test.yaml down` (les dades
persisteixen). Per començar de zero: `docker compose -f compose.test.yaml
down -v` i torneu a executar la comanda d'instal·lació.

## Què provar?

Seguiu les guies de procés amb les dades de demostració:

1. [Posar en marxa una AFA](guides/01-posar-en-marxa-una-afa.md) — configureu
   un curs escolar i la quota anual.
2. [Gestionar les activitats](guides/04-gestionar-activitats.md) — creeu
   l'activitat d'escacs de demostració, inscriviu alumnes i genereu la factura
   mensual.
3. [Gestionar els cobraments](guides/03-gestionar-cobraments.md) — genereu una
   remesa SEPA i descarregueu l'XML `pain.008` (no el pugeu a cap banc, és una
   prova).

## Limitacions de la prova

- Els mòduls de botiga, web i WhatsApp (`afa_apparel_shop`, `afa_website`,
  `afa_membership_webform`, `afa_whatsapp`) no els instal·la `make demo`:
  requereixen configuració addicional i, en el cas de WhatsApp, el mòdul
  propietari de Cybrosys. Podeu afegir els de web a la llista `-i` de la
  comanda manual per veure'ls.
- Els fluxos del banc (versió `pain.008` acceptada, devolucions) només es
  poden validar del tot amb una entitat bancària real en producció.
- El correu sortint no està configurat a la pila de proves: els avisos per
  correu (ordres pagades, devolucions, votacions) no arribaran fins que
  configureu un servidor SMTP.

## Si us quedeu encallats

`make demo` diu clarament què falta si Docker no hi és o si el dimoni no
respon. Si la base de dades no s'ha creat, el motiu és a la sortida de la mateixa
comanda; si l'Odoo ja està arrencat però `http://127.0.0.1:8079` no respon,
`make logs` mostra les darreres 50 línies del servidor. Les causes més habituals
són poc disc o el port 8079 ocupat per una altra pila: `docker ps` ho aclareix.

Després, això és un projecte comunitari en fase de millora de la documentació: si
una secció no és clara o us falta un pas, feu-nos-ho saber obrint un
[issue](https://github.com/oriolpiera/afa_modules/issues). Cada experiència de
prova que no necessita ajuda del mantenidor és documentació que funciona.
