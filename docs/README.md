# Documentació

Tres nivells, segons qui llegeixi:

1. **[README](../README.md)** — presentació del projecte: què gestiona,
   catàleg de mòduls i com provar-ho. Per a una junta d'AFA.
2. **Aquesta carpeta (`docs/`)** — guia d'ús per a les AFA:
   [provar](provar.md) · [instal·lació en producció](instalacio.md) ·
   [dades personals i menors](dades-personals.md) · guies de procés:
   1. [Posar en marxa una AFA](guides/01-posar-en-marxa-una-afa.md)
   2. [Preparar un curs escolar](guides/02-preparar-un-curs-escolar.md)
   3. [Gestionar els cobraments](guides/03-gestionar-cobraments.md)
   4. [Gestionar les activitats](guides/04-gestionar-activitats.md)

   I [fitxes de cada mòdul en català](moduls/): una pàgina per addon amb el
   seu abast, configuració i regles, traducció fidel del `README` tècnic.
3. **Documentació tècnica** — la fitxa de cada mòdul al seu `README`
   (abast, configuració, regles de negoci, proves) i
   [CONTRIBUTING.md](../CONTRIBUTING.md) per a desenvolupament, CI i eines.

Els contractes operatius viuen al costat de la infraestructura:
`deploy/production/README.md` (servidor de producció), `deploy/preview`
(previsualització de PRs) i `ops/bank_sync/README.md` (importació d'extractes).
