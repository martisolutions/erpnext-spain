import frappe
from frappe.model.document import Document
from erpnext_spain.erpnext_spain.integrations.verifactu.api.health_check import HealthCheckAPI


class VerifactuSettings(Document):
    pass


@frappe.whitelist()
def check_connection(docname: str | None = None):
    """
    Call Verifactu health endpoint per OpenAPI:
    GET https://api.verifacti.com/verifactu/health
    Authorization: Bearer <API_KEY>
    
    Uses HealthCheckAPI class to perform the connection check.
    """
    health_api = HealthCheckAPI()
    return health_api.check_connection(silent=False)


def scheduled_health_check():
    """
    Scheduled hourly health check.
    Updates connection status without showing UI messages.
    Logs errors if the check fails.
    
    Uses HealthCheckAPI class to perform the scheduled check.
    """
    health_api = HealthCheckAPI()
    health_api.scheduled_check()

