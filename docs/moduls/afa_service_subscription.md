# Inscripcions als serveis mensuals (`afa_service_subscription`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_service_subscription/README.md), que es manté
> sincronitzat amb el codi.

El personal pot inscriure alumnes als serveis mensuals de l'AFA i revisar-ne els
càrrecs abans de crear factures de client en esborrany, agrupades per família,
mes de facturació, destinatari de la factura, diari de facturació i mètode de
pagament. Aquest mòdul és independent de la quota anual de soci/a.

## Configuració i facturació

1. Atorgueu al personal el grup **Gestor/a de famílies de l'AFA**. Generar
   factures també requereix accés de **Comptabilitat**. Instal·leu
   `afa_service_subscription`.
2. Creeu un curs escolar a **AFA → Configuració → Cursos escolars** i obriu
   **Serveis mensuals**. Seleccioneu un producte de servei vendable, les dates
   d'inici i de finalització de mesos complets, els preus mensuals per a socis
   i per a no socis (abans d'impostos), el diari de vendes i el mètode de
   pagament d'entrada. El producte o la seva categoria determina el compte
   d'ingressos de les línies de factura.
3. Afegiu períodes d'alta i de baixa amb les dates de sol·licitud i un mes
   d'aplicació. Per exemple, les sol·licituds de setembre poden tenir efecte a
   l'octubre; les sol·licituds de baixa de desembre poden tenir efecte al
   gener. Configureu les dates per a cada servei, en lloc de donar per fet que
   aquests exemples s'apliquen a tot arreu.
4. A **Inscripcions als serveis**, creeu una inscripció d'un alumne mentre el
   seu període d'alta estigui obert. Utilitzeu **Sol·licita la baixa** a la
   inscripció per seleccionar un període de baixa obert. Les dates es registren
   en el moment en què té lloc l'acció del personal. Una baixa amb efecte al
   gener factura desembre però no gener.
5. A **AFA → Execucions de facturació → Facturació mensual dels serveis**,
   seleccioneu el primer dia d'un mes i feu clic a **Actualitza la
   previsualització**. Reviseu l'alumne, el servei, la família, el pagador/a, la
   tarifa segons la condició de soci/a, la tarifa base, l'import de la família,
   l'import a càrrec de l'entitat finançadora i l'eventual motiu d'exclusió.
   Desmarqueu els càrrecs no desitjats i feu clic a **Genera les factures
   esborrany**. Reviseu i publiqueu les factures de l'Odoo com de costum.

## Regles de facturació

- Una inscripció factura un mes sencer si és activa el primer dia i el servei
  cobreix aquell mes. No hi ha prorrateig.
- Els serveis de la mateixa família, mes, destinatari de factura, diari de
  vendes i mètode de pagament comparteixen una factura en esborrany. Destinaris
  diferents o paràmetres comptables diferents generen factures de client
  separades.
- Els ajuts per a activitats extraescolars es configuren per família i curs
  escolar. L'ajut pot fer servir la tarifa segons la condició de soci/a efectiva
  o sempre la tarifa de soci/a, sense canviar l'estat de soci/a real de la
  família. El percentatge configurat és la part a càrrec del Consell; la
  factura corresponent és independent per a cada família i mes i no se li
  assigna el mètode de pagament per domiciliació de la família.
- Un càrrec d'ajut desa la tarifa seleccionada, l'estat de soci/a real, el
  percentatge, l'import de la família, l'entitat finançadora i l'import a càrrec
  d'aquesta. Aquests valors no canvien si més endavant es modifica l'ajut. En
  un càrrec dividit, cancel·leu les dues factures abans de regenerar-lo, perquè
  cap dels dos pagadors no sigui facturat dues vegades.
- Els serveis d'una mateixa factura han de pertànyer a la mateixa empresa de
  l'Odoo. La inscripció rebutja les combinacions d'empreses diferents abans que
  puguin derivar en càrrecs no facturables.
- En el mode basat en factures, la condició de soci/a es comprova en generar la
  factura a partir de la vinculació de la quota anual pagada i no revertida del
  curs escolar seleccionat; en el mode manual, es comprova el marcador actual
  de soci/a manual de la família. Un canvi posterior no altera una factura ja
  existent.
- La factura conserva el tutor/a de facturació, el preu, la decisió sobre la
  condició de soci/a i cada càrrec de servei. L'Odoo calcula els impostos a
  partir del producte i la posició fiscal configurats.
- Les factures generades utilitzen la data de generació com a data de la
  factura i l'últim dia del mes facturat com a data comptable. Les línies de
  factura identifiquen el mes del servei pel seu nom localitzat.
- Una facturació repetida omet les inscripcions ja facturades. Els càrrecs
  nous de la mateixa família, mes, diari i mètode de pagament es poden afegir a
  la seva factura en **esborrany**; un cop emesa, cancel·leu aquella factura
  abans de regenerar el grup. Les factures cancel·lades i els seus càrrecs
  originals romanen a l'historial i no es poden reobrir. La cancel·lació aplica
  les regles comptables habituals de l'Odoo; les factures pagades potser
  caldrà revertir-les i conciliar-les primer.
- Si un mes futur ja s'ha facturat, cancel·leu-ne la factura abans de registrar
  una baixa amb efecte en aquell mes o en un d'anterior.
- Les factures emeses poden canviar a un altre mètode de pagament d'entrada
  (per exemple, després d'una domiciliació retornada) mentre no estiguin totalment
  pagades, el saldo restant no formi part d'una ordre de domiciliació activa i
  cap factura germana de la mateixa família, mes, destinatari, diari i tipus de
  facturació no utilitzi ja el mètode de destí. Els diaris queden bloquejats un
  cop publicats.
- Les factures en EUR emeses i impagades es poden cobrar mitjançant
  `afa_sepa` quan el pagador/a té un mandat vàlid i es compleixen els altres
  requisits d'idoneïtat.

Cal executar l'entorn de proves d'Odoo 19 tal com es descriu al README del
repositori, amb `afa_service_subscription` inclosa a la llista d'instal·lació i
`/afa_service_subscription` a `--test-tags`.
