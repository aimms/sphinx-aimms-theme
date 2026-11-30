"""``.. aimms-latest::`` shows the newest release of each release notes page.

    .. aimms-latest::
       :limit: 1

       release-notes
       cloud/release-notes-cloud-portal
       pro/release-notes

For each page it takes the first sections whose title has a full version number (26.8.1)
and links to them, with the page's title above. Read at build time from the pages
themselves, so it is never out of date.
"""
import re

from docutils import nodes
from docutils.parsers.rst import Directive, directives
from sphinx.util import logging

logger = logging.getLogger(__name__)
VERSION = re.compile(r'\d+\.\d+\.\d+')


class aimms_latest(nodes.General, nodes.Element):
    pass


class AimmsLatest(Directive):
    has_content = True
    option_spec = {'limit': directives.nonnegative_int}

    def run(self):
        env = self.state.document.settings.env
        node = aimms_latest()
        base = env.docname.rsplit('/', 1)[0] + '/' if '/' in env.docname else ''
        node['docs'] = [(l.strip()[1:] if l.strip().startswith('/') else base + l.strip())
                        for l in self.content if l.strip()]
        node['limit'] = self.options.get('limit', 1)
        return [node]


def _clean(title):
    return title.rstrip(' .').replace('AIMMS ', '').strip()


def _label(page):
    # aimms is always lowercase, also as a label
    text = page.replace('Release Notes', '').replace('Updates', '').strip(' .')
    return text.replace('AIMMS', 'aimms') or 'aimms'


def process_latest(app, doctree, fromdocname):
    env = app.builder.env
    for node in doctree.traverse(aimms_latest):
        box = nodes.container(classes=['aimms-home-latest'])
        for doc in node['docs']:
            if doc not in env.all_docs:
                logger.warning('aimms-latest: page %s not found', doc, location=node)
                continue
            found = []
            for sec in env.get_doctree(doc).traverse(nodes.section):
                title = sec.next_node(nodes.title)
                if title is None or not VERSION.search(title.astext()):
                    continue
                found.append((title.astext(), sec['ids'][0] if sec['ids'] else ''))
                if len(found) >= node['limit']:
                    break
            if not found:
                continue
            card = nodes.container(classes=['aimms-home-latest-item'])
            page = env.titles[doc].astext() if doc in env.titles else doc
            uri = app.builder.get_relative_uri(fromdocname, doc)
            label = nodes.paragraph(classes=['aimms-home-latest-page'])
            label += nodes.reference('', _label(page),
                                     internal=True, refuri=uri)
            card += label
            for text, anchor in found:
                p = nodes.paragraph(classes=['aimms-home-latest-release'])
                p += nodes.reference('', _clean(text), internal=True, refuri=uri + ('#' + anchor if anchor else ''))
                card += p
            more = nodes.paragraph(classes=['aimms-home-latest-all'])
            more += nodes.reference('', 'All release notes', internal=True, refuri=uri)
            card += more
            box += card
        node.replace_self(box)


def visit_skip(self, node):
    raise nodes.SkipNode


def setup(app):
    app.add_node(aimms_latest, html=(visit_skip, None), latex=(visit_skip, None), text=(visit_skip, None))
    app.add_directive('aimms-latest', AimmsLatest)
    app.connect('doctree-resolved', process_latest)
