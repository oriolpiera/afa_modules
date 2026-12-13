#!/usr/bin/env python3
"""Report AFA model methods that Odoo exposes over RPC without an access check.

Odoo's odoo/service/model.py serves any non-underscore, non-@api.private model method through
call_kw, and builds the receiver with a bare model.browse(ids): no check_access_rights and no
record rules. ir.model.access therefore guards read/write/create/unlink only, never a custom
method. This scanner finds the methods left exposed by that rule and says what to do about each.

Run from anywhere:

    python3 tools/check_rpc_surface.py            # Markdown review list, exit 1 on leaks
    python3 tools/check_rpc_surface.py --json     # machine-readable
    python3 tools/check_rpc_surface.py --quiet    # counts only, for CI

Categories:

  leak   public, no permission check, and nothing in a view or JS calls it. It is an internal
         helper: mark it @api.private.
  guard  public, no permission check, and a view button or JS does call it. It has to stay
         reachable, so it must check permissions itself.
  parent public override of a model this repository does not own. @api.private on an override
         hides the name for the parent too (get_public_method walks the MRO), so it needs a
         guard even when it looks internal.

The scanner reads one method body at a time. A permission check that lives in a helper the method
calls is invisible to it, so treat the output as a review list, not a verdict. It decides whether a
client calls a method from <button name="..."> in the addons' XML and from string literals in their
JavaScript, which is a heuristic: a method reaching a client some other way is reported as
internal. Methods used only inside a QWeb expression (t-value="website.some_method()") are *not*
client calls, because templates render on the server, so they stay candidates for @api.private.
"""

import argparse
import ast
import json
import pathlib
import re
import sys

# Odoo CRUD and framework hooks: reachable over RPC, but Odoo checks access rights inside them.
FRAMEWORK_METHODS = {
    'create',
    'write',
    'unlink',
    'read',
    'copy',
    'init',
    'name_get',
    'display_name',
    'fields_get',
    'default_get',
    'fields_view_get',
    'web_read_group',
    'onchange',
}

# Calls that mean the method decides for itself whether the caller may continue. Read off the
# syntax tree: a word inside a comment or a docstring is not a check, and an earlier version of this
# scanner that matched on source text hid methods carrying a "TODO: add has_group" note.
GUARD_CALLS = {
    'has_group',
    'has_groups',
    'check_access_rights',
    'check_access_rule',
    'check_record_rule',
}
GUARD_CALL_PREFIXES = ('_check_manager', '_require', '_access_check', '_afa_require')
GUARD_RAISES = {'AccessError', 'Forbidden', 'RedirectWarning'}

# Calls that mean the method touches records it does not plainly own.
PRIVILEGED_CALLS = {'sudo', 'create', 'write', 'unlink', 'send_mail', 'execute'}

CLIENT_DECORATORS = ('api.onchange',)


def string_values(node):
    """Literal string(s) assigned to _name or _inherit."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, ast.List):
        return [item.value for item in node.elts if isinstance(item, ast.Constant)]
    return []


def model_names(tree):
    """_name and _inherit values declared in one parsed class body."""
    names = {'owns': [], 'inherits': []}
    for statement in tree.body:
        if not isinstance(statement, ast.Assign):
            continue
        for target in statement.targets:
            if not isinstance(target, ast.Name):
                continue
            if target.id == '_name':
                names['owns'] += string_values(statement.value)
            elif target.id == '_inherit':
                names['inherits'] += string_values(statement.value)
    return names


def client_references(root):
    """Method names a browser can call: view buttons, server actions in client code, JS."""
    buttons = set()
    for path in root.glob('afa_*/**/*.xml'):
        text = path.read_text(encoding='utf-8', errors='replace')
        for tag in re.findall(r'<button[^>]*>', text):
            buttons.update(re.findall(r'name="([^"]+)"', tag))
    for path in root.glob('afa_*/static/**/*.js'):
        buttons.update(re.findall(r"['\"]([a-z_][a-z0-9_]{3,})['\"]", path.read_text('utf-8')))
    return buttons


def called_names(function):
    """Names invoked inside a method, taken from the syntax tree rather than its text.

    Covers ``obj.method()`` calls, bare function calls, ``env.su`` attribute reads and raised
    exceptions. Comments and docstrings are not in the tree, which is the point.
    """
    names = set()
    for node in ast.walk(function):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute):
                names.add(func.attr)
            elif isinstance(func, ast.Name):
                names.add(func.id)
        elif isinstance(node, ast.Attribute) and node.attr == 'su':
            names.add('su')
    return names


def collect_calls(parsed):
    """Map each class in a file to its method name -> calls, unexpanded.

    Keyed per class on purpose. One file can hold several models and two of them can define the same
    method name: afa_extracurricular/models/partner.py extends res.partner and afa.family, each with
    action_open_afa_extracurriculars(). Merging them would let a guard in one class mark the other
    as safe, which is the one error a report like this cannot afford to make.
    """
    by_class = {}
    for node in ast.walk(parsed):
        if not isinstance(node, ast.ClassDef):
            continue
        direct = by_class.setdefault(node.name, {})
        for method in node.body:
            if isinstance(method, ast.FunctionDef):
                direct.setdefault(method.name, set()).update(called_names(method))
    return by_class


def one_hop(direct):
    """Expand a name -> calls map so each method also sees what its own helpers call.

    Exactly one hop, and no more. Resolving deeper, or across name collisions between files, starts
    inventing permission checks that are not there: a method that calls ``_get_company_id()`` would
    read as guarded because some unrelated ``_get_company_id`` somewhere raises AccessError.
    """
    expanded = {}
    for name, calls in direct.items():
        reachable = set(calls)
        for helper in calls:
            reachable |= direct.get(helper, set())
        expanded[name] = reachable
    return expanded


def direct_check(calls):
    """Whether a set of called names contains a real permission decision."""
    if 'su' in calls or calls & GUARD_RAISES or calls & GUARD_CALLS:
        return True
    return any(name.startswith(prefix) for name in calls for prefix in GUARD_CALL_PREFIXES)


def classify(function, owns_repo_model, buttons, decorators, graph):
    name = function.name
    calls = graph.get(name) or called_names(function)
    privileged = bool(calls & PRIVILEGED_CALLS)
    called_by_client = name in buttons or any(
        decorator in decorators for decorator in CLIENT_DECORATORS
    )

    if direct_check(calls) or not name[0].islower():
        return None
    # A method a view or the client calls cannot be closed: it is reachable by design and has to
    # check permissions itself. This is tested first because privatizing a button breaks the UI.
    if called_by_client:
        return {'name': name, 'category': 'guard', 'privileged': privileged}
    if not owns_repo_model:
        # A name this repository invented on a core model is still ours to close. Only a real
        # override, which calls super(), would hide the parent's method as well.
        category = 'parent' if 'super' in calls else 'leak'
        return {'name': name, 'category': category, 'privileged': privileged}
    return {'name': name, 'category': 'leak', 'privileged': privileged}


SAMPLE = '''
class First(models.Model):
    _name = 'afa.first'

    def comment_only(self):
        """TODO: add has_group check before this uses check_access_rights properly."""
        # call check_record_rule here later
        return self.env['res.partner'].sudo().search([])

    def via_helper(self):
        self._board_only()
        return True

    def _board_only(self):
        # The name deliberately does not match GUARD_CALL_PREFIXES: only resolving the call into the
        # helper can find the check inside it.
        if not self.env.user.has_group('base.group_erp_manager'):
            raise AccessError('Only the board may do this.')
        return True

    def actually_guarded(self):
        if not self.env.user.has_group('base.group_system'):
            raise AccessError('Only administrators may do this.')
        return True

    def parent_override(self):
        return super().write({'name': 'x'})


class Second(models.Model):
    _name = 'afa.second'

    def via_helper(self):
        return True
'''


def self_test():
    """Guard the scanner itself: a comment is not a check, and one class is not another."""
    parsed = ast.parse(SAMPLE)
    classes = {node.name: node for node in parsed.body if isinstance(node, ast.ClassDef)}
    methods = {
        name: {node.name: node for node in cls.body if isinstance(node, ast.FunctionDef)}
        for name, cls in classes.items()
    }
    raw = collect_calls(parsed)
    graph = {name: one_hop(d) for name, d in raw.items()}
    first, second = methods['First'], methods['Second']

    cases = {
        'a comment is not a permission check': classify(
            first['comment_only'], True, set(), [], graph['First']
        )
        == {'name': 'comment_only', 'category': 'leak', 'privileged': True},
        'a check inside a helper counts': classify(
            first['via_helper'], True, set(), [], graph['First']
        )
        is None,
        'that case needs the expansion, not a name match': (
            not direct_check(raw['First']['via_helper'])
            and direct_check(graph['First']['via_helper'])
        ),
        'a helper in another class does not guard this one': classify(
            second['via_helper'], True, set(), [], graph['Second']
        )['category']
        == 'leak',
        'has_group() plus a raise is a permission check': classify(
            first['actually_guarded'], True, set(), [], graph['First']
        )
        is None,
        'a view button is a guard, never a leak': classify(
            first['comment_only'], True, {'comment_only'}, [], graph['First']
        )['category']
        == 'guard',
        'a foreign method that calls super() is an override': classify(
            first['parent_override'], False, set(), [], graph['First']
        )['category']
        == 'parent',
        'a foreign method without super() is ours to close': classify(
            first['comment_only'], False, set(), [], graph['First']
        )['category']
        == 'leak',
    }
    for label, passed in cases.items():
        print(('ok   ' if passed else 'FAIL ') + label)
    return 0 if all(cases.values()) else 1


def scan(root):
    buttons = client_references(root)
    paths = sorted(root.glob('afa_*/models/*.py')) + sorted(root.glob('afa_*/wizard/*.py'))
    # A model this repository declares with _name somewhere is ours: extending it with _inherit
    # can be closed with @api.private, unlike extending core, OCA or vendor models.
    owned = set()
    trees = {}
    for path in paths:
        source = path.read_text(encoding='utf-8')
        try:
            parsed = ast.parse(source)
        except SyntaxError as error:  # pragma: no cover - a broken file is a hard failure
            raise SystemExit(f'{path}: cannot parse: {error}') from error
        trees[path] = (source, parsed)
        for node in parsed.body:
            if isinstance(node, ast.ClassDef):
                owned.update(model_names(node)['owns'])

    graphs = {}
    findings = []
    for path in paths:
        source, parsed = trees[path]
        # Helpers resolve inside their own file only. Merging by name across files would let an
        # over-reported, which is the safe direction for a review list.
        # failure this report cannot afford. A guard inherited from another addon is therefore
        # over-reported, which is the safe direction for a review list.
        graphs[path] = {cls: one_hop(d) for cls, d in collect_calls(parsed).items()}

    for path in paths:
        source, parsed = trees[path]
        for node in parsed.body:
            if not isinstance(node, ast.ClassDef):
                continue
            graph = graphs[path].get(node.name, {})
            names = model_names(node)
            owns = bool(names['owns']) or bool(set(names['inherits']) & owned)
            for function in node.body:
                if not isinstance(function, ast.FunctionDef) or function.name.startswith('_'):
                    continue
                if function.name in FRAMEWORK_METHODS:
                    continue
                decorators = [
                    ast.get_source_segment(source, item) or '' for item in function.decorator_list
                ]
                if any('api.private' in decorator for decorator in decorators):
                    continue
                finding = classify(function, owns, buttons, decorators, graph)
                if finding:
                    findings.append(
                        {
                            'file': str(path.relative_to(root)),
                            'model': (names['owns'] or names['inherits'] or [node.name])[0],
                            'method': function.name,
                            'lines': function.lineno,
                            **finding,
                        }
                    )
    return findings


def report(findings, quiet):
    order = {'leak': 0, 'guard': 1, 'parent': 2}
    findings.sort(key=lambda item: (order[item['category']], item['file'], item['method']))
    counts = {key: 0 for key in order}
    for finding in findings:
        counts[finding['category']] += 1

    if quiet:
        print(' '.join(f'{key}={value}' for key, value in counts.items()))
    else:
        titles = {
            'leak': 'internal helpers reachable over RPC, mark @api.private',
            'guard': 'client-facing methods without a permission check',
            'parent': 'real overrides, @api.private would hide the parent too',
        }
        for category in order:
            rows = [item for item in findings if item['category'] == category]
            print(f'\n## {titles[category]} — {len(rows)}')
            for item in rows:
                sudo = ' sudo' if item['privileged'] else ''
                location = f'{item["file"]}::{item["model"]}.{item["method"]}()'
                print(f'- `{location}` line {item["lines"]}{sudo}')
        summary = ', '.join(f'{counts[key]} {key}' for key in order)
        print(f'\n{len(findings)} findings: {summary}')
    return counts['leak']


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--json', action='store_true', help='print findings as JSON')
    parser.add_argument('--quiet', action='store_true', help='print counts only')
    parser.add_argument(
        '--self-test', action='store_true', help='check the classifier and exit without scanning'
    )
    parser.add_argument(
        '--root', default=pathlib.Path(__file__).resolve().parents[1], type=pathlib.Path
    )
    options = parser.parse_args()
    if options.self_test:
        return self_test()

    findings = scan(options.root)
    if options.json:
        print(json.dumps(findings, indent=2, sort_keys=True))
        return 1 if any(item['category'] == 'leak' for item in findings) else 0
    return 1 if report(findings, options.quiet) else 0


if __name__ == '__main__':
    sys.exit(main())
