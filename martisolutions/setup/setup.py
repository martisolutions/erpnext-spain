import frappe
import uuid
import json


def create_martisolutions_settings_doctype():
    """
    Create the Martisolutions Settings DocType if it doesn't exist.
    """
    if not frappe.db.exists("DocType", "Martisolutions Settings"):
        doctype_json_path = frappe.get_app_path(
            "martisolutions",
            "martisolutions",
            "doctype",
            "martisolutions_settings",
            "martisolutions_settings.json",
        )
        
        with open(doctype_json_path, 'r') as f:
            doctype_dict = json.load(f)
        
        # Create the DocType
        doctype = frappe.get_doc(doctype_dict)
        doctype.insert()
        frappe.logger().info("martisolutions: Created Martisolutions Settings DocType")


def ensure_martisolutions_settings():
    """
    Ensure that Martisolutions Settings exists with a unique Instance ID.
    This function is called during install and migrate.
    """
    try:
        # First ensure the DocType exists
        create_martisolutions_settings_doctype()
        
        if frappe.db.exists("Martisolutions Settings"):
            # Settings already exist, just verify instance_id is set
            settings = frappe.get_doc("Martisolutions Settings")
            if not settings.instance_id:
                settings.instance_id = str(uuid.uuid4())
                settings.save()
                frappe.logger().info(f"martisolutions: Generated Instance ID: {settings.instance_id}")
        else:
            # Create new settings document
            settings = frappe.new_doc("Martisolutions Settings")
            settings.instance_id = str(uuid.uuid4())
            settings.save()
            frappe.logger().info(f"martisolutions: Created Martisolutions Settings with Instance ID: {settings.instance_id}")
    except Exception as e:
        frappe.logger().error(f"martisolutions: Error ensuring Martisolutions Settings: {e}")
