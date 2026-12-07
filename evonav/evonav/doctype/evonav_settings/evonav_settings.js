frappe.ui.form.on("Evonav Settings", {
    refresh(frm) {
        if (frappe.user.has_role("System Manager")) {
            frm.add_custom_button(__("Apply Preset"), () => evonav_apply_preset(frm));
        }
        frm.trigger("skin");
        frm.add_custom_button(__("How this works"), () => {
            frappe.msgprint({
                title: __("Evonav — How this works"),
                indicator: "blue",
                message: `
                    <p><b>Workspace Icon Sync</b><br>
                    Adds a "Evonav Workspace Icon" field to every Workspace.
                    On save, that value is synced to the standard icon field
                    and the sidebar cache is cleared so the icon renders
                    immediately.</p>

                    <p><b>Navbar Hide</b><br>
                    Hides navbar items by label match, for every user. Configure
                    one label per line in the "Navbar Hide Labels" field.
                    Matching is case-insensitive.</p>

                    <p><b>Role-based Hide</b> (optional, empty by default)<br>
                    Each row hides a <i>Menu Item</i> (by visible label, including
                    the v16 sidebar and user menus) or a <i>Desk Tile</i> (by app
                    title or app name, on the /desk apps screen and the sidebar
                    Apps list) for every user who holds none of the row's
                    Exempt Roles. Administrator is always exempt.</p>

                    <p><b>Login Style</b> (optional, off by default)<br>
                    Restyles /login and /update-password: centred card,
                    accent-coloured button, a panel with Headline and Subline
                    on screens 992 px and wider, dark colours when the device
                    is in dark mode. The logo comes from Website Settings and
                    the standard sign-in form is unchanged.</p>

                    <p><b>Skin</b> (optional, off by default)<br>
                    A fixed Desk skin (Gills: Charcoal / Teal, light and dark).
                    Not active while nexus_theme is installed. Users pick
                    Light / Dark / Automatic and the variant under
                    <i>Appearance</i> in the sidebar header menu.</p>

                    <p><b>Presets</b><br>
                    <i>Apply Preset</i> shows what would change, then applies
                    a preset shipped with evonav (settings, hide rules, logos,
                    username login, skin defaults). Export a site's look with
                    <code>bench --site X execute evonav.presets.export</code>.</p>

                    <p><b>Defaults installed:</b> About, Help, Frappe Support,
                    Reset Desktop Layout (global list).</p>

                    <p>Changes take effect on the next page load (no bench
                    restart needed).</p>
                `,
            });
        });
    },
    skin(frm) {
        const field = frm.get_field("skin_status");
        if (!field || !frm.doc.skin || frm.doc.skin === "None") return;
        frappe.xcall("evonav.skin.status").then((st) => {
            field.$wrapper.html(
                `<p class="text-muted small">${st.active
                    ? __("Active on this site.")
                    : __("Not active: {0}", [frappe.utils.escape_html(st.reason)])}</p>`
            );
        });
    },
});

function evonav_apply_preset(frm) {
    frappe.xcall("evonav.presets.ui_list").then((names) => {
        frappe.prompt(
            [{ fieldname: "name", fieldtype: "Select", label: __("Preset"), options: names, reqd: 1, default: names[0] }],
            ({ name }) => {
                frappe.xcall("evonav.presets.ui_apply", { name, dry_run: 1 }).then((r) => {
                    const esc = frappe.utils.escape_html;
                    const rows = r.changes.map((c) =>
                        `<tr><td>${esc(c.section)}</td><td>${esc(c.field)}</td><td>${esc(String(c.old ?? ""))}</td><td>${esc(String(c.new ?? ""))}</td></tr>`
                    ).join("");
                    const warn = r.warnings.map((w) => `<p class="text-warning">${esc(w)}</p>`).join("");
                    if (!r.changes.length) {
                        frappe.msgprint(warn + __("Preset {0}: nothing to change.", [esc(name)]));
                        return;
                    }
                    frappe.confirm(
                        `<p>${__("Preset {0}: {1} changes.", [esc(name), r.changes.length])}</p>${warn}
                         <div style="max-height: 50vh; overflow: auto"><table class="table table-bordered small">
                         <tr><th>${__("Where")}</th><th>${__("Field")}</th><th>${__("Now")}</th><th>${__("After")}</th></tr>${rows}</table></div>`,
                        () => frappe.xcall("evonav.presets.ui_apply", { name, dry_run: 0 }).then(() => {
                            frappe.show_alert({ message: __("Preset {0} applied", [esc(name)]), indicator: "green" });
                            frm.reload_doc();
                        })
                    );
                });
            },
            __("Apply Preset"),
            __("Show changes")
        );
    });
}
