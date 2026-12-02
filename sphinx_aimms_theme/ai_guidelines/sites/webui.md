---
name: WebUI
url: https://documentation.aimms.com/webui/
audience: app developers building a WebUI for their aimms applications (not the WebUI developers).
---
## WebUI specifics

- **Documenting a feature** (new widget page or a change to existing pages): use the
  `document-feature` skill (`.claude/skills/document-feature/` in the `webui/` folder, one level
  above `documentation/`; the docs rules are in `.claude/rules/` there). It finds the ticket, works
  out which files change, presents the plan, and writes only after approval.
- **Style reference:** the newest pages, `gantt-chart-widget.rst` and
  `selection-box-widget-v2.rst`. When an old page does something else, follow the newest.
- **Layout:** flat folder, one `.rst` per widget or feature, media in `images/`. `index.rst`
  is the home page and the menu (Getting Started, App Development, WebUI Folder, System
  Library, Custom Widgets, Release Notes); new pages go in the toctree of one of those
  pages. `index2.rst` is only kept for old links.
- **Line blocks are the house voice** for option descriptions and multi-line notes, one
  statement per line; plain paragraphs for overview text:

  ```rst
  | Sets the reference point from which each task's Start time is calculated.
  | This can be a **literal date/time value** or a **scalar string parameter**.
  ```

- **Widget options** follow this pattern (option name in italics, required or optional,
  indented line block; nested options one level deeper):

  ```rst
  * *Option Name* (optional)
      | What the option does, one statement per line.
      | The setting can be a **literal binary switch** or a **scalar binary parameter**.
      | **Note:** limits on the value, if any.
  ```

- **Images and GIFs** are followed by the `\` spacer line:

  ```rst
  .. image:: images/gantt-chart-v2-pivot.png
      :align: center

  \

  ```

- **Version callouts:** "Starting with **WebUI 26.3**, ...". Experimental widgets open with
  an `.. important::` banner with the release, the feature flag name and any layout limits:
  copy the `.. important::` banner at the top of `gantt-chart-widget.rst`.
- **Registration points for a new page:**

  | File | When | What |
  |---|---|---|
  | `widget-types.rst` | New widget page | Add to the toctree, alphabetical |
  | `experimental-features.rst` | Feature behind a flag | Row in the "Current list" table: name, description, version and stage, GA expectation |
  | `feature-alignment.rst` | V2 widget replacing a classic one | Row in the alignment table |
  | `spelling_wordlist.txt` | New terms the spell checker flags | One word per line |

- **Terms:** use the words the page already uses (for example "job (task)" for Gantt items).
- **Do not touch:** `release-notes.rst` (maintained separately, never part of feature
  documentation), `PDF/`, `Makefile`, `make.bat`. Do not run builds unless asked; the
  reviewer reads the drafts.
- **One tree:** this manual is part of documentation.aimms.com (`parent_site` in conf.py). Its sidebar shows the documentation menu with this manual open in it, and Documentation comes first in the breadcrumbs. Keep `parent_site`; do not add a link back to the documentation home in the toctree.
