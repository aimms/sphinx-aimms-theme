"""The debt dashboard: what the lint finds in every docs repo, on one page.

Runs the lint in report mode on each repo next to the theme folder and writes
docs-debt.html (and docs-debt.json) in the current folder:

    python scripts/debt-report.py                 # the repos of scripts/update-all.sh
    python scripts/debt-report.py ../how-to ...   # only these

No Sphinx needed. The page shows, per site, how many pages have a meta block and how many
problems of each kind are left; run it again later to see the numbers go down.
"""
import html
import json
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

THEME = Path(__file__).resolve().parents[1]
ROOT = THEME.parent
REPOS = ['documentation', 'function-reference', 'language-reference', 'user-guide', 'how-to',
         'scn-app/documentation', 'webui/webui/documentation', 'aimmspy/documentation']
LINT = THEME / 'sphinx_aimms_theme' / 'lint.py'


def run(docs):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 's.json'
        subprocess.run([sys.executable, str(LINT), str(docs), '--report', '--quiet', '--summary', str(out)],
                       capture_output=True, text=True)
        return json.loads(out.read_text(encoding='utf-8')) if out.exists() else None


def main(args):
    if args[:1] == ['--json']:   # summaries written by the docs_lint jobs (docs-debt.json artifacts)
        data = [json.loads(Path(p).read_text(encoding='utf-8')) for p in args[1:]]
    else:
        repos = [Path(a).resolve() for a in args] or [ROOT / r for r in REPOS]
        data = [d for d in (run(r) for r in repos if (r / 'conf.py').exists()) if d]
    Path('docs-debt.json').write_text(json.dumps(data, indent=1), encoding='utf-8')
    rules = data[0]['rules'] if data else {}
    # page problems only: the repo rules are the shared setup, fixed once per repo
    order = [k for k in rules if rules[k]['scope'] != 'repo' and any(d['counts'].get(k) for d in data)]
    order.sort(key=lambda k: -sum(d['counts'].get(k, 0) for d in data))
    rows = []
    for d in data:
        pct = 100 * d['pages_with_meta'] / max(d['pages'], 1)
        cells = ''.join('<td class="n%s">%s</td>' % (' zero' if not d['counts'].get(k) else '',
                                                    '{:,}'.format(d['counts'].get(k, 0))) for k in order)
        rows.append('<tr><th>%s</th><td class="n">%s</td><td><div class="bar"><span style="width:%.0f%%"></span>'
                    '</div>%.0f%%</td>%s</tr>' % (html.escape(d['site']), '{:,}'.format(d['pages']), pct, pct, cells))
    head = ''.join('<th title="%s">%s</th>' % (html.escape(rules[k]['title']), html.escape(k)) for k in order)
    page = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>aimms help sites: docs debt</title>
<style>
body{font:14px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;margin:32px;color:#000}
h1{font-size:22px;margin:0 0 4px} p{color:#444;max-width:780px}
table{border-collapse:collapse;margin-top:20px;font-variant-numeric:tabular-nums}
th,td{padding:6px 10px;border-bottom:1px solid #e5e5e5;text-align:left;white-space:nowrap}
thead th{font-weight:600;font-size:12px;color:#444;vertical-align:bottom;writing-mode:vertical-rl;transform:rotate(180deg);height:150px}
thead th:first-child,thead th:nth-child(2),thead th:nth-child(3){writing-mode:horizontal-tb;transform:none;height:auto}
td.n{text-align:right} td.zero{color:#bbb}
.bar{display:inline-block;width:90px;height:8px;background:#eee;border-radius:4px;margin-right:8px;vertical-align:middle}
.bar span{display:block;height:100%%;background:#BCEC48;border-radius:4px}
</style></head><body>
<h1>aimms help sites: docs debt</h1>
<p>What the docs lint (sphinx-aimms-theme) finds in each site, %s. These old problems never
block a merge: the lint only blocks problems in what a branch changes, so every page someone
edits comes out clean and these numbers go down over time. Hover a column for the rule.</p>
<table><thead><tr><th>Site</th><th>Pages</th><th>With meta</th>%s</tr></thead>
<tbody>%s</tbody></table></body></html>""" % (date.today().isoformat(), head, ''.join(rows))
    Path('docs-debt.html').write_text(page, encoding='utf-8')
    print('docs-debt.html written (%d sites)' % len(data))


if __name__ == '__main__':
    main(sys.argv[1:])
