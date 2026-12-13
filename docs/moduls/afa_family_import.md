# Càrrega inicial de famílies (`afa_family_import`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_family_import/README.md), que es manté sincronitzat
> amb el codi.

Instal·la `afa_family_import` després dels mòduls de famílies, de cursos
escolars i de SEPA. Afegeix **AFA → Importació de dades → Carrega les
famílies**, un assistent accessible només als gestors de famílies que crea
famílies completes a partir d'un fitxer CSV o Excel per a la càrrega inicial del
curs escolar de l'AFA.

Baixa la plantilla CSV des de l'assistent i emplenat una **fila per persona**,
mantenint juntes les files d'una mateixa família sota el mateix `family_name`:

| Columna | Significat |
| --- | --- |
| `family_name` | Nom de la família; les files que el comparteixen formen una sola família. |
| `role` | `guardian` o `student`. |
| `is_billing` | `true` al/la tutor/a que paga la quota. |
| `membership_intent` | `true` o `false` opcional a la fila del tutor/a de facturació; buit significa `false`. |
| `name` | Nom de la persona. |
| `email`, `phone` | Dades de contacte, opcionals. |
| `course` | Nom del curs escolar per als alumnes; el curs ja ha d'existir. |
| `iban` | IBAN d'aquesta persona, opcional. |
| `mandate_date` | Data de signatura SEPA, `YYYY-MM-DD`, del tutor/a de facturació. |

Els encapçalaments es comparen ignorant majúscules, minúscules i espais, i una
columna que apareix dues vegades es rebutja en lloc de sobreescriure-la
silenciosament. La columna `membership_intent` és opcional, de manera que els
fitxers més antics segueixen sent vàlids. Cal emplenar-la només a la fila del
tutor/a de facturació; a la resta de files cal deixar-la buida. Cada família
nova es configura mitjançant la seqüència d'alta compartida de
[`afa_sepa`](../../afa_sepa/README.md#family-provisioning): primer el tutor/a de
facturació, després la família vinculada amb la intenció de fer-se soci/a
seleccionada, després la resta de tutors i alumnes amb el seu curs, després un
compte bancari per a cada fila que porta un IBAN i, per al tutor/a de
facturació, un mandat recurrent SEPA Core. El mandat es crea **vàlid**, perquè
la columna `mandate_date` conté la data en què es va signar l'autorització en
paper —a diferència del formulari públic, el mandat del qual comença com a
esborrany.

El botó **Carrega el fitxer** només valida i previsualitza: cada fila rebutjada
mostra el motiu i encara no s'ha escrit res. Una família necessita com a mínim
un tutor/a i com a màxim un tutor/a de facturació; en una família amb un únic
tutor/a i sense cap marcador, aquest queda designat automàticament. Un alumne
ha de portar un curs i només els alumnes en poden portar, els IBAN es verifiquen
amb la suma de verificació mod-97 de la norma ISO 13616 i la data del mandat no
pot ser futura. Desmarca **Crea mandats SEPA** per emmagatzemar els IBAN sense
generar mandats.

**Confirma la importació** crea cada família dins del seu propi punt de
desament: una família que falla es desfà i es reporta, mentre que la resta
s'importen igualment. L'assistent roman obert sempre que almenys una família ha
fallat, de manera que els motius es mantenen a la pantalla; només es tanca quan
totes les famílies hi són. Una família el nom de la qual ja existeix, incloses
les famílies arxivades, s'omet, de manera que tornar a passar el mateix fitxer
no duplica mai famílies, persones, comptes bancaris ni mandats. Dos assistents
que confirmen el mateix nom de família alhora es serialitzen, de manera que cap
dels dos el pot crear dues vegades.
