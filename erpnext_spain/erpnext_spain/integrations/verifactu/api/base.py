"""
Base class for Verifactu API calls
"""
import frappe
import requests
from frappe import _
from frappe.utils.password import get_decrypted_password

DEFAULT_API_BASE = "https://api.verifacti.com"


class VerifactuConnectionError(Exception):
    """Raised when there is a connection or network error with the Verifactu API"""
    pass


class VerifactuServerError(Exception):
    """Raised when the Verifactu API returns a server error (500+)"""
    pass


class BaseVerifactuAPI:
    """Base class for all Verifactu API interactions"""
    
    def __init__(self):
        self.api_base = DEFAULT_API_BASE
        self.timeout = 20
        
    def get_api_key(self) -> str:
        """
        Retrieve and decrypt the API key from Verifactu Settings.
        
        Returns:
            str: Decrypted API key
            
        Raises:
            frappe.ValidationError: If API key is not configured
        """
        api_key = get_decrypted_password(
            "Verifactu Settings", 
            "Verifactu Settings", 
            "api_key", 
            raise_exception=False
        )
        
        if not api_key or not api_key.strip():
            frappe.throw(_("Please configure API Key in Verifactu Settings."))
        
        return api_key.strip()
    
    def get_headers(self) -> dict:
        """
        Build request headers with authorization.
        
        Returns:
            dict: Headers dictionary with Authorization bearer token
        """
        api_key = self.get_api_key()
        return {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
    
    def make_request(self, method: str, endpoint: str, **kwargs) -> requests.Response:
        """
        Make an HTTP request to Verifactu API.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            **kwargs: Additional arguments for requests
            
        Returns:
            requests.Response: Response object
            
        Raises:
            VerifactuConnectionError: If connection fails
        """
        url = f"{self.api_base}{endpoint}"
        headers = kwargs.pop("headers", self.get_headers())
        timeout = kwargs.pop("timeout", self.timeout)
        
        try:
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                timeout=timeout,
                **kwargs
            )
            return response
        except requests.exceptions.RequestException as e:
            raise VerifactuConnectionError(_("Error de conexión con Verifactu: {0}").format(str(e)))
    
    def get_settings(self):
        """
        Get Verifactu Settings singleton document.
        
        Returns:
            Document: Verifactu Settings document
        """
        return frappe.get_single("Verifactu Settings")
