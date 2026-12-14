# Condició de soci/a de l'AFA (`afa_membership`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_membership/README.md), que es manté sincronitzat
> amb el codi.

`afa_membership` afegeix a Odoo 19 Community una intenció de fer-se soci/a
persistent per a la família, els cursos escolars de juliol a juny i les factures
de la quota per família i període. Depèn de `afa_family`, `account` i `product`;
`afa_family` es pot seguir instal·lant tot sol.

## Flux de treball del gestor/a

1. Instal·leu els dos mòduls i atorgueu el grup **Gestor/a de famílies de
   l'AFA** a les persones que gestionen les famílies. També cal accés de
   comptabilitat per crear, publicar i conciliar factures; ser només gestor de
   famílies no atorga accés de comptabilitat.
2. Creeu un curs escolar a **AFA → Configuració → Cursos escolars**. Per
   exemple, el **2026/27** va del **2026-07-01** fins al **2027-06-30**, tots
   dos inclosos.
3. Creeu una **Vinculació de la família al període** per a aquell curs. Trieu un
   producte de la quota vendable amb un preu positiu i seleccioneu **Crea la
   factura de la quota**. La factura de la quota es divideix en una línia base
   (una unitat del producte de la quota) i una línia de recàrrec per a cada
   alumne actiu a partir del segon, amb el preu que dona l'opcional **Producte
   d'infant addicional**. Configureu tots dos productes amb periodicitat anual
   per aplicar les tarifes escalonades (per exemple, 35 € de base més 10 € per
   infant addicional). Quan la família té més d'un alumne actiu, cal configurar
   un producte d'infant addicional abans de facturar. La promoció escolar
   arxiva els alumnes que han graduat i deixen de comptar. L'import és una
   fotografia feta en crear la factura; els canvis posteriors de la família no
   recalculen mai el preu d'una factura de la quota ja emesa. El tutor/a de
   facturació seleccionat es converteix en el destinatari de la factura en el
   moment de crear-la; els canvis posteriors del pagador de la família no
   reescriuen aquesta factura. Només una factura no cancel·lada té validesa per
   a cada vinculació. Una factura cancel·lada es manté vinculada com a
   historial i es pot substituir des del formulari de la vinculació.
4. Marqueu **Té la intenció de fer-se soci/a** a la família. Aquesta elecció
   persistent fa que la família sigui sòcia a tots els efectes de tarifació i
   facturació de l'AFA abans que la quota anual estigui facturada o pagada. Una
   domiciliació SEPA retornada suspèn la condició de soci/a mentre aquella
   factura de la quota continuï impagada, encara que se superin cursos
   escolars; pagar-la correctament més endavant restaura la condició de soci/a
   sense desmarcar l'indicador de la família. Un abonament de client publicat
   que reverteix la factura actual de la quota també revoca la condició de
   soci/a, encara que l'Odoo continuï mostrant la factura original com a `paid`;
   els abonaments en esborrany, els cancel·lats i els que no hi estan
   relacionats no ho fan. Les devolucions de factures de cursos o de serveis no
   afecten la condició de soci/a.

L'**Estat de l'enllaç amb la factura** de la vinculació continua sent un estat
del flux de pagament, separat de la condició de soci/a efectiva de la família:
`pending` abans del curs o mentre la quota no està pagada, `active` quan la
seva factura pagada el qualifica durant el curs, `expired` després del 30 de
juny i `canceled` quan la vinculació s'arxiva. Els valors Vàlid des de i Vàlid
fins al provenen del seu curs escolar i no es poden editar a la vinculació.
Arxivar-la és una operació administrativa; una vinculació arxivada no compta
mai com a idoneïtat de factura. Les vinculacions arxivades segueixen visibles a
**AFA → Soci/es → Vinculacions de la família als períodes** perquè els gestors en puguin
inspeccionar l'estat de cancel·lació. El formulari de la família mostra el curs
escolar actual i la referència de la factura de la quota (no un enllaç a un
registre comptable que els gestors només de famílies no poden obrir). Només els
gestors de famílies de l'AFA poden canviar la intenció i l'estat derivat.
Contactes inclou una columna **Soci/a de l'AFA** només de lectura per als
gestors de famílies; reflecteix la condició de soci/a efectiva de la família del
contacte i no és un valor de soci/a independent per a cada contacte. Feu servir
el filtre **Té la intenció de fer-se soci/a** a la llista Famílies quan
prepareu el cobrament de la quota anual.

En actualitzar des del mode anterior basat en factures, les famílies amb la
quota pagada que compleixen els requisits actuals es marquen automàticament amb
la intenció de seguir sent sòcies. Un gestor/a de famílies de l'AFA pot revisar
i marcar les altres famílies.

## Proves locals

Utilitzeu l'entorn aïllat d'Odoo 19 del [README del
repositori](../../README.md). Trieu un **nom de base de dades nou i sense
utilitzar** per a cada instal·lació de proves; no reutilitzeu mai una base de
dades en ús a la interfície:

```sh
docker compose -f compose.test.yaml run --rm -e AFA_EXPECT_DEMO=1 odoo -d afa_membership_fresh_example -i afa_family,afa_membership --with-demo --test-enable --test-tags /afa_family,/afa_membership --stop-after-init --log-level=test --db_host=db --db_user=odoo --db_password=odoo
```

Reviseu el resum de `odoo.tests.result` per confirmar que no hi ha cap fallada
ni error, i verifiqueu que les classes de proves de tots dos mòduls s'han
iniciat. L'Odoo pot informar fallades de les proves sense que el codi de
sortida del procés sigui d'error. Aquest exemple local no constitueix una
evidència de la CI remota.
