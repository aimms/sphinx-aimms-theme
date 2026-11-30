---
name: Language Reference
url: https://documentation.aimms.com/language-reference/
audience: aimms modelers who need the exact rules of the aimms language.
---
## Language Reference specifics

- **Chapters and sections** with labels (`.. _chap:...`, `.. _sec:...`) that other manuals
  link to. Never rename or remove a label; add a new one instead.
- **Examples** in `code-block:: aimms`, small and complete.
- **The PDF** (`uv run make latexpdf`) is built from the same pages: no raw HTML, no
  sphinx-design cards outside the home page.
- **One tree:** this manual is part of documentation.aimms.com (`parent_site` in conf.py). Its sidebar shows the documentation menu with this manual open in it, and Documentation comes first in the breadcrumbs. Keep `parent_site`; do not add a link back to the documentation home in the toctree.
