# Small site the CI "test" job builds with -W, using the theme as the built wheel.
# It touches the main parts of the theme (home page, section icons, menus, search index,
# aimms code and domain, release notes block), so a broken release fails here and not
# on the live sites. Like every aimms help site, it only sets its own values.
from sphinx_aimms_theme.site import site_config

globals().update(site_config(
    title='Theme test',
    url='https://example.com/aimms-theme-test/',
    home_page_title='aimms theme test',
    home_page_description='Test site for sphinx-aimms-theme',
    home_search_suggestions='Code, Release notes',
    section_icons={
        'guide/index': 'book',
        'guide/release-notes': 'release',
    },
))
