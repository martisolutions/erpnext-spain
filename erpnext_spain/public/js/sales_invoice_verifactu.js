// Descriptions for each invoice type
const TIPO_FACTURA_DESCRIPTIONS = {
  'F1 Factura con Identificación': `
    <div style="padding: 8px; background-color: #e8f4fd; border-left: 3px solid #2490ef; margin: 5px 0;">
      <strong>F1 - Factura con Identificación</strong><br>
      <small>Factura completa con todos los datos del cliente identificado (NIF/CIF). 
      Usa este tipo para facturas normales a empresas o particulares identificados.</small>
    </div>
  `,
  'F2 Factura simplificada sin identificación': `
    <div style="padding: 8px; background-color: #e8f4fd; border-left: 3px solid #2490ef; margin: 5px 0;">
      <strong>F2 - Factura Simplificada</strong><br>
      <small>Factura simplificada sin necesidad de identificar al cliente. 
      Válida para importes inferiores a 400€ o tickets de venta al público.</small>
    </div>
  `,
  'R1 Rectificativa (Art 80.1/80.2/error)': `
    <div style="padding: 8px; background-color: #e8f4fd; border-left: 3px solid #2490ef; margin: 5px 0;">
      <strong>R1 - Rectificativa por Error</strong><br>
      <small>Factura rectificativa por error fundado en derecho (Art. 80.1 y 80.2) 
      o por anulación y expedición de una nueva factura. Usa esta opción cuando corriges errores 
      en la factura original o facturas duplicadas.</small>
    </div>
  `,
  'R2 Rectificativa (Art. 80.3)': `
    <div style="padding: 8px; background-color: #e8f4fd; border-left: 3px solid #2490ef; margin: 5px 0;">
      <strong>R2 - Rectificativa por Art. 80.3</strong><br>
      <small>Factura rectificativa por concurso de acreedores del destinatario (Art. 80.3). 
      Usa esta cuando el cliente está en concurso de acreedores.</small>
    </div>
  `,
  'R3 Rectificativa (Art. 80.4)': `
    <div style="padding: 8px; background-color: #e8f4fd; border-left: 3px solid #2490ef; margin: 5px 0;">
      <strong>R3 - Rectificativa por Art. 80.4</strong><br>
      <small>Factura rectificativa por créditos incobrables (Art. 80.4). 
      Usa esta cuando una deuda se considera incobrable tras procedimientos judiciales o de recobro.</small>
    </div>
  `,
  'R4 Rectificativa (Resto)': `
    <div style="padding: 8px; background-color: #e8f4fd; border-left: 3px solid #2490ef; margin: 5px 0;">
      <strong>R4 - Rectificativa (Otros Casos)</strong><br>
      <small>Factura rectificativa por otros supuestos no contemplados en R1, R2 o R3. 
      Usa esta para rectificaciones que no encajan en las categorías anteriores.</small>
    </div>
  `,
  'R5 Rectificativa simplificada (Art. 80.3)': `
    <div style="padding: 8px; background-color: #e8f4fd; border-left: 3px solid #2490ef; margin: 5px 0;">
      <strong>R5 - Rectificativa Simplificada</strong><br>
      <small>Factura rectificativa simplificada en los supuestos del Art. 80.3. 
      Usa esta para rectificar facturas simplificadas en casos de concurso de acreedores.</small>
    </div>
  `,
  'F3 Sustitución de simplificada': `
    <div style="padding: 8px; background-color: #e8f4fd; border-left: 3px solid #2490ef; margin: 5px 0;">
      <strong>F3 - Sustitución de Factura Simplificada</strong><br>
      <small>Factura que sustituye a una factura simplificada emitida con anterioridad. 
      Usa esta cuando necesitas emitir una factura completa en lugar de una simplificada previa.</small>
    </div>
  `
};

const TIPO_RECTIFICATIVA_INFO = {
  'S': `<div style="padding:8px;background-color:#e8f4fd;border-left:3px solid #2490ef;margin:5px 0;">
    <strong>Sustitución (S)</strong><br>
    <small>Se emite una nueva factura que sustituye completamente a la anterior.<br>
    <b>Ejemplo:</b> Se detecta un error en la base imponible y se cancela la factura original, generando una nueva con los datos correctos.</small>
  </div>`,
  'I': `<div style="padding:8px;background-color:#fff4e6;border-left:3px solid #ff9800;margin:5px 0;">
    <strong>Diferencia (I)</strong><br>
    <small>Se emite una factura que rectifica solo el importe o algún dato concreto, manteniendo la factura original.<br>
    <b>Ejemplo:</b> Se aplica un descuento adicional o se corrige el IVA sin cancelar la factura original.</small>
  </div>`
};

function clear_verifactu_response_fields(frm) {
  // Clear all Verifactu response fields for new/draft invoices
  const fields_to_clear = [
    'verifactu_uuid', 
    'verifactu_estado', 
    'verifactu_url', 
    'verifactu_qr', 
    'verifactu_huella',
    'verifactu_serie',
    'verifactu_numero',
    'verifactu_fecha_expedicion',
    'verifactu_fecha_operacion',
    'verifactu_descripcion'
  ];
  
  fields_to_clear.forEach(field => {
    if (frm.doc[field]) {
      frm.set_value(field, null);
    }
  });
}

function update_tipo_factura_description(frm) {
  const tipo = frm.doc.verifactu_tipo_factura;
  const description_field = frm.fields_dict.verifactu_tipo_factura_descripcion;
  
  if (description_field && tipo && TIPO_FACTURA_DESCRIPTIONS[tipo]) {
    description_field.$wrapper.html(TIPO_FACTURA_DESCRIPTIONS[tipo]);
  } else if (description_field) {
    description_field.$wrapper.html('');
  }
}

function update_tipo_rectificativa_info(frm) {
  const field = frm.fields_dict.verifactu_tipo_rectificativa_info;
  const tipo = frm.doc.verifactu_tipo_rectificativa ? frm.doc.verifactu_tipo_rectificativa[0] : '';
  if (field) {
    field.$wrapper.html(TIPO_RECTIFICATIVA_INFO[tipo] || '');
  }
}

function set_verifactu_tipo_factura_options(frm) {
  // Determine if this is a rectificativa (credit note or amended)
  const is_rectificativa = frm.doc.is_return || frm.doc.amended_from;
  
  let options;
  let default_value;
  
  if (is_rectificativa) {
    // For rectificativas: show only R1-R5 and F3
    options = [
      'R1 Rectificativa (Art 80.1/80.2/error)',
      'R2 Rectificativa (Art. 80.3)',
      'R3 Rectificativa (Art. 80.4)',
      'R4 Rectificativa (Resto)',
      'R5 Rectificativa simplificada (Art. 80.3)',
      'F3 Sustitución de simplificada'
    ];
    default_value = 'R1 Rectificativa (Art 80.1/80.2/error)';
  } else {
    // For new invoices: show only F1 and F2
    options = [
      'F1 Factura con Identificación',
      'F2 Factura simplificada sin identificación'
    ];
    default_value = 'F1 Factura con Identificación';
  }
  
  // Update field options
  frm.set_df_property('verifactu_tipo_factura', 'options', options.join('\n'));
  
  // Set default if field is empty
  if (!frm.doc.verifactu_tipo_factura || 
      (is_rectificativa && (frm.doc.verifactu_tipo_factura.startsWith('F1') || frm.doc.verifactu_tipo_factura.startsWith('F2'))) ||
      (!is_rectificativa && !frm.doc.verifactu_tipo_factura.startsWith('F1') && !frm.doc.verifactu_tipo_factura.startsWith('F2'))) {
    frm.set_value('verifactu_tipo_factura', default_value);
  }
  
  // Update description after setting options
  update_tipo_factura_description(frm);
}

// Map short codes (F1/F2/F3/R1-5) to full option labels used in the Select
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

async function apply_pos_profile_verifactu_defaults(frm) {
  try {
    if (!frm.doc.is_pos || !frm.doc.pos_profile) return;
    const fields = ['verifactu_tipo_factura_f', 'verifactu_tipo_factura_r'];
    const r = await frappe.db.get_value('POS Profile', frm.doc.pos_profile, fields);
    if (!r || !r.message) return;
    const is_rectificativa = frm.doc.is_return || frm.doc.amended_from;
    const code = is_rectificativa ? r.message.verifactu_tipo_factura_r : r.message.verifactu_tipo_factura_f;
    if (!code) return;

    const desired_label = map_tipo_code_to_label((code || '').split(' ')[0]);
    // Ensure options are set correctly before applying default
    set_verifactu_tipo_factura_options(frm);

    // Apply only if empty or mismatched with current context
    if (!frm.doc.verifactu_tipo_factura || (is_rectificativa && frm.doc.verifactu_tipo_factura.startsWith('F')) || (!is_rectificativa && frm.doc.verifactu_tipo_factura.startsWith('R'))) {
      frm.set_value('verifactu_tipo_factura', desired_label);
      update_tipo_factura_description(frm);
    }
  } catch (e) {
    // silent fail
    // console.log('POS Profile defaults error', e);
  }
}

function set_verifactu_header_fields(frm) {
  // Set tipo_factura options based on context
  set_verifactu_tipo_factura_options(frm);
  
  // Hide serie field if this is a new unsaved invoice
  const is_new = !frm.doc.name || frm.doc.name.startsWith('new-sales-invoice');
  frm.set_df_property('verifactu_serie', 'hidden', is_new ? 1 : 0);
  frm.set_df_property('verifactu_numero', 'hidden', is_new ? 1 : 0);
  
  // Compute serie and numero from name (only if saved)
  if (frm.doc.name && !is_new) {
    if (frm.doc.amended_from) {
      // Rectificativa: serie = parte antes del último guion de amended_from, numero = parte después + '-' + sufijo
      const idx = frm.doc.amended_from.lastIndexOf('-');
      if (idx > 0) {
        const serie = frm.doc.amended_from.substring(0, idx);
        const numero = frm.doc.amended_from.substring(idx + 1) + '-' + frm.doc.name.split('-').pop();
        if (frm.doc.verifactu_serie !== serie) {
          frm.set_value('verifactu_serie', serie);
        }
        if (frm.doc.verifactu_numero !== numero) {
          frm.set_value('verifactu_numero', numero);
        }
      }
    } else {
      const idx = frm.doc.name.lastIndexOf('-');
      if (idx > 0) {
        const serie = frm.doc.name.substring(0, idx);
        const numero = frm.doc.name.substring(idx + 1);
        if (frm.doc.verifactu_serie !== serie) {
          frm.set_value('verifactu_serie', serie);
        }
        if (frm.doc.verifactu_numero !== numero) {
          frm.set_value('verifactu_numero', numero);
        }
      } else {
        if (!frm.doc.verifactu_serie) frm.set_value('verifactu_serie', '');
        if (frm.doc.verifactu_numero !== frm.doc.name) frm.set_value('verifactu_numero', frm.doc.name);
      }
    }
  }

  // Set fecha_expedicion to today
  const today = frappe.datetime.get_today();
  if (frm.doc.verifactu_fecha_expedicion !== today) {
    frm.set_value('verifactu_fecha_expedicion', today);
  }

  // Fecha de la operación from posting_date (custom field already fetches when empty, but ensure sync)
  if (frm.doc.posting_date && frm.doc.verifactu_fecha_operacion !== frm.doc.posting_date) {
    frm.set_value('verifactu_fecha_operacion', frm.doc.posting_date);
  }

  // Show QR image if verifactu_qr is populated
  update_qr_image(frm);
}

function update_qr_image(frm) {
  const qr_field = frm.fields_dict.verifactu_qr_image;
  if (qr_field && frm.doc.verifactu_qr) {
    const html = `<div style="text-align: center; padding: 10px;">
      <img src="data:image/png;base64,${frm.doc.verifactu_qr}" 
           style="max-width: 200px; border: 1px solid #ddd; padding: 5px;" 
           alt="Código QR Verifactu" />
    </div>`;
    qr_field.$wrapper.html(html);
  } else if (qr_field) {
    qr_field.$wrapper.html('');
  }
}

frappe.ui.form.on('Sales Invoice', {
  refresh: function(frm) {
    // Hide the standard tax_id field to avoid duplication with verifactu_customer_nif
    frm.set_df_property('tax_id', 'hidden', 1);
    
    // Clear Verifactu fields ONLY for completely new unsaved invoices
    if (frm.doc.__islocal) {
      clear_verifactu_response_fields(frm);
    }
    
    set_verifactu_tipo_factura_options(frm);
  // Apply POS Profile defaults if applicable
  apply_pos_profile_verifactu_defaults(frm);
    set_verifactu_header_fields(frm);
    update_customer_nif_field(frm);
    update_tipo_factura_description(frm);
    update_tipo_rectificativa_info(frm);

    // Remove old Verifactu button if exists
    frm.remove_custom_button('Verifactu');
    // Add new button to check status
    if (frm.doc.verifactu_uuid && frm.doc.docstatus === 1) {
      frm.add_custom_button('Comprobar estado de la factura', function() {
        frappe.call({
          method: 'erpnext_spain.erpnext_spain.integrations.verifactu.api.invoice_status.check_invoice_status',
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
          frappe.set_route('List', 'Sales Invoice', {
            'verifactu_estado': ['!=', '']
          });
        },
        __('View')
      );
    }
  },
  pos_profile: function(frm) {
    // Re-apply defaults when POS Profile changes
    apply_pos_profile_verifactu_defaults(frm);
  },
  customer: function(frm) {
    // Auto-fill verifactu_customer_nif from customer's tax_id
    update_customer_nif_field(frm);
  },
  tax_id: function(frm) {
    // Update custom nif field when tax_id changes
    update_customer_nif_field(frm);
  },
  verifactu_qr: function(frm) {
    update_qr_image(frm);
  },
  verifactu_tipo_factura: function(frm) {
    // Update description when tipo_factura changes
    update_tipo_factura_description(frm);
    update_tipo_rectificativa_info(frm);
  },
  verifactu_tipo_rectificativa: function(frm) {
    update_tipo_rectificativa_info(frm);
  },
  is_return: function(frm) {
    // Recompute tipo_factura options when is_return changes
    set_verifactu_tipo_factura_options(frm);
    apply_pos_profile_verifactu_defaults(frm);
  },
  amended_from: function(frm) {
    // Recompute tipo_factura options when amended_from changes
    set_verifactu_tipo_factura_options(frm);
    apply_pos_profile_verifactu_defaults(frm);
  }
});

function update_customer_nif_field(frm) {
  // Auto-fill verifactu_customer_nif from tax_id if available and field is empty
  if (frm.doc.tax_id && !frm.doc.verifactu_customer_nif) {
    frm.set_value('verifactu_customer_nif', frm.doc.tax_id);
  }
  // Field is always editable, never readonly
}
