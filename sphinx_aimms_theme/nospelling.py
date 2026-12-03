"""Stand-in for sphinxcontrib.spelling where the enchant library is missing (some local
machines): the pages' ``.. spelling:word-list::`` directives then do nothing instead of
failing the build. The pipeline image has enchant and runs the real spell check."""
from docutils.parsers.rst import Directive
from sphinx.domains import Domain


class WordList(Directive):
    has_content = True

    def run(self):
        return []


class SpellingDomain(Domain):
    name = 'spelling'
    label = 'Spelling (not available here)'
    directives = {'word-list': WordList}

    def merge_domaindata(self, docnames, otherdata):
        pass


def setup(app):
    app.add_domain(SpellingDomain)
    # the old name of the directive, still used by some pages
    app.add_directive('spelling', WordList)
    return {'parallel_read_safe': True, 'parallel_write_safe': True}
