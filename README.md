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

4. **Login Style** (0.3.0, opt-in, off by default) — `Evonav Settings >
   Login Style`: *Enable Login Style*, *Headline*, *Subline*, *Accent Colour*.
   Restyles `/login` and `/update-password` only: centred card, accent button
   and focus ring, a split panel with the headline and subline from 992 px,
   an accent strip below that, full-bleed card below 576 px, dark colours
   under `prefers-color-scheme: dark`. Website navbar/footer hidden there.
   - Static stylesheet via `web_include_css` (`evonav_login_v2.css`), plain
     CSS (no nesting / `:is()` / `:has()`), every rule scoped to
     `body.evonav-login-style`, so it is inert until switched on.
   - `update_website_context` (`evonav/website.py`) adds that body class and
     a `:root` block of `--evl-*` variables, only on those two routes and only
     when enabled. No request hooks, no template overrides.
   - Logo: Website Settings (unchanged). Form, `/api/method/login` and
     username login: unchanged. Font: Frappe's own.
   - Do not combine with nexus_theme's own *Use the Nexus Login Page* or
     *Apply to Login & Website*; use one login style.
   - Layout adapted from fizmoh-theme (MIT); see `THIRD_PARTY_NOTICES.md`.

5. **Phone sidebar fix** (0.3.1) — `evonav_phone_sidebar_v1.css`. Below
   576 px Frappe hides the closed sidebar drawer by making it transparent;
   nexus_theme's Tinted / Solid / Gradient sidebar skins set the background
   with `!important`, which left a solid 224 px block over the page on
   phones. The rule restores the transparent closed drawer. It only applies
   under 576 px, with the sidebar closed, while a nexus_theme sidebar skin is
   active (`html[data-app-theme][data-sidebar-style]`); without nexus_theme
   it matches nothing.

## Asset filenames

nginx caches `/assets` for a year, so changed asset files get a new name:
0.2.0 ships `evonav_loader_v2.js` and `navbar_hide_v2.css`; 0.3.0 adds
`evonav_login_v2.css`; 0.3.1 adds `evonav_phone_sidebar_v1.css`. Rename again on the next change to any of them.

## Configuration

After install, visit `/app/evonav-settings` to toggle features and
configure the navbar hide list.

## License

MIT. Third-party notices: `THIRD_PARTY_NOTICES.md`.
