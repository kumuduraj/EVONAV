frappe.ui.form.on("Evonav Settings", {
    refresh(frm) {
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

                    <p><b>Defaults installed:</b> About, Help, Frappe Support,
                    Reset Desktop Layout (global list).</p>

                    <p>Changes take effect on the next page load (no bench
                    restart needed).</p>
                `,
            });
        });
    },
});
