"""AI review of a docs MR: what the lint cannot check, as one comment on the MR.

The lint (sphinx_aimms_theme.lint) checks the rules a machine can measure. This asks Claude
to read the changed pages against AGENTS.md for the rest: is the page clear, does it say
what the reader needs, is the structure right, does the wording follow the guidelines.
The result is one comment on the MR, updated on every push. Advice only: never fails.

In CI (job docs_ai_review in sphinx-aimms-theme/ci/docs-jobs.yml), with the variables
ANTHROPIC_API_KEY and DOCS_REVIEW_TOKEN (project access token, scope api). Optional:
DOCS_REVIEW_MODEL (default below).

Locally, to see what it would say (needs ANTHROPIC_API_KEY, posts nothing):

    uv run python -m sphinx_aimms_theme.review --base origin/master --dry-run
"""
import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

try:
    from .lint import git
except ImportError:
    from lint import git

MARKER = '<!-- aimms-docs-review -->'
MODEL = os.environ.get('DOCS_REVIEW_MODEL', 'claude-sonnet-4-5')
MAX_DIFF = 80_000

SYSTEM = """You review changes to the aimms help sites (Sphinx, reStructuredText) for the docs team.
You get the site's guidelines (AGENTS.md) and the diff of the MR.

An automatic lint already checks, and blocks the MR on: meta blocks and their length, title
length, file names, toctrees, image alt text and folders, em dashes, "AIMMS" in capitals,
raw HTML and HTML links. Do NOT comment on any of those.

Comment only on what a careful human editor would catch and a script cannot:
- the page does not tell the reader what they need, or buries it; missing steps; wrong order
- unclear, wordy or passive sentences; jargon a customer would not know
- headings that do not say what the section is about; Title Case headings
- a meta description that is vague or repeats the title
- wording against the guidelines (filler words, "please note", missing version gates,
  UI labels not in bold, links that should be :doc:/:ref:)
- facts that look wrong or inconsistent within the diff

Rules for your answer:
- Markdown. At most 10 points, most important first. Each point: `file.rst` line N, what is
  wrong, and the fix (a rewritten sentence when that is the fix).
- Only about added or changed lines. Never about the rest of the page.
- Short and concrete. No praise, no summary of the change, no em dashes.
- If there is nothing worth changing, answer exactly: No comments."""


def ask_claude(agents, diff):
    body = json.dumps({
        'model': MODEL,
        'max_tokens': 2000,
        'system': SYSTEM,
        'messages': [{'role': 'user', 'content': '<guidelines>\n%s\n</guidelines>\n\n<diff>\n%s\n</diff>' % (agents, diff)}],
    }).encode()
    req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=body, headers={
        'x-api-key': os.environ['ANTHROPIC_API_KEY'],
        'anthropic-version': '2023-06-01',
        'content-type': 'application/json',
    })
    with urllib.request.urlopen(req, timeout=180) as r:
        data = json.load(r)
    return ''.join(c.get('text', '') for c in data.get('content', [])).strip()


def gitlab(method, path, payload=None):
    url = os.environ['CI_API_V4_URL'] + path
    req = urllib.request.Request(url, method=method, data=json.dumps(payload).encode() if payload else None,
                                 headers={'PRIVATE-TOKEN': os.environ['DOCS_REVIEW_TOKEN'],
                                          'content-type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def post(text):
    mr = '/projects/%s/merge_requests/%s/notes' % (os.environ['CI_PROJECT_ID'], os.environ['CI_MERGE_REQUEST_IID'])
    body = '%s\n### Docs review (Claude)\n\n%s\n\n<sub>Advice on what the lint cannot check, against AGENTS.md. ' \
           'Updated on every push. It never blocks the merge.</sub>' % (MARKER, text)
    for note in gitlab('GET', mr + '?per_page=100&sort=desc'):
        if MARKER in (note.get('body') or ''):
            gitlab('PUT', '%s/%s' % (mr, note['id']), {'body': body})
            return
    gitlab('POST', mr, {'body': body})


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m sphinx_aimms_theme.review')
    ap.add_argument('docs', nargs='?', default='.')
    ap.add_argument('--base', required=True, help='the target branch, e.g. origin/master')
    ap.add_argument('--dry-run', action='store_true', help='print the review, post nothing')
    a = ap.parse_args(argv)
    docs = Path(a.docs).resolve()
    if not os.environ.get('ANTHROPIC_API_KEY'):
        print('docs review: ANTHROPIC_API_KEY is not set, skipped.')
        return 0
    base = a.base
    if not git(docs, 'rev-parse', '--verify', '--quiet', base + '^{commit}', check=False).strip():
        git(docs, 'fetch', '--quiet', 'origin', base.split('/', 1)[-1], check=False)
        base = 'FETCH_HEAD'
    mb = git(docs, 'merge-base', base, 'HEAD', check=False).strip() or base
    diff = git(docs, 'diff', '--no-color', '-U3', mb, '--', '*.rst')
    if not diff.strip():
        print('docs review: no page changed.')
        return 0
    if len(diff) > MAX_DIFF:
        diff = diff[:MAX_DIFF] + '\n[diff cut here: the MR is larger than the review reads]'
    agents = (docs / 'AGENTS.md').read_text(encoding='utf-8', errors='replace') if (docs / 'AGENTS.md').exists() else ''
    try:
        text = ask_claude(agents, diff)
    except Exception as e:
        print('docs review: Claude did not answer (%s).' % e)
        return 0
    print(text)
    if not a.dry_run:
        try:
            post(text)
            print('\ndocs review: posted on the MR.')
        except Exception as e:
            print('docs review: could not post the comment (%s).' % e)
    return 0


if __name__ == '__main__':
    sys.exit(main())
