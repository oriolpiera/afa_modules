# One-command demo stack for people evaluating AFA (docs/provar.md).
#
# These targets wrap compose.test.yaml; they do not redefine it. CI and the
# per-addon test commands in CONTRIBUTING.md keep calling `docker compose`
# directly. Everything here is demo-only: synthetic data, development
# credentials, and a port bound to 127.0.0.1. Never expose it to a network.

COMPOSE ?= docker compose
COMPOSE_FILE ?= compose.test.yaml
DC := $(COMPOSE) -f $(COMPOSE_FILE)

DB ?= afa_demo
URL ?= http://127.0.0.1:8079
LOGIN ?= admin / admin

# The addons an AFA uses daily. The shop, website, webform, kiosk, voting,
# Sentry and WhatsApp addons need extra configuration (or the proprietary
# Cybrosys module), so they stay out of the demo; docs/provar.md says so.
DEMO_ADDONS := afa_family,afa_membership,afa_member_pricing,afa_service_subscription,afa_school_course,afa_school_calendar,afa_extracurricular,afa_acollida,afa_sepa,afa_sepa_return_fee,account_reconcile_payment_order,afa_invoice_receipt,afa_account_reconcile,afa_family_import

# Pinned OCA checkouts those addons depend on, prepared by tools/fetch-oca-deps.sh.
OCA_DIRS := .oca-account-reconcile .oca-bank-payment .oca-account-payment

# One query per check, run against $(DB): does the database exist, and is every
# demo addon in it installed? A run that stopped halfway leaves a database that
# exists but is not complete, and reusing that would show a broken demo.
EXISTS_SQL := SELECT 1 FROM pg_database WHERE datname = current_database()
COMPLETE_SQL := SELECT (count(*) = cardinality(string_to_array('$(DEMO_ADDONS)', ',')))::text FROM ir_module_module WHERE name = ANY (string_to_array('$(DEMO_ADDONS)', ',')) AND state = 'installed'

.DEFAULT_GOAL := help
.PHONY: help check-docker deps oca-deps demo stop reset logs

help:
	@echo 'AFA demo stack - synthetic data, development credentials, localhost only.'
	@echo '  make demo    fetch pinned OCA deps, create the demo database, start Odoo'
	@echo '  make stop    stop the stack and keep the data'
	@echo '  make reset   destroy the stack volumes (asks first; FORCE=1 to skip)'
	@echo '  make logs    last 50 lines of the Odoo container'
	@echo '  make deps    download or restore the pinned OCA checkouts'
	@echo 'Override with: DB=<name> URL=<url> COMPOSE="<cmd>" COMPOSE_FILE=<file>'

check-docker:
	@command -v docker >/dev/null 2>&1 || { \
		echo 'docker: not found. Install Docker Engine first: https://docs.docker.com/engine/install/'; \
		exit 1; }
	@docker info >/dev/null 2>&1 || { \
		echo 'The Docker daemon is not reachable. Start it (on many systems: sudo systemctl start docker).'; \
		exit 1; }
	@$(COMPOSE) version >/dev/null 2>&1 || { \
		echo 'Docker Compose is not available. Install the Compose plugin: https://docs.docker.com/compose/install/linux/'; \
		exit 1; }

deps: check-docker
	@./tools/fetch-oca-deps.sh

# Fast path for demo only. The fetch script is idempotent but needs the network,
# and a trial should not fail because github.com was unreachable while the pinned
# checkouts are already on disk. "make deps" is the explicit way to repair them.
oca-deps: check-docker
	@missing=''; \
	for dir in $(OCA_DIRS); do \
		[ -d "$$dir" ] || missing="$$missing $$dir"; \
	done; \
	if [ -n "$$missing" ]; then \
		echo "Fetching pinned OCA checkouts:$$missing"; \
		./tools/fetch-oca-deps.sh; \
	else \
		echo 'Pinned OCA checkouts present ($(OCA_DIRS)).'; \
		echo 'Run "make deps" to put them back on the pinned revision.'; \
	fi

demo: check-docker oca-deps
	@echo 'Starting PostgreSQL and waiting until it accepts connections...'
	@$(DC) up -d --wait db
	@exists=$$($(DC) exec -T db psql -U odoo -d $(DB) -tAc "$(EXISTS_SQL)" 2>/dev/null || true); \
	if [ "$$exists" = "1" ]; then \
		complete=$$($(DC) exec -T db psql -U odoo -d $(DB) -tAc "$(COMPLETE_SQL)" 2>/dev/null || true); \
		if [ "$$complete" = "true" ]; then \
			echo 'Database $(DB) already has every demo addon installed - reusing it.'; \
			echo 'Use "make reset" to build the demo from scratch.'; \
			exit 0; \
		fi; \
		echo 'Database $(DB) exists but not every demo addon is installed: an earlier'; \
		echo 'run stopped halfway. Nothing was changed. Choose one:'; \
		echo '  make demo DB=$(DB)-2   build the demo in a new database, or'; \
		echo '  make reset             remove the volumes of this stack and start here again.'; \
		exit 1; \
	fi; \
	echo "Creating the demo database $(DB) with $$(echo '$(DEMO_ADDONS)' | awk -F, '{print NF}') addons and demo data."; \
	echo 'The first run downloads the Odoo image and takes several minutes. Please wait.'; \
	$(DC) run --rm odoo \
		-d $(DB) \
		-i $(DEMO_ADDONS) \
		--with-demo --stop-after-init --log-level=warn \
		--db_host=db --db_user=odoo --db_password=odoo \
		|| { echo 'The demo database was not created: read the last messages above, then run "make demo" again.'; exit 1; }
	@$(DC) up -d odoo
	@ready=''; checked=''; \
	if command -v curl >/dev/null 2>&1; then \
		checked=1; \
		printf 'Waiting for Odoo to answer'; \
		for attempt in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do \
			code=$$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 '$(URL)/web/login' 2>/dev/null || echo 000); \
			if [ "$$code" != "000" ]; then ready=1; break; fi; \
			printf '.'; \
			sleep 2; \
		done; \
		echo ''; \
	fi; \
	echo ''; \
	if [ -n "$$checked" ] && [ -z "$$ready" ]; then \
		echo 'Odoo is not answering on $(URL) yet. The containers are up, so this is the'; \
		echo 'server still starting or something else holding the port. With:'; \
		echo '  make logs   you see what Odoo says;'; \
		echo '  make demo   again confirms it once it is up - nothing is rebuilt.'; \
		exit 1; \
	fi; \
	if [ -z "$$checked" ]; then \
		echo 'curl is not installed, so the demo could not be confirmed from here.'; \
		echo 'The stack is up: give Odoo a few seconds and open $(URL).'; \
	else \
		echo 'Demo ready.'; \
	fi; \
	echo '  URL:      $(URL)'; \
	echo '  Database: $(DB)'; \
	echo '  Login:    $(LOGIN)'; \
	echo ''; \
	echo 'Development credentials and fictitious families: keep this on localhost and'; \
	echo 'do not enter real data about minors. Start with the guides in docs/guides/.'

stop: check-docker
	@$(DC) down
	@echo 'Stack stopped. The databases stay in the volumes; "make demo" starts them again.'

reset: check-docker
	@echo 'This deletes the volumes of $(COMPOSE_FILE): every database in this local'
	@echo 'stack disappears, not only $(DB). Containers are removed too.'
	@if [ "$(FORCE)" != "1" ]; then \
		printf 'Type yes to delete them: '; \
		read -r answer || answer=''; \
		if [ "$$answer" != "yes" ]; then echo 'Aborted - nothing was removed.'; exit 1; fi; \
	fi
	@$(DC) down -v --remove-orphans
	@echo 'Volumes removed. "make demo" will build a fresh $(DB).'

logs:
	@$(DC) logs --tail=50 odoo
