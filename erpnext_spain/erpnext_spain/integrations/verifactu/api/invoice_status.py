"""
Invoice Status API - Checks registration status in Verifactu
"""
import frappe
from frappe import _
from .base import BaseVerifactuAPI


class InvoiceStatusAPI(BaseVerifactuAPI):
    """
    API class for checking invoice status in Verifactu.
    Endpoint: GET /verifactu/status?uuid={uuid}
    """
    
    def __init__(self):
        super().__init__()
        self.endpoint = "/verifactu/status"
    
    def check_status(self, invoice_name: str, doctype: str = "Sales Invoice") -> dict:
        """
        Check the registration status of an invoice in Verifactu.
        
        Args:
            invoice_name: Name of the invoice document
            doctype: Document type ("Sales Invoice" or "POS Invoice")
            
        Returns:
            dict: Result with keys:
                - estado: Current status (if successful)
                - url: Invoice URL (if available)
                - data: Full API response data
                - error: Error message (if failed)
                - status_code: HTTP status code (if error)
                
        Note:
            Updates invoice fields (estado, url, qr) and adds comment to activity log.
        """
        # Get invoice document
        invoice = frappe.get_doc(doctype, invoice_name)
        
        # Check if UUID exists
        if not invoice.verifactu_uuid:
            return {"error": _("No hay UUID de Verifactu para esta factura")}
        
        # Make API request
        try:
            response = self.make_request(
                "GET",
                f"{self.endpoint}?uuid={invoice.verifactu_uuid}"
            )
            
            # Handle response
            return self._handle_response(invoice, response)
            
        except Exception as e:
            # Log error
            frappe.log_error(
                f"Error checking Verifactu status for {invoice.doctype} {invoice_name}: {str(e)}",
                "Verifactu Status Error"
            )
            
            # Add comment
            invoice.add_comment(
                "Comment",
                _("❌ Error de conexión Verifactu: {0}").format(str(e))
            )
            
            return {"error": str(e)}
    
    def _handle_response(self, invoice, response) -> dict:
        """
        Handle API response and update invoice.
        
        Args:
            invoice: Invoice document
            response: API response object
            
        Returns:
            dict: Result dictionary
        """
        if response.status_code == 200:
            # Parse successful response
            data = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
            
            # Extract fields
            estado = data.get("estado")
            url = data.get("url")
            qr = data.get("qr")
            
            # Update invoice fields
            if estado:
                frappe.db.set_value(invoice.doctype, invoice.name, "verifactu_estado", estado)
            if url:
                frappe.db.set_value(invoice.doctype, invoice.name, "verifactu_url", url)
            if qr:
                frappe.db.set_value(invoice.doctype, invoice.name, "verifactu_qr", qr)
            frappe.db.commit()
            
            # Add success comment
            invoice.add_comment(
                "Comment",
                _("🔄 Estado actualizado: {0}").format(estado)
            )
            
            return {"estado": estado, "url": url, "data": data}
        
        elif response.status_code == 404:
            # Registration not found yet (still processing)
            invoice.add_comment(
                "Comment",
                _("⚠️ Registro no encontrado en Verifactu (aún en proceso)")
            )
            return {"error": _("Registro no encontrado"), "status_code": 404}
        
        else:
            # Other error
            invoice.add_comment(
                "Comment",
                _("❌ Error al consultar estado Verifactu ({0}): {1}").format(
                    response.status_code, response.text
                )
            )
            return {"error": response.text, "status_code": response.status_code}
    
    def check_pending_invoices(self):
        """
        Check status of all pending invoices (scheduled task).
        
        Queries all Sales Invoices and POS Invoices with estado='Pendiente'
        and updates their status from the API.
        
        Called by scheduled task every 5 minutes.
        """
        # Get all pending invoices
        invoices = []
        for doctype in ("Sales Invoice", "POS Invoice"):
            invoices.extend([
                {"doctype": doctype, "name": inv.name, "verifactu_uuid": inv.verifactu_uuid}
                for inv in frappe.get_all(
                    doctype,
                    filters={"verifactu_estado": "Pendiente", "docstatus": 1},
                    fields=["name", "verifactu_uuid"]
                )
            ])
        
        if not invoices:
            return
        
        # Check each invoice
        for inv in invoices:
            if not inv.get("verifactu_uuid"):
                continue
            
            try:
                self._check_single_pending(inv)
            except Exception as e:
                # Log error and continue with next invoice
                frappe.log_error(
                    f"Error checking status for {inv['doctype']} {inv['name']}: {str(e)}",
                    "Verifactu Scheduled Check"
                )
    
    def _check_single_pending(self, inv_data: dict):
        """
        Check status of a single pending invoice.
        
        Args:
            inv_data: Dictionary with doctype, name, and verifactu_uuid
        """
        try:
            response = self.make_request(
                "GET",
                f"{self.endpoint}?uuid={inv_data['verifactu_uuid']}"
            )
            
            if response.status_code == 200:
                # Update fields from response
                data = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
                
                estado = data.get("estado")
                url = data.get("url")
                qr = data.get("qr")
                
                if estado:
                    frappe.db.set_value(inv_data["doctype"], inv_data["name"], "verifactu_estado", estado)
                if url:
                    frappe.db.set_value(inv_data["doctype"], inv_data["name"], "verifactu_url", url)
                if qr:
                    frappe.db.set_value(inv_data["doctype"], inv_data["name"], "verifactu_qr", qr)
                frappe.db.commit()
                
                # Add comment
                invoice = frappe.get_doc(inv_data["doctype"], inv_data["name"])
                invoice.add_comment("Comment", _("🔄 Estado: {0}").format(estado))
            
            elif response.status_code == 404:
                # Registration not found yet, will retry later
                pass
            
            else:
                # Error response
                invoice = frappe.get_doc(inv_data["doctype"], inv_data["name"])
                invoice.add_comment(
                    "Comment",
                    _("❌ Error al consultar estado Verifactu: {0}").format(response.text)
                )
                
        except Exception as e:
            # Add error comment
            invoice = frappe.get_doc(inv_data["doctype"], inv_data["name"])
            invoice.add_comment(
                "Comment",
                _("❌ Error de conexión Verifactu: {0}").format(str(e))
            )
            raise


# ============================================================================
# WHITELISTED FUNCTIONS (callable from frontend)
# ============================================================================

@frappe.whitelist()
def check_invoice_status(name: str) -> dict:
    """
    Check the registration status of a Sales Invoice in Verifactu.
    
    Args:
        name: Sales Invoice name
        
    Returns:
        dict: Result with estado, url, data, or error keys
        
    Note:
        This function is whitelisted and can be called from the frontend.
    """
    status_api = InvoiceStatusAPI()
    return status_api.check_status(name, doctype="Sales Invoice")


@frappe.whitelist()
def check_pos_invoice_status(name: str) -> dict:
    """
    Check the registration status of a POS Invoice in Verifactu.
    
    Args:
        name: POS Invoice name
        
    Returns:
        dict: Result with estado, url, data, or error keys
        
    Note:
        This function is whitelisted and can be called from the frontend.
    """
    status_api = InvoiceStatusAPI()
    return status_api.check_status(name, doctype="POS Invoice")
