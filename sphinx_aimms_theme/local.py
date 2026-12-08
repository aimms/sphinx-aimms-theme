"""Build and check a docs repo on your own computer, the way the pipeline does.

Run it in the docs folder of any aimms help site (the folder with conf.py):

    uv run python -m sphinx_aimms_theme.local

In order, with the same commands as the pipeline:

1. the HTML build, with -W (every warning is an error);
2. the docs lint, compared with the main branch of the repo (origin/main or origin/master);
3. the spell check;
4. the link check of the links inside the site.

All four always run, so you see every problem at once. At the end it starts a local web server
and opens the site in your browser: the search and the menus need a server, they do not work
from file://. Stop the server with Ctrl+C.

Options: --no-serve (only the checks), --base <branch> (another branch to compare with),
--port <n> (default 8000).

The exit code is 0 when all checks pass, so it also works in scripts.
"""
import argparse
import functools
import http.server
import os
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path


def _base_branch():
    for ref in ('origin/main', 'origin/master'):
        ok = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', ref],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
        if ok:
            return ref
    return None


def _run(title, cmd, env=None):
    print('\n=== ' + title, flush=True)
    code = subprocess.run(cmd, env=env).returncode
    print('=== ' + title + (': OK' if code == 0 else ': FAILED'), flush=True)
    return code == 0


def _serve(folder, port):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(folder))
    for p in range(port, port + 20):
        try:
            server = http.server.ThreadingHTTPServer(('127.0.0.1', p), handler)
            break
        except OSError:
            continue
    else:
        print('No free port found from %d on; open %s yourself.' % (port, folder))
        return
    url = 'http://127.0.0.1:%d/' % server.server_address[1]
    print('\nThe site is at %s (Ctrl+C to stop).' % url, flush=True)
    threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m sphinx_aimms_theme.local',
                                 description='Build and check this docs repo like the pipeline.')
    ap.add_argument('--base', help='branch to compare with (default: origin/main or origin/master)')
    ap.add_argument('--no-serve', action='store_true', help='only run the checks')
    ap.add_argument('--port', type=int, default=8000)
    args = ap.parse_args(argv)

    if not Path('conf.py').is_file():
        print('Run this in the docs folder of the repo, the folder with conf.py.')
        return 2

    py = sys.executable
    results = {}
    results['HTML build'] = _run('HTML build', [py, '-m', 'sphinx', '-W', '--keep-going', '-b', 'html', '.', '_build/html'])

    base = args.base or _base_branch()
    if base:
        results['docs lint'] = _run('docs lint (compared with %s)' % base,
                                    [py, '-m', 'sphinx_aimms_theme.lint', '--base', base])
    else:
        print('\n=== docs lint: skipped, no origin/main or origin/master. Run git fetch, or pass --base.')
        results['docs lint'] = False

    results['spell check'] = _run('spell check', [py, '-m', 'sphinx', '-W', '--keep-going', '-b', 'spelling', '.', '_build/spelling'])

    env = dict(os.environ, SPHINX_IGNORE_EXTERNAL_LINKS='true')
    results['link check'] = _run('link check (links inside the site)',
                                 [py, '-m', 'sphinx', '-W', '--keep-going', '-b', 'linkcheck', '.', '_build/linkcheck'], env=env)

    print('\nSummary:')
    for name, ok in results.items():
        print('  %-12s %s' % (name, 'OK' if ok else 'FAILED'))
    failed = [n for n, ok in results.items() if not ok]
    print('All checks pass: the pipeline should be green.' if not failed
          else 'Fix the problems above before you push: the pipeline runs the same checks.')

    if not args.no_serve and Path('_build/html/index.html').is_file():
        _serve(Path('_build/html').resolve(), args.port)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
