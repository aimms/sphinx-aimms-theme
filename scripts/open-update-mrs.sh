#!/usr/bin/env bash
# Opens one merge request per docs repo that moves it to the sphinx-aimms-theme version just
# published: uv.lock on the new version and AGENTS.md / CLAUDE.md generated again. Runs in the
# theme pipeline after the deploy job (job update_docs_repos), so nobody has to update the repos
# by hand. The pipeline of each MR then builds and lints that site with the new theme.
#
# Needs DOCS_BOT_TOKEN: a token that may push branches to the repos below (scopes api and
# write_repository; role Developer on each repo). Without it the job is skipped.
#
#   bash scripts/open-update-mrs.sh [version]     (default: the version in setup.py)
set -u

VERSION="${1:-$(sed -n "s/^ *version *= *'\([^']*\)'.*/\1/p" setup.py)}"
HOST="${CI_SERVER_HOST:-gitlab.aimms.com}"
BRANCH="feature/sphinx-aimms-theme-$VERSION"
: "${DOCS_BOT_TOKEN:?DOCS_BOT_TOKEN is not set}"

# project path | docs folder in it | target branch | commit prefix
REPOS="aimms/documentation|.|master|
aimms/customer-support/function-reference|.|master|
aimms/customer-support/language-reference|.|master|
aimms/customer-support/user-guide|.|master|
aimms/doc/aimms-how-to|.|master|
aimms/SC_Navigator/applications|documentation|main|
aimms/webui|webui/documentation|master|[doc]
aimms/adxp/aimms_api_py|documentation|main|[doc] "

echo "Waiting for sphinx-aimms-theme $VERSION on PyPI..."
for i in $(seq 1 40); do
  curl -fs "https://pypi.org/pypi/sphinx-aimms-theme/$VERSION/json" >/dev/null && break
  [ "$i" = 40 ] && { echo "not on PyPI after 20 minutes"; exit 1; }
  sleep 30
done

git config --global user.name "aimms docs bot"
git config --global user.email "${DOCS_BOT_EMAIL:-support@aimms.com}"
WORK="$(mktemp -d)"
REPORT=""
FAILED=0

while IFS='|' read -r PROJECT DIR TARGET PREFIX; do
  [ -z "$PROJECT" ] && continue
  echo; echo "================ $PROJECT"
  URL="https://oauth2:${DOCS_BOT_TOKEN}@${HOST}/${PROJECT}.git"
  if git ls-remote --exit-code --heads "$URL" "$BRANCH" >/dev/null 2>&1; then
    REPORT+="$PROJECT: $BRANCH exists already, skipped\n"; continue
  fi
  D="$WORK/$(basename "$PROJECT")"
  # only the docs folder of the big monorepos
  if [ "$DIR" = "." ]; then
    git clone -q --depth 1 -b "$TARGET" "$URL" "$D" || { REPORT+="$PROJECT: clone failed\n"; FAILED=1; continue; }
  else
    git clone -q --depth 1 --filter=blob:none --sparse -b "$TARGET" "$URL" "$D" \
      && git -C "$D" sparse-checkout set "$DIR" \
      || { REPORT+="$PROJECT: clone failed\n"; FAILED=1; continue; }
  fi
  cd "$D/$DIR" || { REPORT+="$PROJECT: no folder $DIR\n"; FAILED=1; continue; }
  git switch -q -c "$BRANCH"
  uv lock --upgrade-package sphinx-aimms-theme --refresh-package sphinx-aimms-theme --quiet \
    || { REPORT+="$PROJECT: uv lock failed\n"; FAILED=1; cd "$WORK"; continue; }
  uv run --quiet python -m sphinx_aimms_theme.guidelines >/dev/null \
    || { REPORT+="$PROJECT: AGENTS.md could not be generated\n"; FAILED=1; cd "$WORK"; continue; }
  git add uv.lock AGENTS.md CLAUDE.md
  if git diff --cached --quiet; then
    REPORT+="$PROJECT: already on $VERSION\n"; cd "$WORK"; continue
  fi
  git commit -q -m "${PREFIX}Move to sphinx-aimms-theme $VERSION"
  # GitLab push options open the MR, no API call needed
  if git push -q \
      -o merge_request.create \
      -o merge_request.target="$TARGET" \
      -o merge_request.title="${PREFIX}Move to sphinx-aimms-theme $VERSION" \
      -o merge_request.description="Opened by the sphinx-aimms-theme pipeline after publishing $VERSION: uv.lock on the new version, AGENTS.md and CLAUDE.md generated again. Merge when the pipeline is green." \
      -o merge_request.remove_source_branch \
      origin "HEAD:refs/heads/$BRANCH"; then
    REPORT+="$PROJECT: MR opened ($BRANCH -> $TARGET)\n"
  else
    REPORT+="$PROJECT: push failed\n"; FAILED=1
  fi
  cd "$WORK"
done <<< "$REPOS"

echo; echo "================ summary"; printf "$REPORT"
exit $FAILED
