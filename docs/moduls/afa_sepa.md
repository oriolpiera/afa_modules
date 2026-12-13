# Cobraments SEPA de l'AFA (`afa_sepa`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_sepa/README.md), que es manté sincronitzat
> amb el codi.

`afa_sepa` prepara **domiciliacions SEPA Core** vinculades a les famílies a
partir de factures de client en EUR ja emeses, a Odoo 19 Community. L'OCA
bank-payment genera el fitxer `pain.008` i el valida contra l'esquema XSD;
cal confirmar encara quina versió accepta el banc. El `pain.001.001.03` que
ja s'utilitza per a les transferències sortents no determina la versió de les
domiciliacions.

## Configuració

1. Instal·leu `afa_sepa` i les seves dependències OCA a partir de les
   revisions 19.0 de bank-payment i account-payment que fixa i documenta el
   README del repositori. Això inclou l'importador de devolucions de
   pagament ISO 20022 per a PAIN.002.001.03. Atorgueu a la persona operadora
   els grups **Gestor/a de famílies de l'AFA** i **Usuari/ària de
   comptabilitat**, així com accés a **Payment Orders** de l'OCA. Quan la
   facturació d'Acollida i d'activitats extraescolars és instal·lada,
   `afa_sepa_return_fee` s'instal·la automàticament com a integració de la
   recàrrec de devolució. Per registrar una devolució es requereix el grup
   **Gestor/a de comptabilitat**.
2. Configureu un diari bancari amb l'IBAN del creditor i el mètode de
   pagament d'entrada per a domiciliacions SEPA, i introduïu l'identificador
   de creditor SEPA a l'empresa o al mètode de pagament. Creeu un mètode de
   pagament d'entrada SEPA Core que faci servir aquest diari; **desactiveu
   Group Lines** perquè cada devolució es pugui traçar fins a una única
   factura.
3. Creeu un mandat SEPA Core firmat i vàlid, vinculat a un IBAN de la
   **mateixa persona que consta com a facturada a la factura**. Emet la
   factura de la quota.
4. Des de **AFA → Execucions de facturació → Prepara els cobraments SEPA**,
   seleccioneu factures i trieu **Comprova si és apte**. Les factures
   excloses mostren el motiu. **Crea l'ordre de domiciliació** obre l'ordre
   de l'OCA; confirmeu-la, genereu l'XML i pujeu-lo al banc.
   Si una altra persona operadora reserva una factura després de la
   previsualització, l'assistent mostra la nova exclusió i manté la resta de
   factures a l'ordre. Utilitzeu **Obre l'ordre de domiciliació** per
   continuar amb aquestes factures. Si la selecció de factures canvia,
   torneu a comprovar l'aptitud; l'ordre anterior continua a les ordres de
   domiciliació de l'OCA. Tornar a comprovar la mateixa selecció manté el
   vincle amb l'ordre que ja tenia preparada. Després d'una devolució,
   torneu a comprovar l'aptitud per preparar una ordre de substitució;
   l'assistent obrirà aquesta ordre nova, i no pas la que ja es va pujar.

## Provisionament de famílies

`afa_sepa` també és el propietari de la **seqüència d'alta de famílies**,
perquè una família només és cobrable quan el pagador, l'IBAN i el mandat
existeixen en l'ordre correcte. Els dos fluxos d'alta —l'assistent de
càrrega inicial de [`afa_family_import`](../../afa_family_import/README.md)
i el formulari públic d'alta amb revisió de
[`afa_membership_webform`](../../afa_membership_webform/README.md)— criden
`afa.family.afa_provision_family()` en lloc de crear els registres per si
mateixos, de manera que la seqüència té una única implementació i un tercer
camí d'alta és una cridadora d'aquesta, no una còpia.

Una sola crida proveeix una família: primer es crea o es localitza el
tutor/a de facturació i es deixa sense assignar, perquè `afa.family` vincula
el seu tutor/a de facturació només quan la família ja existeix; després la
família; després la resta de tutors i alumnes, cadascun vinculat a mesura
que es crea; després un compte bancari per a cada persona l'alta de la qual
porta un IBAN, reutilitzant el compte que ja consti en aquell contacte; i
finalment el mandat sobre el compte del pagador. L'alta concurrent de la
mateixa denominació de família, o del mateix identificador de tutor, es
serialitza amb un blocatge *advisory* d'àmbit transaccional. Una crida que
hagi d'examinar primer el nom adquireix el mateix blocatge a través
d'`afa_existing_family()`.

L'estat del mandat és una decisió de política, no una casualitat, i es nomena
segons l'evidència de què disposa cada flux:

| Evidència de l'alta | Estat del mandat | Per què |
| --- | --- | --- |
| `wet_signature` | `valid` | L'assistent de càrrega conté la data en què es va signar el mandat en paper, de manera que l'associació ja disposa d'una autorització utilitzable. |
| `electronic` | `draft` | El formulari públic registra una autorització marcada en una pàgina web. La persona amb el grup Gestor/a de famílies de l'AFA la valida un cop el banc accepta aquest procés. |

La resta d'aspectes de l'alta correspon al flux que l'ha recollida: si un
duplicat s'omet, es reporta per fila o es rebutja, i quins camps acaba
tenint el registre de contacte d'una persona. Una alta només pot establir
columnes simples del contacte —els valors relacionals es rebutgen, perquè la
cerca del tutor/a requereix permisos elevats que qualsevol ordre de compte
bancari o de categoria heretaria.

Els punts d'entrada són `@api.private`. Odoo exposa tots els mètodes de model
*públics* per RPC sense comprovar els drets d'accés, i l'accés a
`afa.family` només ho restringeix `ir.model.access`: marcar la frontera com a
privada és el que impedeix que un usuari del portal provisioni famílies. És
una interfície d'add-on a add-on, no pas del navegador.

## Famílies amb diversos IBAN de pagador

La majoria de famílies no necessiten cap configuració addicional: quan
existeix exactament un mandat utilitzable, l'assistent de cobrament el fa
servir. Per a una família amb diversos mandats vàlids, obriu la família i
afegiu-hi assignacions a **SEPA Mandates**, per empresa:

- **Per defecte** s'aplica als tipus de facturació sense una assignació
  específica.
- **Acollida** i **Activitats extraescolars** tenen prioritat sobre el valor
  per defecte per a aquelles factures.

Si un mandat assignat deixa de ser vàlid, la factura afectada queda exclosa;
l'assistent mai la redirigeix a un altre IBAN. Si hi ha diversos mandats
vàlids però la factura no té cap assignació inequívoca, l'assistent demana
configuració. Quan una família té una assignació específica per a activitats
extraescolars, la facturació mensual dels serveis separa aquests càrrecs
dels d'altres serveis. Una assignació d'Acollida es factura en una factura
pròpia. Així les factures de les famílies ordinàries es mantenen agrupades i
les de la família excepcional poden utilitzar els mandats prevists.
Qualsevol factura existent que inclogui tipus assignats a mandats diferents
s'ha de cancel·lar i tornar a facturar en factures separades abans del
cobrament.

El mòdul OCA fixat genera `pain.008.001.02` per defecte; el seu mètode de
pagament permet altres versions de `pain.008` compatibles. Abans
d'utilitzar-lo, verifiqueu amb el banc real la versió, l'identificador de
creditor, la data de cobrament sol·licitada i un fitxer d'exemple. Superar
la validació XSD de l'OCA no vol dir que el banc hagi acceptat el fitxer.

## Resultat bancari i devolucions

L'OCA emet un pagament i concilia la factura quan l'ordre es marca com a
**File Successfully Uploaded**. Això passa abans de la confirmació bancària.
Importeu l'extracte bancari d'ingressos i concilieu-hi l'assentament pendent
contra el pagament de l'ordre. Per a una domiciliació retornada, obriu la
seva línia i utilitzeu **Registra la devolució**: això cancel·la aquell
pagament, en desconcilia i en reobre la factura, i en allibera el saldo per
a una ordre futura. Importeu també l'extracte bancari de càrrecs i
concilieu-lo amb l'ingrés bancari original quan escaigui. No cancel·leu una
ordre pujada mentre contingui domiciliacions de l'AFA pendents de resoldre.
Si el banc aplica comissions, comptabilitzeu-les a part.

El registre d'una devolució de la domiciliació de la quota anual de soci/a
suspèn la condició de soci/a de la família mentre aquella factura de la
quota resti impagada. Un pagament posterior amb èxit de la mateixa factura
restaura la condició de soci/a. Les domiciliacions de cursos o de serveis
retornades no alteren la condició de soci/a.

L'assistent **Import Payment Return** de l'OCA pot llegir fitxers
PAIN.002.001.03. La importació crea una devolució en esborrany per
revisar-la; en confirmar una devolució en què cada línia coincideix amb una
domiciliació de l'AFA completa, l'AFA executa la mateixa acció **Registra la
devolució**. Això cancel·la el pagament, reobre la factura, en allibera la
reserva i n'aplica les regles de devolució per a la condició de soci/a. Les
devolucions barrejades o sense correspondència, els imports parcials i les
comissions bancàries es rebutgen per al processament de l'AFA; cal dividir
aquelles línies o gestionar-les a part. L'importador no crea cap assentament
genèric de devolució per a una devolució de l'AFA. El càrrec del banc es
comptabilitza a través de l'extracte bancari.

Un cop registrada correctament una devolució, Odoo posa a la cua un correu
per a cada pagador de factura, agrupant-hi les factures retornades
d'aquell pagador dins de la mateixa operació. El correu indica que les
factures originals tornen a estar obertes i, quan escau, que el recàrrec de
devolució apareixerà en una factura futura apta. El pagador ha de tenir una
adreça electrònica al seu registre de contacte.

El recàrrec de devolució es configura per empresa a **Configuració → AFA**
(*Returned Direct Debits*). El valor per defecte és 4,00 en la moneda de
l'empresa; posar-ho a zero desactiva els recàrrecs nous. El compte
d'ingressos de la línia del recàrrec es pot definir a la mateixa secció
—per exemple, *726000 Serveis bancaris (recuperació devolucions)*; si es
deixa buit, es fa servir el compte d'ingressos del producte SEPA Return Fee
i, si no n'hi ha, el compte per defecte del diari de facturació. L'import es
desa a cada devolució i s'afegeix com una línia separada i sense impostos a
la factura d'Acollida o d'activitats extraescolars següent que es generi per
a la mateixa família, pagador i empresa. Si una factura es cancel·la, la
recàrrec continua pendent per a una factura posterior. Les persones
comptables poden revisar els recàrrecs a **Facturació → Clients → SEPA
Return Fees**, amb els pendents mostrats per defecte. Els recàrrecs que no
s'han de cobrar —per exemple, una devolució causada per les dades bancàries
de la mateixa associació— es poden cancel·lar des del formulari de la
recàrrec amb **Cancel Fee**. Els recàrrecs cancel·lats queden fora de les
factures futures, romanen a l'historial i es poden restaurar amb **Set
Pending Again**; les persones gestores només poden modificar recàrrecs
d'empreses a què tenen accés autoritzat. Els recàrrecs són historial
auditable i no es poden suprimir; la cancel·lació és la via admesa per
desactivar-ne un. Cada formulari de recàrrec té un chatter, de manera que
les persones comptables poden comentar i documentar un recàrrec sense
sortir-ne del registre.

Cada línia conserva la factura, la família, el pagador, el mandat i l'ordre
originals. Les línies pujades romanen reservades encara que la factura es
desconciliï manualment; només **Registra la devolució** les allibera. Les
vistes de l'AFA amaguen el compte bancari del deutor a les persones que no
són gestores de comptabilitat. Les dades bancàries de les altres vistes i
descàrregues de l'OCA continuen subjectes als permisos d'accés de
comptabilitat d'Odoo.

## Verificació local

Cloneu OCA bank-payment 19.0 a `.oca-bank-payment`, a la revisió indicada al
README del repositori, i feu servir una base de dades de proves sense
utilitzar:

```sh
docker compose -f compose.test.yaml run --rm odoo -d afa_sepa_fresh_example -i afa_family,afa_membership,afa_sepa_return_fee --test-enable --test-tags /afa_sepa --stop-after-init --log-level=test --db_host=db --db_user=odoo --db_password=odoo
```

Reviseu la línia final `odoo.tests.result`; Odoo pot tornar èxit fins i tot
quan un test ha fallat. Els tests exerciseixen l'aptitud de les factures, la
validació del pagador i del mandat, la generació de l'XML, la reserva
duplicada, la concordança amb l'extracte bancari i la reobertura de la
factura quan una domiciliació és retornada.
