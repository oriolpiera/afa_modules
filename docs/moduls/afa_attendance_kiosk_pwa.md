# Kiosk d'assistència PWA (`afa_attendance_kiosk_pwa`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_attendance_kiosk_pwa/README.rst), que es manté
> sincronitzat amb el codi.

Afegeix un manifest d'aplicació web a la ruta del kiosk d'assistència d'Odoo
19. El manifest s'ajusta al token del kiosk de l'empresa actual, arrenca
directament en aquell kiosk i utilitza el mode de visualització autònom per
amagar les barres d'adreces i de navegació de Chrome. L'aplicació necessita una
connexió de xarxa; no desa en memòria cau les accions d'assistència.

## Instal·lació

Instal·la el mòdul `afa_attendance_kiosk_pwa` a la base de dades d'Odoo. Depèn
del mòdul `hr_attendance` d'Odoo. A la pila de proves d'aquest repositori,
instal·la'l i executa-ne les proves amb:

```sh
docker compose -f compose.test.yaml run --rm odoo -d afa_kiosk_pwa_test \
  -i hr_attendance,afa_attendance_kiosk_pwa --test-enable \
  --test-tags /afa_attendance_kiosk_pwa --stop-after-init --log-level=test \
  --db_host=db --db_user=odoo --db_password=odoo
```

## Instal·lació a Android

1. Obre la URL del kiosk d'assistència de l'empresa a Chrome.
2. Al menú de Chrome, tria **Instal·la l'aplicació** o **Afegeix a la pantalla
   d'inici**.
3. Obre la nova icona d'Assistència des de la pantalla d'inici. S'obre en una
   finestra autònoma, sense la barra d'adreces ni els controls de navegació del
   navegador.

Per a una base de dades Odoo existent, desplega el codi del mòdul al camí
d'addons configurat, reinicia Odoo, actualitza la llista d'Apps i instal·la
`afa_attendance_kiosk_pwa`.

Si Chrome havia creat abans una drecera normal, elimina-la i torna a afegir
l'aplicació després d'instal·lar o actualitzar aquest mòdul. La URL del kiosk
conté el token d'accés; mantingues-lo en privat i regenera'l a la configuració
d'Assistència si queda exposat.

Això no bloqueja la tauleta sencera: els usuaris poden sortir de la PWA i fer
servir altres aplicacions.
