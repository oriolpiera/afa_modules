# Quotes fixes d'acollida (`afa_acollida`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_acollida/README.md), que es manté sincronitzat
> amb el codi.

Importa a Odoo el full de càlcul de quotes fixes que l'AFA ja utilitza, i
revisa i factura l'import importat per a cada alumne/a i cada mes. Odoo no
recalcula la quota.

## Procediment ràpid

1. Instal·la `afa_acollida` i atorga als operadors el grup **Gestor/a de
   famílies de l'AFA**.
2. A **AFA → Configuració → Configuració de la facturació d'acollida**, crea
   una configuració per al curs escolar. Selecciona-hi el període del curs
   escolar, un producte d'acollida vendable, el diari de vendes, el mètode de
   pagament d'entrada i l'empresa. Defineix el preu base per tram per a aquell
   any (valors per defecte: Tram 1 = 24, Tram 2 = 43); l'importador valida els
   imports del full de càlcul contra aquests valors i la tarifa de tres
   setmanes (el 75 % del preu base).
3. Obre **Importa les quotes fixes**, selecciona la configuració, carrega el
   full de càlcul `.xlsx` actual o un `.csv` en UTF-8 i en previsualitza el
   contingut. Confirma-ho un cop resolts els errors de les files.
4. A **AFA → Execucions de facturació → Facturació mensual d'acollida**,
   selecciona el primer dia d'un mes, actualitza la previsualització i genera
   les factures esborrany.

## Camps del full de càlcul

L'importador espera una fila per alumne/a amb aquestes columnes:

| Columna | Ús |
| --- | --- |
| `Alumne` | Nom de l'alumne/a, que es confronta amb el curs de més avall. |
| `PARE` | Es mostra per revisar-lo; el tutor/a de facturació de la família configurat a Odoo continua sent el pagador. |
| `Curs` | Curs escolar, que serveix per desambiguar alumnes amb el mateix nom. |
| `TRAM`, `HORES/SETMANA` | Detalls de la tarifa importada que serveixen per als avisos, no per al càlcul de la quota. |
| `IMPORT/MES` | Referència de la tarifa base: 24 € per al primer tram (fins a 5 hores/setmana), 43 € per al segon (més de 5 hores/setmana). |
| De `SETEMBRE` a `JUNY` | Imports mensuals finals a facturar. Una cel·la buida no genera cap càrrec. |

Les capçaleres ignoren majúscules i accents. Les cel·les dels XLSX poden
contenir números o valors amb format de moneda; el CSV accepta imports
localitzats com ara `24,00 €` i els separadors habituals de coma, punt i coma
o tabulador. Els valors d'hores setmanals com ara `3.45` i `5:00`
s'interpreten com a hores i minuts per a les comprovacions de coherència.

Les cel·les mensuals són determinants. Odoo mostra un avís no bloquejant quan
les hores, el tram, l'import base o un import mensual no coincideixen amb els
valors de tarifa esperats. L'operador pot confirmar igualment aquestes files.
Cal resoldre, abans de confirmar, els alumnes que falten o que són ambigus,
els imports no vàlids, les files duplicades i els conflictes amb un import ja
importat per al mateix alumne/a i mes.

## Facturació i historial

- Els càrrecs importats es desen per configuració de curs escolar, alumne/a i
  mes.
- Si es torna a importar un import sense canvis, s'omet; mai no crea un càrrec
  duplicat.
- Les factures esborrany s'agrupen per família, mes, diari i mètode de
  pagament, d'acord amb l'agrupació existent de les factures de servei
  mensual. Els càrrecs d'acollida i els d'altres serveis mensuals poden
  compartir la mateixa factura esborrany de la família.
- Si `afa_sepa_return_fee` està instal·lat, els recàrrecs pendents per
  devolució de domiciliació de l'AFA s'afegeixen com a línies separades sense
  impostos a la següent factura de família apta.
- Les factures es generen com a esborranys per a la revisió i l'emissió
  comptables habituals.
- La data de la factura és el dia que es genera l'esborrany; la data comptable
  és l'últim dia del mes facturat.
- Si es cancel·la una factura, en conserva l'historial de càrrecs i desactiva
  aquests càrrecs. Torna a importar el full de càlcul per crear càrrecs
  substitutius per a un mes cancel·lat.

Aquest mòdul cobreix només els usuaris fixes. L'assistència esporàdica i el
seu cobrament queden fora d'abast. Els fitxers `.xls` no són compatibles; desa
el full de càlcul com a `.xlsx` o exporta'l com a CSV en UTF-8.

Executa la pila de proves d'Odoo 19 tal com es descriu al README del
repositori, incloent-hi `afa_acollida` a la llista d'instal·lació i
`/afa_acollida` a `--test-tags`.
