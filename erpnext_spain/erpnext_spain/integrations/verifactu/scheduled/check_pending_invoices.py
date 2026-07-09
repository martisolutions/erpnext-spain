"""
Scheduled task to check pending invoice statuses in Verifactu.
"""
from erpnext_spain.erpnext_spain.integrations.verifactu.api.invoice_status import InvoiceStatusAPI


def check_pending_invoices():
    """
    Scheduled task: Check all Sales Invoices and POS Invoices with 
    verifactu_estado = 'Pendiente' and update their status from Verifactu API.
    
    Runs every 5 minutes via scheduler.
    """
    status_api = InvoiceStatusAPI()
    status_api.check_pending_invoices()
