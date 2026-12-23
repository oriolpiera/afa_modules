# Portal de famílies (`afa_family_portal`)

> Versió en català per a les AFA. L'especificació de referència és el
> [README en anglès](../../afa_family_portal/README.md), que es manté sincronitzat
> amb el codi.

Afegeix una targeta **Resum de la família** a l'inici del portal extern
d'Odoo (`/my/home`). Un tutor/a que inicia sessió hi pot veure d'un cop d'ull:

- si la família és sòcia de l'AFA durant el curs escolar actual i quina és la
  tarifa vigent de la quota anual (`dues_product_id` més el producte de fill
  addicional pels alumnes actius a partir del segon);
- els serveis mensuals i les activitats extraescolars actius el mes en curs,
  per alumne i grup, amb la tarifa vigent de soci/a o no soci/a;
- els càrrecs actius d'Acollida del mes en curs, per alumne, amb les hores
  setmanals i la tarifa vigent de la seva franja horària;
- el nom, el correu i el telèfon del tutor/a de facturació, i tots els mandats
  SEPA Core vàlids actius amb els conceptes que cobreixen (General, Acollida,
  Extraescolars) i l'IBAN emmascarat mostrant només els quatre últims caràcters.

## Accés i privadesa

La targeta només es mostra a usuaris actius del portal el contacte dels quals
sigui un tutor/a de l'AFA vinculat a una família activa. Els alumnes, els
contactes del portal sense família i les altres famílies no la veuen mai.

Tots els valors es calculen al servidor a partir de
`request.env.user.partner_id`; els ajudants del resum són `@api.private` i no
es poden cridar per RPC. L'IBAN complet no arriba mai a la plantilla QWeb.

## Dependències

`afa_family_portal` depèn de `portal`, `afa_family`, `afa_membership`,
`afa_service_subscription`, `afa_acollida`, `afa_extracurricular` i
`afa_sepa`. Instal·leu aquests mòduls amb la seva configuració habitual; no cal
cap paràmetre addicional.

## Proves

Feu servir una base de dades nova amb la pila de proves aïllada d'Odoo 19 del
README del repositori:

```sh
docker compose -f compose.test.yaml run --rm odoo \
  -d afa_family_portal_test -i afa_family_portal \
  --test-enable --test-tags /afa_family_portal \
  --stop-after-init --log-level=test \
  --db_host=db --db_user=odoo --db_password=odoo
```

Les proves HTTP s'autentiquen com a tutors del portal, comproven la condició de
soci/a i les tarifes, verifiquen diversos comptes SEPA emmascarats amb els seus
conceptes i confirmen que les dades d'una altra família i l'IBAN complet no
apareixen a l'HTML.
