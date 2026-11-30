# Guidelines for AI assistants: sphinx-aimms-theme

Rules for any AI assistant working on the theme of the aimms help sites. `CLAUDE.md`
points here.

## The guidelines of the docs repos live here

The `AGENTS.md` and `CLAUDE.md` of every docs repo are generated from this repo, so there is
one source for all of them:

| File | Holds |
|---|---|
| `sphinx_aimms_theme/ai_guidelines/common.md` | The rules for all aimms help sites (plan first, writing, aimms in lowercase, meta block, RST, links, icons, build) |
| `sphinx_aimms_theme/ai_guidelines/sites/<site>.md` | Name, URL, audience and the rules of one site (they win where they differ from common) |
| `sphinx_aimms_theme/ai_guidelines/icons.txt` | The section icons and what each shows |

Each repo's icons and quick searches are read from its `conf.py`. The guidelines ship inside
the package, so a docs repo gets the rules of the theme version in its `uv.lock`.

Flow when a guideline changes:

1. Edit `sphinx_aimms_theme/ai_guidelines/`, bump the version in `setup.py`, merge (publishes).
2. In each docs repo, move `uv.lock` to the new version (`scripts\lock-all.ps1`).
3. The `ai-guidelines` job in the docs repo's pipeline now warns (yellow, does not block)
   that `AGENTS.md` is out of date.
4. In that repo run `uv run python -m sphinx_aimms_theme.guidelines` and commit
   `AGENTS.md` and `CLAUDE.md` with the `uv.lock`.

To regenerate all repos at once from this folder (before a release, to review the result):

```
python sphinx_aimms_theme\guidelines.py ..\how-to ..\documentation ..\function-reference ..\user-guide ..\language-reference ..\scn-manual ..\webui\webui\documentation ..\aimmspy\documentation
```

`--check` only reports. Never edit `AGENTS.md` or `CLAUDE.md` in a docs repo by hand: the
next run overwrites them. A new site needs a `ai_guidelines/sites/<site>.md` whose `url` is
the site's `html_baseurl`.

## What this repo is

The Sphinx theme of all aimms help sites (how-to, documentation, function-reference,
user-guide, language-reference, scn-manual, webui and aimmspy documentation). It inherits
`sphinx_rtd_theme` 3 and is built for Sphinx 8. One release changes all sites, so every
change is checked on real sites before it is released.

## Before you change anything

- Do not commit, push or release unless asked.
- Follow the aimms brand (round 3, Nov 2026): Raleway only; spark blue #2B37C9, lime
  #BCEC48, black, white, beige #E6DCD3, light beige #F4EFEA; never lime on blue or blue on
  lime; no blue text except figures; building blocks are the only graphic element; the logo
  is the v2 master SVG, white or black only; **aimms is always lowercase**.
- No em dashes in any text the theme shows or in the docs.
- Content conventions (meta block, writing rules, headings) are in `sphinx_aimms_theme/ai_guidelines/`; keep
  them in line when the theme changes what it reads from the pages, and sync the repos.

## Where things are

| Part | File |
|---|---|
| Options and defaults | `sphinx_aimms_theme/theme.conf` (documented in README.md) |
| Page header (title, lede, icon, home header) and "+" in the menu | `sphinx_aimms_theme/page.py`, `breadcrumbs.html` |
| conf.py checks (warnings of type `aimms.config`) | `sphinx_aimms_theme/check.py` |
| Search (Pagefind index, settings for the search box) | `sphinx_aimms_theme/search.py` |
| Section icons | `sphinx_aimms_theme/icons/*.svg` |
| Behaviour in the browser (search, right column cards, copy as Markdown, ...) | `sphinx_aimms_theme/static/aimms.js` |
| Styles | `sphinx_aimms_theme/static/aimms_css/styles.css` |
| Home page pattern | `docs/home-page-example.rst` |
| Try the theme on a real repo | `scripts/build-all-local.ps1` (`-Sites`) |
| Content checks | `scripts/check-meta.py` (meta blocks) |
| Guidelines for AI in the docs repos | `sphinx_aimms_theme/ai_guidelines/`, `sphinx_aimms_theme/guidelines.py` |

Server-side first: anything that changes the layout of the page is rendered in the
templates or `page.py`, not moved around by JavaScript after the page loads (no flicker).

## Section icons

Icons sit next to the title of a big section (on the blue header) and on its card on the
home page (on light beige). Each docs repo maps pages to icon names in its conf.py
(`html_theme_options['section_icons']`); the drawings live only here.

### Making a new icon

1. **Check first** that none of the existing icons fits (`sphinx_aimms_theme/ai_guidelines/icons.txt`).
   Reuse beats a new icon.
2. **Draw it** as `sphinx_aimms_theme/icons/<name>.svg`, name lowercase, one word:

   ```svg
   <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><rect class="p" .../><path class="a" .../></svg>
   ```

   - Canvas 48 x 48, shapes inside 3 to 45, no `fill`, `stroke` or `style` attributes:
     the classes give the color.
   - `class="p"`: main shape, filled (black on light, white on blue).
   - `class="a"`: accent, filled (lime on light, white on blue). One accent per icon, and
     a large part of the icon: small lime details disappear on light beige.
   - `class="ps"` / `class="as"`: lines instead of fills (stroke width 4.5, round caps and
     joins, `fill="none"`).
   - **The accent never touches or overlaps the main shape** (keep a gap of 2.5 or more):
     on the blue header both are white and must stay apart. For a shape inside another,
     cut a hole in the outer shape (`fill-rule="evenodd"`) instead of drawing on top.
   - Filled, simple shapes with rounded corners (radius 2 to 5), like the building blocks.
     No text, no gradients, no shadows, no outlines around filled shapes.
3. **Check it** in both colorings, next to the other icons: build a site that uses it
   (`scripts/build-all-local.ps1 -Sites how-to`) and look at the home card and the section header. It must read
   at 38 px.
4. **Describe it** in `sphinx_aimms_theme/ai_guidelines/icons.txt` (name and what it shows) and release the theme;
   the docs repos get the new icon list with their next `uv.lock` update.
5. Release the theme; then map it in the docs repo's `section_icons` and sync that repo.

Colored product logos (the SC Navigator app logos) are not theme icons: the docs repo puts
them as an image right under the title with `:class: aimms-section-icon`, and they get a
white tile.

## Search

Pagefind builds the index at the end of each HTML build; aimms.js runs the search box. The
other help sites are listed in `HELP_SITES` in `search.py`. Algolia is kept as
`search_engine = 'algolia'`.

## Build and check

- `scripts/build-all-local.ps1 -Sites how-to,user-guide` builds docs repos with this folder's
  theme and the production versions (`requirements-prod.txt`). Check at least how-to and one
  manual (function-reference or user-guide) before saying a change is done.
- No new warnings: the docs pipelines build with `-W`.
