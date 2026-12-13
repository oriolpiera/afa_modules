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

## Prova local en 10 minuts

Requisits: Docker Engine i Compose, i prou disc per a un parell de contenidors.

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
down -v` i torneu a executar la comanda d'instal·lació. Utilitzeu sempre un nom
de base de dades nou per a cada instal·lació de prova.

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
  `afa_membership_webform`, `afa_whatsapp`) no s'inclouen a la comanda
  anterior: requereixen configuració addicional i, en el cas de WhatsApp, el
  mòdul propietari de Cybrosys. Podeu afegir els de web a la llista `-i` per
  veure'ls.
- Els fluxos del banc (versió `pain.008` acceptada, devolucions) només es
  poden validar del tot amb una entitat bancària real en producció.
- El correu sortint no està configurat a la pila de proves: els avisos per
  correu (ordres pagades, devolucions, votacions) no arribaran fins que
  configureu un servidor SMTP.

## Si us quedeu encallats

Això és un projecte comunitari en fase de millora de la documentació: si una
secció no és clara o us falta un pas, feu-nos-ho saber obrint un
[issue](https://github.com/oriolpiera/afa_modules/issues). Cada experiència de
prova que no necessita ajuda del mantenidor és documentació que funciona.
