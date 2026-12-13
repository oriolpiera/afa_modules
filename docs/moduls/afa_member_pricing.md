# Tarifació per a socis de l'AFA (`afa_member_pricing`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_member_pricing/README.md), que es manté
> sincronitzat amb el codi.

`afa_member_pricing` aplica les llistes de preus natives de l'Odoo a les vendes
a les famílies i a la botiga web. Depèn de `afa_membership`, `sale` i
`website_sale`. No crea productes duplicats ni substitueix el motor de regles
natiu per a producte/variant/categoria.

## Configuració

1. Activeu les llistes de preus a la configuració de Vendes i creeu una llista
   de preus per a socis i una llista de preus per a no socis en la **mateixa
   moneda** per al **mateix lloc web**. Indiqueu l'empresa de vendes a les
   dues; la llista de preus per a socis no ha de tenir ni l'opció
   **Seleccionable** ni un codi promocional. La llista de preus per a no socis
   sí que pot ser seleccionable.
2. Afegiu elements de llista de preus natius per a productes, variants,
   categories o serveis. La resta de productes fan servir el preu per defecte
   de l'Odoo.
3. A **Configuració → AFA** (Llistes de preus de les famílies), assigneu les
   dues llistes de preus a l'empresa. Cal configurar les dues juntes; una
   empresa sense configurar aplica la tarifació estàndard de l'Odoo. El tutor/a
   de facturació de la família ha d'estar vinculat a `afa.family`.

## Tarifació i procés de pagament

Un/a tutor/a identificat/da amb la condició de soci/a de la família activa rep
la llista de preus per a socis. La resta de clients i els visitants anònims
reben la llista de preus per a no socis. La família que es mostra a la comanda
de venda es deriva del client; el personal no tria una família aliena. Si es
canvia el client o la llista de preus en un pressupost obert, se'n actualitzen
les línies existents. Les comandes confirmades mantenen els preus acordats,
encara que la condició de soci/a canviï més endavant. Els preus i els
descomptes de línia acordats manualment es conserven quan es recalcula un
pressupost; les regles de descompte natives es recalculen. Si la condició de
soci/a canvia en un pressupost obert a la interfície interna, el personal ha de
seleccionar la nova llista de preus aplicable abans de confirmar-lo. La
confirmació refusa una tarifa de soci/a desactualitzada en lloc de canviar la
comanda acordada sense avisar.

El lloc web fa servir la mateixa llista de preus assignada a les pàgines de
producte i als carros. La llista de preus per a socis no es pot seleccionar ni
amb el selector públic ni a través del punt d'accés dels codis promocionals. Si
es reobre un car, es recalcula si ha canviat la idoneïtat. La passarel·la de
pagament rebutja un car desactualitzat abans de crear cap transacció: cal
tornar al car per revisar el preu nou. La condició de soci/a es comprova en
aquests punts de control, no a cada actualització del car.

## Verificació local

Una instal·lació **amb dades de demostració** configura llistes de preus en EUR
al lloc web per defecte i publica els tres productes de roba documentats a
[`afa_apparel_shop`](../../afa_apparel_shop/README.md), amb variants de mida
natives i regles de preu per a socis i per a no socis. Les dades de
demostració no canvien el mode de condició de soci/a ni atorguen la condició de
soci/a a les famílies de demostració; establiu la condició de soci/a segons el
flux de treball del gestor/a per veure el preu de soci/a. Aquests registres són
elements de prova, no dades de producció de producte ni d'estoc.

Utilitzeu un nom de base de dades sense utilitzar; reviseu el resum de
resultats de les proves d'Odoo, no només l'estat de sortida de la comanda:

```sh
docker compose -f compose.test.yaml run --rm -e AFA_EXPECT_DEMO=1 odoo -d afa_pricing_fresh_example -i afa_family,afa_membership,afa_member_pricing --with-demo --test-enable --test-tags /afa_member_pricing --stop-after-init --log-level=test --db_host=db --db_user=odoo --db_password=odoo
```
