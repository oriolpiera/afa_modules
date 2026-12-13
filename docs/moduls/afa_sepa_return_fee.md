# Facturació del recàrrec de devolució SEPA (`afa_sepa_return_fee`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_sepa_return_fee/README.md), que es manté sincronitzat
> amb el codi.

Quan una domiciliació SEPA de l'AFA és retornada, `afa_sepa` registra l'import de
recàrrec configurat sobre aquesta domiciliació. Si el recàrrec encara és pendent
quan la facturació d'acollida o d'activitats extraescolars genera una factura de
la família, aquest mòdul l'afegeix com una línia de factura separada, sense
impostos. La línia identifica la factura original.

L'import del recàrrec es configura per empresa a **Configuració → AFA**
(*Returned Direct Debits*). El valor per defecte és 4,00 en la moneda de
l'empresa; posar-lo a zero desactiva els recàrrecs nous. L'import es congela
en registrar la devolució, de manera que canviar la configuració no altera els
recàrrecs ja registrats.

Les persones comptables els poden revisar a **Facturació → Clients → SEPA
Return Fees**. La llista s'obre amb **Pendent** seleccionat; cal fer servir
**Invoiced** per revisar els recàrrecs ja units a una factura.

Només les factures en esborrany de la mateixa família, del mateix pagador i de
la mateixa empresa, amb data igual o posterior a la devolució, poden rebre un
recàrrec pendent. Si una factura generada es cancel·la o se suprimeix més
endavant, el seu recàrrec torna a quedar pendent per a una futura factura.

La línia de factura del recàrrec es crea explícitament sense impostos. Cal
confirmar amb el comptable de l'associació el tractament fiscal aplicable i
l'autorització per recuperar el recàrrec abans de facturar-lo a les famílies.
