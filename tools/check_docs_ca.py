#!/usr/bin/env python3
"""Guard the Catalan module docs (docs/moduls/<module>.md) against drift.

Every addon with a README must have a Catalan counterpart page whose header
links back to that original, and every relative link it uses must resolve.
Run from the repository root (CI does this as a fast step).
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / 'docs' / 'moduls'

HEADER_LINK = re.compile(r'\[[^\]]+\]\((\.\./\.\./[^)]+/(?:README|readme)\.(?:md|rst))\)')
MD_LINK = re.compile(r'\]\((?!https?://|mailto:)([^)#]+)')


def addon_readmes():
    for manifest in sorted(ROOT.glob('afa_*/__manifest__.py')):
        module = manifest.parent.name
        for name in ('README.md', 'README.rst'):
            if (manifest.parent / name).exists():
                yield module, name
                break
        else:
            print(f'MISSING README: {module} has no README.md/README.rst')


def resolve(link, base):
    return (base.parent / link).resolve()


def check_page(module):
    page = DOCS / f'{module}.md'
    if not page.exists():
        print(f'MISSING CA PAGE: docs/moduls/{module}.md')
        return False
    text = page.read_text(encoding='utf-8')
    ok = True
    if not HEADER_LINK.search(text):
        print(f'NO HEADER LINK: docs/moduls/{module}.md must link to its ../../{module}/README.*')
        ok = False
    for link in MD_LINK.findall(text):
        target = resolve(link, page)
        if not target.exists():
            print(f'BROKEN LINK: docs/moduls/{module}.md -> {link}')
            ok = False
    return ok


def main():
    problems = 0
    modules = []
    for module, _ in addon_readmes():
        modules.append(module)
        problems += not check_page(module)
    # Reverse check: orphan pages without an addon (renamed/deleted module).
    for page in sorted(DOCS.glob('*.md')) if DOCS.is_dir() else []:
        if page.stem != 'README' and page.stem not in modules:
            print(f'ORPHAN PAGE: docs/moduls/{page.name} has no matching addon')
            problems += 1
    if problems:
        print(
            f'\n{problems} problem(s) in docs/moduls/. Keep the Catalan pages in sync '
            'with the module READMEs (CONTRIBUTING.md, Documentació).'
        )
        return 1
    print(f'docs/moduls: {len(modules)} Catalan module pages OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
