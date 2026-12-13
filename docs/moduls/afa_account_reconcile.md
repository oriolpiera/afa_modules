# Conciliació comptable de l'AFA (`afa_account_reconcile`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_account_reconcile/README.md), que es manté sincronitzat
> amb el codi.

Aquest mòdul filtra els contactes que es poden seleccionar a les línies
d'extracte bancari i a la conciliació. Manté disponibles els contactes fora de
les famílies de l'AFA (inclosos els proveïdors) i, entre els membres de cada
família, només hi permet el tutor/a de facturació designat.

El marcador emmagatzemat `afa_is_accounting_partner_eligible` és visible per als
usuaris de comptabilitat i no exposa la pertinença a una família ni els rols de
tutor/a o alumne. Els mòduls d'OCA s'estenen mitjançant vistes heretades; no se
'n modifica el codi font.

Instal·la `afa_account_reconcile` juntament amb les seves dependències per
activar el filtre. El domini del selector és una protecció a nivell
d'interfície d'usuari; no canvia els contactes assignats automàticament durant
la importació d'extractes bancaris.

Executa les proves específiques sobre una base de dades nova:

```sh
docker compose -f compose.test.yaml run --rm odoo \
  -d afa_account_reconcile_test \
  -i afa_account_reconcile \
  --test-enable --test-tags /afa_account_reconcile \
  --stop-after-init --log-level=test \
  --db_host=db --db_user=odoo --db_password=odoo
```
