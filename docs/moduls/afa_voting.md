# Votació de l'AFA (`afa_voting`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_voting/README.md), que es manté sincronitzat
> amb el codi.

Votacions familiars per a Odoo 19 Community, integrades amb `afa_family`. Cada
família convidada rep una única butlleta adreçada al seu `billing_partner_id`;
les opcions i els participants queden congelats quan es publica la votació.

## Instal·lació i configuració

Instal·la `afa_voting` des d'Apps o amb la línia d'ordres d'Odoo. Depèn de
`afa_family`, `mail` i `website`. Configura el servidor de correu de sortida i
assegura't que el tutor/a de facturació de cada família participant té una
adreça electrònica. Atorga **Gestor/a de votacions de l'AFA** al personal que
crea i administra les votacions. Atorga **Usuari/ària de resultats de votacions
de l'AFA** només als usuaris interns que poden consultar els resultats
agregats. Els gestors de votacions també poden inspeccionar les invitacions i
els vots identificables.

Crea un esborrany, afegeix com a mínim dues opcions i selecciona les famílies
participants a la pestanya Participants, o obre **AFA → Famílies** i fes servir
**Afegeix a la votació** del menú **Accions** d'una llista de famílies per
seleccionar-ne diverses i triar una votació en esborrany. Defineix les hores
d'inici i de finalització i publica la votació. En publicar-la es creen les
invitacions i es posen a la cua de correu. El cron tanca les votacions obertes
un cop vencut el termini (en un marge de cinc minuts). Els gestors poden
reenviar les invitacions a les famílies pendents; cada reenviament rota la
credencial i invalida l'enllaç anterior. Si es canvia el tutor/a de facturació
mentre la votació és oberta, s'actualitza el destinatari de la invitació
pendent i se'n rota i reenvia l'enllaç. Les credencials substituïdes i les
instantànies dels destinataris es conserven a l'historial d'invitacions,
visible només per als gestors, amb l'estat revocada; només se'n desen els
hash. Una família que ja ha votat no pot tornar a votar.

## Enllaços privats i privacitat

Els enllaços d'invitació són credencials al portador: qualsevol persona que
tingui un enllaç el pot utilitzar. L'enllaç **no** verifica per si mateix la
identitat real del destinatari. Comparteix-lo només amb el tutor/a previst. Els
tokens es generen amb un generador aleatori criptogràficament segur i la taula
d'invitacions només en desa els hash SHA-256. El token al portador viatja en el
fragment de l'URL, que no s'envia a la petició HTTP; la pàgina de destí
l'elimina de la barra d'adreces i l'envia en el cos d'una petició POST perquè
no quedi als registres d'accés ni a les capçaleres de referrer. Durant el
lliurament, la cua de correu estàndard d'Odoo conté necessàriament l'enllaç
fins que el missatge s'envia i es neteja. El token no apareix mai als logs de
l'aplicació. Les pàgines públiques només mostren la butlleta i les opcions; no
revelen noms de famílies, destinataris, vots individuals ni resultats
agregats. El vot emès és definitiu i no es pot modificar, és identificable per
als gestors de votacions i només se'n permet un per família.

## Resultats i exportacions

La pestanya Resultats mostra els totals de participants i de vots, el nombre
de famílies pendents, el percentatge de participació i els recomptes i els
percentatges agregats per opció. Els gestors poden exportar un CSV amb l'estat
de participació i un CSV amb els resultats agregats. Els vots individuals i
els registres d'invitació queden restringits als gestors de votacions.

El menú de votacions es troba dins del menú **AFA**. La interfície interna
disposa de traducció al català (`ca_ES`).

## Proves

La pila de proves d'Odoo 19 del repositori es documenta al README de l'arrel.
Amb `compose.test.yaml`, executa:

```sh
docker compose -f compose.test.yaml up -d db
docker compose -f compose.test.yaml run --rm odoo -d afa_voting_test -i afa_voting --load-language=ca_ES --test-enable --test-tags /afa_voting --stop-after-init --log-level=test --db_host=db --db_user=odoo --db_password=odoo
```
