import os
import frappe


def after_install():
    compile_app_translations()
    setup_chart_of_accounts()
    ensure_martisolutions_settings()
    frappe.clear_cache()


def compile_app_translations():
    try:
        from frappe.gettext.translate import compile_translations
        compile_translations(target_app="martisolutions", locale="es", force=True)
        print("martisolutions translations compiled successfully.")
    except Exception as e:
        print(f"Could not compile translations: {e}")


def setup_chart_of_accounts():
    import os
    import shutil

    # Define paths
    chart_filename = "es_plan_general_contable.json"
    source_path = frappe.get_app_path("martisolutions", "martisolutions", "charts", chart_filename)
    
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
    ensure_martisolutions_settings()
    frappe.clear_cache()
    print("Translation cache cleared.")


def ensure_martisolutions_settings():
    """
    Ensure that Martisolutions Settings exists with a unique Instance ID.
    This function is called during install and migrate.
    """
    from martisolutions.setup.setup import ensure_martisolutions_settings as setup_ensure
    setup_ensure()
