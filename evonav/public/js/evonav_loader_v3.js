// evonav_loader_v3.js — small bootstrap registered in app_include_js.
//
// Injects the payloads that boot.py puts into bootinfo, each with its own idempotency guard:
//   frappe.boot.evonav_navbar_hide_js  navbar / role-based hide (since 0.1)
//   frappe.boot.evonav_skin_js         Gills Skin (0.4.0, only when the skin is active)
//
// Why this indirection: app_include_js script tags reliably get DOWNLOADED but their IIFE
// top-level code does not always EXECUTE on natural page load in some Frappe environments.
// Manual createElement('script') always runs. So the loader stays tiny and injects the payloads.
//
// IMPORTANT: if you change this file, rename it (e.g. evonav_loader_v4.js) to bust nginx's
// 1-year asset cache, OR fix the nginx cache headers.

(function () {
    "use strict";
    var PAYLOADS = [
        ["evonav_navbar_hide_js", "__evonav_navbar_hide_injected"],
        ["evonav_skin_js", "__evonav_skin_injected"],
    ];

    function inject() {
        var boot = window.frappe && frappe.boot;
        if (!boot) return false;
        PAYLOADS.forEach(function (p) {
            var src = boot[p[0]];
            if (!src || window[p[1]]) return;
            var s = document.createElement("script");
            s.textContent = src;
            document.head.appendChild(s);
            window[p[1]] = true;
        });
        return true;
    }

    // Try immediately — frappe.boot is normally populated inline before app_include_js.
    if (inject()) return;

    // frappe.boot not ready: poll briefly.
    var attempts = 0;
    var MAX = 40; // 40 × 50ms = 2s ceiling
    var iv = setInterval(function () {
        attempts++;
        if (inject() || attempts >= MAX) clearInterval(iv);
    }, 50);
})();
