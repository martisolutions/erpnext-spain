import os
import frappe


def after_install():
    merge_translations()
    setup_chart_of_accounts()
    frappe.clear_cache()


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
    merge_translations()


def after_migrate():
    frappe.clear_cache()
    print("Translation cache cleared.")

def merge_translations():
    import re
    # Path to the translations file in martisolutions
    marti_translations_path = frappe.get_app_path("martisolutions", "translations", "missing_translations.txt")

    # Path to the es.po file in erpnext
    erpnext_po_path = frappe.get_app_path("erpnext", "locale", "es.po")

    if not os.path.exists(marti_translations_path) or not os.path.exists(erpnext_po_path):
        return

    # 1. Parse missing_translations into a dictionary
    translations_to_apply = {}
    # Regex to capture msgid "..." and msgstr "..." pairs
    # Supports multiline and escapes inside quotes
    block_pattern = re.compile(r'msgid\s+"(.*?)"\nmsgstr\s+"(.*?)"', re.DOTALL)
    
    with open(marti_translations_path, "r", encoding="utf-8") as f:
        missing_content = f.read()

    for match in block_pattern.finditer(missing_content):
        msgid = match.group(1)
        msgstr = match.group(2)
        translations_to_apply[msgid] = msgstr

    if not translations_to_apply:
        return

    # 2. Read es.po and perform replacements
    with open(erpnext_po_path, "r", encoding="utf-8") as f:
        po_content = f.read()

    new_po_content = po_content
    count = 0

    for msgid, msgstr in translations_to_apply.items():
        # Escape msgid for regex, but keep literal quotes of msgid "..."
        # We look for the exact literal pattern in PO: msgid "EXACT_ID" followed by msgstr "..."
        # The msgstr in es.po might be empty "" or have a different value
        # We use a non-greedy .*? for msgstr content
        
        # Regex explanation:
        # Group 1: msgid "{msgid}"\n
        # Followed by msgstr "..." (where "..." is replaced by Group 2)
        pattern = re.compile(r'(msgid\s+"' + re.escape(msgid) + r'"\s*\n\s*)msgstr\s+".*?"', re.MULTILINE)
        
        replacement = r'\1msgstr "' + msgstr.replace('\\', '\\\\').replace('"', '\\"') + r'"'
        # Adjust replacement for raw strings/escapes if needed. 
        # Actually, since we read from file, msgstr already has its escapes. 
        # We just need to make sure re.sub doesn't misinterpret them.
        
        # Simpler approach: if pattern exists, update content
        if pattern.search(new_po_content):
            # We use a lambda or string replacement to avoid re.sub injection issues with backslashes
            def repl_func(m, translation=msgstr):
                return f'{m.group(1)}msgstr "{translation}"'
            
            new_po_content = pattern.sub(repl_func, new_po_content)
            count += 1

    # 3. Save es.po if changes were made
    if count > 0:
        with open(erpnext_po_path, "w", encoding="utf-8") as f:
            f.write(new_po_content)
        print(f"Updated {count} translations in {erpnext_po_path}")
        
        # Automate compile-po-to-mo
        try:
            from frappe.gettext.translate import compile_translations
            print("Compiling translations to .mo...")
            compile_translations(locale="es", force=True)
            print("Translations compiled successfully.")
        except Exception as e:
            print(f"Could not compile translations: {e}")
    else:
        print("No matches found to update in es.po")
