"""Move a docs repo to sphinx-aimms-theme 1.5: conf.py becomes site_config, pyproject.toml
lists only the theme, _templates/ and _static/ go (their content is in the theme now).

Run once per repo, on a fresh branch, with a Python that has Sphinx (the repo's uv env):

    cd <docs folder>
    uv run python <theme>/scripts/migrate-site.py .

It reads the old conf.py by running it (the way Sphinx does, as on the pipeline), keeps the
site's own values and drops everything the theme now decides. Read the diff before you
commit: the script prints what it kept and what it dropped.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

import importlib.util

THEME = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('aimms_site', THEME / 'sphinx_aimms_theme' / 'site.py')
aimms_site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aimms_site)

BASE_EXCLUDE = {'_build', 'Thumbs.db', '.DS_Store', '.venv', '.venv-*', 'README.md', 'AGENTS.md', 'CLAUDE.md'}


def old_conf(docs):
    ns = {'__file__': str(docs / 'conf.py'), '__name__': 'conf'}
    cwd = os.getcwd()
    os.chdir(docs)
    os.environ.pop('SPHINX_IGNORE_EXTERNAL_LINKS', None)
    try:
        exec(compile((docs / 'conf.py').read_text(encoding='utf-8'), 'conf.py', 'exec'), ns)
    finally:
        os.chdir(cwd)
    return ns


def literal(v):
    if isinstance(v, dict) and v:
        return '{\n%s    }' % ''.join('        %r: %r,\n' % kv for kv in v.items())
    if isinstance(v, list) and v:
        return '[\n%s    ]' % ''.join('        %r,\n' % x for x in v)
    return repr(v)


def main(docs):
    docs = Path(docs).resolve()
    ns = old_conf(docs)
    if not ns.get('html_baseurl'):
        # several conf.py files set it only off Windows (if os.name != 'nt'): read it from the text
        m = re.search(r'html_baseurl\s*=\s*[\'"]([^\'"]+)[\'"]', (docs / 'conf.py').read_text(encoding='utf-8'))
        if m:
            ns['html_baseurl'] = m.group(1)
    opts = ns.get('html_theme_options', {}) or {}
    site = {
        'title': opts.get('doc_title') or ns.get('project'),
        'url': ns.get('html_baseurl') or '',
        'parent_site': opts.get('parent_site', ''),
        'home_page_title': opts.get('home_page_title', ''),
        'home_page_description': opts.get('home_page_description', ''),
        'home_search_suggestions': opts.get('home_search_suggestions', ''),
        'section_icons': opts.get('section_icons', {}),
        'search_scope': opts.get('search_scope', 'all'),
        'menu_depth': opts.get('navigation_depth', 4),
        # rtd's default is a collapsed menu: keep it where the old conf.py did not say otherwise
        'menu_collapsed': bool(opts.get('collapse_navigation', True)),
        'numbered_figures': bool(ns.get('numfig', False)),
        'repo_url': opts.get('repo_url', '') if (opts.get('is_github') or opts.get('is_gitlab')) else '',
        'repo_path': (ns.get('html_context') or {}).get('conf_py_path', '').strip('/'),
        'exclude': [p for p in ns.get('exclude_patterns', []) if p not in BASE_EXCLUDE],
        'linkcheck_ignore': [p for p in ns.get('linkcheck_ignore', []) if p not in aimms_site.LINKCHECK_IGNORE
                             and p != r'^https?://'],
        'extra_files': [p for p in ns.get('html_extra_path', []) if p != 'robots.txt' and (docs / p).exists()],
        'bibtex_bibfiles': ns.get('bibtex_bibfiles', []),
        'old_folders': ns.get('OLD_FOLDERS', {}),
        'recent_include': opts.get('recent_include', ''),
        'recent_exclude': opts.get('recent_exclude', ''),
    }
    defaults = {'parent_site': '', 'section_icons': {}, 'search_scope': 'all', 'menu_depth': 4,
                'menu_collapsed': False,
                'numbered_figures': False, 'repo_url': '', 'repo_path': '', 'exclude': [],
                'linkcheck_ignore': [], 'extra_files': [], 'bibtex_bibfiles': [], 'old_folders': {},
                'recent_include': '', 'recent_exclude': ''}
    site = {k: v for k, v in site.items() if k not in defaults or v != defaults[k]}
    missing = [k for k in aimms_site.REQUIRED if not site.get(k)]
    if missing:
        print('%s: could not find %s in the old conf.py; fill them in by hand.' % (docs.name, ', '.join(missing)))

    lines = ['"""Sphinx configuration of %s.' % site.get('title', docs.name), '',
             'Only what is particular to this site. Everything else (extensions, intersphinx,',
             'linkcheck, spelling, analytics, the theme options) is shared by all aimms help sites',
             'and lives in sphinx-aimms-theme (sphinx_aimms_theme/site.py): change it there, for',
             'every site at once. The pipeline fails on anything else in this file.', '"""',
             'from sphinx_aimms_theme.site import site_config', '', 'globals().update(site_config(']
    for k, v in site.items():
        lines.append('    %s=%s,' % (k, literal(v)))
    lines += ['))', '']
    old = (docs / 'conf.py').read_bytes()
    (docs / 'conf.py.old').write_bytes(old)
    (docs / 'conf.py').write_text('\n'.join(lines), encoding='utf-8', newline='\n')
    print('%s: conf.py rewritten (old one in conf.py.old, do not commit it). Kept: %s'
          % (docs.name, ', '.join(site)))

    pp = docs / 'pyproject.toml'
    if pp.exists():
        raw = pp.read_bytes().decode('utf-8')
        nl = '\r\n' if '\r\n' in raw else '\n'
        text = raw.replace('\r\n', '\n')
        new = re.sub(r'(?ms)^# One Sphinx stack.*?(?=^dependencies)', '', text)
        new = re.sub(r'(?m)^dependencies\s*=\s*\[(?:[^\]"\']|"[^"]*"|\'[^\']*\')*\]',
                     '# The Sphinx stack comes with the theme, the same for every aimms help site.\n'
                     'dependencies = ["sphinx-aimms-theme>=1.5,<2"]', new)
        if new != text:
            pp.write_bytes(new.replace('\n', nl).encode('utf-8'))
            print('%s: pyproject.toml now lists only sphinx-aimms-theme' % docs.name)

    for d in ('_templates', '_static'):
        if (docs / d).is_dir():
            subprocess.run(['git', 'rm', '-r', '-q', '--ignore-unmatch', d], cwd=docs)
            print('%s: removed %s/ (moved into the theme)' % (docs.name, d))


if __name__ == '__main__':
    for d in sys.argv[1:] or ['.']:
        main(d)
