app_name = "erpnext_spain"
app_title = "ERPNext Spain"
app_publisher = "ERPNext Spain"
app_description = "Adaptacion de ERPNext al mercado espanol"
app_email = "soporte@martisolutions.tech"
app_license = "mpl-2.0"

fixtures = ["Custom Field"]

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "erpnext_spain",
# 		"logo": "/assets/erpnext_spain/logo.png",
# 		"title": "ERPNext Spain",
# 		"route": "/erpnext_spain",
# 		"has_permission": "erpnext_spain.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/erpnext_spain/css/erpnext_spain.css"
app_include_js = "/assets/erpnext_spain/js/erpnext_spain.js"

setup_wizard_requires = "assets/erpnext_spain/js/setup_wizard.js"
setup_wizard_stages = "erpnext_spain.erpnext_spain.utils.setup.get_setup_stages"

# include js, css files in header of web template
# web_include_css = "/assets/erpnext_spain/css/erpnext_spain.css"
# web_include_js = "/assets/erpnext_spain/js/erpnext_spain.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "erpnext_spain/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

doctype_js = {
	"Sales Invoice": "public/js/sales_invoice_verifactu.js",
	"POS Invoice": "public/js/pos_invoice_verifactu.js"
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "erpnext_spain/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "erpnext_spain.utils.jinja_methods",
# 	"filters": "erpnext_spain.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "erpnext_spain.install.before_install"
after_install = "erpnext_spain.erpnext_spain.utils.after_install"
before_migrate = "erpnext_spain.erpnext_spain.utils.before_migrate"
after_migrate = "erpnext_spain.erpnext_spain.utils.after_migrate"

# Uninstallation
# ------------

# before_uninstall = "erpnext_spain.uninstall.before_uninstall"
# after_uninstall = "erpnext_spain.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "erpnext_spain.utils.before_app_install"
# after_app_install = "erpnext_spain.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "erpnext_spain.utils.before_app_uninstall"
# after_app_uninstall = "erpnext_spain.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "erpnext_spain.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	"Sales Invoice": {
		"on_submit": "erpnext_spain.erpnext_spain.integrations.verifactu.api.invoice_sign.auto_sign_on_submit",
		"before_insert": "erpnext_spain.erpnext_spain.integrations.verifactu.api.invoice_sign.clear_verifactu_fields_on_amend"
	},
	"POS Invoice": {
		"on_submit": "erpnext_spain.erpnext_spain.integrations.verifactu.api.invoice_sign.auto_sign_on_submit",
		"before_insert": "erpnext_spain.erpnext_spain.integrations.verifactu.api.invoice_sign.clear_verifactu_fields_on_amend"
	}
}

# Scheduled Tasks
# ---------------

scheduler_events = {
	"hourly": [
		"erpnext_spain.erpnext_spain.doctype.verifactu_settings.verifactu_settings.scheduled_health_check"
	],
	"cron": {
		"*/5 * * * *": [
			"erpnext_spain.erpnext_spain.integrations.verifactu.scheduled.check_pending_invoices.check_pending_invoices"
		]
	}
}

# Testing
# -------

# before_tests = "erpnext_spain.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "erpnext_spain.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "erpnext_spain.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["erpnext_spain.utils.before_request"]
# after_request = ["erpnext_spain.utils.after_request"]

# Job Events
# ----------
# before_job = ["erpnext_spain.utils.before_job"]
# after_job = ["erpnext_spain.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"erpnext_spain.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

