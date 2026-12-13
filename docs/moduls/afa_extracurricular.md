# Activitats extraescolars (`afa_extracurricular`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_extracurricular/README.md), que es manté
> sincronitzat amb el codi.

L'equip defineix les activitats extraescolars per curs escolar, amb un període
informatiu d'inscripció, preus mensuals per a socis i per a no socis, grups,
horaris setmanals i places informatives, i inscriu els alumnes en un grup per
activitat. Aquest mòdul depèn de `afa_service_subscription` i
`afa_school_course`; reutilitza els períodes d'alta i baixa de les
inscripcions, la facturació mensual i la facturació a les famílies, i no
ofereix cap inscripció autogestionada, ni al portal ni al lloc web.

## Configuració

1. Instal·la `afa_extracurricular` i atorga a l'equip el grup **Gestor/a de
   famílies de l'AFA**.
2. Obre **AFA → Escola → Activitats extraescolars** i crea una activitat. És
   un servei mensual, per tant tria el curs escolar, el període d'execució en
   mesos sencers (per exemple, de l'1 d'octubre al 31 de maig), un producte
   vendable i els preus mensuals per a socis i per a no socis. Defineix el
   **període informatiu d'inscripció** (per exemple, del 10 al 20 de
   setembre): es mostra només a títol orientatiu i mai no bloqueja una
   inscripció.
3. Afegeix grups a la pestanya **Grups**. Dona a cada grup un nom únic dins de
   l'activitat, un nombre de places informatiu i el seu horari setmanal (dies
   de la setmana i una franja horària, per exemple dilluns i dimecres de
   12:30 a 13:30).

## Dades de demostració

Amb les dades de demostració activades, aquest mòdul crea una activitat
d'escacs fictícia per al curs escolar actual, un grup i la inscripció d'un
alumne/a, i una sessió cancel·lada amb la data d'avui i el descompte per
defecte de 5 €. Aquests registres es carreguen des de `demo/` mitjançant el
manifest del mòdul i no s'inclouen en les instal·lacions habituals.

## Inscripcions

1. Obre l'activitat i fes clic a **Inscripcions**, i després crea una
   inscripció. El servei i el domini del període d'alta venen de l'activitat, i
   el **grup** és obligatori mentre el període d'alta de l'activitat està
   obert; les regles sobre l'efecte de la pertinença pertanyen a la
   inscripció reutilitzable, no a les dates informatives de l'activitat.
2. La mateixa llista d'inscripcions també és accessible des dels formularis de
   l'**alumne/a** i de la **família** mitjançant els seus botons **Activitats
   extraescolars**. Un alumne/a pot participar en zero, una o diverses
   activitats, però només en un grup per activitat; les regles reutilitzables
   d'inscripcions de servei rebutgen dues inscripcions a la mateixa activitat.
3. Sol·licita la baixa de la inscripció com de costum. Les places informatives mai
   no bloquegen una inscripció, i els horaris que se solapen entre activitats
   es permeten i es mostren només a títol informatiu.

## Importa les inscripcions

Els gestors de famílies poden fer servir **AFA → Importació de dades →
Importa les inscripcions** per carregar un CSV amb una fila per alumne/a i
activitat. Les columnes obligatòries són `curs,nen,extraescolar,grup`;
`telefon` és opcional i es mostra només per revisar-la. Per exemple:

```csv
curs,nen,telefon,extraescolar,grup
i4,Joan,666666666,Manualitats,Dilluns 12:30
3r,Maria,555555555,Manualitats,Dilluns 13:30
i5,Marc,111111111,Circ,Dimarts 12:30
```

Els alumnes es fan coincidir per nom i curs escolar. Les activitats han de
tenir el període d'alta obert, i cada valor de grup ha de coincidir exactament
amb el nom d'un grup d'aquella activitat. Crea els alumnes, les activitats i
els grups abans d'importar; l'importador només crea inscripcions. Primer
previsualitza cada fila, informa de les coincidències ambigües o que falten i
de les inscripcions conflictives, i bloqueja la confirmació mentre quedin
errors. Una inscripció ja assignada al mateix grup s'omet. El flux
d'inscripcions existent segueix sent el responsable de les regles de família,
de període d'alta i de facturació.

## Facturació

Fes servir la revisió de facturació mensual de `afa_service_subscription`:
actualitza un mes a **AFA → Execucions de facturació → Facturació mensual dels
serveis**. Factura només els mesos dins del període d'execució de l'activitat,
usant la tarifa de soci/a de la família per a aquell mes, i genera una factura
esborrany per família i mes. Repetir la previsualització i la confirmació mai
no duplica càrrecs. El mòdul no fa el seguiment de l'assistència habitual;
només registra les sessions cancel·lades perquè el/la monitor/a no hi era
disponible.

Si `afa_sepa_return_fee` està instal·lat, els recàrrecs pendents per devolució
de domiciliació de l'AFA s'afegeixen com a línies separades sense impostos a la
següent factura de família apta.

## Sessions cancel·lades

Abans de generar les factures d'un mes, un gestor/a de famílies pot registrar
una sessió cancel·lada a la llista **Sessions cancel·lades** del seu grup.
Cada registre indica la data de la sessió i un descompte per alumne/a, per
defecte de 5 € i editable pel/a gestor/a. Un grup només pot tenir un registre
de cancel·lació per data. La data ha de caure dins del període d'execució de
l'activitat.

La facturació mensual aplica cada descompte registrat a tots els alumnes
inscrits en aquell grup per al mes de la sessió. Resta el total de descomptes
de la tarifa completa i no permet que el càrrec restant quedi per sota de 0 €;
l'excés no es conserva per a mesos següents. En les famílies amb ajut, els
imports a càrrec del Consell i de la família es recalculen a partir de la
tarifa amb descompte, d'acord amb el percentatge configurat. La
previsualització mostra la tarifa i el descompte abans que es generin les
factures.

Un cop generades les factures d'un mes, els seus registres de cancel·lació no
es poden afegir, editar ni suprimir. Les cancel·lacions tardanes s'han de
gestionar manualment; no canvien automàticament les factures existents.

## Ajuts

En un registre de família, configura com a màxim un ajut per a activitats
extraescolars per curs escolar, amb el Consell Comarcal com a entitat
finançadora, el percentatge que hi paga el Consell i el criteri de tarifa.
Tria entre la tarifa segons la condició de soci/a de la família i la tarifa de
soci/a, sigui qual sigui la seva condició real. Fer servir la tarifa de soci/a
no canvia l'estat de soci/a de la família.

La facturació mensual mostra la tarifa completa i el repartiment. Crea una
factura a la família per l'import restant i una factura separada al Consell per
a aquella família i aquell mes. Les factures al Consell fan servir el diari de
vendes de l'activitat i no se'ls assigna el mètode de pagament de domiciliació
de la família. Si es cancel·la una de les dues factures, cal cancel·lar-ne la
parella abans de regenerar el càrrec. Els registres de càrrec originals
conserven tots dos imports i la configuració de tarifa i subvenció emprada per
a aquell mes de facturació.

Executa la pila de proves d'Odoo 19 tal com es descriu al README del
repositori, incloent-hi `afa_extracurricular` a la llista d'instal·lació i
`/afa_extracurricular` a `--test-tags`.
