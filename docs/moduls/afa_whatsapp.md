# Plantilles de WhatsApp de l'AFA (`afa_whatsapp`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_whatsapp/README.md), que es manté sincronitzat
> amb el codi.

Plantilles de missatges de WhatsApp configurables per al mòdul de proveïdor
`whatsapp_mail_messaging` de Cybrosys (instal·lat a producció des de
`/opt/afa/.cybro-whatsapp`; consulta-hi `PATCH_AFA.md`).

El mòdul de proveïdor preemplena l'assistent de WhatsApp amb un missatge en
anglès definit al codi, llevat que s'hagi definit la plantilla de l'empresa.
Aquest mòdul fa dinàmica aquesta plantilla d'empresa: defineix-la a
**Configuració → General → Whatsapp → Plantilla de missatge** i s'interolarà
per a cada registre abans d'obrir l'assistent.

## Marcadors de posició

| Token              | Valor                                                                    |
|--------------------|--------------------------------------------------------------------------|
| `%(nom)s`          | Nom mostrat del contacte                                                 |
| `%(empresa)s`      | Nom de l'empresa                                                         |
| `%(numero)s`       | Número de factura o de comanda de venda (concats en accions múltiples)  |
| `%(import)s`       | Import total, formatat amb la moneda del document                        |
| `%(referencia)s`   | Referència de pagament de la factura, o número del document a les vendes |
| `%(data)s`         | Data de la factura (`invoice_date`; si no, data comptable; data de la comanda a les comandes de venda) |
| `%(iban_empresa)s` | Primer compte bancari (IBAN) registrat per a l'empresa                   |

Exemple de plantilla:

```text
Hola %(nom)s, aquí tens la factura %(numero)s per import %(import)s de %(empresa)s.
Si us plau, fes servir la referència %(referencia)s per al pagament.
```

Notes:

- Només se substitueixen els set tokens coneguts; els signes `%` aïllats i els
  tokens desconeguts (p. ex. `%(secret)s`) es deixen tal com són i no
  provoquen mai cap fallada.
- Amb una plantilla buida continua aplicant-se el valor per defecte en anglès
  del mòdul original.
- La mateixa lògica s'aplica a les accions individuals i múltiples (massives)
  tant a `account.move` com a `sale.order`.
