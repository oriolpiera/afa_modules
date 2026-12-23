# Fitxes de mòduls en català

Una pàgina per a cada addon: abast, configuració i regles de negoci, en traducció fidel del `README` tècnic en anglès de cada mòdul (cada pàgina enllaça a la seva font). L'original en anglès és la font de veritat: si canvieu un `README` d'addon, actualitzeu-ne aquí la versió catalana al mateix PR; `python3 tools/check_docs_ca.py` (també a CI) falla si falta una pàgina o un enllaç es trenca.

| Mòdul | Fitxa | Què hi trobareu |
|-------|-------|----------------|
| [afa_account_reconcile](./afa_account_reconcile.md) | Conciliació comptable de l'AFA | Aquest mòdul filtra els contactes que es poden seleccionar a les línies d'extracte bancari i a la co… |
| [afa_acollida](./afa_acollida.md) | Quotes fixes d'acollida | Importa a Odoo el full de càlcul de quotes fixes que l'AFA ja utilitza, i revisa i factura l'import … |
| [afa_apparel_shop](./afa_apparel_shop.md) | Botiga de roba de l'AFA | afa_apparel_shop afegeix una reserva d'estoc de set dies a les comandes del lloc web pagades per transferència bancària i admet el pagament amb targeta amb Stripe. |
| [afa_attendance_kiosk_pwa](./afa_attendance_kiosk_pwa.md) | Kiosk d'assistència PWA | Afegeix un manifest d'aplicació web a la ruta del kiosk d'assistència d'Odoo 19. El manifest s'ajust… |
| [afa_extracurricular](./afa_extracurricular.md) | Activitats extraescolars | L'equip defineix les activitats extraescolars per curs escolar, amb un període informatiu d'inscripc… |
| [afa_family](./afa_family.md) | Famílies de l'AFA | S'instal·la sobre Odoo 19 Community amb base i contacts; no cal cap mòdul de comptabilitat. Ator… |
| [afa_family_import](./afa_family_import.md) | Càrrega inicial de famílies | Instal·la afa_family_import després dels mòduls de famílies, de cursos escolars i de SEPA. Afegeix… |
| [afa_family_portal](./afa_family_portal.md) | Portal de famílies | Afegeix una targeta Resum de la família a l'inici del portal extern d'Odoo (`/my/home`), amb la condició de soci/a… |
| [afa_invoice_receipt](./afa_invoice_receipt.md) | Rebuts de factura de l'AFA | Els PDF de les factures de client mantenen l'acció d'informe estàndard d'Odoo i l'adjunt del correu,… |
| [afa_member_pricing](./afa_member_pricing.md) | Tarifació per a socis de l'AFA | afa_member_pricing aplica les llistes de preus natives de l'Odoo a les vendes a les famílies i a l… |
| [afa_membership](./afa_membership.md) | Condició de soci/a de l'AFA | afa_membership afegeix a Odoo 19 Community una intenció de fer-se soci/a persistent per a la famíl… |
| [afa_membership_webform](./afa_membership_webform.md) | Formulari web d'alta de l'AFA | Aquest mòdul substitueix el formulari públic de Google per un formulari al lloc web d'Odoo i una sol… |
| [afa_school_calendar](./afa_school_calendar.md) | Trimestres del curs escolar i dies no lectius | Instal·la afa_school_calendar després del mòdul de socis. Afegeix als registres existents d'**AFA … |
| [afa_school_course](./afa_school_course.md) | Cursos escolars i promoció de final de curs | Instal·leu afa_school_course després dels mòduls de famílies, de condició de soci/a i de serveis m… |
| [afa_sentry_web](./afa_sentry_web.md) | Frontend web de Sentry de l'AFA | Captura errors de JavaScript/OWL del navegador i els envia al projecte Sentry afa-web-frontend. Co… |
| [afa_sepa](./afa_sepa.md) | Cobraments SEPA de l'AFA | afa_sepa prepara **domiciliacions SEPA Core** vinculades a les famílies a partir de factures de cl… |
| [afa_sepa_return_fee](./afa_sepa_return_fee.md) | Facturació del recàrrec de devolució SEPA | Quan una domiciliació SEPA de l'AFA és retornada, afa_sepa registra l'import de recàrrec configura… |
| [afa_service_subscription](./afa_service_subscription.md) | Inscripcions als serveis mensuals | El personal pot inscriure alumnes als serveis mensuals de l'AFA i revisar-ne els càrrecs abans de cr… |
| [afa_voting](./afa_voting.md) | Votació de l'AFA | Votacions familiars per a Odoo 19 Community, integrades amb afa_family. Cada família convidada rep… |
| [afa_website](./afa_website.md) | Lloc web de l'AFA | Aquest mòdul proporciona el lloc web públic de l'AFA Escola La Bòbila en català, inclosa la pàgina d… |
| [afa_whatsapp](./afa_whatsapp.md) | Plantilles de WhatsApp de l'AFA | Plantilles de missatges de WhatsApp configurables per al mòdul de proveïdor whatsapp_mail_messaging… |
