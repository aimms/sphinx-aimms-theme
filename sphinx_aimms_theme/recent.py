"""``.. aimms-recent::`` lists the newest pages of the site, each with its title and
one-liner (the page's ``.. meta:: :description:``).

Automatic (newest first, by the date the page's file was added to git):

    .. aimms-recent::
       :limit: 6
       :include: Articles/*
       :exclude: Articles/9*

From a hand-made list (the first pages a "recently added" page links to, in its order):

    .. aimms-recent:: /Recently_added
       :limit: 6

Across sites (the documentation home lists the newest pages of the manuals too): every
site writes ``aimms-recent.json`` (its newest pages) next to its pages, and

    .. aimms-recent::
       :sites: https://documentation.aimms.com/functionreference/ https://documentation.aimms.com/webui/
       :per-site: 2

merges this site's newest pages with theirs, newest first, with at most ``:per-site:``
pages (default 2) from each site so one busy site does not fill the whole list. For local tests, AIMMS_MENU_SOURCES (see
menus.py) also points to the local ``aimms-recent.json`` next to each ``aimms-menu.json``.
Which pages count: the theme options ``recent_include`` / ``recent_exclude`` (globs on the
page name), or the directive's ``:include:`` / ``:exclude:``.

The automatic list follows renames and moves (a moved page keeps the date it was first
added). It needs the full git history: a shallow clone (the GitLab default) gives wrong
dates, so the docs pipelines set ``GIT_DEPTH: "0"``. Pages that are not in git yet are
left out. Built at build time, so it also works when the site is opened from disk.
"""
import fnmatch
import json
import os
import subprocess
import urllib.request

from docutils import nodes
from docutils.parsers.rst import Directive, directives
from sphinx.util import logging

logger = logging.getLogger(__name__)


class aimms_recent(nodes.General, nodes.Element):
    pass


def _patterns(text):
    return [p for p in (text or '').replace(',', ' ').split() if p]


class AimmsRecent(Directive):
    optional_arguments = 1
    option_spec = {
        'limit': directives.nonnegative_int,
        'include': directives.unchanged,
        'exclude': directives.unchanged,
        'sites': directives.unchanged,
        'per-site': directives.positive_int,
    }

    def run(self):
        env = self.state.document.settings.env
        node = aimms_recent()
        node['limit'] = self.options.get('limit', 6)
        if self.arguments:
            target = self.arguments[0]
            if target.startswith('/'):
                target = target[1:]
            else:
                base = env.docname.rsplit('/', 1)[0] + '/' if '/' in env.docname else ''
                target = base + target
            node['docname'] = target
        else:
            node['docname'] = ''
            node['include'] = _patterns(self.options.get('include'))
            node['exclude'] = _patterns(self.options.get('exclude'))
            node['sites'] = [u if u.endswith('/') else u + '/' for u in _patterns(self.options.get('sites'))]
            node['per_site'] = self.options.get('per-site', 2)
            # the list changes whenever a page is added: rebuild this page every time
            if not hasattr(env, 'aimms_recent_docs'):
                env.aimms_recent_docs = set()
            env.aimms_recent_docs.add(env.docname)
        return [node]


def _description(doctree):
    for n in doctree.traverse(nodes.Element):
        if n.get('name') == 'description' and n.get('content'):
            return n['content']
    return ''


def _resolve(target, fromdoc):
    if target.startswith('/'):
        return target[1:]
    base = fromdoc.rsplit('/', 1)[0] + '/' if '/' in fromdoc else ''
    return base + target


# --- dates from git -------------------------------------------------------------------

def _git(srcdir, *args):
    return subprocess.run(['git', '-C', srcdir] + list(args), capture_output=True,
                          text=True, encoding='utf-8', errors='replace', check=True).stdout


def added_dates(srcdir):
    """{path relative to srcdir: unix time the file was first added}, following renames.
    None when the clone is shallow (the dates would be wrong)."""
    if _git(srcdir, 'rev-parse', '--is-shallow-repository').strip() == 'true':
        return None
    out = _git(srcdir, '-c', 'core.quotepath=off', 'log', '--reverse', '-M',
               '--format=@%ct', '--name-status', '--relative', '--', '.')
    added, when = {}, 0
    for line in out.splitlines():
        if line.startswith('@'):
            when = int(line[1:])
            continue
        parts = line.split('\t')
        if len(parts) < 2:
            continue
        status = parts[0][:1]
        if status in ('A', 'C'):
            added.setdefault(parts[-1], when)
        elif status == 'R' and len(parts) == 3:
            added[parts[2]] = added.pop(parts[1], when)
        elif status == 'D':
            added.pop(parts[1], None)
    return added


def _doc_dates(app):
    env = app.builder.env
    cache = getattr(app, '_aimms_recent_dates', None)
    if cache is not None:
        return cache
    dates = {}
    shows = bool(getattr(env, 'aimms_recent_docs', None))
    try:
        paths = added_dates(app.srcdir)
        if paths is None:
            paths = {}
            msg = ('aimms-recent: the git clone is shallow, so the dates of the newest pages '
                   'are unknown. Set GIT_DEPTH: "0" in the pipeline.')
            if shows:
                logger.warning(msg, type='aimms', subtype='recent')
            else:
                logger.info(msg)
    except (OSError, subprocess.CalledProcessError) as exc:
        paths = {}
        msg = 'aimms-recent: could not read the git history (%s).' % exc
        if shows:
            logger.warning(msg, type='aimms', subtype='recent')
        else:
            logger.info(msg)
    for doc in env.found_docs:
        rel = os.path.relpath(env.doc2path(doc), app.srcdir).replace(os.sep, '/')
        if rel in paths:
            dates[doc] = paths[rel]
    app._aimms_recent_dates = dates
    return dates


def _option(app, name):
    return (app.config.html_theme_options or {}).get(name, '')


def _select(app, include=None, exclude=None, skip=()):
    """This site's pages, newest first."""
    env = app.builder.env
    dates = _doc_dates(app)
    include = include or _patterns(_option(app, 'recent_include')) or ['*']
    exclude = exclude if exclude else _patterns(_option(app, 'recent_exclude'))
    skip = set(skip) | {env.config.master_doc} | set(getattr(env, 'aimms_recent_docs', ()))
    docs = [d for d in dates
            if d not in skip
            and any(fnmatch.fnmatchcase(d, p) for p in include)
            and not any(fnmatch.fnmatchcase(d, p) for p in exclude)]
    # newest first; pages added in the same commit: the higher name first (article numbers)
    docs.sort(key=lambda d: (dates[d], d), reverse=True)
    return docs


def _site_title(app):
    return _option(app, 'doc_title') or app.config.project


_LOADED = {}


def _load_remote(site):
    """The aimms-recent.json of another site, or None."""
    if site in _LOADED:
        return _LOADED[site]
    data = None
    try:
        sources = json.loads(os.environ.get('AIMMS_MENU_SOURCES') or '{}')
    except ValueError:
        sources = {}
    src = sources.get(site)
    try:
        if src and not src.startswith(('http:', 'https:')):
            path = os.path.join(os.path.dirname(src), 'aimms-recent.json')
            with open(path, encoding='utf-8') as f:
                data = json.load(f)
        else:
            url = (src.rsplit('/', 1)[0] + '/' if src else site) + 'aimms-recent.json'
            with urllib.request.urlopen(url, timeout=8) as r:
                data = json.loads(r.read().decode('utf-8'))
    except Exception as e:  # noqa: BLE001  not published yet, offline, ...
        logger.info('aimms-recent: no list of new pages for %s (%s)', site, str(e)[:80])
    _LOADED[site] = data if isinstance(data, dict) and isinstance(data.get('pages'), list) else None
    return _LOADED[site]


def _from_list(app, node):
    env = app.builder.env
    src = node['docname']
    if src not in env.all_docs:
        logger.warning('aimms-recent: page %s not found', src, location=node)
        return None
    docs = []
    for ref in env.get_doctree(src).traverse(lambda n: n.tagname == 'pending_xref'):
        if ref.get('reftype') != 'doc':
            continue
        doc = _resolve(ref['reftarget'], src)
        if doc in env.all_docs and doc not in docs:
            docs.append(doc)
        if len(docs) >= node['limit']:
            break
    return docs


def _entries(app, node, fromdocname):
    """[(title, uri, description, site label)] for one directive, or None if it cannot."""
    env = app.builder.env
    if node['docname']:
        docs = _from_list(app, node)
        if docs is None:
            return None
        dated = [(0, d) for d in docs]
    else:
        dates = _doc_dates(app)
        docs = _select(app, node['include'], node['exclude'], skip=[fromdocname])
        dated = [(dates[d], d) for d in docs[:node['limit']]]
    out = []
    for when, doc in dated:
        title = env.titles[doc].astext() if doc in env.titles else doc
        out.append((when, title, app.builder.get_relative_uri(fromdocname, doc),
                    _description(env.get_doctree(doc)), ''))
    if node['docname'] or not node.get('sites'):
        return out
    own = _site_title(app)
    out = [(w, t, u, d, own) for w, t, u, d, _s in out]
    for site in node['sites']:
        data = _load_remote(site)
        for page in (data or {}).get('pages', []):
            try:
                out.append((int(page['added']), page['title'], page['url'],
                            page.get('description', ''), data.get('site', '')))
            except (KeyError, TypeError, ValueError):
                continue
    out.sort(key=lambda e: e[0], reverse=True)
    # one busy site must not fill the whole list: at most :per-site: entries from each site
    # first (newest first), then the newest of the rest fill any slots still open
    cap = node.get('per_site') or 2
    picked, count, rest = [], {}, []
    for e in out:
        if count.get(e[4], 0) < cap:
            picked.append(e)
            count[e[4]] = count.get(e[4], 0) + 1
        else:
            rest.append(e)
    picked = picked[:node['limit']]
    picked += rest[:node['limit'] - len(picked)]
    picked.sort(key=lambda e: e[0], reverse=True)
    return picked


def process_recent(app, doctree, fromdocname):
    for node in doctree.traverse(aimms_recent):
        entries = _entries(app, node, fromdocname)
        if entries is None:
            node.replace_self([])
            continue
        ul = nodes.bullet_list()
        for _when, title, uri, desc, site in entries:
            ref = nodes.reference('', title, internal=not uri.startswith(('http:', 'https:')),
                                  refuri=uri)
            ref['classes'].append('reference')
            ref['classes'].append('internal' if ref['internal'] else 'external')
            para = nodes.paragraph('', '', ref)
            if site:
                para += nodes.inline(site, site, classes=['aimms-home-recent-site'])
            item = nodes.list_item('', para)
            if desc:
                item += nodes.inline(desc, desc, classes=['aimms-home-recent-desc'])
            ul += item
        box = nodes.container(classes=['aimms-home-recent'])
        box += ul
        node.replace_self(box)


def write_recent(app, exception):
    """aimms-recent.json: this site's newest pages, for the documentation home."""
    if exception or app.builder.format != 'html':
        return
    base = (app.config.html_baseurl or '').rstrip('/') + '/'
    env = app.builder.env
    dates = _doc_dates(app)
    pages = []
    for doc in _select(app)[:30]:
        pages.append({
            'url': base + app.builder.get_target_uri(doc),
            'title': env.titles[doc].astext() if doc in env.titles else doc,
            'description': _description(env.get_doctree(doc)),
            'added': dates[doc],
        })
    with open(os.path.join(app.outdir, 'aimms-recent.json'), 'w', encoding='utf-8') as f:
        json.dump({'site': _site_title(app), 'pages': pages}, f, ensure_ascii=False, indent=1)


def _outdated(app, env, added, changed, removed):
    return [d for d in getattr(env, 'aimms_recent_docs', ()) if d in env.all_docs]


def _purge(app, env, docname):
    getattr(env, 'aimms_recent_docs', set()).discard(docname)


def _merge(app, env, docnames, other):
    if not hasattr(env, 'aimms_recent_docs'):
        env.aimms_recent_docs = set()
    env.aimms_recent_docs |= getattr(other, 'aimms_recent_docs', set()) & set(docnames)


def setup(app):
    app.add_node(aimms_recent)
    app.add_directive('aimms-recent', AimmsRecent)
    app.connect('doctree-resolved', process_recent)
    app.connect('env-get-outdated', _outdated)
    app.connect('env-purge-doc', _purge)
    app.connect('env-merge-info', _merge)
    app.connect('build-finished', write_recent)
