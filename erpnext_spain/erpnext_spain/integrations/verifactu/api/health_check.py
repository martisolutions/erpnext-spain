"""
Health Check API - Verifies connection with Verifactu service
"""
import frappe
from frappe import _
from .base import BaseVerifactuAPI


class HealthCheckAPI(BaseVerifactuAPI):
    """
    API class for health check operations.
    Endpoint: GET /verifactu/health
    """
    
    def __init__(self):
        super().__init__()
        self.endpoint = "/verifactu/health"
    
    def check_connection(self, silent: bool = False) -> dict:
        """
        Check connection to Verifactu API and retrieve service status.
        
        Args:
            silent: If True, does not show UI messages or throw exceptions
            
        Returns:
            dict: Response data with keys:
                - ok: bool indicating success
                - status: HTTP status code
                - data: Response data from API
                - error: Error message if failed (only when silent=True)
        """
        settings = self.get_settings()
        
        try:
            # Make request to health endpoint
            response = self.make_request("GET", self.endpoint)
            
            # Parse response
            content_type = response.headers.get("content-type", "")
            data = {}
            if content_type.startswith("application/json"):
                data = response.json()
            
            # Handle non-200 responses
            if response.status_code != 200:
                self._update_connection_status("Disconnected")
                
                if silent:
                    return {
                        "ok": False,
                        "status": response.status_code,
                        "error": data if data else response.text
                    }
                
                # Try to parse error message
                try:
                    err = response.json()
                except Exception:
                    err = {"message": response.text}
                
                frappe.throw(
                    _("Verifactu health check failed ({0}) against {1}: {2}").format(
                        response.status_code, self.api_base, err
                    )
                )
            
            # Success - update connection status
            self._update_connection_status("Connected")
            
            # Extract response data
            estado = data.get("estado") if isinstance(data, dict) else None
            nif = data.get("nif") if isinstance(data, dict) else None
            entorno = data.get("entorno") if isinstance(data, dict) else None
            
            # Show success message if not silent
            if not silent:
                self._show_success_message(estado, nif, entorno)
            
            return {
                "ok": True,
                "status": response.status_code,
                "data": data
            }
            
        except Exception as e:
            self._update_connection_status("Disconnected")
            
            if silent:
                # Log error without throwing
                frappe.log_error(
                    title="Verifactu Health Check Error",
                    message=str(e)
                )
                return {
                    "ok": False,
                    "error": str(e)
                }
            
            # Re-raise if not silent
            raise
    
    def scheduled_check(self):
        """
        Scheduled health check (runs hourly).
        Updates connection status silently without UI interaction.
        Logs errors if the check fails.
        """
        try:
            # Check if API key is configured
            api_key = frappe.utils.password.get_decrypted_password(
                "Verifactu Settings",
                "Verifactu Settings",
                "api_key",
                raise_exception=False
            )
            
            if not api_key or not api_key.strip():
                # No API key configured, skip silently
                return
            
            # Perform silent check
            result = self.check_connection(silent=True)
            
            # Log failure if not ok
            if not result.get("ok"):
                frappe.log_error(
                    title="Verifactu Health Check Failed",
                    message=f"Status: {result.get('status')}, Error: {result.get('error')}"
                )
                
        except Exception as e:
            # Update status and log error
            self._update_connection_status("Disconnected")
            frappe.log_error(
                title="Verifactu Scheduled Health Check Error",
                message=frappe.get_traceback()
            )
    
    def _update_connection_status(self, status: str):
        """
        Update connection status in Verifactu Settings.
        
        Args:
            status: "Connected" or "Disconnected"
        """
        settings = self.get_settings()
        settings.db_set("connection_status", status, update_modified=False)
        settings.db_set("last_check_time", frappe.utils.now_datetime(), update_modified=False)
        frappe.db.commit()
    
    def _show_success_message(self, estado: str = None, nif: str = None, entorno: str = None):
        """
        Display success message to user with connection details.
        
        Args:
            estado: Service status
            nif: NIF from response
            entorno: Environment (production/test)
        """
        lines = [_("Verifactu health OK against {0}.").format(self.api_base)]
        
        if estado:
            lines.append(_("Estado: {0}").format(estado))
        if nif:
            lines.append(_("NIF: {0}").format(nif))
        if entorno:
            lines.append(_("Entorno: {0}").format(entorno))
        
        frappe.msgprint("<br>".join(lines), title=_("Verifactu"))
