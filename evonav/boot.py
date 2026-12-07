"""
boot.py — reads Evonav Settings and injects the navbar-hide payload source
plus configured hide-labels into bootinfo. The client-side loader
(evonav_loader_v2.js) reads this and injects the payload via
document.createElement('script').

This indirection exists because app_include_js IIFE execution proved
unreliable in some Frappe environments (see Lesson #10 in README).

Two independent sources of hiding:

1. Global hide list (``navbar_hide_labels``, gated by ``enable_navbar_hide``):
   hidden for every user, matched against the classic navbar / dropdown
   selectors. Unchanged since 0.1.0.
2. Role-based hide rules (``role_hide_rules``, opt-in, empty by default):
   each row hides a Menu Item (by label) or a Desk Tile (by app title / name)
   for users who hold none of the row's exempt roles. Administrator is always
   exempt. Menu Item rules also cover the v16 menu component (es-menu rows:
   sidebar header menu, user menu).
"""

import os

import frappe


def get_bootinfo(bootinfo):
    """Extend bootinfo with Evonav config + payload source."""
    try:
        settings = frappe.get_cached_doc("Evonav Settings")
    except frappe.DoesNotExistError:
        # Single doesn't exist yet (pre-install state) — bail silently.
        return
    except Exception:
        # Any other failure: log and bail. Do not break Desk boot.
        frappe.log_error(frappe.get_traceback(), "Evonav boot failed")
        return

    need_payload = False

    # ── Global navbar hide list ────────────────────────────────────────────
    if settings.get("enable_navbar_hide"):
        labels_raw = settings.get("navbar_hide_labels") or ""
        labels = [
            line.strip()
            for line in labels_raw.splitlines()
            if line.strip()
        ]
        bootinfo.evonav_navbar_hide_labels = labels
        need_payload = True

    # ── Role-based hide rules (opt-in) ─────────────────────────────────────
    try:
        menu_labels, tile_labels = get_role_hidden(settings)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Evonav: role-based hide failed")
        menu_labels, tile_labels = [], []

    if menu_labels or tile_labels:
        bootinfo.evonav_role_hide_labels = menu_labels
        bootinfo.evonav_role_hide_tiles = tile_labels
        hide_tiles(bootinfo, tile_labels)
        need_payload = True

    # ── Skin (0.4.0, opt-in; inactive while nexus_theme is installed) ────────
    try:
        from evonav import skin

        skin.boot(bootinfo, settings)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Evonav: skin boot failed")

    if need_payload:
        # Read the payload source from disk and ship it inline.
        # The loader will inject this via createElement('script').
        try:
            payload_path = os.path.join(
                frappe.get_app_path("evonav"),
                "public", "js", "navbar_hide_payload.js",
            )
            with open(payload_path, "r", encoding="utf-8") as f:
                bootinfo.evonav_navbar_hide_js = f.read()
        except Exception:
            frappe.log_error(
                frappe.get_traceback(),
                "Evonav: failed to load navbar_hide_payload.js",
            )


def get_role_hidden(settings, user=None):
    """Return (menu_labels, tile_labels) hidden for ``user`` by the role rules."""
    rules = settings.get("role_hide_rules") or []
    if not rules:
        return [], []

    user = user or frappe.session.user
    if user == "Administrator":
        return [], []

    roles = set(frappe.get_roles(user))
    menu_labels, tile_labels = [], []
    for rule in rules:
        label = (rule.label or "").strip()
        if not label:
            continue
        exempt = {r.strip() for r in (rule.exempt_roles or "").splitlines() if r.strip()}
        if exempt & roles:
            continue
        target = tile_labels if rule.target == "Desk Tile" else menu_labels
        if label not in target:
            target.append(label)
    return menu_labels, tile_labels


def hide_tiles(bootinfo, tile_labels):
    """Take matching apps off the apps screen (and the sidebar Apps list).

    Only ``on_apps_screen`` is cleared: the app stays in ``app_data`` so its
    name/title and dock still resolve wherever the desk references it.
    """
    if not tile_labels:
        return
    wanted = {label.lower() for label in tile_labels}
    for app in bootinfo.get("app_data") or []:
        names = {str(app.get("app_title") or "").lower(), str(app.get("app_name") or "").lower()}
        if names & wanted:
            app["on_apps_screen"] = False
