# Dades personals i menors

El programari gestiona dades de **menors d'edat** (alumnes), famílies,
adreces, correus, telèfons, DNI, dates de naixement, **comptes bancaris
(IBAN)**, mandats de domiciliació i historial de pagaments. Aquest document no
és assessorament jurídic: és el mapa de quines dades tracta el sistema, quines
salvaguardes incorpora el codi i què és responsabilitat de cada AFA.

**La responsabilitat legal és de l'associació.** Que el programari apliqui
controls tècnics no equival, per si sol, al compliment del RGPD, la LOPDGDD ni
la resta de normativa. Cada AFA, com a responsable del tractament, ha de fer el
seu anàlisi de risc, el registre d'activitats de tractament, informar les
famílies i formalitzar els contractes amb els encarregats (hosting, correu,
gestoria). Si les dades les gestiona un tercer, també cal el contracte
d'encarregat de tractament amb qui administra el servidor.

## Quines dades hi ha al sistema

| Dada | On | Nota |
| --- | --- | --- |
| Nom, correu, telèfon, DNI de tutors | Contactes (`afa_family`) | El DNI s'usa per deduplicar altes web |
| Nom i data de naixement d'alumnes | Contactes amb rol `student` | Menors: màxima protecció |
| Adreces i curs escolar | Contactes / famílies | |
| IBAN i titular | Comptes bancaris de contacte | Només per a factures i mandats |
| Mandats SEPA (data, signatura, estat) | `afa_sepa` / OCA | Evidència de l'autorització |
| Factures i rebuts | Comptabilitat d'Odoo | Històric legal |
| Sol·licituds web (DNI, naixements, IBAN) | `afa_membership_webform` | Només visible per als gestors |
| Vots emesos i convidats | `afa_voting` | Testimonis d'enllaços, només hash |

## Salvaguardes ja incorporades al codi

- **Regles de registre i de camp**: els contactes amb rol d'alumne queden exclosos
  de les cerques de contactes per a qui no és gestor; els camps familiars i de
  rol només són visibles i modificables pel grup **AFA Family Manager**.
- **Mascarejat d'IBAN**: els rebuts de factura (`afa_invoice_receipt`) mostren
  només els últims 4 caràcters de l'IBAN del pagador; les dades bancàries dels
  deutors a les vistes OCA queden amagades a qui no és responsable comptable.
- **Auditoria de devolucions**: els recàrrecs per devolució no es poden esborrar,
  només cancel·lar, i cadascun conserva la família, la factura d'origen, el
  mandat i la remesa.
- **Votacions**: els testimonis dels enllaços d'invitació es desen amb SHA-256,
  el token viatja al fragment de la URL (no als logs) i cada vot és final i
  anònim a la vista pública.
- **Formulari web**: validació al servidor, CSRF actiu, honeypot, límit de 20
  alumnes per tramesa, i cap dada bancària en notificacions; les altes queden
  pendents de revisió humana abans de crear contactes ni mandats.
- **Separació d'entorns**: les dades de demostració són fictícies i no es
  carreguen en instal·lacions sense `--with-demo`; les vistes prèvies dels
  PR només han de contenir dades sintètiques.

## Responsabilitats de l'administrador

1. **Accessos**: assigneu **AFA Family Manager** i accessos comptables al mínim
   de persones de la junta; desactiveu usuaris que marxen. La configuració per
   defecte d'Odoo és massa permissiva: reviseu els grups.
2. **Contrasenyes i 2FA**: activeu l'autenticació en dos passos per a comptes
   administradors i canvieu qualsevol credencial per defecte.
3. **HTTPS obligatori**: sense TLS (Caddy ho fa sol) no hi ha garantia en trànsit
   de DNI, IBAN ni sessions.
4. **Correu**: les notificacions no haurien d'incloure dades financeres;
   presteu atenció especial al correu del formulari d'alta i a l'avís de
   devolució, que toquen dades sensibles.
5. **Còpies de seguretat**: xifrades i fora del servidor, amb proves de
   restauració periòdiques (contenen totes les dades anteriors).
6. **Retenció i supressió**: definieu per contracte intern durant quant de temps
   es conserven dades de famílies que marxen (l'obligació comptable-fiscal és el
   límit real, típicament 5-6 anys) i com s'archiveen o s'esborren la resta.
   Archivar no esborra.
7. **Base legal i informació**: informeu els tutors del tractament de dades a
   l'alta (el formulari web recull l'autorització SEPA electrònica amb versió i
   marca de temps; el text l'ha d'acceptar el vostre banc).
8. **Incidents**: teniu un protocol de 72 h per a la notificació de violacions de
   seguretat a l'AEPD.

## Límits coneguts del programari

- No hi ha un camp estructurat d'edat ni de menors d'edat: el sistema tracta
  **tots** els contactes amb rol d'alumne com a protegits, però no diferencia
  majors d'edat.
- No hi ha esborrat en cascada ni "dret a l'oblit" automatitzat:
  l'anonimització cal fer-la manualment i tenint en compte les obligacions
  comptables.
- El registre d'auditoria és el de l'Odoo Community (logs de camp); no és un
  registre forense complet.
