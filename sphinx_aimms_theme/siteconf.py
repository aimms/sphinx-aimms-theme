"""Read a site's conf.py without running it, and say what in it is not allowed.

Used by the lint, by guidelines.py and by the build check. No Sphinx import, so it also runs
from the theme repo against a docs repo.
"""
import ast
from pathlib import Path

FIX = ('conf.py may only hold "from sphinx_aimms_theme.site import site_config" and one '
       '"globals().update(site_config(...))". Shared settings are changed in '
       'sphinx-aimms-theme (sphinx_aimms_theme/site.py), for every site at once.')


def _is_site_config_call(node):
    # globals().update(site_config(...))
    if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)):
        return None
    call = node.value
    f = call.func
    if not (isinstance(f, ast.Attribute) and f.attr == 'update' and isinstance(f.value, ast.Call)
            and isinstance(f.value.func, ast.Name) and f.value.func.id == 'globals'):
        return None
    if len(call.args) != 1 or not isinstance(call.args[0], ast.Call):
        return None
    inner = call.args[0]
    if isinstance(inner.func, ast.Name) and inner.func.id == 'site_config':
        return inner
    return None


def read(conf_path):
    """Return (options, problems). options: the site_config keyword arguments that are
    literals; problems: list of (line, message) for everything conf.py must not contain."""
    path = Path(conf_path)
    text = path.read_text(encoding='utf-8', errors='replace')
    try:
        tree = ast.parse(text)
    except SyntaxError as e:
        return {}, [(e.lineno or 1, 'conf.py does not parse: %s' % e.msg)]
    options, problems, calls = {}, [], 0
    for node in tree.body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            continue  # docstring
        if isinstance(node, ast.ImportFrom) and node.module == 'sphinx_aimms_theme.site' \
                and [a.name for a in node.names] == ['site_config']:
            continue
        call = _is_site_config_call(node)
        if call is not None:
            calls += 1
            if call.args:
                problems.append((node.lineno, 'site_config takes keyword arguments only.'))
            for kw in call.keywords:
                if kw.arg is None:
                    problems.append((node.lineno, 'no **kwargs in site_config: write each option out.'))
                    continue
                try:
                    options[kw.arg] = ast.literal_eval(kw.value)
                except Exception:
                    problems.append((kw.value.lineno, 'site_config(%s=...) must be a plain value '
                                     '(text, number, list or dict), not code.' % kw.arg))
            continue
        problems.append((node.lineno, 'not allowed in conf.py: %s' % ast.get_source_segment(text, node).splitlines()[0][:80]))
    if calls != 1:
        problems.append((1, 'conf.py must call site_config exactly once (found %d).' % calls))
    return options, problems


def is_new_style(conf_path):
    try:
        return 'site_config' in Path(conf_path).read_text(encoding='utf-8', errors='replace')
    except OSError:
        return False
