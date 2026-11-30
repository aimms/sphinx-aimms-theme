# Small site the CI "test" job builds with -W, using the theme as the built wheel.
# It touches the main parts of the theme (home page, section icons, menus, search index,
# aimms code and domain, release notes block), so a broken release fails here and not
# on the live sites.
project = "aimms theme test"
author = "aimms"
copyright = "aimms"

extensions = ["sphinx_aimms_theme"]
html_theme = "sphinx_aimms_theme"

html_theme_options = {
    "doc_title": "Theme test",
    "home_page_title": "aimms theme test",
    "home_page_description": "Test site for sphinx-aimms-theme",
    "home_search_suggestions": "Code, Release notes",
    "support_url": "https://www.aimms.com/support/",
    "section_icons": {"guide/index": "book", "guide/release-notes": "release"},
}
