import frappe
from frappe import _
from frappe.model.document import Document

from evonav.website import normalize_hex


class EvonavSettings(Document):
    def validate(self):
        # Normalize line endings and strip blank lines.
        if self.navbar_hide_labels:
            self.navbar_hide_labels = normalize_lines(self.navbar_hide_labels)

        for rule in self.get("role_hide_rules") or []:
            rule.label = (rule.label or "").strip()
            rule.exempt_roles = normalize_lines(rule.exempt_roles or "")
            for role in rule.exempt_roles.splitlines():
                if not frappe.db.exists("Role", role):
                    frappe.throw(
                        _("Row {0}: Role {1} does not exist").format(rule.idx, frappe.bold(role))
                    )

        for field in ("appearance_roles", "default_roles"):
            value = normalize_lines(self.get(field) or "")
            self.set(field, value)
            for role in value.splitlines():
                if not frappe.db.exists("Role", role):
                    frappe.throw(_("{0}: Role {1} does not exist").format(self.meta.get_label(field), frappe.bold(role)))

        if self.login_accent_color:
            self.login_accent_color = self.login_accent_color.strip()
            if not normalize_hex(self.login_accent_color):
                frappe.throw(_("Accent Colour must be a hex colour such as #ec1f27"))

    def on_update(self):
        # Clear cached bootinfo so changes take effect on next page load
        # without a bench restart.
        frappe.clear_cache()


def normalize_lines(value):
    return "\n".join(line.strip() for line in (value or "").splitlines() if line.strip())
