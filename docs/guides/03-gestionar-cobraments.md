# Guia 3 · Gestionar els cobraments

Objectiu: del document comptable fins als diners al banc, amb domiciliació SEPA.
Freqüència: mensual (acollida i extraescolars) i anual (quotes). Mòduls:
[afa_sepa](../../afa_sepa/README.md),
[afa_invoice_receipt](../../afa_invoice_receipt/README.md),
[afa_sepa_return_fee](../../afa_sepa_return_fee/README.md),
[afa_account_reconcile](../../afa_account_reconcile/README.md) i els OCA de
conciliació.

## 1. Generar les factures del mes

1. **AFA → Billing Runs → Monthly Service Billing** (serveis mensuals) o
   **Acollida Monthly Billing**: seleccioneu el primer dia del mes, refresqueu
   la previsualització i reviseu línies per família, tarifa de sòcia, descomptes
   i exclusions.
2. Desmarqueu el que no toqui i **Generate Draft Invoices**. Odoo agrupa per
   família, pagador, diari i mode de pagament.
3. Reviseu i **fixeu les factures** pel flux comptable normal. La data comptable
   és l'últim dia del mes facturat.

Regles completes (cancel·lacions, beques, canvi de mode de pagament):
[afa_service_subscription](../../afa_service_subscription/README.md).

## 2. Preparar la remesa SEPA

1. **AFA → Billing Runs → Prepare SEPA Collections**: seleccioneu les factures
   EUR pendents i **Check Eligibility**. Cada exclosa mostra el motiu (mandat
   inexistent o invàlid, IBAN del pagador diferent, deute en una altra remesa).
2. **Create Debit Order** obre l'ordre OCA; si un altre gestor ha reservat una
   factura mentrestant, l'assistent ho detecta i manté la resta.
3. Genereu l'XML `pain.008` i **valideu-lo contra el vostre banc abans del primer
   cobrament real**: la versió, el creditor ID i la data de cobrament demanada.

## 3. Pujar la remesa al banc

Pugeu el fitxer al banking electrònic de l'entitat. Quan marqueu l'ordre com a
**File Successfully Uploaded**, OCA registra el pagament i concilia les
factures. Compte: això passa **abans** que el banc confirmi l'adeudament. Si una
remesa conté dèbits AFA sense resoldre, no la cancel·leu.

## 4. Confirmar amb l'extracte

Importeu l'extracte del banc (CSV, N43 o CFGS; vegeu `ops/bank_sync` per a la
sincronització automàtica en mode només-lectura) i conciliau l'assentament
pendent contra el pagament de l'ordre. El filtre de partners de
[afa_account_reconcile](../../afa_account_reconcile/README.md) assegura que la
contrapartida d'una factura familiar és sempre el seu tutor de pagament.

## 5. Devolucions

Quan un dèbit torna:

1. Obriu la línia de l'ordre i feu **Record Return**: es cancel·la el pagament,
   la factura es reobre i allibera el seu deute per a una remesa futura.
   Alternativa: **Import Payment Return** amb el fitxer PAIN.002 del banc;
   les devolucions parcials, barrejades o amb comissió no es poden processar
   automàticament i cal tractar-les a part.
2. El recàrrec de devolució (4 € per defecte,
   [afa_sepa_return_fee](../../afa_sepa_return_fee/README.md)) queda pendent i
   s'afegeix com a línia sense impostos a la factura d'acollida o d'extraescolars
   següent de la mateixa família i pagador. Es revisa a
   **Invoicing → Customers → SEPA Return Fees**.
3. Odoo encola automàticament un correu per pagador que resumeix les seves
   factures tornades. Si la devolució és culpa de l'associació, cancel·leu el
   recàrrec (**Cancel Fee**) — mai no s'esborra, queda a l'històric.
4. Si el dèbit tornat era la quota anual, la condició de **sòcia queda suspesa**
   mentre aquella factura no es pagui; un pagament posterior la restaura.

Torneu a preparar la remesa de reposició quan la família hagi esmenat el mandat.

## 6. Perquè les famílies entenguin les factures

Els PDF de rebut ([afa_invoice_receipt](../../afa_invoice_receipt/README.md))
s'adapten a la intenció de pagament:

- Domiciliació amb mandat vàlid: entitat, IBAN emmascarat (últims 4 dígits) i
  data de càrrec prevista.
- Sense mandat usable: petició de les dades bancàries o transferència al compte
  de l'associació.
- Mode de transferència: sempre demana la referència (número de factura).

Perquè la transferència inclogui l'IBAN de l'associació, el compte bancari
d'empresa ha d'estar configurat a l'Odoo.

## 7. Cobraments sense SEPA

- **Transferència manual**: confirmeu el pagament des de la factura i conciliau
  amb l'extracte. Per a la botiga web, el flux és el de
  [afa_apparel_shop](../../afa_apparel_shop/README.md): una comanda es considera
  pagada quan les seves factures fixades estan cobertes, o quan les transaccions
  en línia cobreixen el total.
- **Pagament en efectiu o per un altre concepte**: registre comptable normal amb
  el diari corresponent; no cal cap assistència AFA.

## 8. Tancament mensual

1. Totes les factures del mes, fixades i conciliades.
2. Cap remesa amb línies sense resoldre (upload ≠ confirmació bancària).
3. Recàrrecs pendents de revisar (`SEPA Return Fees → Pending`).
4. Arxiu: els PDF de rebut queden als xerrats de cada factura; el banc us dona
   el justificant de la remesa.
