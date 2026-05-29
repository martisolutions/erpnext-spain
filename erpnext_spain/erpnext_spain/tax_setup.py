import json

import frappe


TEMPLATE_PATH = "fixtures/tax_templates_es.example.json"


def _upsert_tax_template(doc):
    existing = frappe.db.get_value(
        doc["doctype"],
        {"title": doc["title"], "company": doc["company"]},
        "name",
    )

    if existing:
        current = frappe.get_doc(doc["doctype"], existing)
        current.update(doc)
        current.name = existing
        current.save(ignore_permissions=True)
        return existing, "updated"

    created = frappe.get_doc(doc)
    created.insert(ignore_permissions=True)
    return created.name, "created"


@frappe.whitelist()
def install_spanish_tax_templates(
    company,
    iva_sales_account,
    iva_purchase_account,
    igic_sales_account,
    igic_purchase_account,
):
    """Create or update Spanish VAT/IGIC tax templates for one company.

    Includes sales and purchase templates for IVA 21/10/4 and IGIC 8,
    each with tax-inclusive and tax-exclusive variants.
    """
    template_file = frappe.get_app_path("erpnext_spain", TEMPLATE_PATH)

    with open(template_file) as f:
        payload = f.read()

    replacements = {
        "REEMPLAZAR_EMPRESA": company,
        "REEMPLAZAR_CUENTA_IVA_VENTAS": iva_sales_account,
        "REEMPLAZAR_CUENTA_IVA_COMPRAS": iva_purchase_account,
        "REEMPLAZAR_CUENTA_IGIC_VENTAS": igic_sales_account,
        "REEMPLAZAR_CUENTA_IGIC_COMPRAS": igic_purchase_account,
    }

    for marker, value in replacements.items():
        payload = payload.replace(marker, value)

    docs = json.loads(payload)

    results = []
    for doc in docs:
        name, action = _upsert_tax_template(doc)
        results.append({"name": name, "action": action, "doctype": doc["doctype"]})

    frappe.db.commit()
    return {"status": "ok", "count": len(results), "results": results}
