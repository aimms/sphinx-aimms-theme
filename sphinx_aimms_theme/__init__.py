from os import path
from sphinx.util import logging
from datetime import datetime

def setup_my_func(app, pagename, templatename, context, doctree):
   # The template function
   def current_year():
       return str(datetime.now().year)
   # Add it to the page's context
   context['current_year'] = current_year

def setup(app):

    # Import the necessary python files for the custom AIMMS lexer, and the custom AIMMS domain
    from .AIMMSLexer import AIMMSLexer
    from .AIMMSDomain import AIMMSDomain
    from pygments.formatters import HtmlFormatter
    app.add_lexer("aimms", AIMMSLexer)
    logger = logging.getLogger(__name__)
    logger.info('AIMMS Lexer added')
    app.add_domain(AIMMSDomain)
    # the home pages and the example cards use sphinx-design grids and cards
    try:
        app.setup_extension('sphinx_design')
    except Exception:
        logging.getLogger(__name__).warning(
            'aimms help site check: install sphinx-design (see pyproject.toml); the home page cards need it.',
            type='aimms', subtype='config')
    from . import recent
    recent.setup(app)
    from . import page
    page.setup(app)
    from . import check
    check.setup(app)
    from . import search
    search.setup(app)
    from . import menus
    menus.setup(app)
    from . import latest
    latest.setup(app)
    from . import pdf
    pdf.setup(app)
    from . import redirects
    redirects.setup(app)
    logger.info('AIMMS Domain added')
    
    # Make current_time() function accessible in the template (see https://www.sphinx-doc.org/en/master/development/theming.html#defining-custom-template-functions)
    app.connect("html-page-context", setup_my_func)
    
    # See http://www.sphinx-doc.org/en/stable/theming.html#distribute-your-theme-as-a-python-package
    app.add_html_theme('sphinx_aimms_theme', path.abspath(path.dirname(__file__)))
    
    # including javascript for the copy code functionality
    app.add_js_file('copycode.js')
    # page tools: page tools row, Copy page as Markdown, Used on this page
    app.add_js_file('aimms.js')

    # AIMMSDomain merges its data, so documents can be read in parallel (sphinx-build -j)
    return {'parallel_read_safe': True, 'parallel_write_safe': True}
