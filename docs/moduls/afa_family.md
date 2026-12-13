# Famílies de l'AFA (`afa_family`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_family/README.md), que es manté sincronitzat
> amb el codi.

S'instal·la sobre Odoo 19 Community amb `base` i `contacts`; no cal cap mòdul
de comptabilitat. Atorga el grup **Gestor/a de famílies de l'AFA** a les
persones que gestionen les famílies. El menú Famílies conté vistes de llista i
de formulari amb les seccions de tutors i d'alumnes. El botó Membres obre els
Contactes filtrats a la família actual. Els gestors també poden assignar el rol
familiar i la pertinença a una família des del formulari d'un contacte. Des de
les pestanyes Tutors i Alumnes, els gestors poden fer servir **Afegeix
existents** per vincular-hi un o més contactes sense assignar sense duplicar
cap empresa.

Cada contacte com a màxim una família AFA i un rol (`guardian` o `student`).
Una família pot tenir diversos tutors i alumnes. El tutor de facturació es pot
marcar a la línia de la pestanya de tutors (també mentre es crea la família,
sense desar primer), o seleccionar al camp Tutor/a de facturació quan el tutor
és un contacte existent sense assignar; en ambdós casos el tutor queda
vinculat a la família com a pagador. Un cop creada, el pagador es canvia
marcant un altre tutor de la família o en seleccionant un que ja hi estigui
vinculat. Moure, degradar o esborrar el pagador actual es rebutja fins que se
n'triï un de substitut. Aquest vincle no utilitza mai `res.partner.parent_id` i
no duplica contactes.

Els contactes amb rol d'alumne queden exclosos de les cerques generals de
Contactes i de les lectures directes per a qui no sigui gestor, mitjançant una
regla de registre global basada en un marcador tècnic d'alumnat emmagatzemat.
Els camps de vincle familiar i de rol estan restringits als gestors a nivell de
camp i de mutació; els contactes no relacionats segueixen disponibles amb els
permisos habituals de Contactes. A Contactes, els gestors poden mostrar la
columna Rol familiar de l'AFA; les columnes de curs i d'estat de soci efectiu
les aporten els seus respectius mòduls. Aquests camps de l'AFA romanen ocults a
qui no sigui gestor. La regla tracta tots els contactes amb rol d'alumne com a
privats perquè aquest mòdul no desa cap edat ni marcador de menor d'edat. Els
gestors sí que poden llegir i mantenir tots els contactes de la família. Només
els gestors poden esborrar membres d'una família. El grup de gestors atorga
accés directe als Contactes; no implica el grup més ampli Contactes/Creació ni
canvia els permisos de Contactes de qui no és gestor.

`billing_partner_id` identifica el destinatari previst per a les factures
**futures**; aquest mòdul no canvia el destinatari de cap factura ja emesa. Les
factures emeses conserven el contacte registrat. La creació i la
integració de factures queda fora de l'abast d'aquest mòdul autònom; el mòdul
opcional [`afa_membership`](../../afa_membership/README.md) proporciona el flux de
quota integrat amb comptabilitat. La prova de regressió comprova que canviar el
pagador de la família no altera una referència de contacte capturada prèviament;
no exercita `account.move` perquè aquest mòdul, deliberadament, no depèn d'`account`.

## Contactes de demostració ficticis

Instal·lar amb les dades de demostració activades afegeix les famílies
d'exemple Serra i Puig. Cadascuna té dos contactes de tutor, dos d'alumne i un
tutor pagador designat. No conté noms, adreces ni dades de contacte reals. El
contacte pagador es crea primer sense assignar; en crear la família s'hi
vincula aquest contacte existent, i després s'hi vinculen la resta de tutors i
alumnes. Els registres són a la llista `demo` del manifest, de manera que les
instal·lacions només-de-dades habituals no els inclouen. Consulta el README
principal per a la comanda de proves aïllada amb Odoo 19.
