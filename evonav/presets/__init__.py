"""Presets (0.4.0): a site's evonav look, as one JSON file in this package.

    bench --site X execute evonav.presets.apply --kwargs "{'name': 'gills', 'dry_run': 1}"
    bench --site X execute evonav.presets.apply --kwargs "{'name': 'gills', 'dry_run': 0}"
    bench --site X execute evonav.presets.export --kwargs "{'name': 'gills'}"

A preset holds: Evonav Settings (incl. role hide rules, Login Style, Skin, Appearance and
default rules), logos for Navbar / Website Settings (bytes in presets/assets/), System
Settings ``allow_login_using_user_name`` / ``login_with_email_link``, and — only applied where nexus_theme is installed —
nexus Theme Definitions. Never: users, passwords, Role / Module Profiles, Property Setters.

``apply`` is idempotent and prints a diff; with dry_run nothing is written. ``export`` writes
stable JSON (sorted keys) so a look change is a clean git diff. Nothing runs on install or
migrate.
"""

import hashlib
import json
import os

import frappe
from frappe import _

from evonav import skin

PRESET_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(PRESET_DIR, "assets")

SETTINGS_FIELDS = (
    "enable_icon_sync",
    "enable_navbar_hide",
    "navbar_hide_labels",
    "enable_login_style",
    "login_headline",
    "login_subline",
    "login_accent_color",
    "skin",
    "appearance_roles",
    "default_roles",
    "default_variant",
    "default_mode",
)
RULE_FIELDS = ("target", "label", "exempt_roles")
NAVBAR_FILE_FIELDS = ("app_logo",)
WEBSITE_FIELDS = ("app_name",)
WEBSITE_FILE_FIELDS = ("app_logo", "banner_image", "splash_image", "favicon")
SYSTEM_FIELDS = ("allow_login_using_user_name", "login_with_email_link")
THEME_FIELDS = (
    "theme_name",
    "is_default",
    "is_dark",
    "is_public",
    "bg_primary",
    "bg_surface",
    "bg_input",
    "text_primary",
    "text_muted",
    "border",
    "accent",
    "accent_hover",
    "button_bg",
    "button_text",
    "button_hover_bg",
    "font_family",
    "font_size_base",
    "font_weight_base",
    "transition_duration",
    "border_radius",
    "enable_hover_lift",
    "sidebar_style",
    "sidebar_pattern",
    "icon_tints",
    "sidebar_bg",
    "sidebar_text",
    "sidebar_active_bg",
)


# ---- helpers --------------------------------------------------------------------------------


def _path(name):
    if not name or not name.replace("-", "").replace("_", "").isalnum():
        frappe.throw(_("Invalid preset name {0}").format(name))
    return os.path.join(PRESET_DIR, f"{name}.json")


def list_names():
    return sorted(f[:-5] for f in os.listdir(PRESET_DIR) if f.endswith(".json"))


def load(name):
    with open(_path(name), encoding="utf-8") as f:
        return json.load(f)


def _norm(value):
    """Comparable form: None / '' are the same, ints stay ints, text is stripped of \\r."""
    if value in (None, ""):
        return None
    if isinstance(value, str):
        return value.replace("\r\n", "\n")
    return value


def _md5(data):
    return hashlib.md5(data).hexdigest()


def _public_file_bytes(file_url):
    if not (file_url or "").startswith("/files/"):
        return None
    path = frappe.get_site_path("public", "files", file_url[len("/files/") :])
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as f:
        return f.read()


def _asset_bytes(file_url):
    with open(os.path.join(ASSET_DIR, os.path.basename(file_url)), "rb") as f:
        return f.read()


def _theme_installed():
    return "nexus_theme" in frappe.get_installed_apps()


# ---- export ---------------------------------------------------------------------------------


def snapshot(name):
    """The current site's look as preset ``name`` (Theme Definitions: names starting with it)."""
    es = frappe.get_single("Evonav Settings")
    data = {
        "evonav_settings": {f: _norm(es.get(f)) for f in SETTINGS_FIELDS},
        "role_hide_rules": [{f: _norm(r.get(f)) for f in RULE_FIELDS} for r in es.get("role_hide_rules") or []],
        "navbar_settings": {f: _norm(frappe.db.get_single_value("Navbar Settings", f)) for f in NAVBAR_FILE_FIELDS},
        "website_settings": {
            f: _norm(frappe.db.get_single_value("Website Settings", f)) for f in WEBSITE_FIELDS + WEBSITE_FILE_FIELDS
        },
        "system_settings": {f: _norm(frappe.db.get_single_value("System Settings", f)) for f in SYSTEM_FIELDS},
    }
    if _theme_installed():
        names = sorted(frappe.get_all("Theme Definition", filters={"name": ["like", f"{name}%"]}, pluck="name"))
        data["nexus_theme_definitions"] = {
            n: {f: _norm(frappe.db.get_value("Theme Definition", n, f)) for f in THEME_FIELDS} for n in names
        }
    return data


def _files_in(data):
    urls = list((data.get("navbar_settings") or {}).values())
    urls += [(data.get("website_settings") or {}).get(f) for f in WEBSITE_FILE_FIELDS]
    return sorted({u for u in urls if u and u.startswith("/files/")})


def dumps(data):
    return json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def export(name="gills"):
    """Write presets/<name>.json and the logo files from this site. Prints what changed."""
    data = snapshot(name)
    data["preset"] = name
    if not _theme_installed():
        # keep the committed Theme Definitions when exporting from a site without nexus_theme
        try:
            old = load(name)
            if old.get("nexus_theme_definitions"):
                data["nexus_theme_definitions"] = old["nexus_theme_definitions"]
                print("nexus_theme not installed: kept nexus_theme_definitions from the committed preset")
        except FileNotFoundError:
            pass
    written = []
    os.makedirs(ASSET_DIR, exist_ok=True)
    for url in _files_in(data):
        content = _public_file_bytes(url)
        if content is None:
            frappe.throw(_("{0} is not a public file on this site").format(url))
        target = os.path.join(ASSET_DIR, os.path.basename(url))
        if not os.path.exists(target) or open(target, "rb").read() != content:
            with open(target, "wb") as f:
                f.write(content)
            written.append(os.path.relpath(target, PRESET_DIR))
    text = dumps(data)
    path = _path(name)
    if not os.path.exists(path) or open(path, encoding="utf-8").read() != text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        written.append(os.path.basename(path))
    print(f"export {name}: " + (", ".join(written) + " written" if written else "no changes"))
    return {"preset": name, "written": written}


# ---- apply ----------------------------------------------------------------------------------


def _diff_settings(section, current, wanted, changes):
    for key, new in wanted.items():
        old = _norm(current.get(key))
        if old != _norm(new):
            changes.append({"section": section, "field": key, "old": old, "new": _norm(new)})


def plan(name="gills"):
    """Compute (changes, warnings, preset) without writing anything."""
    preset = load(name)
    current = snapshot(name)
    changes, warnings = [], []

    wanted_settings = dict(preset.get("evonav_settings") or {})
    _diff_settings("Evonav Settings", current["evonav_settings"], wanted_settings, changes)
    if frappe.db.get_single_value("Evonav Settings", "active_preset") != name:
        changes.append(
            {
                "section": "Evonav Settings",
                "field": "active_preset",
                "old": frappe.db.get_single_value("Evonav Settings", "active_preset"),
                "new": name,
            }
        )
    if current["role_hide_rules"] != preset.get("role_hide_rules", []):
        changes.append(
            {
                "section": "Evonav Settings",
                "field": "role_hide_rules",
                "old": f"{len(current['role_hide_rules'])} rules",
                "new": f"{len(preset.get('role_hide_rules', []))} rules",
            }
        )

    for section, doctype in (("navbar_settings", "Navbar Settings"), ("website_settings", "Website Settings")):
        _diff_settings(doctype, current[section], preset.get(section) or {}, changes)
    for url in _files_in(preset):
        have = _public_file_bytes(url)
        want = _asset_bytes(url)
        if have is None or _md5(have) != _md5(want):
            changes.append(
                {"section": "File", "field": url, "old": have and _md5(have), "new": _md5(want)}
            )
    _diff_settings("System Settings", current["system_settings"], preset.get("system_settings") or {}, changes)

    themes = preset.get("nexus_theme_definitions") or {}
    if themes and not _theme_installed():
        warnings.append(f"nexus_theme not installed: skipped {len(themes)} Theme Definitions")
    elif themes:
        have = current.get("nexus_theme_definitions") or {}
        for key, fields in sorted(themes.items()):
            if key not in have:
                changes.append({"section": "Theme Definition", "field": key, "old": None, "new": "create"})
                continue
            _diff_settings(f"Theme Definition {key}", have[key], fields, changes)

    # defaults for users, evaluated with the settings as they will be after apply
    es = frappe._dict(wanted_settings, active_preset=name)
    rule = None
    if es.get("skin") in skin.SKINS and not skin.nexus_installed() and skin.lines(es.get("default_roles")):
        rule = (set(skin.lines(es.get("default_roles"))), es.get("default_variant"), es.get("default_mode"))
    elif skin.lines(es.get("default_roles")):
        warnings.append("skin not active on this site: user defaults not applied")
    if rule:
        for user in frappe.get_all("User", filters={"user_type": "System User", "enabled": 1}, pluck="name"):
            for field, old, new in skin.user_default_changes(user, frappe.get_roles(user), rule):
                changes.append({"section": f"User {user}", "field": field, "old": old, "new": new})
    return changes, warnings, preset, rule


def _ensure_file(url, doctype, field):
    """Make /files/<name> on this site hold the preset's bytes; returns the resulting file_url."""
    want = _asset_bytes(url)
    have = _public_file_bytes(url)
    if have is not None and _md5(have) == _md5(want):
        return url
    f = frappe.get_doc(
        {
            "doctype": "File",
            "file_name": os.path.basename(url),
            "content": want,
            "is_private": 0,
            "attached_to_doctype": doctype,
            "attached_to_name": doctype,
            "attached_to_field": field,
        }
    )
    f.flags.ignore_permissions = True
    f.insert()
    return f.file_url


def apply(name="gills", dry_run=1):
    """Apply preset ``name`` to this site (dry_run=1: only print the diff)."""
    dry_run = int(dry_run)
    changes, warnings, preset, rule = plan(name)
    _print(name, changes, warnings, dry_run)
    if dry_run or not changes:
        return {"preset": name, "dry_run": dry_run, "changes": changes, "warnings": warnings}

    for url in _files_in(preset):
        owner, field = next(
            (doctype, key)
            for doctype, section in (("Navbar Settings", "navbar_settings"), ("Website Settings", "website_settings"))
            for key, value in (preset.get(section) or {}).items()
            if value == url
        )
        got = _ensure_file(url, owner, field)
        if got != url:
            frappe.throw(_("{0} was stored as {1}; rename or remove the existing file first").format(url, got))

    es = frappe.get_single("Evonav Settings")
    es.update(preset.get("evonav_settings") or {})
    es.set("role_hide_rules", [])
    for row in preset.get("role_hide_rules") or []:
        es.append("role_hide_rules", row)
    es.active_preset = name
    es.flags.ignore_permissions = True
    es.save()

    for doctype, section in (("Navbar Settings", "navbar_settings"), ("Website Settings", "website_settings")):
        wanted = preset.get(section) or {}
        if any(_norm(frappe.db.get_single_value(doctype, k)) != _norm(v) for k, v in wanted.items()):
            doc = frappe.get_single(doctype)
            doc.update(wanted)
            doc.flags.ignore_permissions = True
            doc.save()
    for key, value in (preset.get("system_settings") or {}).items():
        if _norm(frappe.db.get_single_value("System Settings", key)) != _norm(value):
            frappe.db.set_single_value("System Settings", key, value)

    themes = preset.get("nexus_theme_definitions") or {}
    if themes and _theme_installed():
        for key, fields in sorted(themes.items()):
            if frappe.db.exists("Theme Definition", key):
                doc = frappe.get_doc("Theme Definition", key)
            else:
                doc = frappe.new_doc("Theme Definition")
                doc.theme_key = key
            doc.update(fields)
            doc.flags.ignore_permissions = True
            doc.save()

    if rule:
        for user in frappe.get_all("User", filters={"user_type": "System User", "enabled": 1}, pluck="name"):
            skin.apply_user_changes(user, skin.user_default_changes(user, frappe.get_roles(user), rule))

    frappe.db.commit()
    frappe.clear_cache()
    left, _w, _p, _r = plan(name)
    print(f"applied {name}: {len(changes)} changes; re-check: {len(left)} left")
    return {"preset": name, "dry_run": 0, "changes": changes, "warnings": warnings, "left": left}


def _print(name, changes, warnings, dry_run):
    print(f"preset {name} ({'dry run' if dry_run else 'apply'}): {len(changes)} changes")
    def flat(value):
        return str(value).replace("\n", " | ")

    for c in changes:
        print(f"  {c['section']:<34} {c['field']:<28} {flat(c['old'])[:40]:<42} -> {flat(c['new'])[:60]}")
    for w in warnings:
        print(f"  warning: {w}")


# ---- Evonav Settings button -----------------------------------------------------------------


@frappe.whitelist()
def ui_list() -> list:
    frappe.only_for("System Manager")
    return list_names()


@frappe.whitelist()
def ui_apply(name: str, dry_run: int = 1) -> dict:
    frappe.only_for("System Manager")
    if name not in list_names():
        frappe.throw(_("Unknown preset {0}").format(name))
    return apply(name, dry_run=dry_run)
