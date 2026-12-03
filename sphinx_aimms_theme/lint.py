"""aimms docs lint: the rules of AGENTS.md that a machine can check, on every MR.

In a docs repo (the folder with conf.py):

    uv run python -m sphinx_aimms_theme.lint --base origin/master        what this branch changed
    uv run python -m sphinx_aimms_theme.lint --base origin/master --fix  also fix what can be fixed
    uv run python -m sphinx_aimms_theme.lint --report                    the whole repo, never fails

What blocks a merge (exit code 1), the "ratchet":

* the repo rules (conf.py, pyproject.toml, _templates, _static, AGENTS.md, CI jobs), always;
* the page rules only where the branch worked: a new file must pass every rule, a changed
  page must pass the page rules (meta, title, toctrees), and a changed line must pass the
  line rules (images, links, writing). Old problems elsewhere are reported as debt and never
  block: nobody has to fix pages they did not touch, and every page someone touches comes
  out clean.

--codequality FILE writes a GitLab Code Quality report, so the problems show up on the lines
of the MR diff. --summary FILE writes the counts per rule, for the debt dashboard.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    from . import guidelines, siteconf
except ImportError:  # run as a script from the theme repo
    import guidelines
    import siteconf

# ---------------------------------------------------------------- rules

ERROR, WARNING = 'error', 'warning'
REPO, ADDED, FILE, LINE = 'repo', 'added', 'file', 'line'

RULES = {
    # code: (severity, scope, what is wrong, how to fix)
    'conf': (ERROR, REPO, 'conf.py holds more than the site options', siteconf.FIX),
    'pyproject': (ERROR, REPO, 'pyproject.toml lists more than sphinx-aimms-theme',
                  'The Sphinx stack comes with sphinx-aimms-theme: dependencies = ["sphinx-aimms-theme>=1.5,<2"] '
                  'and nothing else. A new extension goes into the theme, for every site.'),
    'templates': (ERROR, REPO, 'the site overrides the theme templates',
                  'Remove _templates/. The look comes only from sphinx-aimms-theme: change it there.'),
    'static': (ERROR, REPO, 'the site has its own CSS or JavaScript',
               'Remove _static/. Styles live in sphinx-aimms-theme (static/aimms_css/styles.css).'),
    'agents-md': (ERROR, REPO, 'AGENTS.md or CLAUDE.md is out of date with the theme',
                  'Run: uv run python -m sphinx_aimms_theme.guidelines, and commit the result.'),
    'ci': (ERROR, REPO, 'a docs job is missing in .gitlab-ci.yml',
           'Copy the docs jobs from sphinx-aimms-theme/ci/docs-jobs.yml.'),
    'meta-missing': (ERROR, FILE, 'the page has no meta block',
                     'Add, right after the title:  .. meta::  with  :description: (120 to 160 characters)'
                     '  and  :keywords: (5 to 10 terms).'),
    'meta-description': (ERROR, FILE, 'the meta description is not 120 to 160 characters',
                         'One sentence of 120 to 160 characters on what the reader can do or learn here.'),
    'meta-keywords': (ERROR, FILE, 'the meta keywords are not 5 to 10 terms',
                      '5 to 10 comma-separated terms people would search for.'),
    'title-length': (ERROR, FILE, 'the page title is longer than 60 characters',
                     'Shorten the title to 60 characters at most, so it fits on one line in search results.'),
    'title-case': (WARNING, FILE, 'the title looks like Title Case',
                   'Use sentence case: "Create a scenario", not "Create A Scenario".'),
    'heading-order': (ERROR, ADDED, 'the headings of a new page do not use = - ~ ^ " in this order',
                      'Title with =, sections with -, subsections with ~, then ^ and ". Underline only.'),
    'file-name': (ERROR, ADDED, 'the file name is not lowercase with hyphens',
                  'Rename to lowercase letters, digits and hyphens: create-scenario.rst, map-widget-arcs.png.'),
    'toctree-maxdepth': (ERROR, FILE, 'a toctree does not have :maxdepth: 1',
                         'Every toctree gets :maxdepth: 1 (the menu shows the deeper levels). '
                         'The lint fixes it with --fix.'),
    'toctree-indent': (ERROR, FILE, 'the toctree options and entries are not aligned',
                       'Indent options and entries the same, with a blank line between them. '
                       'The lint fixes it with --fix.'),
    'toctree-in-section': (ERROR, FILE, 'a toctree is inside a section, so the menu does not show its pages',
                           'Move the toctree up, before the first section heading (with :hidden: if the '
                           'section should keep its own list: then link the pages there with :doc:). '
                           'The menu lists only the sub pages of toctrees that are not in a section.'),
    'toctree-entry': (ERROR, LINE, 'a toctree entry has spaces or capitals',
                      'Entries are file names without .rst, lowercase with hyphens.'),
    'image-alt': (ERROR, LINE, 'the image has no :alt: text',
                  'Add :alt: with a short description of what the image shows.'),
    'image-missing': (ERROR, LINE, 'the image file does not exist',
                      'Fix the path, or add the file. Paths are case sensitive on the pipeline.'),
    'image-folder': (ERROR, LINE, 'the image is not in an images/ folder',
                     'Put images in the images/ folder next to the page.'),
    'media-folder': (ERROR, ADDED, 'a new image or video is not in an images/ folder',
                     'Move it into the images/ folder next to the page that shows it.'),
    'media-format': (ERROR, ADDED, 'a new media file has a format the sites do not use',
                     'Use .png for screenshots, .gif for short animations, .svg for drawings, .mp4 for videos.'),
    'media-size': (ERROR, ADDED, 'a new media file is too large',
                   'Compress it: png and jpg up to 1 MB, svg 0.5 MB, gif 5 MB, mp4 20 MB.'),
    'media-unused': (ERROR, ADDED, 'a media file is not used by any page',
                     'Remove the file, or show it on a page.'),
    'em-dash': (ERROR, LINE, 'em dash in the text',
                'No em dashes: use a comma, a colon, parentheses or two sentences.'),
    'aimms-case': (ERROR, LINE, '"AIMMS" in capitals in the text',
                   'aimms is always lowercase in running text, headings and link text.'),
    'filler': (WARNING, LINE, 'filler word',
               'Leave out "simply", "just", "easily" and "please note that".'),
    'raw-html': (ERROR, LINE, 'raw HTML that is not a video',
                 'No raw HTML: use the rst directives (list-table, image, admonitions). '
                 'Only videos use .. raw:: html.'),
    'html-link': (ERROR, LINE, 'an HTML link to a page of this site',
                  'Use :doc:`page` or :ref:`label`, so the build checks the link.'),
    'article-path': (ERROR, ADDED, 'a new article is not in articles/<number>/<number>-<slug>.rst',
                     'One folder per article: articles/<number>/<number>-<slug>.rst, '
                     'images in articles/<number>/images/.'),
}

MEDIA = {'.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.mp4', '.webm', '.bmp', '.tif', '.tiff', '.mov', '.avi'}
MEDIA_OK = {'.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.mp4', '.webm'}
SIZE_LIMIT = {'.png': 1_000_000, '.jpg': 1_000_000, '.jpeg': 1_000_000, '.webp': 1_000_000,
              '.svg': 500_000, '.gif': 5_000_000, '.mp4': 20_000_000, '.webm': 20_000_000}
SKIP_DIRS = {'_build', '.venv', 'venv', 'node_modules', '.git', '__pycache__', 'public', '.claude'}
DOWNLOAD_DIRS = {'downloads', 'download', 'model', 'models', 'mainproject', 'user files', 'resources', 'project'}
TEXT_EXT = ('.rst', '.txt', '.html', '.py', '.css', '.js', '.md', '.json', '.yml', '.yaml', '.ipynb')
NAME_RE = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*\.[a-z0-9]+$')
UNDERLINE = re.compile(r'^([=\-~^"\'`#*+:._])\1{2,}\s*$')
FILLER = re.compile(r'\b(simply|just|easily|please note that)\b', re.I)
AIMMS_UPPER = re.compile(r'(?<![\w/.@-])AIMMS(?![\w/@-])')
HTML_LINK = re.compile(r'`[^`]*<(?!https?:|mailto:|ftp:)([^>`]+\.html(?:#[^>`]*)?)>`__?')
IMAGE = re.compile(r'^(\s*)\.\.\s+(?:\|[^|]+\|\s+)?(image|figure)::\s*(.*?)\s*$')
TOCTREE = re.compile(r'^(\s*)\.\.\s+toctree::\s*$')
DIRECTIVE = re.compile(r'^(\s*)\.\.\s+(?:\|[^|]+\|\s+)?([\w:-]+)::(.*)$')
EXPLICIT = re.compile(r'^(\s*)\.\.(\s|$)')
OPTION = re.compile(r'^\s+:[\w -]+:(\s|$)')
# directives whose content is not running text
NONPROSE = {'code-block', 'code', 'sourcecode', 'literalinclude', 'raw', 'math', 'highlight', 'toctree',
            'meta', 'image', 'include', 'csv-table', 'parsed-literal', 'graphviz', 'mermaid', 'aimms-pdf',
            'spelling:word-list', 'index', 'literal'}


class Finding:
    def __init__(self, rule, path, line=1, detail=''):
        self.rule, self.path, self.line, self.detail = rule, path, line, detail
        self.severity, self.scope, self.title, self.fix = RULES[rule]
        self.blocking = False

    def text(self):
        return '%s:%d  [%s] %s%s' % (self.path, self.line, self.rule, self.title,
                                     (': ' + self.detail) if self.detail else '')


# ---------------------------------------------------------------- git

def git(cwd, *args, check=True):
    r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd, capture_output=True,
                       text=True, encoding='utf-8', errors='replace')
    if check and r.returncode:
        raise RuntimeError('git %s: %s' % (' '.join(args), r.stderr.strip()))
    return r.stdout


def _unquote(p):
    p = p.strip()
    if len(p) > 1 and p[0] == p[-1] == '"':
        p = p[1:-1].replace('\\"', '"').replace('\\\\', '\\')
    return p


def repo_prefix(docs):
    top = Path(git(docs, 'rev-parse', '--show-toplevel').strip())
    prefix = os.path.relpath(docs, top).replace('\\', '/')
    return top, ('' if prefix == '.' else prefix + '/')


def changes(docs, base):
    """What the branch changed, compared with the merge base of `base`.
    Returns (added, changed_lines): paths relative to the docs folder;
    changed_lines maps every added or modified file to the set of its new or changed lines."""
    _, prefix = repo_prefix(docs)

    def has(ref):
        return git(docs, 'rev-parse', '--verify', '--quiet', ref + '^{commit}', check=False).strip() != ''

    if not has(base):
        name = base.split('/', 1)[1] if base.startswith('origin/') else base
        git(docs, 'fetch', '--quiet', 'origin', name, check=False)
        if not has(base):
            base = 'FETCH_HEAD'
    mb = git(docs, 'merge-base', base, 'HEAD', check=False).strip() or base

    def rel(p):
        p = _unquote(p)
        return p[len(prefix):] if p.startswith(prefix) else None

    added, lines = set(), {}
    for row in git(docs, 'diff', '--name-status', '-M', mb, '--', '.').splitlines():
        parts = row.split('\t')
        path = rel(parts[-1])
        if path is None:
            continue
        if parts[0][:1] in 'ARC':
            added.add(path)
        if parts[0][:1] != 'D':
            lines.setdefault(path, set())
    for p in git(docs, 'ls-files', '--others', '--exclude-standard', '--full-name', '--', '.').splitlines():
        p = rel(p)
        if p is not None:
            added.add(p)
            lines.setdefault(p, set())
    cur = None
    for row in git(docs, 'diff', '-U0', '--no-color', '-M', mb, '--', '.').splitlines():
        if row.startswith('+++ '):
            t = _unquote(row[4:])
            cur = rel(t[2:]) if t.startswith('b/') else None
        elif row.startswith('@@') and cur is not None:
            m = re.match(r'@@ -\S+ \+(\d+)(?:,(\d+))? @@', row)
            if m:
                start, count = int(m.group(1)), int(m.group(2) or 1)
                lines.setdefault(cur, set()).update(range(start, start + count))
    return added, lines


# ---------------------------------------------------------------- pages

def walk(docs):
    for dirpath, dirnames, filenames in os.walk(docs):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith('.venv'))
        for f in sorted(filenames):
            full = Path(dirpath) / f
            yield full, full.relative_to(docs).as_posix()


def indent(s):
    return len(s) - len(s.lstrip())


def headings(lines):
    out = []
    i = 0
    while i < len(lines) - 1:
        t, u = lines[i], lines[i + 1]
        if t.strip() and not t[:1].isspace() and UNDERLINE.match(u) and not UNDERLINE.match(t) \
                and len(u.rstrip()) >= len(t.rstrip()) and not t.startswith('..'):
            over = i > 0 and UNDERLINE.match(lines[i - 1]) and lines[i - 1].strip()[0] == u.strip()[0]
            out.append((i + 1, t.strip(), ('o' if over else '') + u.strip()[0]))
            i += 2
            continue
        i += 1
    return out


def prose_mask(lines):
    """True for the lines that are running text: not code, directives, options or comments."""
    mask = [False] * len(lines)
    block = None          # indent of a non-prose block we are in
    literal_from = None   # a paragraph ended with :: at this indent
    opts_of = None        # option lines right below a directive
    for i, line in enumerate(lines):
        s = line.rstrip()
        if not s:
            opts_of = None
            continue
        ind = indent(s)
        if block is not None:
            if ind > block:
                continue
            block = None
        if literal_from is not None:
            lf, literal_from = literal_from, None
            if ind > lf:
                block = lf
                continue
        if opts_of is not None and OPTION.match(s) and ind > opts_of:
            continue
        opts_of = None
        m = DIRECTIVE.match(s)
        if m:
            name = m.group(2)
            if name in NONPROSE or (name.endswith('-table') and name != 'list-table'):
                block = ind
            else:
                opts_of = ind
            continue
        if EXPLICIT.match(s):   # comment, target, footnote, substitution
            block = ind
            continue
        if UNDERLINE.match(s):
            continue
        mask[i] = True
        if s.endswith('::'):
            literal_from = ind
    return mask


def strip_inline(s):
    s = re.sub(r'``.*?``', ' ', s)
    s = re.sub(r':[\w:+.-]+:`[^`]*`', ' ', s)
    s = re.sub(r'`[^`]*`_{0,2}', ' ', s)
    s = re.sub(r'\|[^|\s][^|]*\|_{0,2}', ' ', s)
    s = re.sub(r'(https?|ftp)://\S+', ' ', s)
    return s


def meta_block(lines):
    """(line of the meta directive, description, keywords), or (None, None, None)."""
    for i, line in enumerate(lines):
        if re.match(r'^\.\.\s+meta::\s*$', line):
            d = k = None
            j = i + 1
            while j < len(lines) and (not lines[j].strip() or lines[j][:1].isspace()):
                m = re.match(r'^\s+:(description|keywords):\s*(.*)$', lines[j])
                if m:
                    val, jj = m.group(2).strip(), j + 1
                    while jj < len(lines) and lines[jj].strip() and indent(lines[jj]) > indent(lines[j]) \
                            and not OPTION.match(lines[jj]):
                        val += ' ' + lines[jj].strip()
                        jj += 1
                    if m.group(1) == 'description':
                        d = val
                    else:
                        k = val
                j += 1
            return i + 1, d, k
    return None, None, None


def is_title_case(title):
    words = re.findall(r"[A-Za-z][A-Za-z'’-]*", title)[1:]
    long = [w for w in words if len(w) > 3]
    caps = [w for w in long if w[0].isupper() and not w.isupper() and not re.search(r'[a-z][A-Z]', w)]
    return len(caps) >= 2 and len(caps) >= 0.6 * len(long)


def toctrees(lines):
    """Yield (directive index, option indexes, blank index or None, entry indexes)."""
    for i, line in enumerate(lines):
        m = TOCTREE.match(line)
        if not m:
            continue
        base = len(m.group(1))
        opts, entries, blank = [], [], None
        j = i + 1
        while j < len(lines):
            s = lines[j]
            if not s.strip():
                if not entries and blank is None:
                    blank = j
                j += 1
                continue
            if indent(s) <= base:
                break
            if not entries and blank is None and OPTION.match(s):
                opts.append(j)
            else:
                entries.append(j)
            j += 1
        yield i, opts, (blank if opts else blank), entries


def check_page(rel, lines, ctx, findings):
    """Page and line rules for one .rst file."""
    heads = headings(lines)
    if rel not in ctx['included'] and heads:
        ln, title, _ = heads[0]
        mline, desc, kw = meta_block(lines)
        if mline is None:
            findings.append(Finding('meta-missing', rel, ln))
        else:
            if desc is None or not 120 <= len(desc) <= 160:
                findings.append(Finding('meta-description', rel, mline, '%d characters' % len(desc or '')))
            n = len([x for x in (kw or '').split(',') if x.strip()])
            if not 5 <= n <= 10:
                findings.append(Finding('meta-keywords', rel, mline, '%d terms' % n))
        if len(title) > 60:
            findings.append(Finding('title-length', rel, ln, '%d characters' % len(title)))
        if is_title_case(title):
            findings.append(Finding('title-case', rel, ln, title))
        order = []
        for _, _, c in heads:
            if c not in order:
                order.append(c)
        # existing pages keep the markers they use; only new pages must use the standard order
        if rel in ctx['added'] and order != list('=-~^"')[:len(order)]:
            findings.append(Finding('heading-order', rel, ln, ' '.join(order)))

    # (the home page is the root of the menu: every toctree in it counts, wherever it is)
    first_section = heads[1][0] if len(heads) > 1 and rel != 'index.rst' else None
    for i, opts, blank, entries in toctrees(lines):
        # the menu (titles only) drops the sub pages of a toctree that sits inside a section
        if first_section and i + 1 > first_section and entries:
            findings.append(Finding('toctree-in-section', rel, i + 1))
        vals = {}
        for o in opts:
            m = re.match(r'^\s*:([\w-]+):\s*(.*)$', lines[o])
            if m:
                vals[m.group(1)] = m.group(2).strip()
        if vals.get('maxdepth') != '1':
            findings.append(Finding('toctree-maxdepth', rel, i + 1))
        if opts and entries and (indent(lines[opts[0]]) != indent(lines[entries[0]]) or blank is None):
            findings.append(Finding('toctree-indent', rel, i + 1))
        for e in entries:
            target = lines[e].strip()
            m = re.search(r'<([^>]+)>$', target)
            target = m.group(1) if m else target
            if target == 'self' or re.match(r'https?://', target) or '*' in target:
                continue
            if ' ' in target or target != target.lower():
                findings.append(Finding('toctree-entry', rel, e + 1, target))

    mask = prose_mask(lines)
    page_dir = Path(rel).parent
    for i, line in enumerate(lines):
        n = i + 1
        m = IMAGE.match(line)
        if m:
            target = m.group(3)
            opts, j = [], i + 1
            while j < len(lines) and OPTION.match(lines[j]):
                opts.append(lines[j].strip())
                j += 1
            external = target.startswith(('http://', 'https://'))
            if not any(o.startswith(':alt:') for o in opts) and 'img.shields.io' not in target:
                findings.append(Finding('image-alt', rel, n, target))
            if target and not external:
                path = Path(target.lstrip('/')) if target.startswith('/') else page_dir / target
                norm = os.path.normpath(path.as_posix()).replace('\\', '/')
                if not (ctx['docs'] / norm).exists():
                    findings.append(Finding('image-missing', rel, n, target))
                folders = Path(norm).parts[:-1]
                if not any(p in ('images', '_images') for p in folders):
                    findings.append(Finding('image-folder', rel, n, target))
                elif ctx['site'] == 'how-to':
                    a = re.match(r'^articles/(\d+)/', rel)
                    if a and not norm.startswith('articles/%s/images/' % a.group(1)):
                        findings.append(Finding('image-folder', rel, n, '%s (an article keeps its images in '
                                                'articles/%s/images/)' % (target, a.group(1))))
        if re.match(r'^\s*\.\.\s+raw::\s*html', line):
            body, j = [], i + 1
            while j < len(lines) and (not lines[j].strip() or lines[j][:1].isspace()):
                body.append(lines[j])
                j += 1
            if '<video' not in '\n'.join(body).lower():
                findings.append(Finding('raw-html', rel, n))
        h = HTML_LINK.search(line)
        if h:
            findings.append(Finding('html-link', rel, n, h.group(1)))
        if not mask[i]:
            continue
        text = strip_inline(line)
        if '—' in text:
            findings.append(Finding('em-dash', rel, n))
        # labels of the software ("About AIMMS", **AIMMS PRO**) are written as they appear
        if AIMMS_UPPER.search(re.sub(r'"[^"]*"|\*\*[^*]*\*\*|\*[^*]*\*', ' ', text)):
            findings.append(Finding('aimms-case', rel, n))
        f = FILLER.search(text)
        if f:
            findings.append(Finding('filler', rel, n, f.group(1)))


# ---------------------------------------------------------------- repo rules

def check_repo(docs, top, findings):
    conf = docs / 'conf.py'
    if not siteconf.is_new_style(conf):
        findings.append(Finding('conf', 'conf.py', 1, 'conf.py does not use site_config'))
    else:
        for line, msg in siteconf.read(conf)[1]:
            findings.append(Finding('conf', 'conf.py', line, msg))

    pp = docs / 'pyproject.toml'
    if pp.exists():
        text = pp.read_text(encoding='utf-8', errors='replace')
        m = re.search(r'^dependencies\s*=\s*\[((?:[^\]"\']|"[^"]*"|\'[^\']*\')*)\]', text, re.M)
        deps = re.findall(r'["\']([^"\']+)["\']', re.sub(r'#.*', '', m.group(1))) if m else []
        others = [d for d in deps if not re.match(r'sphinx[-_]aimms[-_]theme\b', d)]
        if others or not deps:
            findings.append(Finding('pyproject', 'pyproject.toml', 1, ', '.join(others) or 'no sphinx-aimms-theme'))
        if re.search(r'^\[tool\.uv\.sources\]', text, re.M):
            findings.append(Finding('pyproject', 'pyproject.toml', 1, '[tool.uv.sources] takes the theme from elsewhere'))
    else:
        findings.append(Finding('pyproject', 'pyproject.toml', 1, 'there is no pyproject.toml'))

    for d, rule in (('_templates', 'templates'), ('_static', 'static')):
        files = [p for p in (docs / d).rglob('*') if p.is_file()] if (docs / d).is_dir() else []
        if files:
            findings.append(Finding(rule, d + '/', 1, ', '.join(sorted(p.name for p in files))[:120]))

    try:
        base, sugg, icons = guidelines.conf_values(conf)
        site = next((s for s in guidelines.sites().values()
                     if base and base.rstrip('/') == s['url'].rstrip('/')), None)
        if site:
            for name, want in (('AGENTS.md', guidelines.render(site, sugg, icons)), ('CLAUDE.md', guidelines.CLAUDE)):
                p = docs / name
                if not p.exists() or guidelines._read(p) != want:
                    findings.append(Finding('agents-md', name, 1))
    except Exception as e:  # the guidelines check must never crash the lint
        findings.append(Finding('agents-md', 'AGENTS.md', 1, 'could not check it: %s' % e))

    ci = ''
    for p in {docs / '.gitlab-ci.yml', top / '.gitlab-ci.yml'}:
        if p.exists():
            ci += p.read_text(encoding='utf-8', errors='replace')
    for token, what in (('sphinx_aimms_theme.lint', 'the docs_lint job'),
                        ('codequality', 'the Code Quality report of docs_lint'),
                        ('SPHINX_IGNORE_EXTERNAL_LINKS', 'the gating linkcheck of internal links'),
                        ('-b linkcheck', 'the linkcheck jobs'),
                        ('-b spelling', 'the spellcheck job'),
                        ('-b html', 'the HTML build')):
        if token not in ci:
            findings.append(Finding('ci', '.gitlab-ci.yml', 1, what))
    if not re.search(r'GIT_DEPTH:\s*["\']?0', ci):
        findings.append(Finding('ci', '.gitlab-ci.yml', 1, 'GIT_DEPTH: "0" on the jobs that build HTML'))


def check_media(files, added, corpus, findings):
    for full, rel in files:
        ext = Path(rel).suffix.lower()
        if ext not in MEDIA:
            continue
        # files inside a downloadable project or model are not pictures of the site
        if any(p.lower() in DOWNLOAD_DIRS for p in Path(rel).parts[:-1]):
            continue
        name = Path(rel).name.lower()
        if name not in corpus and name.replace(' ', '%20') not in corpus:
            findings.append(Finding('media-unused', rel, 1))
        if rel not in added:
            continue
        if ext not in MEDIA_OK:
            findings.append(Finding('media-format', rel, 1, ext))
        try:
            size = full.stat().st_size
        except OSError:
            size = 0
        if size > SIZE_LIMIT.get(ext, 10 ** 12):
            findings.append(Finding('media-size', rel, 1, '%.1f MB' % (size / 1e6)))
        if not any(p in ('images', '_images') for p in Path(rel).parts[:-1]):
            findings.append(Finding('media-folder', rel, 1))


# ---------------------------------------------------------------- fix

def fix_toctrees(path):
    raw = path.read_bytes().decode('utf-8', errors='replace')
    nl = '\r\n' if '\r\n' in raw else '\n'
    lines = raw.split(nl)
    changed = False
    for i, opts, blank, entries in reversed(list(toctrees(lines))):
        if not entries:
            continue
        ind = lines[entries[0]][:indent(lines[entries[0]])]
        new, has_depth = [], False
        for o in opts:
            s = lines[o].strip()
            if s.startswith(':maxdepth:'):
                s, has_depth = ':maxdepth: 1', True
            new.append(ind + s)
        if not has_depth:
            new.insert(0, ind + ':maxdepth: 1')
        block = new + ['']
        if lines[i + 1:entries[0]] != block:
            lines[i + 1:entries[0]] = block
            changed = True
    if changed:
        path.write_bytes(nl.join(lines).encode('utf-8'))
    return changed


# ---------------------------------------------------------------- main

def fingerprint(f):
    return hashlib.md5(('%s|%s|%s|%s' % (f.rule, f.path, f.line, f.detail)).encode()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m sphinx_aimms_theme.lint',
                                 description='Check an aimms docs repo against the rules in AGENTS.md.')
    ap.add_argument('docs', nargs='?', default='.', help='the docs folder (the one with conf.py)')
    ap.add_argument('--base', help='branch or commit to compare with (origin/master): only problems '
                                   'in what the branch changed block')
    ap.add_argument('--all', action='store_true', help='every problem blocks (for a repo that is clean)')
    ap.add_argument('--report', action='store_true', help='report only, never fail (default branch)')
    ap.add_argument('--fix', action='store_true', help='fix what can be fixed (toctrees) in the changed files')
    ap.add_argument('--codequality', help='write a GitLab Code Quality report to this file')
    ap.add_argument('--summary', help='write the counts per rule, for the dashboard, to this file')
    ap.add_argument('--quiet', action='store_true', help='only what blocks')
    a = ap.parse_args(argv)

    docs = Path(a.docs).resolve()
    if not (docs / 'conf.py').exists():
        print('aimms lint: %s has no conf.py' % docs)
        return 2
    try:
        top, prefix = repo_prefix(docs)
    except Exception:
        top, prefix = docs, ''
    added, changed = set(), None
    if a.base:
        try:
            added, changed = changes(docs, a.base)
        except Exception as e:
            if os.environ.get('CI') == 'true':
                # on the pipeline, a lint that cannot compare must not pass silently
                print('aimms lint: cannot compare with %s (%s). Check that the job clones the '
                      'whole history (GIT_DEPTH: "0") and trusts the checkout (git safe.directory).'
                      % (a.base, e))
                return 2
            print('aimms lint: cannot compare with %s (%s); reporting only.' % (a.base, e))
            a.report = True

    conf = docs / 'conf.py'
    opts = siteconf.read(conf)[0] if siteconf.is_new_style(conf) else {}
    url = opts.get('url') or guidelines.conf_values(conf)[0]
    site = next((k for k, s in guidelines.sites().items()
                 if url and s['url'].rstrip('/') == url.rstrip('/')), docs.name)
    excluded = [str(x).rstrip('/') for x in opts.get('exclude', [])]

    def skip(rel):
        return any(rel == e or rel.startswith(e + '/') or fnmatch.fnmatch(rel, e) for e in excluded)

    # files git ignores (local drafts, build output) are not part of the site: leave them out
    ignored = set()
    try:
        out = git(docs, 'ls-files', '--others', '--ignored', '--exclude-standard', '--directory', '--', '.')
        # (paths relative to the docs folder: ls-files runs there, without --full-name)
        ignored = {_unquote(p).rstrip('/') for p in out.splitlines() if p.strip()}
    except Exception:
        pass

    def is_ignored(rel):
        return any(rel == i or rel.startswith(i + '/') for i in ignored)

    files = [(f, r) for f, r in walk(docs) if not skip(r) and not is_ignored(r)]
    texts, included, corpus = {}, set(), []
    for f, r in files:
        if f.suffix.lower() not in TEXT_EXT:
            continue
        t = f.read_bytes().decode('utf-8', errors='replace')
        corpus.append(t.lower())
        if f.suffix.lower() == '.rst':
            texts[r] = t.replace('\r\n', '\n').split('\n')
            for m in re.finditer(r'^\s*\.\.\s+include::\s*(\S+)', t, re.M):
                inc = m.group(1)
                p = inc.lstrip('/') if inc.startswith('/') else (Path(r).parent / inc).as_posix()
                included.add(os.path.normpath(p).replace('\\', '/'))
    corpus = '\n'.join(corpus)
    ctx = {'docs': docs, 'site': site, 'included': included, 'added': added}

    if a.fix:
        fixed = [r for r in texts if (changed is None or r in changed) and fix_toctrees(docs / r)]
        for r in fixed:
            texts[r] = (docs / r).read_text(encoding='utf-8', errors='replace').replace('\r\n', '\n').split('\n')
        print('aimms lint: fixed the toctrees in %d file(s)%s'
              % (len(fixed), (': ' + ', '.join(fixed)) if fixed else ''))

    findings = []
    check_repo(docs, top, findings)
    for r, lines in texts.items():
        check_page(r, lines, ctx, findings)
    check_media(files, added, corpus, findings)
    for r in sorted(added):
        p = docs / r
        if skip(r) or not p.exists() or p.suffix.lower() not in MEDIA | {'.rst'}:
            continue
        if not NAME_RE.match(p.name):
            findings.append(Finding('file-name', r, 1, p.name))
        if site == 'how-to' and r.startswith('articles/') and p.suffix == '.rst' \
                and not re.match(r'^articles/(\d+)/\1-[a-z0-9]+(?:-[a-z0-9]+)*\.rst$', r):
            findings.append(Finding('article-path', r, 1))

    # the ratchet: what blocks
    for f in findings:
        if a.report or f.severity != ERROR:
            continue
        if f.scope == REPO or a.all:
            f.blocking = True
        elif changed is None:
            f.blocking = False   # no --base: a report of the whole repo
        elif f.path in added:
            f.blocking = True
        elif f.scope == FILE and f.path in changed:
            f.blocking = True
        elif f.scope == LINE and f.line in changed.get(f.path, ()):
            f.blocking = True

    touched = set(changed or ()) | added
    blocking = [f for f in findings if f.blocking]
    warnings = [f for f in findings if f.severity == WARNING and f.path in touched
                and (f.scope != LINE or f.path in added or f.line in (changed or {}).get(f.path, ()))]
    debt = [f for f in findings if f.severity == ERROR and not f.blocking]

    pages = [r for r in texts if r not in included and headings(texts[r])]
    with_meta = sum(1 for r in pages if meta_block(texts[r])[0] is not None)
    print('aimms lint: %s, %d pages%s' % (site, len(pages), (', compared with %s' % a.base) if a.base else ''))
    if blocking:
        print('\nMust be fixed before merging (%d):' % len(blocking))
        for rule in sorted({f.rule for f in blocking}, key=list(RULES).index):
            print('\n  %s\n  how to fix: %s' % (RULES[rule][2][0].upper() + RULES[rule][2][1:], RULES[rule][3]))
            for f in sorted((f for f in blocking if f.rule == rule), key=lambda f: (f.path, f.line)):
                print('    %s:%d%s' % (prefix + f.path, f.line, ('  ' + f.detail) if f.detail else ''))
    if warnings and not a.quiet:
        print('\nWorth a look, not blocking (%d):' % len(warnings))
        for f in sorted(warnings, key=lambda f: (f.path, f.line)):
            print('    ' + prefix + f.text())
    counts = {}
    for f in findings:
        counts[f.rule] = counts.get(f.rule, 0) + 1
    if not a.quiet:
        print('\nThe whole repo: %d of %d pages have a meta block.' % (with_meta, len(pages)))
        dc = {}
        for f in debt:
            dc[f.rule] = dc.get(f.rule, 0) + 1
        if dc:
            print('Old problems in pages this branch did not touch (they never block; they are fixed\n'
                  'when someone edits those pages):')
            for k, v in sorted(dc.items(), key=lambda kv: -kv[1]):
                print('  %6d  %s' % (v, RULES[k][2]))
    print('\n%s' % (('FAILED: fix the %d problem(s) above, then push again.' % len(blocking)) if blocking else 'OK'))

    if a.codequality:
        shown = blocking + warnings + [f for f in debt if f.path in touched]
        sev = {True: 'major'}
        Path(a.codequality).write_text(json.dumps([{
            'description': '%s%s. %s' % (f.title[0].upper() + f.title[1:], (': ' + f.detail) if f.detail else '', f.fix),
            'check_name': 'aimms-docs/' + f.rule,
            'fingerprint': fingerprint(f),
            'severity': sev.get(f.blocking, 'minor' if f.severity == WARNING else 'info'),
            'location': {'path': prefix + f.path, 'lines': {'begin': f.line}},
        } for f in shown], indent=1), encoding='utf-8')
    if a.summary:
        Path(a.summary).write_text(json.dumps({
            'site': site, 'generated': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'pages': len(pages), 'pages_with_meta': with_meta, 'counts': counts,
            'rules': {k: {'severity': v[0], 'scope': v[1], 'title': v[2]} for k, v in RULES.items()},
        }, indent=1), encoding='utf-8')
    return 1 if blocking else 0


if __name__ == '__main__':
    sys.exit(main())
