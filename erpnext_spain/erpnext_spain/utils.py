import os
import frappe


def after_install():
    from erpnext_spain.erpnext_spain.tax_setup import normalize_spanish_tax_templates_for_all_companies

    compile_app_translations()
    setup_chart_of_accounts()
    normalize_spanish_tax_templates_for_all_companies()
    frappe.clear_cache()


def compile_app_translations():
    try:
        from frappe.gettext.translate import compile_translations
        compile_translations(target_app="erpnext_spain", locale="es", force=True)
        print("erpnext_spain translations compiled successfully.")
    except Exception as e:
        print(f"Could not compile translations: {e}")


def setup_chart_of_accounts():
    import os
    import shutil

    # Define paths
    chart_filename = "es_plan_general_contable.json"
    source_path = frappe.get_app_path("erpnext_spain", "erpnext_spain", "charts", chart_filename)
    
    # Destination in erpnext/accounts/doctype/account/chart_of_accounts/verified/
    try:
        dest_dir = frappe.get_app_path("erpnext", "accounts", "doctype", "account", "chart_of_accounts", "verified")
        if not os.path.exists(dest_dir):
            # Fallback for older versions or different paths if necessary
            return

        dest_path = os.path.join(dest_dir, chart_filename)
        
        if os.path.exists(source_path):
            shutil.copy(source_path, dest_path)
            print(f"Chart of Accounts copied to {dest_path}")
        else:
            print(f"Source Chart of Accounts not found at {source_path}")
            
    except Exception as e:
        print(f"Failed to copy Chart of Accounts: {str(e)}")


def before_migrate():
    compile_app_translations()


def after_migrate():
    from erpnext_spain.erpnext_spain.tax_setup import normalize_spanish_tax_templates_for_all_companies

    normalize_spanish_tax_templates_for_all_companies()
    frappe.clear_cache()
    print("Translation cache cleared.")
