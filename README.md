# evonav

Frappe Desk tweaks for workspace icons and navbar items.

## Features

1. **Workspace icon sync** — adds a custom field `evonav_workspace_icon` to
   Workspace. On save, the icon is synced to the standard `icon` field and
   sidebar cache is cleared, so the icon renders immediately.

2. **Navbar hide** — hides navbar items by label. Default hidden labels:
   "About", "Help", "Frappe Support", "Reset Desktop Layout". Configurable via the `Evonav Settings`
   Single DocType.

3. **Role-based hide** (0.2.0, opt-in) — the `Role-based Hide Rules` table in
   `Evonav Settings` (empty by default, so existing sites behave exactly as
   before). Each row:
   - **Target** `Menu Item`: hides a navbar / dropdown row by visible label,
     including the v16 menu component (sidebar header menu, user menu).
     A menu group whose rows are all hidden is hidden too.
   - **Target** `Desk Tile`: takes an app tile off the `/desk` apps screen and
     the sidebar *Apps* list, matched by app title or app name
     (server-side `app_data[].on_apps_screen = False`, plus a client-side
     filter on `frappe.utils.get_apps_screen_apps()`).
   - **Exempt Roles**: one role per line; users with any of them still see the
     item. Administrator is always exempt.

   Limitations: the standalone `/apps` web page is not filtered (it renders
   from the `add_to_apps_screen` hooks directly); hiding is visual, not a
   permission.

## Asset filenames

nginx caches `/assets` for a year, so changed asset files get a new name:
0.2.0 ships `evonav_loader_v2.js` and `navbar_hide_v2.css`. Rename again on
the next change to either file.

## Configuration

After install, visit `/app/evonav-settings` to toggle features and
configure the navbar hide list.

## License

MIT
