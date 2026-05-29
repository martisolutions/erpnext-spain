import json

import frappe


TEMPLATE_PATH = "fixtures/tax_templates_es.example.json"
IVA_TEMPLATE_TITLES = [
    "IVA 21%",
    "IVA 21% Imp. Incl.",
    "IVA 10%",
    "IVA 10% Imp. Incl.",
    "IVA 4%",
    "IVA 4% Imp. Incl.",
    "IVA 0%",
    "IVA 0% Imp. Incl.",
    "Spain Tax",
]


def _get_tax_account_name(company, account_number, fallback_account_name):
    account = frappe.db.get_value(
        "Account",
        {"company": company, "account_number": account_number, "is_group": 0},
        "name",
    )
    if account:
        return account

    return frappe.db.get_value(
        "Account",
        {"company": company, "account_name": fallback_account_name, "is_group": 0},
        "name",
    )


def _normalize_template_rows(doctype, company, titles, target_account):
    if not target_account:
        return 0

    names = frappe.get_all(
        doctype,
        filters={"company": company, "title": ["in", titles]},
        pluck="name",
    )

    updated = 0
    for name in names:
        doc = frappe.get_doc(doctype, name)
        changed = False
        for row in doc.taxes:
            if row.account_head != target_account:
                row.account_head = target_account
                changed = True

        if changed:
            doc.save(ignore_permissions=True)
            updated += 1

    return updated


def _normalize_item_tax_template_rows(company, target_account):
    if not target_account:
        return 0

    templates = frappe.get_all(
        "Item Tax Template",
        filters={"company": company},
        pluck="name",
    )

    updated = 0
    for template_name in templates:
        details = frappe.get_all(
            "Item Tax Template Detail",
            filters={"parent": template_name, "tax_type": "VAT - PA"},
            fields=["name", "tax_type"],
        )
        for detail in details:
            if detail.tax_type != target_account:
                frappe.db.set_value(
                    "Item Tax Template Detail",
                    detail.name,
                    "tax_type",
                    target_account,
                    update_modified=False,
                )
                updated += 1

    return updated


def normalize_spanish_tax_templates_for_company(company):
    iva_sales_account = _get_tax_account_name(company, "477", "Hacienda Pública, IVA repercutido")
    iva_purchase_account = _get_tax_account_name(company, "472", "Hacienda Pública, IVA soportado")

    results = {
        "company": company,
        "sales_templates_updated": _normalize_template_rows(
            "Sales Taxes and Charges Template",
            company,
            IVA_TEMPLATE_TITLES,
            iva_sales_account,
        ),
        "purchase_templates_updated": _normalize_template_rows(
            "Purchase Taxes and Charges Template",
            company,
            IVA_TEMPLATE_TITLES,
            iva_purchase_account,
        ),
        "item_tax_rows_updated": _normalize_item_tax_template_rows(company, iva_sales_account),
        "sales_account": iva_sales_account,
        "purchase_account": iva_purchase_account,
    }

    return results


@frappe.whitelist()
def normalize_spanish_tax_templates_for_all_companies():
    companies = frappe.get_all("Company", pluck="name")
    results = [normalize_spanish_tax_templates_for_company(company) for company in companies]
    frappe.db.commit()
    return {"status": "ok", "results": results}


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

    Includes sales and purchase templates for IVA 21/10/4/0 and IGIC 8,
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
