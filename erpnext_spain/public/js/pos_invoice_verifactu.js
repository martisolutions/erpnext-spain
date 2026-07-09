// POS Invoice Verifactu integration: auto-apply tipo_factura from POS Profile and mirror SI behavior

function clear_verifactu_response_fields(frm) {
  const fields = [
    'verifactu_uuid', 'verifactu_estado', 'verifactu_url', 'verifactu_qr', 'verifactu_huella',
    'verifactu_serie', 'verifactu_numero', 'verifactu_fecha_expedicion', 'verifactu_fecha_operacion', 'verifactu_descripcion'
  ];
  fields.forEach((f) => frm.doc[f] && frm.set_value(f, null));
}

function map_tipo_code_to_label(code) {
  const map = {
    'F1': 'F1 Factura con Identificación',
    'F2': 'F2 Factura simplificada sin identificación',
    'F3': 'F3 Sustitución de simplificada',
    'R1': 'R1 Rectificativa (Art 80.1/80.2/error)',
    'R2': 'R2 Rectificativa (Art. 80.3)',
    'R3': 'R3 Rectificativa (Art. 80.4)',
    'R4': 'R4 Rectificativa (Resto)',
    'R5': 'R5 Rectificativa simplificada (Art. 80.3)'
  };
  return map[code] || code;
}

async function apply_pos_profile_defaults(frm) {
  try {
    if (!frm.doc.pos_profile) return;
    const fields = ['verifactu_tipo_factura_f', 'verifactu_tipo_factura_r'];
    const r = await frappe.db.get_value('POS Profile', frm.doc.pos_profile, fields);
    if (!r || !r.message) return;
    const is_rectificativa = frm.doc.is_return || frm.doc.amended_from;
    const code = is_rectificativa ? r.message.verifactu_tipo_factura_r : r.message.verifactu_tipo_factura_f;
    if (!code) return;
    const desired_code = (code || '').split(' ')[0];
    const desired_label = map_tipo_code_to_label(desired_code);

    // Determine current code (first token of current label)
    const current_code = (frm.doc.verifactu_tipo_factura || '').split(' ')[0];
    // Apply if empty OR current code differs from desired code
    if (!current_code || current_code !== desired_code) {
      frm.set_value('verifactu_tipo_factura', desired_label);
    }

    // If rectificativa and S/I empty, default to 'S' (only for R1-R4)
    if ((desired_label || '').startsWith('R') && (!frm.doc.verifactu_tipo_rectificativa)) {
      if (!desired_label.startsWith('R5')) {
        frm.set_value('verifactu_tipo_rectificativa', 'S Sustitución');
      }
    }
  } catch (e) {
    // silent
  }
}

function set_header_fields(frm) {
  // Read-only enforce for tipo_factura; hide rectificativa selector in POS
  frm.set_df_property('verifactu_tipo_factura', 'read_only', 1);
  frm.set_df_property('verifactu_tipo_rectificativa', 'hidden', 1);

  const is_new = !frm.doc.name || frm.doc.name.startsWith('new-pos-invoice');
  frm.set_df_property('verifactu_serie', 'hidden', is_new ? 1 : 0);
  frm.set_df_property('verifactu_numero', 'hidden', is_new ? 1 : 0);

  if (frm.doc.name && !is_new) {
    const idx = frm.doc.name.lastIndexOf('-');
    if (idx > 0) {
      const serie = frm.doc.name.substring(0, idx);
      const numero = frm.doc.name.substring(idx + 1);
      if (frm.doc.verifactu_serie !== serie) frm.set_value('verifactu_serie', serie);
      if (frm.doc.verifactu_numero !== numero) frm.set_value('verifactu_numero', numero);
    } else {
      if (!frm.doc.verifactu_serie) frm.set_value('verifactu_serie', '');
      if (frm.doc.verifactu_numero !== frm.doc.name) frm.set_value('verifactu_numero', frm.doc.name);
    }
  }

  const today = frappe.datetime.get_today();
  if (frm.doc.verifactu_fecha_expedicion !== today) frm.set_value('verifactu_fecha_expedicion', today);
  if (frm.doc.posting_date && frm.doc.verifactu_fecha_operacion !== frm.doc.posting_date) frm.set_value('verifactu_fecha_operacion', frm.doc.posting_date);

  update_qr_image(frm);
}

function update_qr_image(frm) {
  const qr_field = frm.fields_dict.verifactu_qr_image;
  if (qr_field && frm.doc.verifactu_qr) {
    const html = `<div style="text-align: center; padding: 10px;">
      <img src="data:image/png;base64,${frm.doc.verifactu_qr}" style="max-width: 200px; border: 1px solid #ddd; padding: 5px;" alt="Código QR Verifactu" />
    </div>`;
    qr_field.$wrapper.html(html);
  } else if (qr_field) {
    qr_field.$wrapper.html('');
  }
}

function update_customer_nif_field(frm) {
  if (frm.doc.tax_id && !frm.doc.verifactu_customer_nif) {
    frm.set_value('verifactu_customer_nif', frm.doc.tax_id);
  }
}

frappe.ui.form.on('POS Invoice', {
  refresh(frm) {
    // Hide standard tax_id if present
    try { frm.set_df_property('tax_id', 'hidden', 1); } catch (e) {}

    if (frm.doc.__islocal) {
      clear_verifactu_response_fields(frm);
    }

    apply_pos_profile_defaults(frm);
    set_header_fields(frm);
    update_customer_nif_field(frm);

    // Button to check status
    if (frm.doc.verifactu_uuid && frm.doc.docstatus === 1) {
      frm.add_custom_button('Comprobar estado de la factura', function() {
        frappe.call({
          method: 'erpnext_spain.erpnext_spain.integrations.verifactu.api.invoice_status.check_pos_invoice_status',
          args: { name: frm.doc.name },
          freeze: true,
          callback: function(r) {
            if (r.message && r.message.estado) {
              frappe.show_alert({
                message: 'Estado actualizado: ' + r.message.estado,
                indicator: r.message.estado === 'Correcto' ? 'green' : (r.message.estado === 'Pendiente' ? 'orange' : 'red')
              });
              frm.reload_doc();
            }
          }
        });
      });
    }

    if (!frm.is_new()) {
      frm.add_custom_button(
        __('Comprobaciones de Verifactu'),
        function() {
          frappe.set_route('List', 'POS Invoice', {
            'verifactu_estado': ['!=', '']
          });
        },
        __('View')
      );
    }
  },
  validate(frm) {
    // no-op
  },
  pos_profile(frm) {
    apply_pos_profile_defaults(frm);
  },
  is_return(frm) {
    apply_pos_profile_defaults(frm);
  },
  amended_from(frm) {
    apply_pos_profile_defaults(frm);
  },
  verifactu_qr(frm) {
    update_qr_image(frm);
  }
});
