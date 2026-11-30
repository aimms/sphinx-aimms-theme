"""Server-side parts of the page layout.

Built here, in the HTML, instead of by aimms.js after the page loads, so nothing
jumps or flickers when a page opens:

- the blue page header: the page title is taken out of the body and the template
  (breadcrumbs.html) renders it with the breadcrumbs, the one-liner and the page tools;
- the building blocks on the home page header;
- the section icon next to the title and on the home page cards: the ``section_icons``
  theme option maps a page (docname, or a URL for cards that link to another site) to one
  of the icons in ``icons/``; an image with ``:class: aimms-section-icon`` still wins;
- a "+" in the sidebar for pages that have sub pages but are not expanded
  (with collapse_navigation, Sphinx leaves their children out of the menu).
"""
import html as _html
import os
import posixpath
import re

from markupsafe import Markup

H1 = re.compile(r'<h1(?:\s[^>]*)?>(.*?)</h1>\s*', re.S)
HOME_SUB = re.compile(r'<h[2-6][^>]*class="[^"]*home_header[^"]*"[^>]*>(.*?)</h[2-6]>\s*', re.S)
DESC = re.compile(r'<meta\s+(?:content="([^"]*)"\s+name="description"|name="description"\s+content="([^"]*)")', re.I)
TAGS = re.compile(r'<[^>]+>')
ICON = re.compile(r'<img\s[^>]*class="[^"]*aimms-section-icon[^"]*"[^>]*>\s*', re.S)
TOC_LI = re.compile(r'<li class="(toctree-l\d+)"><a class="reference internal" href="([^"#]+)(#[^"]*)?">')


def _block(x, y, s, square):
    r = 0.11 * s
    c = {k: (0 if k in square else r) for k in ('tl', 'tr', 'br', 'bl')}
    f = lambda v: ('%.1f' % v).rstrip('0').rstrip('.')
    return ('M{a},{y} H{b} Q{xs},{y} {xs},{c1} V{d} Q{xs},{ys} {e},{ys} H{g} Q{x},{ys} {x},{h} V{i} Q{x},{y} {a},{y} Z'
            .format(a=f(x + c['tl']), y=f(y), b=f(x + s - c['tr']), xs=f(x + s), c1=f(y + c['tr']),
                    d=f(y + s - c['br']), ys=f(y + s), e=f(x + s - c['br']), g=f(x + c['bl']), x=f(x),
                    h=f(y + s - c['bl']), i=f(y + c['tl'])))


def _fillet(px, py, dx, dy, k):
    f = lambda v: ('%.1f' % v).rstrip('0').rstrip('.')
    return 'M{0},{1} Q{0},{2} {3},{2} L{0},{2} Z'.format(f(px), f(py + dy * k), f(py), f(px + dx * k))


def block_cluster(size=480):
    """The brand's four-block cluster (two on top, one in the middle, one bottom left)."""
    s = size / 3.0
    k = 1.8 * 0.11 * s
    d = [_block(0, 0, s, ['br']), _block(2 * s, 0, s, ['bl']), _block(s, s, s, ['tl', 'tr', 'bl']),
         _block(0, 2 * s, s, ['tr']),
         _fillet(s, s, 1, -1, k), _fillet(s, s, -1, 1, k), _fillet(2 * s, s, -1, -1, k),
         _fillet(2 * s, s, 1, 1, k), _fillet(s, 2 * s, 1, 1, k), _fillet(s, 2 * s, -1, -1, k)]
    return ('<svg class="aimms-home-blocks" viewBox="0 0 {0} {0}" aria-hidden="true"><path d="{1}"/></svg>'
            .format(size, ' '.join(d)))


# in a wrapper that clips the blocks to the header, so the header itself can let the
# search dropdown (Algolia) hang out below it
BLOCKS = '<div class="aimms-home-blocks-wrap" aria-hidden="true">' + block_cluster() + '</div>'


ICON_DIR = os.path.join(os.path.dirname(__file__), 'icons')
_ICONS = {}
CARD = re.compile(r'<div class="sd-card ([^"]*)"')
CARD_BODY = re.compile(r'<div class="sd-card-body[^"]*">')
CARD_LINK = re.compile(r'class="sd-stretched-link[^"]*"\s+href="([^"]*)"|href="([^"]*)"[^>]*class="sd-stretched-link')


def icon_svg(name, extra=''):
    """One of the theme's section icons as inline SVG, so CSS can color it per place."""
    name = str(name).strip()
    if name not in _ICONS:
        path = os.path.join(ICON_DIR, name + '.svg')
        _ICONS[name] = open(path, encoding='utf-8').read().strip() if os.path.isfile(path) else ''
    svg = _ICONS[name]
    if not svg:
        return ''
    return svg.replace('<svg ', '<svg class="aimms-icon %s" aria-hidden="true" focusable="false" ' % extra, 1)


def _icon_map(context):
    icons = context.get('theme_section_icons')
    return icons if isinstance(icons, dict) else {}


def _target(pagename, href):
    href = _html.unescape(href or '').split('#')[0]
    if not href:
        return ''
    if href.startswith(('http:', 'https:')):
        return href
    doc = posixpath.normpath(posixpath.join(posixpath.dirname(pagename), href))
    for end in ('/index.html', '.html'):
        if doc.endswith(end):
            return doc[:-len('.html')] if end == '.html' else doc[:-len(end)] + '/index'
    return doc


def _card_icons(pagename, body, icons):
    """Put the section icon in the topic cards (not in the big colored path cards)."""
    starts = [m.start() for m in CARD.finditer(body)]
    if not starts:
        return body
    out = [body[:starts[0]]]
    for i, start in enumerate(starts):
        part = body[start:starts[i + 1] if i + 1 < len(starts) else len(body)]
        cls = CARD.match(part).group(1)
        link = CARD_LINK.search(part)
        opening = CARD_BODY.search(part)
        if link and opening and 'aimms-path' not in cls and 'aimms-card-icon' not in part:
            href = link.group(1) or link.group(2)
            name = icons.get(_target(pagename, href)) or icons.get(href)
            svg = icon_svg(name, 'aimms-card-icon') if name else ''
            if svg:
                part = part[:opening.end()] + svg + part[opening.end():]
        out.append(part)
    return ''.join(out)


def _on(value):
    return str(value).strip().lower() not in ('', 'false', '0', 'no', 'off', 'none')


def _wrap_toctree(app, pagename, toctree, context):
    env = app.builder.env
    includes = getattr(env, 'toctree_includes', {})
    base = posixpath.dirname(pagename)

    def mark(match):
        cls, href = match.group(1), match.group(2)
        if href.startswith(('http:', 'https:', '/')):
            return match.group(0)
        target = posixpath.normpath(posixpath.join(base, href))
        target = target[:-5] if target.endswith('.html') else target
        if not includes.get(target):
            return match.group(0)
        # a page with sub pages that the collapsed menu does not show: same look as rtd's expand button
        return match.group(0)[:-1].replace('<li class="%s">' % cls, '<li class="%s aimms-has-more">' % cls) + \
            '><button class="toctree-expand" tabindex="-1" aria-hidden="true"></button>'

    def wrapped(*args, **kwargs):
        out = toctree(*args, **kwargs)
        if not out:
            return out
        from .menus import add_external_menus, unify
        site = app.config.html_baseurl or ''
        site = site if not site or site.endswith('/') else site + '/'
        out = unify(str(out), context, site, context['pathto'](app.config.master_doc))
        out = add_external_menus(out)
        if not _on(kwargs.get('collapse', False)):
            return Markup(out)
        return Markup(TOC_LI.sub(mark, out))
    return wrapped


def page_context(app, pagename, templatename, context, doctree):
    context['aimms_site_url'] = app.config.html_baseurl or ''
    from .search import search_config
    context['aimms_search'] = search_config(app, context)
    if 'toctree' in context:
        context['toctree'] = _wrap_toctree(app, pagename, context['toctree'], context)
        from .menus import parent_menu
        parent, menu = parent_menu(context)
        if menu and not context.get('theme_help_breadcrumbs'):
            context['theme_help_breadcrumbs'] = [(menu.get('title') or 'Documentation', parent)]

    if not _on(context.get('theme_page_header', True)):
        return
    body = context.get('body')
    if not body:
        return
    m = H1.search(body)
    if not m:
        return
    body = body[:m.start()] + body[m.end():]
    context['aimms_title'] = Markup(m.group(1).strip())
    # a section icon goes next to the title: an image with :class: aimms-section-icon
    # (colored product logos), else the icon section_icons gives this page
    icons = _icon_map(context)
    icon = ICON.search(body, 0, m.start() + 4000)
    if icon:
        body = body[:icon.start()] + body[icon.end():]
        context['aimms_icon'] = Markup(icon.group(0).strip())
    elif icons.get(pagename):
        svg = icon_svg(icons[pagename])
        if svg:
            context['aimms_icon'] = Markup(svg)
            context['aimms_icon_svg'] = True

    lede = ''
    is_home = pagename == app.config.master_doc
    if is_home:
        sub = HOME_SUB.search(body)
        if sub and '<img' not in sub.group(1):
            lede = _html.unescape(TAGS.sub('', sub.group(1))).strip()
            body = body[:sub.start()] + body[sub.end():]
        context['aimms_blocks'] = Markup(BLOCKS)
        if icons:
            body = _card_icons(pagename, body, icons)
    if not lede:
        d = DESC.search(context.get('metatags', '') or '')
        if d:
            lede = _html.unescape(d.group(1) or d.group(2) or '').strip()
        elif is_home:
            lede = str(context.get('theme_home_page_description', '') or '').strip()
    context['aimms_lede'] = lede
    context['body'] = body


def setup(app):
    app.connect('html-page-context', page_context)
