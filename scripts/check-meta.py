"""List the pages of a docs repo that miss their meta description or keywords.

Every page of the aimms help sites starts with (see AGENTS.md in each docs repo):

    .. meta::
       :description: One sentence of 120 to 160 characters.
       :keywords: 5 to 10, comma, separated, terms

Usage, from the theme folder or anywhere:

    python scripts/check-meta.py ../how-to             # summary + the pages to fix
    python scripts/check-meta.py ../how-to --csv out.csv
"""
import csv
import re
import sys
from pathlib import Path

SKIP_DIRS = {'_build', '.venv', '.venv-sphinx', 'venv', 'aimms-plugins', '_templates', 'node_modules', '.git'}
TITLE = re.compile(r'^(?P<t>[^\s.].*)\n(?P<u>([=\-~^*"+#`])\3{2,})\s*$', re.M)


def pages(root):
    for p in sorted(root.rglob('*.rst')):
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS or part.startswith('.') for part in rel.parts[:-1]):
            continue
        yield p, rel


def check(path):
    text = path.read_text(encoding='utf-8', errors='replace')
    if not TITLE.search(text):
        return None  # a fragment that is included somewhere, not a page
    desc = re.search(r'^\s+:description:\s*(.+)$', text, re.M)
    kw = re.search(r'^\s+:keywords:\s*(.+)$', text, re.M)
    issues = []
    if not desc:
        issues.append('no description')
    else:
        n = len(desc.group(1).strip())
        if n < 60 or n > 200:
            issues.append('description %d chars' % n)
    if not kw:
        issues.append('no keywords')
    else:
        k = len([x for x in kw.group(1).split(',') if x.strip()])
        if k < 3:
            issues.append('%d keywords' % k)
    return issues


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    root = Path(argv[0])
    out = argv[argv.index('--csv') + 1] if '--csv' in argv else None
    rows, total = [], 0
    for p, rel in pages(root):
        issues = check(p)
        if issues is None:
            continue
        total += 1
        if issues:
            rows.append((str(rel).replace('\\', '/'), ', '.join(issues)))
    print('%s: %d pages, %d complete, %d to fix' % (root, total, total - len(rows), len(rows)))
    for rel, issues in rows[:200]:
        print('  %-70s %s' % (rel, issues))
    if len(rows) > 200:
        print('  ... %d more (use --csv)' % (len(rows) - 200))
    if out:
        with open(out, 'w', newline='', encoding='utf-8') as f:
            csv.writer(f).writerows([('page', 'issues')] + rows)
        print('written: ' + out)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
