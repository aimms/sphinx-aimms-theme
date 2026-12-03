#!/usr/bin/env bash
# Move every docs repo to a new sphinx-aimms-theme version in one go (Git Bash).
#
#   ./scripts/update-all.sh 1.4.1            # branch, lock, sync, guidelines, build, commit
#   ./scripts/update-all.sh 1.4.1 --no-build # skip the local build (CI builds anyway)
#
# Each repo gets a branch feature/theme-<version>, made from the branch it is on
# (normally master after the merges). Nothing is pushed: push the branches yourself
# (Sourcetree) and open the MRs.
#   SITES="webui aimmspy" ./scripts/update-all.sh 1.4.1   # only these
#
# Expects the docs repos next to the theme repo (../documentation, ../how-to, ...).
# documentation goes first: the manuals read its aimms-menu.json.
# A repo whose build fails is not committed; the summary at the end says which.
set -u
VERSION="${1:?usage: update-all.sh <version> [--no-build]}"; shift
BUILD=1
for a in "$@"; do
  case "$a" in --no-build) BUILD=0 ;; esac
done
NEW="feature/theme-$VERSION"

THEME="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="$(dirname "$THEME")"
# name|docs folder|target branch (the new branch always starts from it)|commit prefix
ALL="documentation|documentation|master|
function-reference|function-reference|master|
language-reference|language-reference|master|
user-guide|user-guide|master|
how-to|how-to|master|
scn|scn-app/documentation|main|
webui|webui/webui/documentation|master|[doc] 
aimmspy|aimmspy/documentation|main|[doc] "

# 1. wait until PyPI serves the version (it can take a few minutes after the release)
echo "Waiting for sphinx-aimms-theme $VERSION on PyPI..."
for i in $(seq 1 40); do
  if curl -fs "https://pypi.org/pypi/sphinx-aimms-theme/$VERSION/json" >/dev/null; then echo "  found"; break; fi
  [ "$i" = 40 ] && { echo "  not on PyPI after 20 minutes, stopping"; exit 1; }
  sleep 30
done

REPORT=""
while IFS='|' read -r NAME DIR TARGET PREFIX; do
  [ -z "$NAME" ] && continue
  if [ -n "${SITES:-}" ] && [[ " $SITES " != *" $NAME "* ]]; then continue; fi
  echo; echo "================ $NAME"
  cd "$ROOT/$DIR" 2>/dev/null || { REPORT+="$NAME: folder not found\n"; continue; }
  # always from the target branch as it is on GitLab; if fetching does not work here (ssh),
  # from the local one: update it first (pull in Sourcetree)
  # FROM_BRANCH=<branch> starts from another branch instead (an open MR that is not merged yet)
  if [ -n "${FROM_BRANCH:-}" ]; then BASE="$FROM_BRANCH"
  elif git fetch -q origin "$TARGET" 2>/dev/null; then BASE="origin/$TARGET"; else
    BASE="$TARGET"; echo "could not fetch: starting from the local $TARGET, make sure it is up to date"
  fi
  if [ "$(git branch --show-current)" = "$NEW" ]; then
    echo "already on $NEW"
  elif git show-ref --verify --quiet "refs/heads/$NEW"; then
    git switch -q "$NEW" || { REPORT+="$NAME: could not switch to $NEW (local changes?)\n"; continue; }
    echo "switched to existing $NEW"
  else
    git switch -q -c "$NEW" "$BASE" || { REPORT+="$NAME: could not create $NEW from $BASE (local changes? commit or stash them)\n"; continue; }
    echo "created $NEW from $BASE"
  fi
  FROM="$BASE"

  # 1.5: conf.py becomes site_config and pyproject.toml lists only the theme (once per repo)
  MIGRATED=""
  if ! grep -q site_config conf.py; then
    uv run python "$THEME/scripts/migrate-site.py" . || { REPORT+="$NAME: migrate-site.py failed\n"; continue; }
    rm -f conf.py.old
    MIGRATED=" (conf.py now site_config)"
  fi
  # --refresh-package: uv may still have the index from before the release in its cache
  uv lock --upgrade-package sphinx-aimms-theme --refresh-package sphinx-aimms-theme --quiet || { REPORT+="$NAME: uv lock failed\n"; continue; }
  GOT="$(grep -A1 'name = "sphinx-aimms-theme"' uv.lock | sed -n 's/version = "\(.*\)"/\1/p')"
  [ "$GOT" != "$VERSION" ] && { REPORT+="$NAME: lock has $GOT, not $VERSION\n"; continue; }
  uv sync --quiet || { REPORT+="$NAME: uv sync failed\n"; continue; }
  uv run python -m sphinx_aimms_theme.guidelines >/dev/null

  if [ "$BUILD" = 1 ]; then
    EXTRA=()
    # how-to: the local draft articles 901-971 are not in git, keep them out of the build
    [ "$NAME" = how-to ] && EXTRA=(-D "exclude_patterns=_build,.venv,articles/9[0-7][0-9]")
    if ! uv run sphinx-build -E -W --keep-going -q -b html "${EXTRA[@]}" . _build/html; then
      REPORT+="$NAME: BUILD FAILED, not committed\n"; continue
    fi
  fi

  # the shared setup must pass the lint (page problems are not this commit's business)
  if ! uv run python -m sphinx_aimms_theme.lint --base HEAD --quiet; then
    REPORT+="$NAME: lint: the shared setup is not clean yet (see above; usually the docs jobs in .gitlab-ci.yml)\n"
  fi
  git add uv.lock AGENTS.md CLAUDE.md conf.py pyproject.toml 2>/dev/null
  if git diff --cached --quiet; then
    REPORT+="$NAME: already on $VERSION, nothing to commit\n"; continue
  fi
  git commit -q -m "${PREFIX}Move to sphinx-aimms-theme $VERSION" || { REPORT+="$NAME: commit failed\n"; continue; }
  REPORT+="$NAME: committed on $NEW (from $FROM)$MIGRATED\n"
done <<< "$ALL"

echo; echo "================ summary"; printf "$REPORT"
echo; echo "Push the $NEW branches (Sourcetree) and open the MRs."
