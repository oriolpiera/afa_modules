#!/usr/bin/env python3
"""Guard the Catalan module docs (docs/moduls/<module>.md) against drift.

Every addon with a README must have a Catalan counterpart page whose header
links back to that module's own original, and every relative link must
resolve. Run from the repository root (CI does this as a fast step).
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / 'docs' / 'moduls'

HEADER_LINK = re.compile(r'\[[^\]]+\]\((\.\./\.\./([^/]+)/README\.(?:md|rst))\)')
MD_LINK = re.compile(r'\]\((?!https?://|mailto:)([^)#]+)')


def check_links(page: Path) -> int:
    """Return the number of broken relative links in page."""
    problems = 0
    for link in MD_LINK.findall(page.read_text(encoding='utf-8')):
        if not (page.parent / link).resolve().exists():
            print(f'BROKEN LINK: {page.relative_to(ROOT)} -> {link}')
            problems += 1
    return problems


def addon_readmes():
    """Yield (module, readme_name); flag addons with no README at all."""
    for manifest in sorted(ROOT.glob('afa_*/__manifest__.py')):
        module = manifest.parent.name
        for name in ('README.md', 'README.rst'):
            if (manifest.parent / name).exists():
                yield module, name
                break
        else:
            print(f'MISSING README: {module} has no README.md/README.rst')
            yield module, None


def check_page(module, readme_name):
    page = DOCS / f'{module}.md'
    if not page.exists():
        print(f'MISSING CA PAGE: docs/moduls/{module}.md')
        return False
    text = page.read_text(encoding='utf-8')
    header = HEADER_LINK.search(text)
    if not header or header.group(2) != module:
        print(
            f'BAD HEADER LINK: docs/moduls/{module}.md must link back to '
            f'../../{module}/README.md (or .rst), found: '
            f'{header.group(1) if header else "none"}'
        )
        return False
    return check_links(page) == 0


def main():
    problems = 0
    modules = []
    for module, readme_name in addon_readmes():
        modules.append(module)
        if readme_name is None:
            problems += 1  # no source to mirror: count the README gap itself
            continue
        problems += not check_page(module, readme_name)
    index = DOCS / 'README.md'
    if not index.exists():
        print('MISSING INDEX: docs/moduls/README.md')
        problems += 1
    else:
        problems += check_links(index)
    # Reverse check: orphan pages without an addon (renamed/deleted module).
    for page in sorted(DOCS.glob('*.md')) if DOCS.is_dir() else []:
        if page.name != 'README.md' and page.stem not in modules:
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
