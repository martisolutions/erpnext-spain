import unittest
import frappe
from frappe.tests.utils import FrappeTestCase

class TestVerifactuIntegration(FrappeTestCase):

    def test_verifactu_settings_doctype_exists(self):
        """Test if the Verifactu Settings doctype migrated successfully"""
        doc = frappe.get_doc("DocType", "Verifactu Settings")
        self.assertEqual(doc.module, "ERPNext Spain")

    def test_sales_invoice_hooks(self):
        """Test if the hooks for Sales Invoice are correctly registered"""
        doc_events = frappe.get_hooks("doc_events")
        
        self.assertIn("Sales Invoice", doc_events)
        
        on_submit_hooks = doc_events.get("Sales Invoice").get("on_submit", [])
        self.assertIn(
            "erpnext_spain.erpnext_spain.integrations.verifactu.api.invoice_sign.auto_sign_on_submit", 
            on_submit_hooks
        )
        
        before_insert_hooks = doc_events.get("Sales Invoice").get("before_insert", [])
        self.assertIn(
            "erpnext_spain.erpnext_spain.integrations.verifactu.api.invoice_sign.clear_verifactu_fields_on_amend", 
            before_insert_hooks
        )

    def test_pos_invoice_hooks(self):
        """Test if the hooks for POS Invoice are correctly registered"""
        doc_events = frappe.get_hooks("doc_events")
        
        self.assertIn("POS Invoice", doc_events)
        
        on_submit_hooks = doc_events.get("POS Invoice").get("on_submit", [])
        self.assertIn(
            "erpnext_spain.erpnext_spain.integrations.verifactu.api.invoice_sign.auto_sign_on_submit", 
            on_submit_hooks
        )

    def test_scheduler_events(self):
        """Test if scheduler events are registered"""
        scheduler_events = frappe.get_hooks("scheduler_events")
        
        hourly = scheduler_events.get("hourly", [])
        self.assertIn(
            "erpnext_spain.erpnext_spain.doctype.verifactu_settings.verifactu_settings.scheduled_health_check", 
            hourly
        )
        
        cron = scheduler_events.get("cron", {}).get("*/5 * * * *", [])
        self.assertIn(
            "erpnext_spain.erpnext_spain.integrations.verifactu.scheduled.check_pending_invoices.check_pending_invoices", 
            cron
        )

    def test_custom_fields_exist(self):
        """Test if verifactu custom fields were installed"""
        exists = frappe.db.exists("Custom Field", "Sales Invoice-verifactu_estado")
        self.assertTrue(exists, "Verifactu custom fields were not found on Sales Invoice")

    def test_auto_sign_on_submit_validation_blocks(self):
        """Test that validation errors (like AEAT 400) block document submission"""
        from unittest.mock import patch
        from erpnext_spain.erpnext_spain.integrations.verifactu.api.invoice_sign import InvoiceSignAPI
        
        sign_api = InvoiceSignAPI()
        
        # Create a mock invoice doc
        invoice = frappe.get_doc({
            "doctype": "Sales Invoice",
            "customer": "Test Customer",
            "verifactu_tipo_factura": "F1 Factura con Identificación"
        })
        
        # Mock sign_invoice to throw ValidationError (as when AEAT responds 400)
        with patch.object(sign_api, "sign_invoice", side_effect=frappe.ValidationError("Verifactu 400 error")):
            with self.assertRaises(frappe.ValidationError):
                sign_api.auto_sign_on_submit(invoice)

    def test_auto_sign_on_submit_connection_does_not_block(self):
        """Test that connection/server errors do NOT block document submission (logged as warnings)"""
        from unittest.mock import patch
        from erpnext_spain.erpnext_spain.integrations.verifactu.api.invoice_sign import InvoiceSignAPI
        from erpnext_spain.erpnext_spain.integrations.verifactu.api.base import VerifactuConnectionError
        
        sign_api = InvoiceSignAPI()
        
        # Create mock invoice doc
        invoice = frappe.get_doc({
            "doctype": "Sales Invoice",
            "customer": "Test Customer",
            "verifactu_tipo_factura": "F1 Factura con Identificación"
        })
        
        # Mock sign_invoice to throw VerifactuConnectionError
        with patch.object(sign_api, "sign_invoice", side_effect=VerifactuConnectionError("Connection timeout")):
            with patch.object(sign_api, "_sync_customer_tax_id"):
                with patch("frappe.log_error") as mock_log:
                    # Should run without raising an exception (does not block submission)
                    sign_api.auto_sign_on_submit(invoice)
                    mock_log.assert_called_once()


