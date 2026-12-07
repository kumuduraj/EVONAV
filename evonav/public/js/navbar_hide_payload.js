// navbar_hide_payload.js — runs after being injected by evonav_loader_v2.js.
//
// 1. Global hide list (Evonav Settings > Navbar Hide Labels): hides navbar
//    items whose visible text matches a label, for every user. Unchanged
//    since 0.1.0 (classic navbar / dropdown selectors only).
// 2. Role-based hide rules (Evonav Settings > Role-based Hide, opt-in): the
//    server sends only the labels/tiles hidden for the current user.
//    - Menu Item labels: hidden in the classic selectors AND in v16 menu
//      rows (.es-menu__item: sidebar header menu, user menu). A menu group
//      whose rows are all hidden is hidden too.
//    - Desk Tile labels: already taken off the apps screen server-side
//      (app_data[].on_apps_screen = false). As a safety net the client also
//      filters frappe.utils.get_apps_screen_apps(), because the desk can
//      receive a fresh app_data copy after a workspace is saved.
//
// Uses a MutationObserver because Frappe renders menus lazily — items may
// appear after page load when the user opens a menu. The observer keeps the
// hidden state enforced.
//
// Idempotency: window.__evonav_navbar_hide_installed prevents double-attach
// if this payload is injected more than once.

(function () {
    "use strict";
    var DEBUG = false;

    if (window.__evonav_navbar_hide_installed) return;
    window.__evonav_navbar_hide_installed = true;

    var boot = (window.frappe && frappe.boot) || {};
    var labels = boot.evonav_navbar_hide_labels || [];
    var roleLabels = boot.evonav_role_hide_labels || [];
    var roleTiles = boot.evonav_role_hide_tiles || [];
    if (!labels.length && !roleLabels.length && !roleTiles.length) {
        if (DEBUG) console.log("[evonav] navbar_hide: nothing configured, skipping");
        return;
    }

    // Normalize for case-insensitive matching.
    function lower(list) {
        return list.map(function (l) { return String(l).toLowerCase().trim(); });
    }
    var lowerLabels = lower(labels.concat(roleLabels));
    var menuLabels = lower(roleLabels);
    var tileLabels = lower(roleTiles);

    function hideEl(el) {
        el.style.display = "none";
        el.setAttribute("data-evonav-hidden", "true");
    }

    // ── Desk tiles: client-side safety net ─────────────────────────────────
    function tileHidden(app) {
        var title = String(app.app_title || "").toLowerCase();
        var name = String(app.app_name || "").toLowerCase();
        return tileLabels.indexOf(title) !== -1 || tileLabels.indexOf(name) !== -1;
    }
    function wrapAppsScreen() {
        var utils = window.frappe && frappe.utils;
        if (!tileLabels.length || !utils || !utils.get_apps_screen_apps) return;
        if (utils.get_apps_screen_apps.__evonav) return;
        var original = utils.get_apps_screen_apps;
        var wrapped = function () {
            return original.apply(this, arguments).filter(function (app) {
                return !tileHidden(app);
            });
        };
        wrapped.__evonav = true;
        utils.get_apps_screen_apps = wrapped;
    }
    wrapAppsScreen();

    // ── Menu rows ──────────────────────────────────────────────────────────
    function hideClassicItems() {
        if (!lowerLabels.length) return;
        // Selectors cover the classic navbar element types in Frappe v15/v16:
        //   - Top navbar Help dropdown (#toolbar-help) and User dropdown (#toolbar-user)
        //   - Sidebar context menu (.frappe-menu) created by frappe.ui.create_menu()
        //   - Generic dropdown-menu items as fallback
        var selectors = [
            "#toolbar-help .dropdown-item",
            "#toolbar-user .dropdown-item",
            ".dropdown-help .dropdown-menu .dropdown-item",
            ".dropdown-navbar-user .dropdown-menu .dropdown-item",
            ".frappe-menu .dropdown-menu-item",
            ".frappe-menu .menu-item-title",
            ".navbar a",
            ".navbar .dropdown-item",
            ".dropdown-menu a",
            ".dropdown-menu .dropdown-item",
            "header .nav-link",
            ".navbar-nav .nav-item a",
        ];
        var nodes = document.querySelectorAll(selectors.join(","));
        nodes.forEach(function (el) {
            if (el.dataset.evonavHidden === "true") return; // already hidden
            var text = (el.textContent || "").trim().toLowerCase();
            if (!text) return;
            if (lowerLabels.indexOf(text) !== -1) {
                hideEl(el);
                // Hide the wrapping container so the gap also collapses.
                var container = el.closest("li, .dropdown-menu-item, .nav-item");
                if (container) container.style.display = "none";
            }
        });
    }

    // v16 menu component rows (frappe.ui.Dropdown / es-menu). Role rules only,
    // so sites that use just the global list behave exactly as before.
    function hideMenuRows() {
        if (!menuLabels.length) return;
        document.querySelectorAll(".es-menu__item").forEach(function (el) {
            if (el.dataset.evonavHidden === "true") return;
            var label = el.querySelector(".es-menu__label");
            if (!label) return;
            var text = label.textContent || "";
            var description = label.querySelector(".es-menu__description");
            if (description) text = text.slice(0, text.length - description.textContent.length);
            text = text.trim().toLowerCase();
            if (text && menuLabels.indexOf(text) !== -1) hideEl(el);
        });
        // A group whose rows are all hidden goes too, rule and all.
        document.querySelectorAll(".es-menu__group").forEach(function (group) {
            if (group.dataset.evonavHidden === "true") return;
            var rows = group.querySelectorAll(":scope > .es-menu__item");
            if (!rows.length) return;
            for (var i = 0; i < rows.length; i++) {
                if (rows[i].dataset.evonavHidden !== "true") return;
            }
            hideEl(group);
        });
    }

    function hideMatchingItems() {
        hideClassicItems();
        hideMenuRows();
    }

    // Initial sweep.
    hideMatchingItems();

    // Re-sweep on any DOM mutation (menus load lazily).
    var observer = new MutationObserver(function () {
        hideMatchingItems();
    });
    observer.observe(document.body, { childList: true, subtree: true });

    // Also re-sweep on every Frappe route change (extra safety).
    // Guard for v16 API: frappe.router.on may be frappe.router.events.on.
    try {
        if (window.frappe && frappe.router) {
            var router = frappe.router.events || frappe.router;
            if (router.on) router.on("change", function () {
                wrapAppsScreen();
                hideMatchingItems();
            });
        }
    } catch (e) { /* router hook not critical */ }

    if (DEBUG) console.log("[evonav] navbar_hide: installed", labels, roleLabels, roleTiles);
})();
