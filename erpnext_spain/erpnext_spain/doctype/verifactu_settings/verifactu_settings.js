frappe.ui.form.on('Verifactu Settings', {
    refresh: function(frm) {
        // Add a Refresh button too
        if (!frm.is_new()) {
            frm.add_custom_button(__('Check Connection'), () => {
                frappe.call({
                    method: 'erpnext_spain.erpnext_spain.doctype.verifactu_settings.verifactu_settings.check_connection',
                    callback: (r) => {
                        // server already shows msgprint
                    }
                });
            });
        }
    },
    check_connection: function(frm) {
        // When clicking the field Button
        frappe.call({
            method: 'erpnext_spain.erpnext_spain.doctype.verifactu_settings.verifactu_settings.check_connection',
            callback: (r) => {
                // server already shows msgprint
            }
        });
    }
});
