---
name: Function Reference
url: https://documentation.aimms.com/functionreference/
audience: aimms developers looking up one function, procedure, predefined identifier or suffix.
---
## Function Reference specifics

- **One page per function**, starting with the aimms domain directive and its label:

  ```rst
  .. aimms:function:: Card(Identifier, Suffix)

  .. _Card:

  Card
  ====
  ```

  Then: what it does, the syntax in a `code-block:: aimms`, the arguments, the return
  value, an example, and "See also".
- **Link to functions** with `:aimms:func:` (they show up in "Used on this page").
- **The meta description** of a function page is one sentence on what the function does.
- **The PDF** (`uv run make latexpdf`) is built from the same pages: no raw HTML, no
  sphinx-design cards outside the home page.
- **One tree:** this manual is part of documentation.aimms.com (`parent_site` in conf.py). Its sidebar shows the documentation menu with this manual open in it, and Documentation comes first in the breadcrumbs. Keep `parent_site`; do not add a link back to the documentation home in the toctree.
