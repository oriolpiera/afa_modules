# Guia 1 · Posar en marxa una AFA

Objectiu: d'un Odoo 19 buit a una AFA preparada per facturar el primer curs.
Destinataris: la junta i qui faci d'administrador. Temps orientatiu: diverses
setmanes, perquè depèn de dades bancàries i del conveni amb el banc.

Mòduls involucrats: [afa_family](../../afa_family/README.md),
[afa_membership](../../afa_membership/README.md),
[afa_school_course](../../afa_school_course/README.md),
[afa_family_import](../../afa_family_import/README.md),
[afa_sepa](../../afa_sepa/README.md) i els productes comptables d'Odoo.

## 1. Crear l'entitat i configurar l'empresa

1. Instal·leu la pila seguint la [guia d'Instal·lació](../instalacio.md).
2. A **Settings → Companies**, el nom, el NIF i l'adreça de l'associació.
3. Activeu el **pla comptable espanyol** (`l10n_es`) amb l'assessor:
   comptes d'ingressos de quotes, d'acollida, d'activitats i de recàrrecs.
4. Creeu un **diari de vendes** (customer journal) i el **mode de pagament de
   transferència**, si la botiga o el pagament manual són rellevants.

## 2. Configurar els cursos escolars

Abans d'importar famílies cal l'escala de cursos:

1. Anem a **AFA → School → Quick Course Setup**.
2. Marqueu els nivells que imparteix la vostra escola (infantil i3-i5, primària
   1r-6è, ESO 1r-4t) i confimeu.
3. L'assistent crea els cursos, els ordena i els enllaça amb el successor
   (inclosos els salts d'etapa: i5→1r, 6è→1r d'ESO). L'últim curs sense
   successor significa graduació.

Detalls i excepcions (escales personalitzades, reordenacions):
[afa_school_course](../../afa_school_course/README.md).

## 3. Crear el curs escolar i la quota anual

1. **AFA → Configuration → School Years**: creeu el curs, p. ex. **2026/27**
   de l'1 de juliol de 2026 al 30 de juny de 2027.
2. Creeu els productes de quota: un producte base (p. ex. 35 €) i un de fill
   addicional (p. ex. 10 €), vendibles i amb el compte d'ingressos correcte.
3. **AFA → Family Period Links**: enllaceu el curs escolar amb el producte de
   quota i activeu **Create Dues Invoice**. Cada factura de quota es divideix en
   una línia base i un suplement per cada alumne actiu a partir del segon.

Les regles de condició de sòcia (intenció de fer-se sòcia, suspensió per
devolució, notes de crèdit que la revoquen) són a
[afa_membership](../../afa_membership/README.md).

## 4. Donar d'alta les famílies

Tres vies, segons el volum:

### Opció A — Importació inicial (recomanada per començar)

1. **AFA → Data Import → Load Families**: descarregueu la plantilla CSV.
2. Una línia per persona, agrupada per `family_name`: rols `guardian`/`student`,
   marca `is_billing`, intenció de sòcia, IBAN del pagador i data de signatura
   del mandat.
3. **Load File** valida sense escriure res: corregiu les files rebutjades (curs
   inexistent, IBAN invàlid, data de signatura futura).
4. **Confirm Import** crea família, contactes, compte bancari i mandat SEPA
   recurrent vàlid, cada família dins el seu punt de desament (savepoint): si
   una falla, la resta s'importen. Repetir el mateix fitxer no duplica res.

Detalls: [afa_family_import](../../afa_family_import/README.md).

### Opció B — Alta manual

Des del menú **AFA → Families** creeu la família amb el tutor de pagament (es
pot marcar a la pestanya de tutors sense desar abans) i afegiu tutors i alumnes
existents amb **Add Existing** per no duplicar contactes. Els alumnes es
creen al costat del seu curs. Base:
[afa_family](../../afa_family/README.md).

### Opció C — Altes web contínua

Si teniu el lloc web muntat, el [formulari d'alta](../../afa_membership_webform/README.md)
substitueix el Google Form: la junta revisa cada sol·licitud (DNI, IBAN,
autorització SEPA) i l'aprovació crea contactes i mandat esborrany.

## 5. Configurar la domiciliació bancària

1. **Compte creditor SEPA**: el banc us l'ha d'haver assignat. Anoteu el
   *Creditor Identifier* a l'empresa o al mode de pagament.
2. Creeu un **diari bancari** amb l'IBAN de l'associació i el mètode de
   dèbit directe SEPA, i un **mode de pagament SEPA Core** entrant amb
   **Group Lines desactivat** (així una devolució es pot lligar a una factura).
3. Comproveu amb el banc quina versió de `pain.008` accepta: el mòdul OCA fixat
   genera per defecte `pain.008.001.02`.
4. Si voleu recuperar les comissions per devolució,
   [afa_sepa_return_fee](../../afa_sepa_return_fee/README.md) afegeix el
   recàrrec (per defecte 4 €) a la següent factura de la mateixa família.

Configuració completa i verificació local:
[afa_sepa](../../afa_sepa/README.md).

## 6. Abans de facturar res

- Valideu la generació de la remesa **en una base de proves**: genereu l'XML i
  reviseu-lo (la validació XSD no significa que el banc l'accepti).
- Verifiqueu el correu sortint: els avisos de devolució i els rebuts van per
  correu i necessiten adreces vàlides a les famílies.
- Llegiu [Dades personals i menors](../dades-personals.md): esteu a punt de
  carregar DNI, IBAN i dades de menors reals.

## Següent pas

[Guia 2: preparar un curs escolar](02-preparar-un-curs-escolar.md) per a les
renovacions anuals i l'arrencada de serveis.
