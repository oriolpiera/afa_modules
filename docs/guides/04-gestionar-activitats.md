# Guia 4 · Gestionar les activitats

Objectiu: el cicle de vida d'una activitat extraescolar o de qualsevol servei
mensual, des de la configuració fins a la factura i les baixes. Mòduls:
[afa_extracurricular](../../afa_extracurricular/README.md),
[afa_service_subscription](../../afa_service_subscription/README.md).

## 1. Crear l'activitat

1. **AFA → School → Extracurriculars** → nova: curs escolar, període
   d'execució en mesos sencers (p. ex. 1 d'octubre – 31 de maig), producte
   vendible i preus mensuals de sòcia i de no sòcia (sense impostos).
2. **Període informatiu d'inscripció** (p. ex. 10-20 de setembre): només
   orientatiu, no bloca cap inscripció.
3. Pestanya **Groups**: nom únic dins de l'activitat, places informatives
   (no bloquegen) i horari setmanal (dies de la setmana i franja horària).

## 2. Obrir les inscripcions

El que controla realment les altes són les **finestres d'alta i baixa** del
servei (`afa_service_subscription`): data de la petició + mes efectiu. Per
exemple: peticions de setembre amb efecte a octubre — el primer mes facturat és
octubre. Configureu-les abans de començar el termini.

## 3. Inscriure l'alumnat

### A mà
Obriu l'activitat → **Enrollments** → nova subscripció: alumne i **grup**
(obligatori mentre la finestra d'alta és oberta). Un alumne pot tenir diverses
activitats, però **un sol grup per activitat**. Les inscripcions també són
accessibles des de les fitxes de l'alumne i de la família.

### En bloc (CSV)
**AFA → Data Import → Import Enrollments**, una línia per alumne i activitat:

```csv
curs,nen,telefon,extraescolar,grup
i4,Joan,666666666,Manualitats,Dilluns 12:30
3r,Maria,555555655,Manualitats,Dilluns 13:30
i5,Marc,111111111,Circ,Dimarts 12:30
```

Els alumnes s'assignen per nom i curs; `grup` ha de coincidir exactament amb
el nom del grup. La previsualització marca els casos ambigus i els errors i no
deixa confirmar fins que no estan resolts; les inscripcions ja existents al
mateix grup s'ometen.

## 4. Baixes i canvis

- **Request Withdrawal** a la subscripció, amb la finestra de baixa oberta i el
  mes efectiu. Una baixa amb efecte a gener factura desembre, però no gener.
- Si un mes ja facturat ha de quedar anul·lat, cancel·leu la factura abans de
  registrar la baixa.
- No hi ha prorrateig: un alumne que l'1 de mes està actiu genera
  el mes sencer.

## 5. Sessions cancel·lades (descomptes)

Quan un monitor falta:

1. A la llista **Canceled Sessions** del grup, registreu la data (ha de caure
   dins del període d'execució) i el descompte per alumne (per defecte 5 €).
   Només un registre per data i grup.
2. En generar la factura mensual, el descompte s'aplica a tots els alumnes del
   grup en el mes de la sessió, amb mínim zero i sense arrossegament d'excés.
3. Un cop generada la factura del mes, els registres queden bloquejats: les
   cancel·lacions tardanes es gestionen manualment.

## 6. Beques del Consell Comarcal

A la fitxa de la família, **una beca per curs escolar** amb el patró (el
Consell), el percentatge que paga el Consell i la base de tarifa (la tarifa de
sòcia efectiva, o sempre la de sòcia sense canviar l'estatus real). La factura
mensual es divideix:

- factura a la família per la part restant, amb la seva domiciliació;
- factura al Consell per família i mes, amb el diari d'activitat i **sense** el
  mode de pagament de la família.

Si cal cancel·lar un càrrec dividit, cancel·leu **les dues factures** abans de
regenerar-lo.

## 7. Facturar el mes

Com a la [Guia 3, pas 1](03-gestionar-cobraments.md): **Monthly Service
Billing** → triar mes → revisar previsualització (tarifa, descompte,
import de família i de patró, exclusions) → esborrar el que no toqui →
generar esborranys → fixar. Repetir el procés no duplica càrrecs ja cobrats.

## 8. Final de curs i tancament

- Els alumnes que pugen de curs ho fan amb la promoció anual
  ([Guia 2, pas 2](02-preparar-un-curs-escolar.md)); els graduats surten de
  les activitats abans d'archivar-se.
- L'activitat no cal tancar-la manualment: el període d'execució en mesos
  sencers determina quins mesos es poden facturar.
- Reviseu que no queden subscripcions actives d'un curs caducat; la promoció
  les exigeix donades de baixa amb finestra vàlida.
