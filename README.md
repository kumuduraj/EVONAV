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
   - Static stylesheet via `web_include_css` (`evonav_login_v3.css`), plain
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

5. **Phone tweaks** (0.4.2) — `evonav_mobile_v1.css`, phones only (< 576 px):
   the Appearance dialog keeps 16 px from both screen edges and has 40 px
   selects and buttons; menu rows (`.es-menu__item`, e.g. the header menu's
   Appearance / Change Password) are 40 px tall; on /login and
   /update-password the "Forgot password?" and "Back to sign in" links are
   40 px tap targets (in `evonav_login_v3.css`). Nothing changes from 576 px
   up. It replaces the 0.3.1 phone sidebar fix (`evonav_phone_sidebar_v1.css`),
   which only matched nexus_theme's attributes and was inert after
   nexus_theme was removed.

6. **Gills Skin** (0.4.0, opt-in, off by default) — `Evonav Settings > Skin`
   = *None* / *Gills*. A fixed CSS skin with predefined Gills variants, not a
   theme engine: no user colours, no editor.
   - `evonav_skin_gills_v2.css`: Frappe v16 CSS variables for light and dark,
     values from the Gills Theme Definitions on dash (Gills Charcoal = light,
     charcoal sidebar; Gills Teal = light, teal sidebar; Gills Dark = dark).
     Mapping and component rules ported from nexus_theme 2.1.2 (MIT, see
     `THIRD_PARTY_NOTICES.md`), every rule scoped to `html.evonav-skin-gills`.
     Includes the closed-sidebar phone fix (no nexus dependency).
     Table headers (0.4.3): the skin colours Frappe's own headers only —
     Bootstrap `.table` headers, the datatable header and the form grid
     heading. A plain `<table>` gets just the thead row colour, so an app's
     own `th` classes (e.g. slprod's dashboard day columns) show without
     `!important`; datatable header text inherits from its header cell.
   - **Mode** = Frappe's own `User.desk_theme` (Light / Dark / Automatic).
     **Variant** (Charcoal / Teal; only the light sidebar differs) = a per-user
     default owned by evonav (`evonav_skin_variant`), applied as a body class.
   - Delivered through bootinfo: `evonav_loader_v3.js` injects the CSS and
     `evonav_skin_payload.js`, so nothing loads on sites with Skin = None.
   - **Active only while nexus_theme is NOT installed.** With nexus_theme on a
     site, nexus owns the look; Skin = Gills is stored but stays off (Evonav
     Settings shows why). Removing nexus_theme switches the skin on.
   - **Appearance** row in the sidebar header menu (a `standard_navbar_items`
     Navbar Settings row; its condition hides it unless the skin is active and
     the user holds one of *Appearance Roles*, empty = every desk user): Mode
     and Variant, applied without reload and kept after reload. The v16 user
     (avatar) menu is fixed in Frappe's sidebar.js and has no extension point,
     so the entry sits in the header menu, beside slprod's *Change Password*.
   - **Default Roles / Default Variant / Default Mode**: while a preset is
     active (and the skin is active), users with one of the roles get the
     default once — on User insert / update and on preset apply — marked with
     `evonav_skin_defaults_applied`, so their own later choice is never
     overridden. Users with System Manager are never touched.

7. **Presets** (0.4.0) — `evonav/presets/<name>.json` + `presets/assets/`
   (logo files). A preset holds Evonav Settings (hide list, role hide rules,
   Login Style, Skin, Appearance and default rules), Navbar / Website Settings
   logos and app name, System Settings `allow_login_using_user_name` and
   `login_with_email_link` (0.4.1), and
   nexus Theme Definitions (applied only where nexus_theme is installed,
   skipped with a warning otherwise). Never users, passwords, Role / Module
   Profiles or Property Setters (those belong to the business app, e.g.
   slprod). Nothing is applied on install or migrate.
   ```
   bench --site X execute evonav.presets.apply --kwargs "{'name': 'gills', 'dry_run': 1}"
   bench --site X execute evonav.presets.apply --kwargs "{'name': 'gills', 'dry_run': 0}"
   bench --site X execute evonav.presets.export --kwargs "{'name': 'gills'}"
   ```
   `apply` is idempotent: it prints a diff (section, field, now, after),
   writes nothing with `dry_run`, and re-checks itself after applying.
   `export` writes sorted, stable JSON and only touches files whose content
   changed, so a look change is a clean git diff. *Apply Preset* in Evonav
   Settings (System Manager) shows the same diff and asks before applying.

## New Gills site

Passwords never as command-line arguments: generate them inside Python /
bench code or read them from a file (rajerp, `chmod 600`).

1. Create the database and site (DB name/password and Administrator password
   generated into a 600 file; the site is created with
   `frappe.installer` from Python reading that file).
2. `bench --site S install-app erpnext`, run the setup wizard
   (`frappe.desk.page.setup_wizard.setup_wizard.setup_complete`), then
   `bench --site S install-app slprod` and `bench --site S install-app evonav`.
3. `bench --site S backup --with-files && bench --site S migrate` (same step). Needed once after
   the installs: Frappe syncs `standard_navbar_items` (slprod *Change Password*, evonav
   *Appearance*) into Navbar Settings only on migrate, not on install-app.
4. `bench --site S execute evonav.presets.apply --kwargs "{'name': 'gills', 'dry_run': 1}"`
   — read the diff — then the same with `'dry_run': 0`.
5. Create users with the *Production User* / *Production Manager* role
   profiles (slprod); they get Charcoal + Automatic from the preset rule.
6. Do not install nexus_theme (the skin is off while it is installed).
7. System Settings *Login with Email Link* is in the preset since 0.4.1 (off, as on dash; new
   sites default to on).

## Changing the look

Change it in the UI on one site (Evonav Settings, Navbar / Website Settings
logos, …) → `bench --site S execute evonav.presets.export --kwargs "{'name': 'gills'}"`
→ review `git diff` in apps/evonav → commit → push → on each other site
`evonav.presets.apply` (dry run first). The skin's colours are fixed in
`evonav_skin_gills_v2.css`; changing them is a code change with a new file
name (`_v3`).

## Asset filenames

nginx caches `/assets` for a year, so changed asset files get a new name:
0.2.0 ships `evonav_loader_v2.js` and `navbar_hide_v2.css`; 0.3.0 adds
`evonav_login_v2.css`; 0.3.1 adds `evonav_phone_sidebar_v1.css`; 0.4.0 replaces the loader with `evonav_loader_v3.js` and adds
`evonav_skin_gills_v1.css` (inlined through bootinfo, so the name is for consistency); 0.4.2 replaces
`evonav_phone_sidebar_v1.css` with `evonav_mobile_v1.css` and renames the login sheet to `evonav_login_v3.css`; 0.4.3 renames the skin
to `evonav_skin_gills_v2.css`. Rename again on the next
change to any of them.

## Configuration

After install, visit `/app/evonav-settings` to toggle features and
configure the navbar hide list.

## License

MIT. Third-party notices: `THIRD_PARTY_NOTICES.md`.
