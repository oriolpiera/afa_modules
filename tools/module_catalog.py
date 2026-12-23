#!/usr/bin/env python3
"""Generate an AFA module inventory from addon manifests.

Prints a Markdown table (module, summary, dependencies split into internal
addons, OCA/vendor modules, and Odoo core). The README catalog is editorial
Catalan prose; use this inventory to keep its dependency columns honest.
Run from anywhere:

    python3 tools/module_catalog.py

Keep the AREA mapping below in sync with the README grouping.
"""

import ast
import pathlib
import sys

# External modules that do not ship with Odoo Community.
OCA_MODULES = {
    'account_payment_mode',
    'account_payment_order',
    'account_banking_pain_base',
    'account_banking_mandate',
    'account_banking_sepa_direct_debit',
    'account_payment_return',
    'account_payment_return_import',
    'account_payment_return_import_iso20022',
    'account_reconcile_oca',
    'account_statement_base',
    'account_statement_import_base',
    'account_statement_import_file',
    'account_statement_import_sheet_file',
    'account_statement_import_sheet_file_xls',
    'account_statement_import_sheet_file_xlsx',
    'l10n_es_account_statement_import_n43',
    'l10n_es_mis_report',
    'mis_builder',
    'sentry',
}
PROPRIETARY_MODULES = {
    'whatsapp_mail_messaging': 'Cybrosys (proprietary)',
}

AREA = {
    'afa_family': 'Core: families and membership',
    'afa_membership': 'Core: families and membership',
    'afa_member_pricing': 'Core: families and membership',
    'afa_service_subscription': 'Core: families and membership',
    'afa_school_course': 'Core: families and membership',
    'afa_school_calendar': 'Core: families and membership',
    'afa_acollida': 'School services',
    'afa_extracurricular': 'School services',
    'afa_sepa': 'Billing and collections',
    'afa_sepa_return_fee': 'Billing and collections',
    'afa_invoice_receipt': 'Billing and collections',
    'afa_account_reconcile': 'Billing and collections',
    'afa_family_import': 'Data and signups',
    'afa_family_portal': 'Shop, website and communication',
    'afa_membership_webform': 'Data and signups',
    'afa_apparel_shop': 'Shop, website and communication',
    'afa_website': 'Shop, website and communication',
    'afa_whatsapp': 'Shop, website and communication',
    'afa_voting': 'Participation and operations',
    'afa_sentry_web': 'Participation and operations',
    'afa_attendance_kiosk_pwa': 'Participation and operations',
}


def read_manifest(path: pathlib.Path) -> dict:
    return ast.literal_eval(path.read_text(encoding='utf-8'))


def split_deps(deps):
    internal, external, core = [], [], []
    for dep in deps:
        if dep.startswith('afa_'):
            internal.append(dep)
        elif dep in PROPRIETARY_MODULES:
            external.append(f'{dep} ({PROPRIETARY_MODULES[dep]})')
        elif dep in OCA_MODULES:
            external.append(f'{dep} (OCA)')
        else:
            core.append(dep)
    return internal, external, core


def main() -> int:
    root = pathlib.Path(__file__).resolve().parent.parent
    addons = sorted(
        p for p in root.iterdir() if p.name.startswith('afa_') and (p / '__manifest__.py').is_file()
    )
    if not addons:
        print('No afa_* addons found next to the tools/ directory.', file=sys.stderr)
        return 1

    print('| Area | Module | Summary | Internal deps | External deps | Odoo core deps |')
    print('| --- | --- | --- | --- | --- | --- |')
    unmapped = []
    for addon in addons:
        manifest = read_manifest(addon / '__manifest__.py')
        name = addon.name
        if name not in AREA:
            unmapped.append(name)
        internal, external, core = split_deps(manifest.get('depends', []))
        readme = 'README.md'
        if not (addon / 'README.md').exists():
            for candidate in ('README.rst', 'README.txt'):
                if (addon / candidate).exists():
                    readme = candidate
                    break
        cells = [
            AREA.get(name, 'UNMAPPED'),
            f'[{name}]({name}/{readme})',
            manifest.get('summary', ''),
            ', '.join(f'`{d}`' for d in internal) or '—',
            ', '.join(external) or '—',
            ', '.join(f'`{d}`' for d in core) or '—',
        ]
        print('| ' + ' | '.join(cells) + ' |')

    if unmapped:
        print(
            '\nWARNING: add these modules to AREA in this script: ' + ', '.join(unmapped),
            file=sys.stderr,
        )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
