app_name = "evonav"
app_title = "Evonav"
app_publisher = "Evonet"
app_description = "Frappe Desk navbar/sidebar tweaks"
app_email = "admin@evonet.lk"
app_license = "MIT"

# ─────────────────────────────────────────────────────────────────────────────
# Static asset injection — the loader is small; the real payload is read from
# disk by boot.py and shipped inline via bootinfo. See Lesson #10 in the
# README for why we don't put the payload directly in app_include_js.
# ─────────────────────────────────────────────────────────────────────────────
app_include_js = [
    # 0.4.0: v3 also injects the skin payload
    "/assets/evonav/js/evonav_loader_v3.js",
]

app_include_css = [
    "/assets/evonav/css/navbar_hide_v2.css",
    # 0.4.2: phones only (< 576 px): Appearance dialog margins, 40 px menu rows.
    # Replaces evonav_phone_sidebar_v1.css (0.3.1, nexus_theme-keyed, inert since its removal).
    "/assets/evonav/css/evonav_mobile_v1.css",
]

# ─────────────────────────────────────────────────────────────────────────────
# Login Style (opt-in, 0.3.0). The stylesheet is inert unless
# evonav.website.update_website_context marks /login or /update-password with
# body.evonav-login-style, which it only does when Evonav Settings >
# Enable Login Style is ticked.
# ─────────────────────────────────────────────────────────────────────────────
web_include_css = [
    "/assets/evonav/css/evonav_login_v3.css",
]

update_website_context = "evonav.website.update_website_context"

# ─────────────────────────────────────────────────────────────────────────────
# Bootinfo extension — reads Evonav Settings and injects payload source +
# config into frappe.boot so the loader can pick it up client-side.
# ─────────────────────────────────────────────────────────────────────────────
extend_bootinfo = "evonav.boot.get_bootinfo"

# 0.4.0: "Appearance" (skin mode + variant) in the sidebar header menu. Navbar Settings row,
# synced by migrate; its condition hides it unless the skin is active for this user.
standard_navbar_items = [
    {
        "item_label": "Appearance",
        "item_type": "Action",
        "action": "evonav.open_appearance()",
        "icon": "palette",
        "condition": "!!(frappe.boot.evonav_skin && frappe.boot.evonav_skin.appearance_menu && window.evonav && evonav.open_appearance)",
        "is_standard": 1,
    },
]

# ─────────────────────────────────────────────────────────────────────────────
# Workspace icon sync — on every Workspace save, sync the custom icon field
# to the standard icon field and clear cache so the sidebar refreshes.
# ─────────────────────────────────────────────────────────────────────────────
doc_events = {
    "Workspace": {
        "on_update": "evonav.overrides.workspace_icon_sync.on_workspace_update",
    },
    # 0.4.0: preset skin defaults for matching users (never System Managers)
    "User": {
        "after_insert": "evonav.skin.on_user_change",
        "on_update": "evonav.skin.on_user_change",
    },
}

# ─────────────────────────────────────────────────────────────────────────────
# Custom field for workspace icon — installed via fixtures.
# ─────────────────────────────────────────────────────────────────────────────
fixtures = [
    {
        "doctype": "Custom Field",
        "filters": [
            ["name", "in", ["Workspace-evonav_workspace_icon"]]
        ]
    }
]

# ─────────────────────────────────────────────────────────────────────────────
# Setup hooks — after install, create the default Evonav Settings Single
# with sensible defaults (About / Help / Frappe Support hidden).
# ─────────────────────────────────────────────────────────────────────────────
after_install = "evonav.install.after_install"
before_uninstall = "evonav.install.before_uninstall"
