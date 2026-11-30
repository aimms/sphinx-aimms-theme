---
name: Documentation
url: https://documentation.aimms.com/
audience: people who install, run and manage aimms: the platform, the Cloud, PRO, SENSAI, libraries, data integration and the release notes.
---
## Documentation specifics

- **One folder per product or library** (`cloud/`, `pro/`, `sensai/`, `dataexchange/`, ...),
  each with its own `index.rst`; the root `index.rst` ties them together. Shared images in
  `Images/`, section images in `<section>/images/`.
- **The other manuals** (Function Reference, User's Guide, Language Reference, WebUI,
  Python Bridge) are separate repos and sites. Link to them through intersphinx
  (configured for functionreference, language-reference, how-to, user-guide,
  aimmsxllibrary and webui) or their full URL; never copy their content.
- **Release notes** pages are lists of versions, newest first; keep the existing format.
- **conf.py behaves per platform:** on Windows (local) it shows "Edit on GitLab" and leaves
  out Google Analytics; on Linux (CI) it adds Google Analytics, the sitemap and "last
  updated" dates.
- **PDF:** `uv run make latexpdf` (needs MikTeX on Windows).
- **Branches and publishing:** work on a feature branch and merge to `develop` for the weekly
  review. `master` deploys to production: never push there directly unless it is urgent.
  Every other branch gets its own GitLab Pages preview at `<CI_PAGES_URL>/<branch-slug>/`
  (link in the pipeline's environment); previews expire after three months without
  activity.
- **Old theme copy:** the `aimms-plugins/` folder is no longer used (the theme comes from
  PyPI); do not edit it.
- **What's new** on the home page (`.. aimms-latest::`) reads the newest release from the
  release notes pages listed there. Keep the full version number (26.8.1) in the title of
  every release section, newest first, or it will not be found.
- **The manuals' menus** (Function Reference, User's Guide, ...) appear under their entries
  in the sidebar, read from each manual's published `aimms-menu.json` at build time.
- **Recently added is automatic:** the home page (`.. aimms-recent::` with `:sites:`) shows
  the six newest pages of this site and of the manuals (Function Reference, User's Guide,
  Language Reference, WebUI, Python Bridge), by the date each page was first added in git.
  Release notes are left out. A new page only needs its toctree entry and a good meta
  block: its description is what the list shows. There is no list to keep by hand.
