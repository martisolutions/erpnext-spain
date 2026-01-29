import frappe


def create_ai_page():
    """Create the `ai_chat` Page record if it doesn't exist."""
    if frappe.db.exists("Page", "ai_chat"):
        print("Page 'ai_chat' already exists")
        return
    # Temporarily enable developer mode so Page can be created programmatically
    old_dev = getattr(frappe.local, "conf", {}).get("developer_mode") if getattr(frappe, "local", None) else None
    try:
        if getattr(frappe, "local", None):
            frappe.local.conf.developer_mode = 1
        else:
            frappe.conf.developer_mode = 1

        doc = frappe.get_doc({
            "doctype": "Page",
            "name": "ai_chat",
            "module": "Martisolutions",
            "page_name": "ai_chat",
            "title": "AI Chat",
            "roles": [{"role": "All"}],
            "standard": "No",
        })

        doc.insert(ignore_permissions=True)
        frappe.db.commit()
        print("Created Page 'ai_chat'")
    finally:
        # restore previous developer_mode
        try:
            if getattr(frappe, "local", None):
                if old_dev is None:
                    frappe.local.conf.pop("developer_mode", None)
                else:
                    frappe.local.conf.developer_mode = old_dev
            else:
                if old_dev is None:
                    frappe.conf.pop("developer_mode", None)
                else:
                    frappe.conf.developer_mode = old_dev
        except Exception:
            pass
