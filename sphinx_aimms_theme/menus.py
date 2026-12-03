"""Menus of the other help sites inside this site's sidebar, and one tree for a group of sites.

The documentation site links to the manuals that are separate sites (Function Reference,
User's Guide, Language Reference, WebUI, Python Bridge). To show their main sections in the
sidebar, under the link to each of them:

- every site writes ``aimms-menu.json`` (its title and its whole menu tree, as deep as its own
  menu goes) next to its pages;
- when a site is built, a sidebar entry that links to another site gets that site's main
  sections as sub items, read from ``<site>/aimms-menu.json``.

A site that is part of another one (the manuals under documentation.aimms.com) sets the
theme option ``parent_site``: its sidebar then shows the parent's menu, with this site open
inside it at its own place, and the parent comes first in the breadcrumbs. One tree for
all of documentation.aimms.com, although every manual is built on its own.

The menus are read when the site is built (the pipeline has internet), so the pages work
without a script. An unreachable menu just leaves the entry as a plain link. On
documentation.aimms.com aimms.js reads the same aimms-menu.json files again in the browser
(data-aimms-menu), so a menu change on one site shows up on the others without rebuilding them.
The tree of another manual is loaded when someone opens its +, and then looks exactly like
that manual's own menu, from whichever site. For a local test,
the environment variable AIMMS_MENU_SOURCES can map a site URL to a local aimms-menu.json:
``{"https://documentation.aimms.com/webui/": "../review/webui/aimms-menu.json"}``.
"""
import html as _html
import json
import os
import re
import urllib.request

from sphinx.util import logging

logger = logging.getLogger(__name__)

EXTERNAL_L1 = re.compile(r'<li class="toctree-l1"><a class="reference external" href="([^"]+)">(.*?)</a></li>', re.S)
_CACHE = {}


def write_menu(app, exception):
    if exception or app.builder.format != 'html' or app.builder.name not in ('html', 'dirhtml'):
        return
    from sphinx import addnodes
    env = app.env
    root = app.config.master_doc
    items = []
    opts0 = app.config.html_theme_options or {}
    parent = str(opts0.get('parent_site') or '').strip()
    # The whole tree, as deep as this site's own menu goes, so the other sites show this
    # manual exactly as it shows itself (aimms.js loads it when someone opens its +).
    depth = int(opts0.get('navigation_depth') or 4)
    includes = getattr(env, 'toctree_includes', {})

    def subtree(doc, level, seen):
        if level > depth:
            return []
        out = []
        for c in includes.get(doc, []):
            if c not in env.titles or c in seen:
                continue
            it = {'title': env.titles[c].astext(), 'url': app.builder.get_target_uri(c)}
            kids = subtree(c, level + 1, seen | {c})
            if kids:
                it['items'] = kids
            out.append(it)
        return out

    for toc in env.get_doctree(root).traverse(addnodes.toctree):
        for title, ref in toc['entries']:
            if ref == 'self':
                continue
            if '://' in ref:
                if parent and ref.startswith(parent):
                    continue  # the link back to the parent site: the parent's tree has it
                items.append({'title': title or ref, 'url': ref})
            elif ref in env.titles:
                item = {'title': title or env.titles[ref].astext(), 'url': app.builder.get_target_uri(ref)}
                subs = subtree(ref, 2, {root, ref})
                if subs:
                    item['items'] = subs
                items.append(item)
    opts = app.config.html_theme_options or {}
    menu = {'title': str(opts.get('doc_title') or app.config.project or ''), 'items': items}
    with open(os.path.join(app.outdir, 'aimms-menu.json'), 'w', encoding='utf-8') as f:
        json.dump(menu, f, ensure_ascii=False, separators=(',', ':'))


def _site_of(url):
    url = url.split('#')[0]
    return url[:-len('index.html')] if url.endswith('index.html') else (url if url.endswith('/') else url + '/')


def _load(site):
    if site in _CACHE:
        return _CACHE[site]
    menu = None
    try:
        sources = json.loads(os.environ.get('AIMMS_MENU_SOURCES') or '{}')
    except ValueError:
        sources = {}
    try:
        src = sources.get(site)
        if src and not src.startswith(('http:', 'https:')):
            with open(src, encoding='utf-8') as f:
                menu = json.load(f)
        else:
            with urllib.request.urlopen(src or site + 'aimms-menu.json', timeout=8) as r:
                menu = json.loads(r.read().decode('utf-8'))
    except Exception as e:  # noqa: BLE001  not published yet, offline, ...: leave the plain link
        logger.info('aimms menus: no menu for %s (%s)', site, str(e)[:80])
    _CACHE[site] = menu if isinstance(menu, dict) and menu.get('items') else None
    return _CACHE[site]


def add_external_menus(html):
    """Give sidebar entries that link to another help site that site's main sections."""
    def repl(m):
        href, title = m.group(1), m.group(2)
        if not href.startswith(('http:', 'https:')):
            return m.group(0)
        site = _site_of(href)
        menu = _load(site)
        src = _html.escape(site + 'aimms-menu.json', quote=True)
        if not menu or not menu.get('items'):
            # that manual's menu is not there (yet): the theme's script loads it in the browser,
            # so its sections and the + show up without rebuilding this site
            return ('<li class="toctree-l1 aimms-external-menu" data-aimms-menu="%s">'
                    '<a class="reference external" href="%s">%s</a></li>' % (src, href, title))
        subs = ''.join('<li class="toctree-l2"><a class="reference external" href="%s">%s</a></li>'
                       % (_html.escape(site + it['url'], quote=True), _html.escape(it['title']))
                       for it in menu['items'])
        # the theme's script adds the expand button to items with a sub list
        return ('<li class="toctree-l1 aimms-external-menu" data-aimms-menu="%s">'
                '<a class="reference external" href="%s">%s</a><ul>%s</ul></li>'
                % (src, href, title, subs))
    return EXTERNAL_L1.sub(repl, html)


LEVEL = re.compile(r'toctree-l(\d+)')
CAPTION = re.compile(r'<p class="caption[^"]*"[^>]*>.*?</p>', re.S)


def _tree(items, base, level, depth=1):
    """Nested <li> of a menu from aimms-menu.json, the way Sphinx writes its own menu, `depth`
    levels deep. The pages get one level only: this menu is copied into every page of the site,
    and aimms.js adds the deeper levels in the browser."""
    out = []
    for c in items:
        url = c['url'] if '://' in c['url'] else base + c['url']
        kids = '<ul>%s</ul>' % _tree(c['items'], base, level + 1, depth - 1) if c.get('items') and depth > 1 else ''
        out.append('<li class="toctree-l%d"><a class="reference external" href="%s">%s</a>%s</li>'
                   % (level, _html.escape(url, quote=True), _html.escape(c['title']), kids))
    return ''.join(out)


def parent_menu(context):
    parent = str(context.get('theme_parent_site') or '').strip()
    if not parent:
        return None, None
    parent = parent if parent.endswith('/') else parent + '/'
    return parent, _load(parent)


def unify(html, context, site, home_uri):
    """The parent's menu, with this site's own menu open at this site's place."""
    parent, menu = parent_menu(context)
    if not menu or not site:
        return html
    own = CAPTION.sub('', html)
    # links back to the parent's home are not needed inside the parent's tree
    own = re.sub(r'<li class="toctree-l1"><a class="reference external" href="%s(index\.html)?">.*?</a></li>'
                 % re.escape(parent), '', own)
    own = LEVEL.sub(lambda m: 'toctree-l%d' % (int(m.group(1)) + 1), own)
    own = re.sub(r'^\s*<ul class="current">|^\s*<ul>', '<ul>', own.strip())
    out = []
    for it in menu['items']:
        url = it['url'] if '://' in it['url'] else parent + it['url']
        title = _html.escape(it['title'])
        if _site_of(url) == site:
            out.append('<li class="toctree-l1 current aimms-this-site" data-aimms-site="%s"><a class="reference internal" href="%s">%s</a>%s</li>'
                       % (_html.escape(site, quote=True), home_uri, title, own))
        elif it.get('items'):
            out.append('<li class="toctree-l1 aimms-parent-item"><a class="reference external" href="%s">%s</a><ul>%s</ul></li>'
                       % (_html.escape(url, quote=True), title, _tree(it['items'], parent, 2)))
        elif _site_of(url) != parent and '://' in it['url']:
            # another manual: add_external_menus gives it that manual's sections
            out.append('<li class="toctree-l1"><a class="reference external" href="%s">%s</a></li>'
                       % (_html.escape(url, quote=True), title))
        else:
            out.append('<li class="toctree-l1 aimms-parent-item"><a class="reference external" href="%s">%s</a></li>'
                       % (_html.escape(url, quote=True), title))
    # aimms.js reads the parent's menu again in the browser, so a change there shows up here
    # without a rebuild of this site (see refreshMenus in aimms.js)
    return '<ul class="current" data-aimms-menu="%s" data-aimms-parent="%s">%s</ul>' % (
        _html.escape(parent + 'aimms-menu.json', quote=True), _html.escape(parent, quote=True), ''.join(out))


def setup(app):
    app.connect('build-finished', write_menu)
