"""Gills Skin (0.4.0): a fixed CSS skin with predefined variants, not a theme engine.

Evonav Settings > Skin = None / Gills (default None). The skin is *active* only when it is
set to Gills **and nexus_theme is not installed** (the two would paint the same variables;
while nexus_theme is on a site, nexus owns the look and the skin stays off).

- Mode: Frappe's own ``User.desk_theme`` (Light / Dark / Automatic) -> ``html[data-theme]``.
- Variant: Charcoal / Teal, a per-user default owned by evonav (``evonav_skin_variant`` in
  DefaultValue) -> body class. Teal only changes the light sidebar.
- Delivery: bootinfo carries the CSS and a small payload; evonav_loader_v3.js injects them.
- "Appearance" (sidebar header menu, ``standard_navbar_items``): shown when the skin is active
  and the user holds one of Evonav Settings > Appearance Roles (blank = every desk user).
- Defaults for new / matching users: Default Roles + Default Variant + Default Mode, applied
  once per user (marker ``evonav_skin_defaults_applied``) while a preset is active and the
  skin is active. Users with System Manager are never touched.
"""

import os

import frappe
from frappe import _

SKINS = {
    "Gills": {
        "css": "evonav_skin_gills_v2.css",
        "class": "evonav-skin-gills",
        "variants": {"Charcoal": "", "Teal": "evonav-skin-teal"},
        "default_variant": "Charcoal",
    },
}
MODES = ("Light", "Dark", "Automatic")
VARIANT_KEY = "evonav_skin_variant"
DEFAULTS_APPLIED_KEY = "evonav_skin_defaults_applied"
NEVER_TOUCH_ROLE = "System Manager"
PAYLOAD_JS = "evonav_skin_payload.js"


def lines(value):
    return [line.strip() for line in (value or "").splitlines() if line.strip()]


def nexus_installed():
    return "nexus_theme" in frappe.get_installed_apps()


def get_settings():
    return frappe.get_cached_doc("Evonav Settings")


def active_skin(settings=None):
    """Name of the active skin, or None (skin off, unknown, or nexus_theme installed)."""
    settings = settings or get_settings()
    skin = settings.get("skin") or "None"
    if skin not in SKINS or nexus_installed():
        return None
    return skin


def get_user_default(key, user):
    return frappe.db.get_value("DefaultValue", {"parent": user, "defkey": key}, "defvalue")


def get_variant(skin, user):
    variant = get_user_default(VARIANT_KEY, user)
    return variant if variant in SKINS[skin]["variants"] else SKINS[skin]["default_variant"]


def may_use_appearance(settings, user=None):
    user = user or frappe.session.user
    if user == "Administrator":
        return True
    allowed = set(lines(settings.get("appearance_roles")))
    return not allowed or bool(allowed & set(frappe.get_roles(user)))


def _read_public(*parts):
    with open(os.path.join(frappe.get_app_path("evonav"), "public", *parts), encoding="utf-8") as f:
        return f.read()


def boot(bootinfo, settings):
    """Called from evonav.boot.get_bootinfo."""
    skin = active_skin(settings)
    if not skin:
        return
    user = frappe.session.user
    spec = SKINS[skin]
    variant = get_variant(skin, user)
    bootinfo.evonav_skin = {
        "name": skin,
        "class": spec["class"],
        "variant": variant,
        "variants": {name: cls for name, cls in spec["variants"].items()},
        "mode": frappe.db.get_value("User", user, "desk_theme") or "Light",
        "appearance_menu": may_use_appearance(settings, user),
    }
    bootinfo.evonav_skin_css = _read_public("css", spec["css"])
    bootinfo.evonav_skin_js = _read_public("js", PAYLOAD_JS)


@frappe.whitelist()
def set_appearance(mode: str | None = None, variant: str | None = None) -> dict:
    """Save the session user's own mode and/or variant (Appearance dialog)."""
    settings = get_settings()
    skin = active_skin(settings)
    if not skin:
        frappe.throw(_("The evonav skin is not active on this site."))
    if not may_use_appearance(settings):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    user = frappe.session.user
    if mode:
        if mode not in MODES:
            frappe.throw(_("Mode must be one of {0}").format(", ".join(MODES)))
        # same write as frappe.core.doctype.user.user.switch_theme
        frappe.db.set_value("User", user, "desk_theme", mode)
    if variant:
        if variant not in SKINS[skin]["variants"]:
            frappe.throw(_("Unknown variant {0}").format(variant))
        frappe.defaults.set_user_default(VARIANT_KEY, variant, user)
    # the user's own choice: preset defaults never override it afterwards
    frappe.defaults.set_user_default(DEFAULTS_APPLIED_KEY, "1", user)
    return {"mode": frappe.db.get_value("User", user, "desk_theme"), "variant": get_variant(skin, user)}


@frappe.whitelist()
def status() -> dict:
    frappe.only_for("System Manager")
    settings = get_settings()
    skin = settings.get("skin") or "None"
    if skin == "None":
        return {"active": False, "reason": "Skin is None"}
    if skin not in SKINS:
        return {"active": False, "reason": f"unknown skin {skin}"}
    if nexus_installed():
        return {"active": False, "reason": "nexus_theme is installed (it owns the look; remove it to switch over)"}
    return {"active": True, "reason": ""}


# ---- preset-driven defaults for users ------------------------------------------------------


def defaults_rule(settings=None):
    """(roles, variant, mode) from Evonav Settings, or None when the rule does not apply."""
    settings = settings or get_settings()
    if not settings.get("active_preset") or not active_skin(settings):
        return None
    roles = set(lines(settings.get("default_roles")))
    if not roles:
        return None
    return roles, settings.get("default_variant") or None, settings.get("default_mode") or None


def user_default_changes(user, roles, rule):
    """Changes the rule would make for ``user`` (list of (field, old, new)); [] if none."""
    if not rule or user in ("Administrator", "Guest"):
        return []
    rule_roles, variant, mode = rule
    if NEVER_TOUCH_ROLE in roles or not (rule_roles & set(roles)):
        return []
    if get_user_default(DEFAULTS_APPLIED_KEY, user):
        return []
    changes = []
    if mode:
        old = frappe.db.get_value("User", user, "desk_theme")
        if old != mode:
            changes.append(("desk_theme", old, mode))
    if variant:
        old = get_user_default(VARIANT_KEY, user)
        if old != variant:
            changes.append((VARIANT_KEY, old, variant))
    changes.append((DEFAULTS_APPLIED_KEY, None, "1"))
    return changes


def apply_user_changes(user, changes):
    for field, _old, new in changes:
        if field == "desk_theme":
            frappe.db.set_value("User", user, "desk_theme", new, update_modified=False)
        else:
            frappe.defaults.set_user_default(field, new, user)


def on_user_change(doc, method=None):
    """User after_insert / on_update: apply the preset's defaults once (never to System Managers)."""
    try:
        rule = defaults_rule()
        if not rule or doc.user_type != "System User":
            return
        roles = [r.role for r in doc.get("roles") or []]
        changes = user_default_changes(doc.name, roles, rule)
        if changes:
            apply_user_changes(doc.name, changes)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "evonav: skin defaults for user failed")
