"""Redirect pages for folders a site renamed (site option ``old_folders``).

How-to renamed Articles, C_Examples and C_Toolkit to articles, examples and toolkit. After
each HTML build every page under a renamed folder also gets a small page at its old URL that
sends the reader on (keeping any #anchor), so links from search engines, the community,
GitHub READMEs and the other help sites keep working.
"""
import os

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>This page has moved</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{canonical}">
<meta http-equiv="refresh" content="0; url={rel}">
<script>location.replace("{rel}" + location.hash);</script>
</head><body><p>This page has moved to <a href="{rel}">{canonical}</a>.</p></body></html>
"""


def write_old_urls(app, exception):
    folders = app.config.aimms_old_folders or {}
    if exception or not folders or app.builder.format != 'html':
        return
    base = (app.config.html_baseurl or '').rstrip('/') + '/'
    for doc in app.env.found_docs:
        for new, old in folders.items():
            if not doc.startswith(new):
                continue
            target = app.builder.get_target_uri(doc)
            old_path = old + target[len(new):]
            path = os.path.join(app.outdir, old_path)
            page = os.path.join(app.outdir, target)
            # Windows: Articles and articles are the same folder; never overwrite the page
            if os.path.exists(path) and os.path.samefile(path, page):
                continue
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                # relative, so it also works on staging and in a local build
                rel = '../' * old_path.count('/') + target
                f.write(PAGE.format(rel=rel, canonical=base + target))


def setup(app):
    app.add_config_value('aimms_old_folders', {}, 'html')
    app.connect('build-finished', write_old_urls)
