---
name: How-To
url: https://how-to.aimms.com/
audience: everyone who builds with aimms: modelers, app developers, administrators and end users. Practical guides, worked examples, toolkits and fixes.
---
## How-To specifics

- **One folder per article:** `Articles/<number>/<number>-<slug>.rst`, with its images in
  `Articles/<number>/images/` and any downloadable model in `Articles/<number>/model/`.
  Use the next free number; related articles and projects share the number (`711-...`).
- **Add a new article** to the toctree of its topic (`<topic>/index.rst`) and at the top of
  `Recently_added.rst`. The home page shows the newest ones from that list.
  `Recently_added.rst` is not in the menu (it is `:orphan:`): keep it out of the toctree.
- **Downloads and repositories** are shields.io badges right after the meta block. The theme
  turns them into buttons in the page header and lists the files in the Downloads card:

  ```rst
  .. image:: https://img.shields.io/badge/Zip-white?style=for-the-badge&logo=github&labelColor=000081&color=1847c9
     :target: https://github.com/aimms/<repo>/releases/latest/download/<repo>.zip

  .. image:: https://img.shields.io/badge/Repository-white?style=for-the-badge&logo=github&labelColor=000081&color=1847c9
     :target: https://github.com/aimms/<repo>
  ```

- **Repositories:** a toolkit repo has no number and gets its own article in the Toolkit
  section; projects that belong to an article start with the article number (`711-...`).
  A toolkit library repo holds only the library, no test project. Releases are named
  `v<version>` (v1.0, v1.1). README banners live in `.assets/banner.png`.
- **Toolkit articles** use the same top-level section titles as the other toolkit
  articles: copy the structure of an existing one.
- **Tested with:** a `:tested-with: 25.6` field at the top shows "Tested with aimms 25.6"
  in the header.
