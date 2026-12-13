# Trimestres del curs escolar i dies no lectius (`afa_school_calendar`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_school_calendar/README.md), que es manté
> sincronitzat amb el codi.

Instal·la `afa_school_calendar` després del mòdul de socis. Afegeix als
registres existents d'**AFA → Configuració → Cursos escolars** una pestanya
**Trimestres** on el gestor/a de famílies llista els trimestres lectius
d'aquell curs escolar, per exemple:

- 1r trimestre: del 08/09/2026 al 21/12/2026
- 2n trimestre: del 08/01/2027 al 01/04/2027
- 3t trimestre: del 18/04/2027 al 20/06/2027

Els trimestres han d'encaixar dins del curs escolar (de l'1 de juliol al 30 de
juny) i no es poden solapar. Prem **Genera els dies no lectius** i tots els
dies del curs escolar que no quedin coberts per un trimestre es converteixen
en un absentisme per a tota l'empresa (`resource.calendar.leaves` sense recurs
ni calendari), de manera que les vacances d'estiu, el Nadal i la Pasqua
apareixen automàticament per a tothom. La regeneració només substitueix els
dies generats pel curs escolar; els dies sense curs escolar mai no es toquen.
Torna a prémer el botó després d'editar els trimestres o les dates del curs.
**Elimina els dies generats** esborra només els dies generats.

Els cinc o sis festius de lliure elecció de l'escola que cauen dins d'un
trimestre són manuals: obre **AFA → Escola → Dies del calendari escolar**,
crea el dia i deixa buit el camp de curs escolar. Els dies generats guarden el
curs escolar per traçabilitat i es filtren amb el filtre de cerca **Generats**.

El botó fa servir la zona horària de l'horari de feina de l'empresa per
construir franges horàries de dia sencer. Els dies generats s'apliquen a tots
els recursos de l'empresa, que és com Odoo Community modela els festius
oficials; `hr.leave.mandatory.day` no està disponible a Community.

Les regles de registre del nucli reserven l'absentisme d'empresa
(`resource_id` buit) als usuaris amb `base.group_erp_manager`, per això el
mòdul afegeix una única regla de registre que atorga aquest àmbit a
`afa_family.group_family_manager` i res més. Les regles de registre de grups
diferents es combinen amb OR, de manera que els usuaris interns corrents
conserven intacte el comportament del nucli de «modificar els recursos
propis». Les dates dels trimestres es tornen a comprovar cada vegada que
canvien les dates del curs escolar, de manera que els buits generats mai no
poden quedar fora del curs.
