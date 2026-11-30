---
name: User's Guide
url: https://documentation.aimms.com/user-guide/
audience: aimms developers working in the aimms IDE: projects, the model tree, data, solvers and the developer tools.
---
## User's Guide specifics

- **Chapters and sections** with labels (`.. _chap:...`, `.. _sec:...`) that other manuals
  link to. Never rename or remove a label; add a new one instead.
- **The PDF** (`uv run make latexpdf`) is built from the same pages: no raw HTML, no
  sphinx-design cards outside the home page.
- **One tree:** this manual is part of documentation.aimms.com (`parent_site` in conf.py). Its sidebar shows the documentation menu with this manual open in it, and Documentation comes first in the breadcrumbs. Keep `parent_site`; do not add a link back to the documentation home in the toctree.
