# Botiga de roba de l'AFA (`afa_apparel_shop`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_apparel_shop/README.md), que es manté sincronitzat
> amb el codi.

`afa_apparel_shop` afegeix una reserva d'estoc de set dies a les comandes del
lloc web pagades per transferència bancària. Fa servir les variants de producte
d'Odoo, l'aplicació Inventari, les tarifes per a socis de l'AFA existents i el
proveïdor de pagament Transferència bancària integrat. Les comandes es recullen
a l'escola amb un mètode d'enviament de recollida sense cost.

## Configuració en producció

1. Instal·leu `afa_apparel_shop`, configureu un magatzem al lloc web i activeu el
   seguiment d'estoc per als productes de roba. Desactiveu **Vendre quan no hi
   hagi estoc** perquè els clients no puguin demanar una talla que no estigui
   disponible. Establiu el mètode de reserva de les ordres de lliurament del
   magatzem com a **A la confirmació**.
2. Creeu aquests productes com a béns amb l'atribut **Mida**. Definiu el preu
   públic al producte i afegiu una regla de preu fix per a cada producte a la
   tarifa per a socis de l'AFA:

   - **Jaqueta Xandall NOU MODEL** — talles 2, 4, 6, 8, 10, 12, S, M, L;
     30 € per a socis, 35 € per a no socis.
   - **Samarreta màniga curta** — talles 3-4, 5-6, 7-8, 9-10, 11-12, S, M, L;
     12 € per a socis, 15 € per a no socis.
   - **Samarreta màniga llarga** — talles 3-4, 5-6, 7-8, 9-10, 11-12, S, M, L;
     15 € per a socis, 18 € per a no socis.

   `afa_member_pricing` aplica el preu per a socis als tutors i tutores
   identificats de famílies amb la condició de soci activa. La resta de clients
   veuen el preu per a no socis. Els preus i els productes de les dades de
   demostració del mòdul són dades de prova; creeu el catàleg real a la base de
   dades de producció.
3. Introduïu la quantitat inicial de cada talla mitjançant **Inventari →
   Operacions → Inventari físic**. Les comptitats i les correccions futures també
   s'hi poden aplicar. L'estoc es gestiona per variant, de manera que cada talla
   té el seu propi recompte disponible.
4. Configureu el proveïdor de pagament Transferència bancària amb les dades
   bancàries de l'AFA. Establiu-ne la comunicació a partir de la referència de la
   comanda de venda i indiqueu a les famílies que incloguin aquesta referència a
   l'assumpte de la transferència. Configureu per al lloc web un mètode
   d'enviament **Recollida a l'escola** sense cost i marqueu-hi **Recollida a
   l'escola (sense adreça)**, perquè el procés de pagament ofereixi primer
   l'opció de recollida i mai no demani una adreça d'entrega quan les famílies
   recullin a l'escola.
5. A **Configuració → AFA** (Notificacions de comandes), establiu **Correu de
   comanda pagada** amb l'adreça interna (o una llista separada per comes) que ha
   de rebre les comandes pagades per preparar l'entrega. Deixeu-ho buit perquè no
   s'enviï res.

## Flux de comandes i d'estoc

- En el procés de pagament, les famílies trien primer com rebran la comanda. Un
  mètode d'enviament marcat com a **Recollida a l'escola (sense adreça)** no
  demana mai una adreça d'entrega: les famílies veuen l'opció de recollida,
  confirmen i paguen sense indicar el carrer, la ciutat ni el codi postal. Les
  comandes seleccionades per a l'enviament a domicili mantenen el requeriment
  d'adreça habitual d'Odoo.

- Amb el pagament per transferència bancària, Odoo deixa la comanda en estat
  **Pressupost enviat**. Aquest mòdul reserva les variants seleccionades durant
  set dies i mostra el venciment a la comanda de venda.
- El lloc web i les altres confirmacions de comandes de venda tenen en compte les
  reserves actives del lloc web. Això evita que una altra comanda consumeixi les
  unitats retingudes i, alhora, manté el flux habitual de *backorders* d'Odoo
  quan cap reserva web hi entra en conflicte. Diverses comandes en procés de
  pagament simultani no poden reservar la mateixa unitat restant.
- Un cop conciliada la transferència bancària, l'equip confirma la comanda de
  venda. Aleshores Odoo continua amb el seu flux normal de lliurament
  d'estoc; la família recull la comanda a l'escola.
- Quan una comanda està pagada, una acció programada cada 15 minuts envia un
  correu a l'adreça interna configurada amb les línies de la comanda i un enllaç
  a la comanda, de manera que qui prepari la recollida o l'entrega rep la llista
  sense obrir Odoo. Odoo 19 no té cap estat de pagament a les comandes de venda,
  per això aquest mòdul considera una comanda pagada quan totes les factures
  emeses de la comanda estan cobrades; mentre la comanda no està facturada, es
  considera pagada un cop les transaccions en línia cobreixen el total. Cada
  comanda es notifica una sola vegada, controlat pel camp **Correu de comanda
  pagada enviat** al formulari de la comanda.
- Una acció programada horària cancel·la les comandes no pagades després del
  venciment de la reserva i en allibera les talles. Les comandes caducades no es
  poden confirmar.
- Aquesta reserva s'aplica només al proveïdor integrat Transferència bancària. Un
  futur proveïdor de pagament en línia podrà fer servir el flux normal d'Odoo de
  pagament satisfactori i confirmació d'estoc.

## Proves locals

Utilitzeu un nom de base de dades nou i reviseu el resum de proves d'Odoo, no
només el codi de sortida del procés:

```sh
docker compose -f compose.test.yaml run --rm -e AFA_EXPECT_DEMO=1 odoo -d afa_apparel_shop_fresh_example -i afa_family,afa_membership,afa_member_pricing,afa_apparel_shop --with-demo --test-enable --test-tags /afa_apparel_shop --stop-after-init --log-level=test --db_host=db --db_user=odoo --db_password=odoo
```
