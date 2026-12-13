# Rebuts de factura de l'AFA (`afa_invoice_receipt`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_invoice_receipt/README.md), que es manté sincronitzat
> amb el codi.

Els PDF de les factures de client mantenen l'acció d'informe estàndard d'Odoo i
l'adjunt del correu, però presenten les factures emeses com a rebuts.
Mostren una única data d'emissió i, si hi ha un pagament, la seva data.
S'ometen les altres dates i els altres desglossaments de factura, venciment,
lliurament i impostos. Això no altera les dades comptables ni fiscals de la
factura.

El redactat segueix la intenció de pagament de la factura. Les factures
previstes per a domiciliació SEPA (un mètode de pagament de tipus domiciliació,
un mandat a la factura o cap mètode de pagament) mostren instruccions de
domiciliació: per a un mandat SEPA Core vàlid, el PDF i el correu mostren el nom
del banc del pagador (quan està configurat) i un IBAN emmascarat amb només els
quatre últims caràcters; sense un mandat utilitzable, demanen al pagador que
faciliti les dades bancàries o que faci una transferència al compte bancari de
l'empresa.

Les factures el mètode de pagament de les quals no és una domiciliació, com una
transferència manual rebuda, demanen sempre una transferència amb el número de
factura com a referència, fins i tot quan el pagador encara té un mandat SEPA
vàlid registrat. L'IBAN de la transferència s'obté de la factura quan apunta a un
compte bancari de l'empresa; en cas contrari, s'obté de l'IBAN de l'empresa
configurat a Odoo.

Instal·la o actualitza aquest mòdul juntament amb la seva dependència
`afa_sepa`. Cal que el compte bancari de l'empresa en producció estigui
configurat a Odoo perquè les instruccions de transferència n'incorporin l'IBAN.
