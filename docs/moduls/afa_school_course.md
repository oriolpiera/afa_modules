# Cursos escolars i promoció de final de curs (`afa_school_course`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_school_course/README.md), que es manté
> sincronitzat amb el codi.

Instal·leu `afa_school_course` després dels mòduls de famílies, de condició de
soci/a i de serveis mensuals. Un gestor/a de famílies de l'AFA defineix els
cursos a **AFA → Escola → Cursos escolars**. Atorgueu a cada curs una seqüència
distinta i seleccioneu-ne el curs següent; deixeu l'últim curs sense curs
següent.
Assigneu un curs a cada alumne actiu des del contacte de l'alumne/a o des del
formulari de la família.

Per a l'escala habitual, obriu **AFA → Escola → Configuració ràpida dels
cursos**, marqueu Educació infantil (i3, i4, i5), Educació primària (de 1r a
6è) i Educació secundària (de 1r a 4t d'ESO), i confirmeu. L'assistent crea els
cursos que falten, els ordena per seqüència i enllaça cada curs amb el
següent, també als límits d'etapa quan se'n selecciona més d'una (i5 → 1r i
6è → 1r ESO). L'últim curs de l'última etapa seleccionada no tindrà curs següent
i, per tant, indicarà la graduació. Es mantindrà qualsevol curs següent ja
configurat. No es modificaran els cursos existents: només es crearan els que
falten i s'ompliran els cursos següents buids; l'assistent es nega a executar-se
si cal canviar una seqüència o un enllaç existent, i també si el resultat
deixaria els cursos en més d'una escala. Seleccioneu, juntament amb
les etapes noves, aquelles que continuen els cursos existents.

A partir de juny, obriu **AFA → Escola → Promociona els alumnes**, seleccioneu
el curs escolar que acaba o que acaba de finalitzar i actualitzeu la
previsualització. L'assistent mostra tots els alumnes actius i el seu curs
següent. Un curs següent buit indica la graduació. En confirmar, tots els alumnes
actius avancen de curs sense excepcions. Els alumnes que graduen causen baixa
dels serveis d'aquest curs abans que se n'arxivi el contacte; se'n conserven la
família, les factures i l'historial d'inscripcions. Els serveis
d'altres cursos romanen sense canvis.

Configureu un període de baixa vàlid i obert per a cada inscripció d'un alumne
que gradua i encara no ha causat baixa. Si falta un període, un alumne que
gradua té una inscripció en un curs escolar posterior, un càrrec futur impedeix
una baixa o un alumne no té cap curs, la promoció sencera es rebutja.
Cancel·leu les factures futures incompatibles mitjançant el flux de facturació
de serveis existent i actualitzeu la previsualització abans de tornar-ho a
provar. Com que els períodes de baixa tanquen com a molt tard el 30 de juny,
completeu les baixes dels serveis abans que acabi el curs seleccionat. Un cop
arxivats, els alumnes que han graduat no es poden inscriure en serveis nous. Un
curs ja finalitzat no es pot promocionar dues vegades.
