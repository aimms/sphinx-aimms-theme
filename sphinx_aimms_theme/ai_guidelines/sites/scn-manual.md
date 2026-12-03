---
name: SC Navigator
url: https://scnavigator-manual.aimms.com/
audience: SC Navigator users and administrators: setup, every screen of the apps, best practices and the terms used in the apps.
---
## SC Navigator specifics

- **Product names** keep their own spelling: SC Navigator, Data Navigator, Inventory
  Planning, Center of Gravity.
- **App logos:** the four app sections (SC Navigator, Data Navigator, Inventory Planning,
  System Configuration) use the colored app logos from `Images/app-icons/`, right under the
  title with `:class: aimms-section-icon` (they are product logos, not theme icons):

  ```rst
  .. image:: ../Images/app-icons/AIMMS-SCNavigator-RoseSCN-110px.png
      :alt:
      :class: aimms-section-icon
  ```

  The empty `:alt:` marks the logo as decorative (the title next to it names the app), so
  screen readers skip it instead of reading the file path. The same for the app cards on
  the home page.

- **Search** only looks in this manual (`search_scope='site'` in `site_config(...)` in conf.py). Keep it so.
- **Recently added:** the home page lists the six newest pages by itself (the date the file
  was added to git, release notes left out), with their meta description. A new page needs a
  good meta block and nothing else.
