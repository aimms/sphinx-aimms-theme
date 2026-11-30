"""Search for the aimms help sites.

Two engines, chosen with the ``search_engine`` theme option:

- ``pagefind`` (default): the search index is built with the site. After ``sphinx-build``
  the theme runs Pagefind on the HTML output, which writes a ``pagefind/`` folder next to
  the pages. No account, crawler or keys; the index is never out of date.
- ``algolia``: the previous setup, kept in case we go back.

The same search box behaviour for both:

- top bar: all aimms help sites, grouped per site;
- home page search and its quick searches: this site first, then the other sites;
- ``search_scope = 'site'`` (the SC Navigator manual): only this site.
"""
import html as _html
import json
import os
import re
import subprocess
import sys

from markupsafe import Markup
from sphinx.util import logging

logger = logging.getLogger(__name__)

# The aimms help sites: their address, the name shown above their results, and (for Pagefind)
# the index each one publishes at <address>pagefind/. The longest matching address wins.
HELP_SITES = [
    ('https://how-to.aimms.com/', 'How-To'),
    ('https://documentation.aimms.com/functionreference/', 'Function Reference'),
    ('https://documentation.aimms.com/user-guide/', "User's Guide"),
    ('https://documentation.aimms.com/language-reference/', 'Language Reference'),
    ('https://documentation.aimms.com/webui/', 'WebUI'),
    ('https://documentation.aimms.com/aimmspy/', 'Python Bridge'),
    ('https://documentation.aimms.com/', 'Documentation'),
    ('https://scnavigator-manual.aimms.com/', 'SC Navigator'),
]

# Algolia (search_engine = 'algolia'): the public search-only keys of the help indexes
HELP_INDEXES = [
    {'app': 'IW8ZL7FCKQ', 'key': '6673ed276a44e7ddcb8638d7c41cf2e3', 'index': 'aimms_how-to'},
    {'app': 'O7P0H7XDLZ', 'key': 'acafdefd4d3b6319f20faf2c9052a24b', 'index': 'aimms'},
]

PAGEFIND_ARGS = ['--output-subdir', 'pagefind', '--keep-index-url', '--force-language', 'en',
                 '--include-characters', '_:', '--quiet']
# not part of the text: the ¶ links next to headings, line numbers, the help band
for _sel in ('a.headerlink', '.linenos', '.aimms-page-meta', '.aimms-home-extras', '.aimms-help-band'):
    PAGEFIND_ARGS += ['--exclude-selectors', _sel]


def _on(value):
    return str(value).strip().lower() not in ('', 'false', '0', 'no', 'off', 'none')


def _opt(context, name, default=''):
    value = context.get('theme_' + name)
    return default if value is None else str(value).strip()


def engine(config_or_context):
    if isinstance(config_or_context, dict):
        value = _opt(config_or_context, 'search_engine', 'pagefind')
    else:
        opts = getattr(config_or_context, 'html_theme_options', None) or {}
        value = str(opts.get('search_engine', 'pagefind')).strip()
    return 'algolia' if value.lower() == 'algolia' else 'pagefind'


def site_url(app, context=None):
    url = _opt(context or {}, 'algolia_site_url') or app.config.html_baseurl or ''
    return url if not url or url.endswith('/') else url + '/'


def site_label(app, context):
    url = site_url(app, context)
    best = ''
    label = _opt(context, 'doc_title') or (app.config.project or '')
    for u, l in HELP_SITES:
        if url.startswith(u) and len(u) > len(best):
            best, label = u, l
    return label


def search_config(app, context):
    scope = 'site' if _opt(context, 'search_scope', 'all').lower() == 'site' else 'all'
    site = site_url(app, context)
    label = site_label(app, context)
    root = context['pathto']('', 1) or './'
    cfg = {
        'scope': scope,
        'site': site,
        'siteLabel': label,
        'sites': [{'url': u, 'label': l} for u, l in HELP_SITES],
        'show': int(_opt(context, 'algolia_hitsperpage', '8') or 8),
        'searchPage': context['pathto']('search'),
    }
    if engine(context) == 'algolia':
        if not _on(_opt(context, 'display_algolia_search')):
            return ''
        own = {'app': _opt(context, 'algolia_appid'), 'key': _opt(context, 'algolia_appkey'),
               'index': _opt(context, 'algolia_indexname')}
        if not all(own.values()):
            return ''
        indexes = [own] + ([i for i in HELP_INDEXES if (i['app'], i['index']) != (own['app'], own['index'])]
                           if scope == 'all' else [])
        cfg.update({'engine': 'algolia', 'indexes': indexes})
    else:
        cfg.update({
            'engine': 'pagefind',
            'bundle': root + 'pagefind/',
            'baseUrl': root,
            # the other help sites' indexes, merged into the top bar and home searches
            'merge': [{'bundle': u + 'pagefind/', 'baseUrl': u} for u, l in HELP_SITES
                      if scope == 'all' and u != site and l != 'SC Navigator'],
        })
    return Markup('<script>window.AIMMS_SEARCH = %s;</script>' % json.dumps(cfg))


def mark_page(app, pagename, templatename, context, doctree):
    """Tell Pagefind what to index: the article, with its title and site."""
    if engine(context) != 'pagefind' or templatename != 'page.html' or not context.get('body'):
        return
    title = str(context.get('aimms_title') or context.get('title') or '')
    title = re.sub(r'<a [^>]*class="headerlink"[^>]*>.*?</a>', '', title, flags=re.S)
    title = re.sub('[\ue000-\uf8ff\u00b6]', '', Markup(title).striptags())
    title = ' '.join(title.split())
    attrs = 'data-pagefind-body data-pagefind-filter="site:%s"' % _html.escape(site_label(app, context), quote=True)
    if title:
        attrs += ' data-pagefind-meta="title:%s"' % _html.escape(title, quote=True)
    context['body'] = Markup('<div %s>' % attrs) + Markup(context['body']) + Markup('</div>')


def build_index(app, exception):
    if exception or app.builder.format != 'html' or app.builder.name not in ('html', 'dirhtml'):
        return
    if engine(app.config) != 'pagefind':
        return
    try:
        import pagefind  # noqa: F401
    except ImportError:
        logger.warning('aimms help site check: install pagefind (see pyproject.toml); '
                       'without it the site has no search index.', type='aimms', subtype='config')
        return
    logger.info('building the search index (pagefind)... ', nonl=True)
    run = subprocess.run([sys.executable, '-m', 'pagefind', '--site', app.outdir] + PAGEFIND_ARGS,
                         capture_output=True, text=True)
    if run.returncode != 0:
        logger.warning('pagefind failed: %s', (run.stderr or run.stdout).strip()[-500:],
                       type='aimms', subtype='search')
    else:
        logger.info('done')


def setup(app):
    # after page.py (it takes the title out of the body first)
    app.connect('html-page-context', mark_page, priority=900)
    app.connect('build-finished', build_index)
