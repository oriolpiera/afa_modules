# AFA WhatsApp Templates

Configurable WhatsApp message templates for the Cybrosys
`whatsapp_mail_messaging` vendor module (installed in production from
`/opt/afa/.cybro-whatsapp`, see `PATCH_AFA.md` there).

The vendor module prefills the WhatsApp wizard with a hard-coded English
message unless the company template is set. This module makes that company
template dynamic: set it in **Settings → General → Whatsapp → Message
Template** and it will be interpolated per record before opening the wizard.

## Placeholders

| Token          | Value                                                         |
|----------------|---------------------------------------------------------------|
| `%(nom)s`      | Partner display name                                          |
| `%(empresa)s`  | Company name                                                  |
| `%(numero)s`   | Invoice/SO number (joined for multi actions)                  |
| `%(import)s`   | Amount total, formatted with the document currency            |
| `%(referencia)s` | Invoice payment reference, or document number for sales     |
| `%(data)s`     | Invoice date (`invoice_date`, fallback accounting date; order date for SOs) |
| `%(iban_empresa)s` | First bank account (IBAN) registered for the company      |

Example template:

```text
Hola %(nom)s, aquí tens la factura %(numero)s per import %(import)s de %(empresa)s.
Si us plau, fes servir la referència %(referencia)s per al pagament.
```

Notes:

- Only the seven known tokens are replaced; stray `%` signs and unknown
  tokens (e.g. `%(secret)s`) are left untouched and never crash.
- With an empty template the upstream English default still applies.
- The same logic applies to single and multi (mass) actions on both
  `account.move` and `sale.order`.
