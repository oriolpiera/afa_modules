# Guia 2 · Preparar un curs escolar

Objectiu: passar del curs que acaba al que comença, amb l'alumnat promocionat,
les quotes renovades i els serveis configurats. Època natural: de juny a
setembre. Mòduls: [afa_school_course](../../afa_school_course/README.md),
[afa_school_calendar](../../afa_school_calendar/README.md),
[afa_membership](../../afa_membership/README.md),
[afa_service_subscription](../../afa_service_subscription/README.md),
[afa_extracurricular](../../afa_extracurricular/README.md),
[afa_acollida](../../afa_acollida/README.md).

## 1. Crear el curs escolar nou

**AFA → Configuration → School Years**: 2027/28, de l'1 de juliol de 2027 al
30 de juny de 2028. Tots els serveis mensuals i les quotes s'agafen d'aquí.

## 2. Promocionar i graduar l'alumnat

1. Des de **juny**, obriu **AFA → School → Promote Students**, seleccioneu el
   curs que acaba i refresqueu la previsualització.
2. Reviseu la llista: cada alumne mostra el curs següent; buit = graduació.
3. Abans de confirmar, cal que cada suscripció activa de cada graduat tingui una
   **finestra de baixa vàlida oberta** (les de juny caduquen el 30 de juny). Si
   hi ha factures futures incompatibles, cancel·leu-les primer amb el flux de
   facturació mensual.
4. Confirmeu: l'assistent avança tots els alumnes actius sense excepcions,
   retira els graduats dels serveis del curs i n'archiveja el contacte. Es
   conserven la família, les factures i l'historial.

Un curs tancat no es pot promocionar dues vegades.

## 3. Preparar les quotes anuals

1. Creeu el producte de quota del nou curs (o reutilitzeu el mateix amb preu
   nou) i, si escau, el de fill addicional.
2. **AFA → Members → Family Period Links**: nou enllaç per família pel curs 2027/28 amb
   **Create Dues Invoice**; si la família té més d'un alumne actiu cal
   configurar també l'**Additional Child Product** o el botó roman ocult.
   L'import és una fotografia feta en crear la factura; canvis familiars
   posteriors no repricen factures emeses.
3. Useu el filtre **Intends to Be a Member** a la llista de famílies per veure
   quin col·lectiu de socis toca i quines cal renovar o donar de baixa.
4. Genereu i comproveu les factures de quota i, si escau, prepareu la primera
   remesa ([Guia 3](03-gestionar-cobraments.md)).

## 4. Calendari escolar i dies no lectius

1. A **AFA → Configuration → School Years**, pestanya **Terms** del curs nou:
   introduïu els trimestres oficials (p. ex. 08/09–21/12, 08/01–01/04,
   18/04–20/06). Han de cabre al curs i no solapar-se.
2. **Generate Non-Teaching Days**: tots els dies del curs sense cobertura de
   trimestre es converteixen en festius d'empresa (estiu, Nadal,
   Setmana Santa). Es pot regenerar tantes vegades com cal; només
   substitueix els dies generats per a aquest curs.
3. Les festes electives dins de trimestre (5-6 per curs) es creen a mà a
   **AFA → School → School Calendar Days** sense vincular-hi el curs escolar.

## 5. Activitats extraescolars

Per a cada activitat del nou curs
([afa_extracurricular](../../afa_extracurricular/README.md)):

1. **AFA → School → Extracurriculars**: nom, curs escolar, període d'execució en
   mesos sencers (p. ex. d'octubre a maig), producte vendible i preus de
   sòcia/no sòcia.
2. Definiu la **finestra d'alta/baixa** del servei associat: per exemple,
   peticions de setembre amb efecte a octubre.
3. Pestanya **Groups**: nom únic, places informatives i horari setmanal
   (p. ex. dilluns i dimecres 12:30-13:30).
4. Les inscripcions es faran a [Guia 4](04-gestionar-activitats.md).

## 6. Acollida

1. **AFA → Configuration → Acollida Billing Setup**: una configuració per curs
   amb el producte d'acollida, diari, mode de pagament i preus base per tram
   (per defecte 24 € el tram 1, 43 € el tram 2 i 75% per a la tarifa de
   tres setmanes).
2. Importeu el full de càlcul de quotes fixes mensuals quan l'escola el
   lliuri (`.xlsx` o CSV UTF-8), reviseu els avisos de coherència i confirmeu.
   L'Odoo no recalcula: el que diu el full és el que es factura.
   Detalls: [afa_acollida](../../afa_acollida/README.md).

## 7. Renovar el que ja funciona

- Comproveu que les **finestres d'alta i baixa** de cada servei tenen dates del
  nou curs.
- Reviseu el **recàrrec per devolució** (Settings → AFA) i la tarifa de socis si
  canvien els preus.
- Si teniu [formulari d'alta web](../../afa_membership_webform/README.md),
  actualitzeu l'etiqueta de la versió de les condicions SEPA si n'heu canviat
  els textos.

## Següent pas

[Guia 4: gestionar les activitats](04-gestionar-activitats.md) per obrir el
període d'inscripcions, i [Guia 3](03-gestionar-cobraments.md) per al cicle de
facturació i cobrament del curs.
