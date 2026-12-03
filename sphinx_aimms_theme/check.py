"""Checks a site's conf.py against what every aimms help site needs.

Each problem is a Sphinx warning of type ``aimms.config``. The docs pipelines build with
``-W``, so a conf.py change that breaks the shared setup fails the pipeline instead of
reaching the live site unnoticed. A site that really needs an exception can add
``suppress_warnings = ['aimms.config']`` to its conf.py.
"""
import os

import sphinx
from sphinx.util import logging

from . import siteconf

logger = logging.getLogger(__name__)

REQUIRED = {
    'doc_title': 'the site name in the menu and the breadcrumbs',
    'home_page_title': 'the browser title of the home page',
    'home_page_description': 'the one-liner on the home page and in search results',
    'home_search_suggestions': 'the search suggestions under the home page search',
}

# options that belonged to the old look and now do nothing, or do harm
RETIRED = {
    'generate_aimms_support_menu': 'the old blue support menu is replaced by the top bar (Contact support)',
    'aimms_support_menu_id': 'the old blue support menu is replaced by the top bar (Contact support)',
    'display_help_and_feedback': 'the Help & feedback block is replaced by the help band at the end of each page',
}


def _warn(msg):
    logger.warning('aimms help site check: ' + msg, type='aimms', subtype='config')


def check_config(app, config):
    if config.html_theme != 'sphinx_aimms_theme':
        return
    opts = config.html_theme_options or {}
    for key, why in REQUIRED.items():
        if not str(opts.get(key, '') or '').strip():
            _warn("html_theme_options['%s'] is not set (%s)." % (key, why))
    for key, why in RETIRED.items():
        if key in opts:
            _warn("remove html_theme_options['%s']: %s." % (key, why))
    if not config.language:
        _warn("set language = 'en' in conf.py.")
    conf_py = os.path.join(app.confdir or '', 'conf.py')
    if not config.aimms_site_config:
        _warn('conf.py does not use site_config. ' + siteconf.FIX)
    elif os.path.exists(conf_py):
        for line, msg in siteconf.read(conf_py)[1]:
            _warn('conf.py line %d: %s %s' % (line, msg, siteconf.FIX))
    if sphinx.version_info[0] < 8:
        _warn('built with Sphinx %s; the aimms help sites use Sphinx 8 (see pyproject.toml).' % sphinx.__version__)


# the PDF builds (latex) used the old AIMMS logo files; the theme ships the new one
OLD_LATEX_LOGOS = ('aimms_logo', 'aimms-logo-s-rgb', 'aimms-logo-h-rgb')
PRINT_LOGO = os.path.join(os.path.dirname(__file__), 'static', 'aimms-logo-print.png')


def brand_latex_logo(app, config):
    if config.html_theme != 'sphinx_aimms_theme':
        return
    logo = os.path.basename(config.latex_logo or '').lower()
    if not logo or logo.startswith(OLD_LATEX_LOGOS):
        config.latex_logo = PRINT_LOGO


def setup(app):
    app.add_config_value('aimms_site_config', False, 'env')
    app.connect('config-inited', brand_latex_logo)
    app.connect('config-inited', check_config)
