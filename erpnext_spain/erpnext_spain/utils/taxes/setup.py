import frappe
import copy


def sync_taxes_and_accounts():
    """
    Main entrypoint called during after_install and after_migrate.
    Iterates over all companies, ensures required VAT accounts exist,
    creates the Spanish Sales/Purchase Taxes templates, deletes the default
    Spain Tax templates, and normalizes item tax templates.
    """
    companies = frappe.get_all("Company", fields=["name", "abbr", "cost_center"])

    for company in companies:
        company_name = company.name
        abbr = company.abbr

        # 1. Ensure/create accounts 472 and 477 if missing
        iva_purchase_account = ensure_tax_account(
            company_name, 
            "472", 
            "Hacienda Pública, IVA soportado", 
            "Asset"
        )
        iva_sales_account = ensure_tax_account(
            company_name, 
            "477", 
            "Hacienda Pública, IVA repercutido", 
            "Liability"
        )

        # 2. Get cost center
        cost_center = company.cost_center
        if not cost_center:
            cost_center = frappe.db.get_value(
                "Cost Center", 
                {"company": company_name, "is_group": 0}, 
                "name"
            )

        # 3. Delete old/default "Spain Tax" templates
        delete_spain_tax_templates(company_name, abbr)

        # 4. Create the new dynamic Spanish tax templates
        if iva_sales_account and iva_purchase_account:
            create_spanish_tax_templates(
                company_name, 
                iva_sales_account, 
                iva_purchase_account, 
                cost_center
            )
            # 5. Normalize any item tax templates
            normalize_item_tax_templates(company_name, iva_sales_account)

    frappe.db.commit()


def _get_tax_account(company, account_number, default_name):
    account = frappe.db.get_value(
        "Account",
        {"company": company, "account_number": account_number, "is_group": 0},
        "name"
    )
    if account:
        return account
    # Fallback search by name
    account = frappe.db.get_value(
        "Account",
        {"company": company, "account_name": default_name, "is_group": 0},
        "name"
    )
    return account


def ensure_tax_account(company_name, account_number, account_name, root_type):
    """
    Checks if a tax account exists by number or name.
    If not, creates it under the company's 'Duties and Taxes' or standard group.
    """
    existing = _get_tax_account(company_name, account_number, account_name)
    if existing:
        return existing

    # Find a suitable group parent account
    parent_account = frappe.db.get_value(
        "Account",
        {"is_group": 1, "root_type": root_type, "account_type": "Tax", "company": company_name}
    )
    if not parent_account:
        parent_account = frappe.db.get_value(
            "Account",
            {"is_group": 1, "root_type": root_type, "account_name": "Duties and Taxes", "company": company_name}
        )
    if not parent_account:
        # Fallback to any group under Asset or Liability
        parent_account = frappe.db.get_value(
            "Account",
            {"is_group": 1, "root_type": root_type, "company": company_name}
        )

    if not parent_account:
        print(f"Skipped account creation for {account_name} ({account_number}) - No parent group found.")
        return None

    doc = frappe.get_doc({
        "doctype": "Account",
        "company": company_name,
        "account_name": account_name,
        "account_number": account_number,
        "parent_account": parent_account,
        "report_type": "Balance Sheet",
        "account_type": "Tax",
        "root_type": root_type,
        "is_group": 0
    })
    doc.insert(ignore_permissions=True, ignore_if_duplicate=True)
    return doc.name


def delete_spain_tax_templates(company_name, abbr):
    """
    Finds and deletes default "Spain Tax" templates created by core ERPNext.
    """
    names_to_delete = [f"Spain Tax - {abbr}", "Spain Tax"]
    for doctype in ["Sales Taxes and Charges Template", "Purchase Taxes and Charges Template", "Item Tax Template"]:
        for name in names_to_delete:
            if frappe.db.exists(doctype, name):
                try:
                    frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)
                    print(f"Deleted core default template: {doctype} '{name}'")
                except Exception as e:
                    print(f"Could not delete default template '{name}': {e}")


def create_spanish_tax_templates(company_name, iva_sales_account, iva_purchase_account, cost_center):
    """
    Creates Spanish tax templates (IVA 21%, 10%, 4%, 0% and their inclusive variants)
    for both sales and purchases, and dynamic Item Tax Templates.
    """
    rates = [21.0, 10.0, 4.0, 0.0]

    for rate in rates:
        rate_int = int(rate)
        # Create standard and inclusive variant templates
        for inclusive in [False, True]:
            suffix = " Imp. Incl." if inclusive else ""
            title = f"IVA {rate_int}%{suffix}"

            # Sales Tax Template
            _upsert_template(
                doctype="Sales Taxes and Charges Template",
                title=title,
                company_name=company_name,
                target_account=iva_sales_account,
                rate=rate,
                inclusive=inclusive,
                cost_center=cost_center
            )

            # Purchase Tax Template
            _upsert_template(
                doctype="Purchase Taxes and Charges Template",
                title=title,
                company_name=company_name,
                target_account=iva_purchase_account,
                rate=rate,
                inclusive=inclusive,
                cost_center=cost_center
            )

        # Create Item Tax Template (one per rate)
        _upsert_item_tax_template(
            company_name=company_name,
            title=f"IVA {rate_int}%",
            tax_type=iva_sales_account,
            rate=rate
        )


def _upsert_template(doctype, title, company_name, target_account, rate, inclusive, cost_center):
    tax_row = {
        "charge_type": "On Net Total",
        "account_head": target_account,
        "description": f"IVA @ {rate}",
        "rate": rate,
        "included_in_print_rate": 1 if inclusive else 0,
        "cost_center": cost_center
    }

    if doctype == "Purchase Taxes and Charges Template":
        tax_row["category"] = "Total"
        tax_row["add_deduct_tax"] = "Add"

    doc_data = {
        "doctype": doctype,
        "title": title,
        "company": company_name,
        "is_default": 0,
        "disabled": 0,
        "taxes": [tax_row]
    }

    existing = frappe.db.get_value(doctype, {"title": title, "company": company_name}, "name")
    if existing:
        doc = frappe.get_doc(doctype, existing)
        doc.set("taxes", [])  # Clear to avoid duplicating rows
        doc.update(doc_data)
        doc.name = existing
        doc.save(ignore_permissions=True)
    else:
        doc = frappe.get_doc(doc_data)
        doc.insert(ignore_permissions=True)


def _upsert_item_tax_template(company_name, title, tax_type, rate):
    doc_data = {
        "doctype": "Item Tax Template",
        "title": title,
        "company": company_name,
        "disabled": 0,
        "taxes": [
            {
                "tax_type": tax_type,
                "tax_rate": rate
            }
        ]
    }

    existing = frappe.db.get_value("Item Tax Template", {"title": title, "company": company_name}, "name")
    if existing:
        doc = frappe.get_doc("Item Tax Template", existing)
        doc.set("taxes", [])  # Clear to avoid duplicating rows
        doc.update(doc_data)
        doc.name = existing
        doc.save(ignore_permissions=True)
    else:
        doc = frappe.get_doc(doc_data)
        doc.insert(ignore_permissions=True)


def normalize_item_tax_templates(company_name, target_account):
    """
    Normalizes any Item Tax Templates that reference temporary/old VAT accounts.
    """
    templates = frappe.get_all(
        "Item Tax Template",
        filters={"company": company_name},
        pluck="name",
    )
    for template_name in templates:
        details = frappe.get_all(
            "Item Tax Template Detail",
            filters={"parent": template_name, "tax_type": ["in", ["VAT - PA", "VAT"]]},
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
