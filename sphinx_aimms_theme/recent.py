"""``.. aimms-recent::`` lists the first articles of a "recently added" page,
each with its title and one-liner (the article's ``.. meta:: :description:``).

    .. aimms-recent:: /Recently_added
       :limit: 6

Built at build time, so it also works when the site is opened from disk.
"""
from docutils import nodes
from docutils.parsers.rst import Directive, directives
from sphinx.util import logging

logger = logging.getLogger(__name__)


class aimms_recent(nodes.General, nodes.Element):
    pass


class AimmsRecent(Directive):
    required_arguments = 1
    option_spec = {'limit': directives.nonnegative_int}

    def run(self):
        env = self.state.document.settings.env
        node = aimms_recent()
        target = self.arguments[0]
        if target.startswith('/'):
            target = target[1:]
        else:
            base = env.docname.rsplit('/', 1)[0] + '/' if '/' in env.docname else ''
            target = base + target
        node['docname'] = target
        node['limit'] = self.options.get('limit', 6)
        return [node]


def _description(doctree):
    for n in doctree.traverse(nodes.Element):
        if n.get('name') == 'description' and n.get('content'):
            return n['content']
    return ''


def _resolve(target, fromdoc):
    if target.startswith('/'):
        return target[1:]
    base = fromdoc.rsplit('/', 1)[0] + '/' if '/' in fromdoc else ''
    return base + target


def process_recent(app, doctree, fromdocname):
    env = app.builder.env
    for node in doctree.traverse(aimms_recent):
        src = node['docname']
        if src not in env.all_docs:
            logger.warning('aimms-recent: page %s not found', src, location=node)
            node.replace_self([])
            continue
        source_tree = env.get_doctree(src)
        docs = []
        for ref in source_tree.traverse(lambda n: n.tagname == 'pending_xref'):
            if ref.get('reftype') != 'doc':
                continue
            doc = _resolve(ref['reftarget'], src)
            if doc in env.all_docs and doc not in docs:
                docs.append(doc)
            if len(docs) >= node['limit']:
                break
        ul = nodes.bullet_list()
        for doc in docs:
            title = env.titles[doc].astext() if doc in env.titles else doc
            ref = nodes.reference('', title, internal=True,
                                  refuri=app.builder.get_relative_uri(fromdocname, doc))
            ref['classes'].append('reference')
            ref['classes'].append('internal')
            item = nodes.list_item('', nodes.paragraph('', '', ref))
            desc = _description(env.get_doctree(doc))
            if desc:
                item += nodes.inline(desc, desc, classes=['aimms-home-recent-desc'])
            ul += item
        box = nodes.container(classes=['aimms-home-recent'])
        box += ul
        node.replace_self(box)


def setup(app):
    app.add_node(aimms_recent)
    app.add_directive('aimms-recent', AimmsRecent)
    app.connect('doctree-resolved', process_recent)
