"""Opt-in Login Style (Evonav Settings > Login Style).

The look itself lives in a static stylesheet shipped through web_include_css
(public/css/evonav_login_v1.css). Every rule in it is scoped to
body.evonav-login-style, so on its own it changes nothing.

This update_website_context hook switches it on: only when
"Enable Login Style" is ticked and only on /login and /update-password, it
adds that body class and a short :root block of CSS variables (accent shades,
headline, subline). Nothing else on the page is touched: the standard form,
/api/method/login and username login work exactly as before.
"""

import re

import frappe

LOGIN_PATHS = ("login", "update-password")
BODY_CLASS = "evonav-login-style"
DEFAULT_ACCENT = "#171717"
HEX_COLOR = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def update_website_context(context):
    try:
        path = (context.get("path") or getattr(frappe.local, "path", "") or "").strip(
            "/"
        )
        if path not in LOGIN_PATHS:
            return
        settings = frappe.get_cached_doc("Evonav Settings")
        if not settings.get("enable_login_style"):
            return
        css = login_style_vars(
            settings.get("login_accent_color"),
            settings.get("login_headline"),
            settings.get("login_subline"),
        )
    except Exception:  # noqa: BLE001 - a settings error must never break the login page
        # Never break the login page: without the class the stylesheet is inert.
        return

    context.body_class = f"{context.get('body_class') or ''} {BODY_CLASS}".strip()
    # Rendered by base.html as <style>{{ colocated_css }}</style>; login.html
    # overrides head_include but not this block.
    context.colocated_css = (context.get("colocated_css") or "") + css


def login_style_vars(accent, headline, subline):
    accent = normalize_hex(accent) or DEFAULT_ACCENT
    rgb = hex_to_rgb(accent)
    values = {
        "--evl-accent": accent,
        "--evl-accent-rgb": "{}, {}, {}".format(*rgb),
        "--evl-accent-hover": mix(rgb, (0, 0, 0), 0.15),
        # Link text on white needs more contrast than a button face.
        "--evl-accent-text": mix(rgb, (0, 0, 0), 0.2),
        "--evl-accent-text-dark": mix(rgb, (255, 255, 255), 0.35),
        "--evl-panel-mid": mix(rgb, (0, 0, 0), 0.35),
        "--evl-panel-deep": mix(rgb, (0, 0, 0), 0.7),
        "--evl-headline": css_string(headline),
        "--evl-subline": css_string(subline),
    }
    return ":root{" + "".join(f"{k}:{v};" for k, v in values.items()) + "}"


def normalize_hex(value):
    value = (value or "").strip()
    if not HEX_COLOR.match(value):
        return None
    if len(value) == 4:
        value = "#" + "".join(c * 2 for c in value[1:])
    return value.lower()


def hex_to_rgb(value):
    return tuple(int(value[i : i + 2], 16) for i in (1, 3, 5))


def mix(rgb, other, weight):
    return "#" + "".join(
        f"{round(c + (o - c) * weight):02x}" for c, o in zip(rgb, other)
    )


def css_string(value):
    """A CSS string literal that cannot end the string or the <style> element."""
    out = []
    for ch in (value or "").strip():
        if ch in '\\"<>&' or ord(ch) < 0x20 or ord(ch) == 0x7F:
            out.append(f"\\{ord(ch):x} ")
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'
