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
      :class: aimms-section-icon
  ```

- **Search** only looks in this manual (`search_scope = 'site'` in conf.py). Keep it so.
- **Recently added:** a new page goes at the top of the list in `recently-added.rst`
  (newest first, give the page its meta block). The home page shows the first six with
  their descriptions. That page is not in the menu (`:orphan:`): keep it out of the toctree.
