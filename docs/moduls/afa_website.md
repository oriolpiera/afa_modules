# Lloc web de l'AFA (`afa_website`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_website/README.md), que es manté sincronitzat
> amb el codi.

Aquest mòdul proporciona el lloc web públic de l'AFA Escola La Bòbila en català,
inclosa la pàgina d'inici, les pàgines de les comissions, el formulari de
contacte i una navegació adaptada a tots els dispositius.

## Edició del contingut del lloc web

Les pàgines XML, els menús, la imatge de marca i la personalització de la pàgina
de contacte són només dades inicials. Un cop instal·lat, utilitzeu l'editor del
lloc web d'Odoo per actualitzar els textos, les imatges i el menú. Els registres
estan marcats com a `noupdate`, de manera que actualitzar el mòdul no
sobrescriu aquestes edicions fetes a la base de dades. Les instal·lacions
existents queden protegides per la pre-migració `19.0.1.1.0`. Els canvis futurs
en el codi d'aquests registres s'han d'aplicar manualment o mitjançant una
migració deliberada.

## Desplegament en producció

1. Afegiu `afa_website` al camí d'addons d'Odoo de producció i desplieu-ne els
   fitxers, inclosos els de `static/src/img/`.
2. Comproveu que l'aplicació Lloc web d'Odoo està instal·lada i reinicieu Odoo
   perquè pugui detectar el mòdul.
3. Instal·leu `afa_website` des d'**Aplicacions**, o actualitzeu la base de dades
   durant una finestra de manteniment amb `odoo-bin -d <database> -u afa_website
   --stop-after-init`.
4. Verifiqueu la pàgina d'inici, les pàgines de les comissions, la navegació
   mòbil i el formulari de contacte. El formulari envia els missatges a
   `hola@afabobila.cat`; confirmeu que el servidor de correu de producció pot
   lliurar a aquesta adreça abans d'anunciar el lloc.
5. L'enllaç **Inicia sessió** obre `/web/login`. Quan un usuari del portal inicia
   la sessió, la capçalera mostra el seu nom i un menú de compte amb **El meu
   compte** i **Tanca la sessió**. Les capçaleres mòbils també mostren icones
   directes de compte i d'inici de sessió. Quan `website_sale` està instal·lat,
   el botó de cistella d'Odoo es manté visible a les capçaleres d'escriptori i
   mòbil, inclòs el distintiu de quantitat. Els comptes de les famílies i els
   seus drets d'accés s'han d'aprovisionar per separat; aquest mòdul no crea
   usuaris.

Les pàgines s'assignen a `website.default_website`. En bases de dades amb
diversos llocs web, reviseu l'assignació de pàgines i menús abans d'instal·lar.
