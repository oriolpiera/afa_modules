# Formulari web d'alta de l'AFA (`afa_membership_webform`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_membership_webform/README.md), que es manté sincronitzat
> amb el codi.

Aquest mòdul substitueix el formulari públic de Google per un formulari al lloc
web d'Odoo i una sol·licitud d'alta com a soci/a que un/a gestor/a revisa.
Instal·leu-lo juntament amb els mòduls de l'AFA per al lloc web, les famílies,
els socis, els cursos escolars i el SEPA.

Els enviaments públics es desen com a **Pendent de revisió**. No creen cap
contacte familiar ni cap mandat fins que un/a Gestor/a de famílies de l'AFA
aprova la sol·licitud. L'aprovació executa la seqüència d'alta compartida de
[`afa_sepa`](../../afa_sepa/README.md#family-provisioning): crea o reutilitza un
tutor/a sense assignar que coincideix pel DNI, crea els contactes de la família i
de l'alumne/a, registra els cursos escolars seleccionats i, quan s'ha acceptat
una autorització SEPA, crea el compte bancari del pagador/a i un mandat SEPA
Core recurrent. El mandat es crea com a **esborrany**, perquè aquest flux només
compta amb una autorització electrònica marcada en una pàgina web; un fitxer de
càrrega que contingui un mandat en paper signat, en canvi, en genera un de
vàlid. El mandat pot cobrir la quota de soci/a i qualsevol servei d'acollida o
extraescolar contractat. Un/a gestor/a ha de validar el mandat després de
confirmar que el banc accepta el procés d'autorització electrònica. La
sol·licitud registra la marca de temps de l'autorització explícita i la versió de
les condicions. L'etiqueta de versió segellada es configura per empresa a
**Configuració → AFA** (Formulari web d'alta); actualitzeu-ne el número cada
vegada que canviïn els textos del mandat. Els enviaments rebutjats no creen cap
registre de família ni de contacte.

Configureu l'escala de cursos de l'escola a **AFA → Escola → Cursos escolars**
abans de publicar el formulari; el selector de cursos fa servir aquests
registres.

Només els gestors de famílies de l'AFA poden accedir als registres de les
sol·licituds, que inclouen el DNI, les dates de naixement de l'alumnat i els
IBAN. La ruta pública manté activa la protecció CSRF HTTP d'Odoo, valida tots els
valors enviats al servidor i mai no inclou dades bancàries a les notificacions.
Un honeypot rebutja els enviaments automàtics bàsics. Es poden afegir files
d'alumnes dinàmicament; els enviaments estan limitats a 20 alumnes per frenar les
peticions abusives.

## Dependència de la configuració del SEPA

El text d'autorització electrònica i el justificant que exigeix el banc del
creditor s'han de confirmar amb el banc abans d'utilitzar els mandats generats
per a cobraments reals. Configureu l'empresa, l'identificador de creditor, el
mètode de pagament i el diari bancari tal com es descriu a la guia de
[`afa_sepa`](../../afa_sepa/README.md).

## Proves locals

Utilitzeu una base de dades nova amb el conjunt de proves aïllat d'Odoo 19:

```sh
docker compose -f compose.test.yaml run --rm odoo -d afa_membership_webform_test -i afa_membership_webform --test-enable --test-tags /afa_membership_webform --stop-after-init --log-level=test --db_host=db --db_user=odoo --db_password=odoo
```

Reviseu el resum `odoo.tests.result` i confirmeu que les proves de les
sol·licituds i del web s'han executat. Odoo pot informar fallades en les proves
sense retornar un codi de sortida d'error del procés.
