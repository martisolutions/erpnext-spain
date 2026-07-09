"""
Invoice Sign API - Creates Verifactu records for invoices
"""
import frappe
from frappe import _
from .base import BaseVerifactuAPI, VerifactuConnectionError, VerifactuServerError
from .helpers import (
    build_lineas_from_invoice,
    determine_series_and_number,
    format_amount,
    format_date_ddmmyyyy,
    get_invoice_total,
    today_ddmmyyyy
)


class InvoiceSignAPI(BaseVerifactuAPI):
    """
    API class for signing invoices with Verifactu.
    Endpoint: POST /verifactu/create
    """
    
    def __init__(self):
        super().__init__()
        self.endpoint = "/verifactu/create"
    
    def sign_invoice(self, invoice_name: str, doctype: str = "Sales Invoice") -> dict:
        """
        Create Verifactu record for given invoice.
        
        Args:
            invoice_name: Name of the invoice document
            doctype: Document type ("Sales Invoice" or "POS Invoice")
            
        Returns:
            dict: Response data with keys:
                - ok: bool indicating success
                - data: API response data (uuid, estado, url, qr, huella)
                - payload: Request payload sent to API
                
        Raises:
            frappe.ValidationError: If validation fails or API returns error
        """
        # Get invoice document
        invoice = frappe.get_doc(doctype, invoice_name)
        
        # Validate required fields
        self._validate_invoice(invoice)
        
        # Build payload
        payload = self._build_payload(invoice)
        
        # Make API request
        response = self.make_request("POST", self.endpoint, json=payload)
        
        # Handle response
        return self._handle_response(invoice, response, payload)
    
    def _validate_invoice(self, invoice):
        """
        Validate invoice has required fields for Verifactu.
        
        Args:
            invoice: Invoice document
            
        Raises:
            frappe.ValidationError: If validation fails
        """
        # Check tipo_factura is set
        if not invoice.get("verifactu_tipo_factura"):
            frappe.throw(_("El campo 'Tipo de Factura (Verifactu)' es obligatorio."))
        
        # Get tipo_factura code
        tipo_sel = (invoice.get("verifactu_tipo_factura") or "").strip()
        tipo_factura = tipo_sel.split(" ")[0] if tipo_sel else ""
        
        # Validate tipo_rectificativa for rectificativas (except R5)
        if tipo_factura in ("R1", "R2", "R3", "R4"):
            if not invoice.get("verifactu_tipo_rectificativa"):
                # For POS, auto-set to 'S' to avoid blocking
                if invoice.doctype == "POS Invoice":
                    invoice.db_set("verifactu_tipo_rectificativa", "S Sustitución", update_modified=False)
                else:
                    frappe.throw(
                        _("El campo 'Tipo de Rectificativa' es obligatorio para facturas rectificativas (R1-R4).")
                    )
        
        # Check lineas limit
        lineas = build_lineas_from_invoice(invoice)
        if len(lineas) > 12:
            frappe.throw(
                _("La factura supera el máximo de 12 líneas permitidas por Verifactu. Agrupa por tipo de IVA.")
            )
    
    def _build_payload(self, invoice) -> dict:
        """
        Build API payload from invoice data.
        
        Args:
            invoice: Invoice document
            
        Returns:
            dict: Payload for API request
        """
        # Determine tipo_factura
        tipo_sel = (invoice.get("verifactu_tipo_factura") or "").strip()
        tipo_factura = tipo_sel.split(" ")[0] if tipo_sel else (
            "R1" if getattr(invoice, "is_return", 0) else "F1"
        )
        
        # Get serie and numero
        serie, numero = determine_series_and_number(invoice)
        
        # Get descripcion
        descripcion = (
            invoice.get("verifactu_descripcion") or 
            invoice.get("remarks") or 
            ""
        ).strip() or _(f"Factura ERPNext {invoice.name}")
        
        # Get destinatario data
        nif = (invoice.get("verifactu_customer_nif") or "").strip() or None
        nombre = (invoice.get("customer_name") or invoice.get("customer") or "").strip() or None
        
        # Build lineas
        lineas = build_lineas_from_invoice(invoice)
        
        # Get total
        total = get_invoice_total(invoice)
        
        # Get dates
        fecha_expedicion = today_ddmmyyyy()
        fecha_operacion = format_date_ddmmyyyy(
            invoice.get("verifactu_fecha_operacion") or invoice.get("posting_date")
        )
        
        # Build base payload
        payload = {
            "serie": serie or "",
            "numero": f"{numero}",
            "fecha_expedicion": fecha_expedicion,
            "tipo_factura": tipo_factura,
            "descripcion": descripcion[:500],
            "lineas": lineas,
            "importe_total": format_amount(total),
        }
        
        # Add optional fecha_operacion
        if fecha_operacion:
            payload["fecha_operacion"] = fecha_operacion
        
        # Add destinatario for normal invoices (not simplified)
        if tipo_factura in ("F1", "F3", "R1", "R2", "R3", "R4"):
            if nif:
                payload["nif"] = nif
            if nombre:
                payload["nombre"] = nombre[:120]
        
        # Add tipo_rectificativa for rectificativas
        if tipo_factura in ("R1", "R2", "R3", "R4", "R5"):
            tipo_rectificativa = (invoice.get("verifactu_tipo_rectificativa") or "").strip()
            if tipo_rectificativa:
                payload["tipo_rectificativa"] = tipo_rectificativa[0]  # S or I
        
        return payload
    
    def _handle_response(self, invoice, response, payload) -> dict:
        """
        Handle API response and update invoice.
        
        Args:
            invoice: Invoice document
            response: API response object
            payload: Original request payload
            
        Returns:
            dict: Result with ok, data, and payload
            
        Raises:
            frappe.ValidationError: If API returns error
        """
        if response.status_code == 200:
            # Parse response
            data = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
            
            # Extract serie/numero from payload
            serie = payload.get("serie", "")
            numero = payload.get("numero", "")
            
            # Update invoice fields
            invoice.db_set("verifactu_uuid", data.get("uuid"), update_modified=False)
            invoice.db_set("verifactu_estado", data.get("estado"), update_modified=False)
            invoice.db_set("verifactu_url", data.get("url"), update_modified=False)
            invoice.db_set("verifactu_qr", data.get("qr"), update_modified=False)
            invoice.db_set("verifactu_huella", data.get("huella"), update_modified=False)
            invoice.db_set("verifactu_serie", serie, update_modified=False)
            invoice.db_set("verifactu_numero", numero, update_modified=False)
            invoice.db_set("verifactu_fecha_expedicion", frappe.utils.nowdate(), update_modified=False)
            frappe.db.commit()
            
            # Add success comment
            doctype_label = "POS" if invoice.doctype == "POS Invoice" else ""
            invoice.add_comment(
                "Comment",
                _("✅ Factura {0} enviada a Verifactu. Estado del registro: {1}").format(
                    doctype_label, data.get("estado")
                )
            )
            
            return {"ok": True, "data": data, "payload": payload}
        
        elif response.status_code == 400:
            # Validation error
            try:
                err = response.json()
            except Exception:
                err = {"error": response.text}
            frappe.throw(_("Verifactu rechazó la petición (400): {0}").format(err))
        
        else:
            # Other error
            raise VerifactuServerError(_("Error de servidor Verifactu ({0}): {1}").format(response.status_code, response.text))
    
    def auto_sign_on_submit(self, invoice):
        """
        Automatically sign invoice when submitted (if not already signed).
        
        Called from doc_events hook on_submit.
        Synchronizes customer tax_id and signs the invoice.
        
        Args:
            invoice: Invoice document being submitted
        """
        # Sync customer tax_id with verifactu_customer_nif
        self._sync_customer_tax_id(invoice)
        
        # Only sign if not already signed
        if not invoice.get("verifactu_uuid"):
            try:
                self.sign_invoice(invoice.name, invoice.doctype)
            except (VerifactuConnectionError, VerifactuServerError) as e:
                # Log temporary errors but don't block submission
                frappe.log_error(
                    f"Error temporal de Verifactu al firmar la factura {invoice.name}: {str(e)}",
                    "Verifactu Auto-Sign"
                )
                
                # Add warning comment
                doctype_label = "POS" if invoice.doctype == "POS Invoice" else ""
                invoice.add_comment(
                    "Comment",
                    _("⚠️ La factura {0} se guardó correctamente, pero hubo un error de conexión/servidor al enviarla a Verifactu (se reintentará en segundo plano): {1}").format(
                        doctype_label, str(e)
                    )
                )
    
    def _sync_customer_tax_id(self, invoice):
        """
        Sync customer's tax_id with invoice's verifactu_customer_nif.
        
        Args:
            invoice: Invoice document
        """
        if invoice.get("verifactu_customer_nif") and invoice.get("customer"):
            try:
                customer = frappe.get_doc("Customer", invoice.customer)
                if customer.tax_id != invoice.verifactu_customer_nif:
                    customer.tax_id = invoice.verifactu_customer_nif
                    customer.save(ignore_permissions=True)
                    frappe.db.commit()
            except Exception as e:
                frappe.log_error(
                    f"Error updating tax_id for customer {invoice.customer}: {str(e)}",
                    "Verifactu Customer Update"
                )


def auto_sign_on_submit(doc, method=None):
    """
    Automatically sign invoice when submitted (if not already signed).
    
    Called from doc_events hook on_submit for Sales Invoice and POS Invoice.
    Synchronizes customer tax_id and signs the invoice.
    
    Args:
        doc: Invoice document being submitted
        method: Hook method name (unused, required by Frappe hooks)
    """
    sign_api = InvoiceSignAPI()
    sign_api.auto_sign_on_submit(doc)


def clear_verifactu_fields_on_amend(doc, method=None):
    """
    Clear Verifactu fields when creating a rectificativa (amended invoice).
    
    Called from doc_events hook before_insert.
    Clears UUID, estado, url, qr, huella, serie, numero, fechas, descripcion.
    Does NOT clear verifactu_customer_nif or verifactu_tipo_factura.
    
    Args:
        doc: Invoice document being created (amended)
        method: Hook method name (unused, required by Frappe hooks)
    """
    if getattr(doc, "amended_from", None):
        for field in [
            "verifactu_uuid", "verifactu_estado", "verifactu_url", "verifactu_qr", 
            "verifactu_huella", "verifactu_serie", "verifactu_numero", 
            "verifactu_fecha_expedicion", "verifactu_fecha_operacion", "verifactu_descripcion"
        ]:
            doc.set(field, None)


# ============================================================================
# WHITELISTED FUNCTIONS (callable from frontend)
# ============================================================================

@frappe.whitelist()
def sign_invoice(name: str) -> dict:
    """
    Create Verifactu record for given Sales Invoice using /verifactu/create.
    
    Args:
        name: Sales Invoice name
        
    Returns:
        dict: Response data with ok, data, and payload keys
        
    Note:
        This function is whitelisted and can be called from the frontend.
    """
    sign_api = InvoiceSignAPI()
    return sign_api.sign_invoice(name, doctype="Sales Invoice")


@frappe.whitelist()
def sign_pos_invoice(name: str) -> dict:
    """
    Create Verifactu record for given POS Invoice using /verifactu/create.
    
    Args:
        name: POS Invoice name
        
    Returns:
        dict: Response data with ok, data, and payload keys
        
    Note:
        This function is whitelisted and can be called from the frontend.
    """
    sign_api = InvoiceSignAPI()
    return sign_api.sign_invoice(name, doctype="POS Invoice")

