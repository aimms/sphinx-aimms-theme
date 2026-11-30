"""``.. aimms-pdf::`` shows a PDF inside the page, with links to open it in a new tab or download it.

Usage::

    .. aimms-pdf:: https://documentation.aimms.com/_downloads/AIMMS_modeling.pdf
       :title: aimms Modeling Guide
       :height: 900

The browser's own PDF viewer shows the file, so the server must send it inline (not as a
download). On small screens only the two links are shown: embedded PDFs work badly there.
"""
import html as _html

from docutils import nodes
from docutils.parsers.rst import Directive, directives


class AimmsPdf(Directive):
    required_arguments = 1
    final_argument_whitespace = False
    option_spec = {
        'title': directives.unchanged,
        'height': directives.positive_int,
    }

    def run(self):
        url = self.arguments[0].strip()
        title = self.options.get('title') or 'PDF'
        height = self.options.get('height', 900)
        u = _html.escape(url, quote=True)
        t = _html.escape(title, quote=True)
        html = (
            '<div class="aimms-pdf" data-title="%(t)s">'
            '<object class="aimms-pdf-frame" data="%(u)s#view=FitH" type="application/pdf" '
            'title="%(t)s" style="height:%(h)dpx"></object>'
            '<div class="aimms-pdf-actions">'
            '<a class="aimms-pdf-open" href="%(u)s" target="_blank" rel="noopener">Open in a new tab</a>'
            '<a class="aimms-pdf-download" href="%(u)s" download>Download PDF</a>'
            '</div></div>' % {'u': u, 't': t, 'h': height})
        return [nodes.raw('', html, format='html')]


def setup(app):
    app.add_directive('aimms-pdf', AimmsPdf)
    return {'parallel_read_safe': True, 'parallel_write_safe': True}
