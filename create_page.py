import frappe

def create_page():
    page_name = "spain-setup"
    if not frappe.db.exists("Page", page_name):
        doc = frappe.get_doc({
            "doctype": "Page",
            "page_name": page_name,
            "title": "Spain Setup",
            "module": "ERPNext Spain",
            "standard": "Yes",
            "roles": [{"role": "System Manager"}]
        })
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
        print(f"Page {page_name} created.")
    else:
        print(f"Page {page_name} already exists.")

create_page()
