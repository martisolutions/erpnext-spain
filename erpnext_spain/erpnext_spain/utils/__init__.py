import os
import frappe


def after_install():
    compile_app_translations()
    setup_chart_of_accounts()
    set_system_settings_defaults()
    frappe.clear_cache()

def set_system_settings_defaults():
    try:
        system_settings = frappe.get_single("System Settings")
        system_settings.country = "Spain"
        system_settings.time_zone = "Europe/Madrid"
        system_settings.currency = "EUR"
        system_settings.language = ""
        system_settings.save(ignore_permissions=True)
        frappe.db.commit()
        print("System Settings initialized for Spain.")
    except Exception as e:
        print(f"Could not set System Settings defaults: {e}")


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
    frappe.clear_cache()
    print("Translation cache cleared.")
