"""The Sphinx configuration every aimms help site shares.

A site's conf.py is only this, and the lint fails on anything else in it:

    from sphinx_aimms_theme.site import site_config

    globals().update(site_config(
        title='WebUI',
        url='https://documentation.aimms.com/webui/',
        parent_site='https://documentation.aimms.com/',
        home_page_title='aimms WebUI',
        home_page_description='...',
        home_search_suggestions='Table widget, Gantt chart, ...',
        section_icons={'getting-started': 'start'},
    ))

Everything else (extensions, intersphinx, linkcheck, spelling, analytics, sitemap, the
theme options) is decided here, once, for all sites. To change it for one site, change it
here for all of them, or add a site option below; never in a site's conf.py.
"""
import inspect
import os
from datetime import datetime

# The aimms help sites, by the names their pages use in :ref:`name:...` and :doc:. Several
# names point to the same site because the sites grew apart; all of them keep working.
SITES = {
    'documentation': 'https://documentation.aimms.com/',
    'functionreference': 'https://documentation.aimms.com/functionreference/',
    'language-reference': 'https://documentation.aimms.com/language-reference/',
    'user-guide': 'https://documentation.aimms.com/user-guide/',
    'how-to': 'https://how-to.aimms.com/',
    'webui': 'https://documentation.aimms.com/webui/',
    'aimmsxllibrary': 'https://documentation.aimms.com/aimmsxllibrary/',
}
INTERSPHINX_NAMES = {
    'docs': 'documentation', 'doc': 'documentation',
    'fr': 'functionreference', 'functionreference': 'functionreference',
    'lr': 'language-reference',
    'ug': 'user-guide',
    'howto': 'how-to',
    'webui': 'webui',
    'axll': 'aimmsxllibrary', 'aimmsxllibrary': 'aimmsxllibrary',
}

# Links the link checker never follows: placeholders in examples, local servers, and the
# relative .html links between pages (the HTML build checks those already).
LINKCHECK_IGNORE = [
    r'http://localhost:\d+/?', r'http://0\.0\.0\.0[:/]\d+/?', r'http://127\.0\.0\.1[:/]\d+/?',
    r'\b[\w-]+\.html', r'\.\..+\.html#?\w*', r'_downloads/\w+\.pdf',
    r'http://your-server-name:\d+', r'https?://example\.com/?.*', r'https://yourproportal/?.*',
    r'https://your.*', r'https://cloud-name\.aimms\.cloud', r'https://cloud-name\.cloud\.aimms\.com',
]

# What a site may set, and what each option is for. Anything else is a TypeError, so a
# typo or a setting that belongs in the theme fails the build at once.
OPTIONS = {
    # required
    'title': 'the site name in the menu, the top bar and the breadcrumbs',
    'url': 'where the site is published, with a trailing slash',
    'home_page_title': 'the browser title of the home page',
    'home_page_description': 'the one-liner on the home page and in search results',
    'home_search_suggestions': 'comma separated search suggestions under the home page search',
    # optional
    'parent_site': 'the site this one is part of (the manuals: https://documentation.aimms.com/)',
    'section_icons': "icons per section: {'getting-started/index': 'start'}",
    'search_scope': "'all' (default) or 'site'",
    'menu_depth': 'how many levels the menu shows (default 4)',
    'menu_collapsed': 'the menu shows only the open branch, not the whole tree (default False). '
                      'Needed for big manuals: the whole tree is copied into every page.',
    'numbered_figures': 'number the figures and tables (default False)',
    'repo_url': 'the repository, for the Edit button (GitHub or GitLab)',
    'repo_path': 'the folder of the docs in that repository, when it is not the root',
    'exclude': 'extra files or folders to leave out of the build (drafts)',
    'linkcheck_ignore': 'extra links the link checker must skip (regular expressions)',
    'extra_files': 'extra files copied as they are into the site root (robots.txt goes by itself)',
    'bibtex_bibfiles': 'BibTeX files, for sites that cite literature',
    'old_folders': "renamed folders that get redirect pages: {'articles/': 'Articles/'}",
    'recent_include': 'pages that count as new for Recently added (globs, space separated)',
    'recent_exclude': 'pages that never count as new (globs, space separated)',
}
REQUIRED = ('title', 'url', 'home_page_title', 'home_page_description', 'home_search_suggestions')


def _confdir():
    for frame in inspect.stack()[2:]:
        if os.path.basename(frame.filename) == 'conf.py':
            return os.path.dirname(os.path.abspath(frame.filename))
    return os.getcwd()


def _norm(url):
    return url.rstrip('/') + '/'


def _intersphinx(own_url):
    # Sphinx wants one URL per name; a second name for the same site gets the URL without
    # its trailing slash, which links to the same pages.
    out, seen = {}, set()
    for name, key in INTERSPHINX_NAMES.items():
        uri = SITES[key]
        if _norm(uri) == own_url:
            continue
        if uri in seen:
            uri = uri.rstrip('/')
        seen.add(uri)
        out[name] = (uri, None)
    return out


def site_config(**site):
    unknown = sorted(set(site) - set(OPTIONS))
    if unknown:
        raise TypeError(
            'site_config: %s is not a site option. Shared settings live in '
            'sphinx_aimms_theme/site.py; the site options are: %s'
            % (', '.join(unknown), ', '.join(OPTIONS)))
    missing = [k for k in REQUIRED if not str(site.get(k, '')).strip()]
    if missing:
        raise TypeError('site_config: set %s.' % ', '.join(missing))

    confdir = _confdir()
    url = _norm(site['url'])
    on_ci = os.environ.get('CI') == 'true'

    extensions = [
        'sphinx.ext.todo',
        'sphinx.ext.mathjax',
        'sphinx.ext.intersphinx',
        'sphinx_aimms_theme',
        'sphinx_design',
        'sphinx_sitemap',
        'sphinx_last_updated_by_git',
    ]
    try:
        import sphinxcontrib.spelling  # noqa: F401  (needs the enchant C library)
        extensions.append('sphinxcontrib.spelling')
    except Exception:
        extensions.append('sphinx_aimms_theme.nospelling')
    if site.get('bibtex_bibfiles'):
        extensions.append('sphinxcontrib.bibtex')

    linkcheck_ignore = LINKCHECK_IGNORE + list(site.get('linkcheck_ignore', []))
    # The gating linkcheck run checks only the links inside the site; external sites rot and
    # rate-limit on their own schedule, so their run is allowed to fail.
    if os.environ.get('SPHINX_IGNORE_EXTERNAL_LINKS') == 'true':
        linkcheck_ignore.append(r'^https?://')

    extra = [f for f in ['robots.txt'] + list(site.get('extra_files', []))
             if os.path.exists(os.path.join(confdir, f))]

    theme_options = {
        'doc_title': site['title'],
        'home_page_title': site['home_page_title'],
        'home_page_description': site['home_page_description'],
        'home_search_suggestions': site['home_search_suggestions'],
        'section_icons': site.get('section_icons', {}),
        'search_scope': site.get('search_scope', 'all'),
        'parent_site': site.get('parent_site', ''),
        'recent_include': site.get('recent_include', ''),
        'recent_exclude': site.get('recent_exclude', ''),
        'logo_only': True,
        'prev_next_buttons_location': 'bottom',
        'style_external_links': True,
        'collapse_navigation': bool(site.get('menu_collapsed', False)),
        'sticky_navigation': True,
        'navigation_depth': site.get('menu_depth', 4),
        'titles_only': True,
        'display_local_toc': True,
        # analytics only on the published sites, never in a local build
        'google_tag_manager_id': 'GTM-5T37RFM',
        'generate_google_tag_manager': on_ci,
    }
    context = {'suffix': '.rst'}
    repo = site.get('repo_url', '').rstrip('/')
    if repo:
        theme_options['repo_url'] = repo
        theme_options['is_github' if 'github.com' in repo else 'is_gitlab'] = True
        if site.get('repo_path'):
            context['conf_py_path'] = site['repo_path'].strip('/') + '/'

    conf = {
        'project': site['title'],
        'author': 'aimms',
        'copyright': '2018-%d, aimms' % datetime.now().year,
        'version': '',
        'release': '',
        'language': 'en',
        'master_doc': 'index',
        'root_doc': 'index',
        'source_suffix': {'.rst': 'restructuredtext'},
        'extensions': extensions,
        'templates_path': [],
        'exclude_patterns': ['_build', 'Thumbs.db', '.DS_Store', '.venv', '.venv-*', 'README.md',
                             'AGENTS.md', 'CLAUDE.md'] + list(site.get('exclude', [])),
        # unmarked literal blocks (::) are aimms code; a block that is not aimms just shows
        # without colors instead of failing the build
        'highlight_language': 'aimms',
        'suppress_warnings': ['misc.highlighting_failure'],
        'pygments_style': 'default',
        'rst_prolog': '\n:tocdepth: 2\n',
        'numfig': bool(site.get('numbered_figures', False)),
        'add_function_parentheses': False,
        'todo_include_todos': False,
        'html_theme': 'sphinx_aimms_theme',
        'html_theme_options': theme_options,
        'html_context': context,
        'html_baseurl': url,
        'html_static_path': [],
        'html_extra_path': extra,
        'html_show_sourcelink': False,
        'html_use_index': True,
        'html_last_updated_fmt': '%b %d, %Y',
        'sitemap_url_scheme': '{link}',
        'intersphinx_mapping': _intersphinx(url),
        'intersphinx_disabled_reftypes': [],
        'linkcheck_ignore': linkcheck_ignore,
        'linkcheck_timeout': 15,
        'linkcheck_retries': 2,
        'spelling_lang': 'en_US',
        'spelling_word_list_filename': [
            os.path.join(os.path.dirname(__file__), 'spelling_wordlist.txt')
        ] + (['spelling_wordlist.txt'] if os.path.exists(os.path.join(confdir, 'spelling_wordlist.txt')) else []),
        'spelling_filters': ['enchant.tokenize.URLFilter',
                             'sphinx_aimms_theme.AIMMSspellingFilters.ProperNounsFilter'],
        # marks a conf.py that went through site_config (checked by sphinx_aimms_theme.check)
        'aimms_site_config': True,
        'aimms_old_folders': dict(site.get('old_folders', {})),
    }
    if site.get('bibtex_bibfiles'):
        conf['bibtex_bibfiles'] = list(site['bibtex_bibfiles'])
    return conf
