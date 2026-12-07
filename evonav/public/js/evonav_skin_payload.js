// evonav_skin_payload.js (evonav 0.4.0) — injected by evonav_loader_v3.js from bootinfo.
// Only sent when Evonav Settings > Skin is active (see evonav/skin.py). Applies the skin
// class to <html>, the variant class to <body>, inlines the skin CSS, and provides the
// Appearance dialog (mode = Frappe's own desk_theme, variant = evonav per-user default).
(function () {
    "use strict";
    var cfg = window.frappe && frappe.boot && frappe.boot.evonav_skin;
    if (!cfg || window.__evonav_skin_applied) return;
    window.__evonav_skin_applied = true;

    var root = document.documentElement;
    root.classList.add(cfg.class);

    if (frappe.boot.evonav_skin_css && !document.getElementById("evonav-skin-css")) {
        var style = document.createElement("style");
        style.id = "evonav-skin-css";
        style.textContent = frappe.boot.evonav_skin_css;
        document.head.appendChild(style);
    }

    function setVariant(variant) {
        var classes = cfg.variants || {};
        Object.keys(classes).forEach(function (name) {
            if (classes[name]) document.body.classList.remove(classes[name]);
        });
        if (classes[variant]) document.body.classList.add(classes[variant]);
        cfg.variant = variant;
    }

    function setMode(mode) {
        root.setAttribute("data-theme-mode", mode.toLowerCase());
        if (frappe.ui && frappe.ui.set_theme) frappe.ui.set_theme();
        cfg.mode = mode;
    }

    if (document.body) setVariant(cfg.variant);
    else document.addEventListener("DOMContentLoaded", function () { setVariant(cfg.variant); });

    function save(args) {
        return frappe.xcall("evonav.skin.set_appearance", args);
    }

    window.evonav = window.evonav || {};
    window.evonav.open_appearance = function () {
        var d = new frappe.ui.Dialog({
            title: __("Appearance"),
            fields: [
                {
                    fieldname: "mode",
                    fieldtype: "Select",
                    label: __("Mode"),
                    options: ["Light", "Dark", "Automatic"].map(function (v) { return { label: __(v), value: v }; }),
                    default: cfg.mode || "Light",
                    description: __("Automatic follows the device's light / dark setting."),
                    change: function () {
                        var v = d.get_value("mode");
                        if (!v || v === cfg.mode) return;
                        setMode(v);
                        save({ mode: v });
                    },
                },
                {
                    fieldname: "variant",
                    fieldtype: "Select",
                    label: __("Variant"),
                    options: Object.keys(cfg.variants || {}).map(function (v) { return { label: __(v), value: v }; }),
                    default: cfg.variant,
                    description: __("Sidebar colour in light mode."),
                    change: function () {
                        var v = d.get_value("variant");
                        if (!v || v === cfg.variant) return;
                        setVariant(v);
                        save({ variant: v });
                    },
                },
            ],
            primary_action_label: __("Done"),
            primary_action: function () { d.hide(); },
        });
        d.$wrapper.addClass("evonav-appearance-dialog");
        d.show();
        return d;
    };
})();
