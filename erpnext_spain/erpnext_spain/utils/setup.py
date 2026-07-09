import frappe
from erpnext_spain.erpnext_spain.utils.taxes.setup import sync_taxes_and_accounts


import json

@frappe.whitelist()
def is_spain_setup_completed():
    """
    Checks if the custom Spain setup wizard has already completed.
    Returns:
        bool: True if completed, False otherwise.
    """
    return frappe.db.get_global("spain_setup_completed") == "1"


def get_setup_stages(args):
    return [
        {
            "status": "Configurando Localización España...",
            "fail_msg": "Fallo al configurar la localización de España",
            "tasks": [
                {
                    "fn": execute_spain_setup,
                    "args": args,
                    "fail_msg": "Fallo al crear cuentas bancarias e impuestos",
                }
            ]
        }
    ]

def execute_spain_setup(args):
    """
    Executes the native Spain setup wizard tasks.
    """
    banks = args.get("spain_banks")
    if banks:
        if isinstance(banks, str):
            try:
                banks = json.loads(banks)
            except Exception:
                banks = []
            
        if banks:
            companies = frappe.get_all("Company", filters={"country": "Spain"})
            for c in companies:
                company = frappe.get_doc("Company", c.name)
                parent_account = frappe.db.get_value(
                    "Account", 
                    {"company": company.name, "account_number": "572"}
                )
                
                if parent_account:
                    pa = frappe.get_doc("Account", parent_account)
                    if not pa.is_group:
                        pa.is_group = 1
                        pa.account_type = ""
                        pa.save(ignore_permissions=True)
                        
                    for bank in banks:
                        bank = bank.strip()
                        if not bank:
                            continue
                        
                        account_name = f"{bank} - {company.abbr}"
                        if not frappe.db.exists("Account", account_name):
                            doc = frappe.get_doc({
                                "doctype": "Account",
                                "account_name": bank,
                                "parent_account": parent_account,
                                "company": company.name,
                                "account_type": "Bank",
                                "is_group": 0
                            })
                            doc.insert(ignore_permissions=True)

    sync_taxes_and_accounts()
    setup_spain_accounting_defaults()
    set_default_company_accounts()
    
    # Set default Stock UOM to Unit/Unidades
    stock_settings = frappe.get_single("Stock Settings")
    stock_settings.stock_uom = "Unit" if frappe.db.exists("UOM", "Unit") else "Nos"
    stock_settings.save(ignore_permissions=True)
        
    frappe.db.set_global("spain_setup_completed", "1")



def create_or_update_property_setter(doctype, fieldname, property, value, property_type):
    filters = {
        "doc_type": doctype,
        "field_name": fieldname,
        "property": property
    }
    existing = frappe.db.get_value("Property Setter", filters, "name")
    if existing:
        doc = frappe.get_doc("Property Setter", existing)
        if doc.value != value:
            doc.value = value
            doc.save(ignore_permissions=True)
    else:
        from frappe.custom.doctype.property_setter.property_setter import make_property_setter
        make_property_setter(
            doctype=doctype,
            fieldname=fieldname,
            property=property,
            value=value,
            property_type=property_type
        )


def set_default_company_accounts():
    """
    Sets the default accounts for Spanish companies using the PGC chart of accounts.
    """
    companies = frappe.get_all("Company", filters={"country": "Spain"})
    
    defaults_map = {
        "default_bank_account": "572",
        "default_cash_account": "570",
        "default_receivable_account": "430",
        "default_payable_account": "400",
        "default_expense_account": "600",
        "default_income_account": "700",
        "write_off_account": "650",
        "round_off_account": "659",
        "round_off_for_opening": "113",
        "default_deferred_revenue_account": "485",
        "default_deferred_expense_account": "480",
        "accumulated_depreciation_account": "281",
        "depreciation_expense_account": "681",
        "disposal_account": "771",
        "capital_work_in_progress_account": "239",
        "asset_received_but_not_billed": "4009"
    }
    
    for c in companies:
        company = frappe.get_doc("Company", c.name)
        modified = False
        
        # Helper to find exact ledger account name
        def get_account(prefix):
            acc = frappe.db.sql(f"""
                SELECT name FROM `tabAccount`
                WHERE company=%s AND account_number LIKE %s AND is_group=0
                LIMIT 1
            """, (company.name, prefix + '%'), as_dict=True)
            return acc[0].name if acc else None

        for fieldname, prefix in defaults_map.items():
            account_name = get_account(prefix)
            if account_name:
                company.set(fieldname, account_name)
                modified = True
                
        if not company.series_for_depreciation_entry:
            company.series_for_depreciation_entry = "JV-"
            modified = True
            
        if not company.depreciation_cost_center:
            # Create or get "Main - {abbr}"
            cost_center_name = f"Main - {company.abbr}"
            if not frappe.db.exists("Cost Center", cost_center_name):
                # We won't create it here to be safe, just try to get it
                pass
            if frappe.db.exists("Cost Center", cost_center_name):
                company.depreciation_cost_center = cost_center_name
                modified = True

        if modified:
            company.flags.ignore_mandatory = True
            company.save(ignore_permissions=True)


def setup_spain_accounting_defaults():
    """
    Checks and applies mandatory defaults in Accounts Settings, Global Defaults, and System Settings,
    and updates field descriptions via Property Setters for Spain tax compliance.
    """
    # 1. Accounts Settings
    accounts_settings = frappe.get_doc("Accounts Settings")
    accounts_settings.update({
        "enable_immutable_ledger": 1,
        "check_supplier_invoice_uniqueness": 1,
        "automatically_fetch_payment_terms": 1,
        "enable_common_party_accounting": 1,
        "enable_accounting_dimensions": 1,
        "enable_discounts_and_margin": 1,
        "book_deferred_entries_via_journal_entry": 1,
        "show_taxes_as_table_in_print": 1,
        "show_payment_schedule_in_print": 1,
        "maintain_same_internal_transaction_rate": 1,
        "maintain_same_rate_action": "Stop",
        "fetch_valuation_rate_for_internal_transaction": 1,
        "allow_pegged_currencies_exchange_rates": 1,
        "allow_stale": 0,
        "exchange_gain_loss_posting_date": "Reconciliation Date",
        "auto_reconcile_payments": 0,
        "enable_loyalty_point_program": 0,
        "fetch_payment_schedule_in_payment_request": 1,
        "calculate_depr_using_total_days": 1,
        "book_asset_depreciation_entry_automatically": 1,
        "role_to_notify_on_depreciation_failure": None,
        "ignore_account_closing_balance": 0,
        "use_legacy_controller_for_pcv": 0,
        "general_ledger_remarks_length": 0,
        "receivable_payable_remarks_length": 0,
        "receivable_payable_fetch_method": "Buffered Cursor",
        "default_ageing_range": "30, 60, 90",
        "ignore_is_opening_check_for_reporting": 0,
        "show_balance_in_coa": 1,
        "enable_party_matching": 0,
        "create_pr_in_draft_status": 1,
        "use_legacy_budget_controller": 0,
    })
    accounts_settings.save(ignore_permissions=True)

    # 2. Global Defaults
    global_defaults = frappe.get_doc("Global Defaults")
    global_defaults.update({
        "default_distance_unit": "Meter",
        "disable_rounded_total": 1,
        "disable_in_words": 1,
    })
    global_defaults.save(ignore_permissions=True)

    # 3. System Settings
    system_settings = frappe.get_doc("System Settings")
    system_settings.update({
        "enable_onboarding": 0,
        "number_format": "#.###,##",
        "first_day_of_the_week": "Monday",
    })
    system_settings.save(ignore_permissions=True)

    # 3.5. POS Settings
    pos_settings = frappe.get_doc("POS Settings")
    pos_settings.update({
        "invoice_type": "Sales Invoice",
        "post_change_gl_entries": 1,
    })
    pos_settings.save(ignore_permissions=True)

    # 3.6. Selling Settings
    selling_settings = frappe.get_doc("Selling Settings")
    selling_settings.update({
        "fallback_to_default_price_list": 1,
        "editable_price_list_rate": 0,
        "maintain_same_sales_rate": 1,
        "validate_selling_price": 1,
        "editable_bundle_item_rates": 1,
        "allow_negative_rates_for_items": 0,
        "so_required": "No",
        "dn_required": "No",
        "sales_update_frequency": "Each Transaction",
        "allow_multiple_items": 0,
        "allow_against_multiple_purchase_orders": 0,
        "hide_tax_id": 0,
        "allow_sales_order_creation_for_expired_quotation": 0,
        "dont_reserve_sales_order_qty_on_sales_return": 1,
        "enable_cutoff_date_on_bulk_delivery_note_creation": 1,
        "set_zero_rate_for_expired_batch": 0,
        "allow_zero_qty_in_quotation": 0,
        "allow_zero_qty_in_sales_order": 0,
        "blanket_order_allowance": 0,
        "enable_tracking_sales_commissions": 1,
        "enable_discount_accounting": 1,
        "enable_utm": 0,
        "allow_delivery_of_overproduced_qty": 0,
        "deliver_secondary_items": 1,
    })
    selling_settings.save(ignore_permissions=True)

    # 3.7. Buying Settings
    buying_settings = frappe.get_doc("Buying Settings")
    buying_settings.update({
        "po_required": "No",
        "pr_required": "No",
        "project_update_frequency": "Each Transaction",
        "allow_multiple_items": 0,
        "allow_negative_rates_for_items": 0,
        "set_valuation_rate_for_rejected_materials": 1,
        "disable_last_purchase_rate": 1,
        "bill_for_rejected_quantity_in_purchase_invoice": 0,
        "use_transaction_date_exchange_rate": 1,
        "allow_zero_qty_in_supplier_quotation": 0,
        "allow_zero_qty_in_request_for_quotation": 0,
        "allow_zero_qty_in_purchase_order": 0,
        "blanket_order_allowance": 0,
    })
    buying_settings.save(ignore_permissions=True)

    # 3.8. Stock Settings
    stock_settings = frappe.get_doc("Stock Settings")
    stock_settings.update({
        "item_naming_by": "Item Code",
        "valuation_method": "FIFO",
        "auto_insert_price_list_rate_if_missing": 0,
        "update_existing_price_list_rate": 0,
        "allow_to_edit_stock_uom_qty_for_sales": 0,
        "allow_to_edit_stock_uom_qty_for_purchase": 0,
        "allow_uom_with_conversion_rate_defined_in_item": 1,
        "default_warehouse": "",
        "sample_retention_warehouse": "",
        "item_group": "",
        "over_delivery_receipt_allowance": 0,
        "mr_qty_allowance": 0,
        "over_picking_allowance": 0,
        "role_allowed_to_over_deliver_receive": "",
        "allow_negative_stock": 0,
        "show_barcode_field": 1,
        "clean_description_html": 1,
        "allow_internal_transfer_at_arms_length_price": 0,
        "validate_material_transfer_warehouses": 1,
        "enable_serial_and_batch_no_for_item": 1,
        "allow_existing_serial_no": 0,
        "do_not_use_batchwise_valuation": 0,
        "auto_create_serial_and_batch_bundle_for_outward": 1,
        "pick_serial_and_batch_based_on": "FIFO",
        "disable_serial_no_and_batch_selector": 0,
        "use_serial_batch_fields": 1,
        "do_not_update_serial_batch_on_creation_of_auto_bundle": 0,
        "allow_negative_stock_for_batch": 0,
    })
    stock_settings.save(ignore_permissions=True)

    # 4. Property Setters (Field Descriptions)
    create_or_update_property_setter(
        "Accounts Settings",
        "enable_immutable_ledger",
        "description",
        "Al activar esta opción, el Libro Mayor pasa a ser inmutable (obligatorio para VeriFactu / TicketBAI), prohibiendo la eliminación de asientos y forzando la creación de reversiones para mantener el rastro de auditoría exigido por la AEAT.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "confirm_before_resetting_posting_date",
        "description",
        "Al activar esta opción, el sistema requiere confirmación antes de restablecer la fecha de contabilización, evitando cambios accidentales de fecha y protegiendo de registrar ingresos/gastos en el trimestre fiscal equivocado (Modelos 303 y 130).\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "enable_common_party_accounting",
        "description",
        "Al activar esta opción, se habilita la contabilidad de terceros comunes que permite compensar saldos operativamente cuando una empresa es cliente y proveedor a la vez, respetando la separación de las cuentas 430 y 400 del PGC.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "enable_accounting_dimensions",
        "description",
        "Al activar esta opción, se habilitan las dimensiones contables para llevar el control de rentabilidad por proyectos/centros de coste (Analítica) sin ensuciar ni alterar las cuentas de los grupos 6 y 7 del Plan General Contable (PGC).\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "check_supplier_invoice_uniqueness",
        "description",
        "Al activar esta opción, el sistema comprueba la unicidad del número de factura del proveedor, bloqueando la duplicidad accidental de facturas de compra para evitar deducir el IVA dos veces y prevenir descuadres graves en el Modelo 347.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "automatically_fetch_payment_terms",
        "description",
        "Al activar esta opción, los términos de pago se obtienen automáticamente desde el Pedido/Presupuesto (exigencia de la Ley Crea y Crece), garantizando que las fechas de vencimiento viajen correctamente al archivo XML de Facturae para evitar la morosidad.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "unlink_payment_on_cancellation_of_invoice",
        "description",
        "Al activar esta opción, los cobros/pagos se desvinculan automáticamente al cancelar una factura, manteniendo la coherencia con los extractos bancarios (Norma 43) para que el dinero cobrado quede registrado como saldo a favor del cliente en lugar de borrarse.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "unlink_advance_payment_on_cancelation_of_order",
        "description",
        "Al activar esta opción, los anticipos se desvinculan automáticamente al cancelar un pedido, manteniendo la coherencia con los extractos bancarios (Norma 43) para que el dinero cobrado quede registrado como saldo a favor del cliente en lugar de borrarse.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "enable_subscription",
        "description",
        "Al activar esta opción, se habilita el seguimiento de suscripciones, motor esencial para automatizar la facturación de cuotas recurrentes, igualas de servicios o mantenimientos sin intervención manual.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "enable_discounts_and_margin",
        "description",
        "Al activar esta opción, se habilitan los descuentos y márgenes en los productos, permitiendo insertar descuentos comerciales legales en la propia factura antes de calcular la base imponible del IVA.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "add_taxes_from_item_tax_template",
        "description",
        "Al activar esta opción (obligatorio para SII y Facturae), se aplican automáticamente los impuestos definidos en la plantilla del artículo, permitiendo que una misma factura tenga líneas con distinto IVA (ej. 21% y 10%) separando correctamente las bases imponibles.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "show_taxes_as_table_in_print",
        "description",
        "Al activar esta opción (exigido por el Reglamento de Facturación RD 1619/2012), se muestran los impuestos en una tabla al imprimir, forzando la impresión de un cuadro resumen al pie del PDF desglosando base y cuota por cada tipo impositivo.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "show_payment_schedule_in_print",
        "description",
        "Al activar esta opción (exigencia de la Ley Crea y Crece), se muestra el calendario o cronograma de pagos al imprimir, garantizando que los plazos y vencimientos pactados consten por escrito en el documento entregado al cliente.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "maintain_same_internal_transaction_rate",
        "description",
        "Al activar esta opción (cumpliendo el Principio de Prudencia del PGC), se obliga a mantener la misma tasa en transacciones internas, garantizando que los traspasos de mercancía entre almacenes propios se hagan a estricto precio de coste sin generar beneficios ficticios.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "fetch_valuation_rate_for_internal_transaction",
        "description",
        "Al activar esta opción (cumpliendo el Principio de Prudencia del PGC), se obtiene automáticamente el precio de valoración para transacciones internas, garantizando que los traspasos de mercancía entre almacenes propios se hagan a estricto precio de coste sin generar beneficios ficticios.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "automatically_process_deferred_accounting_entry",
        "description",
        "Al activar esta opción, el sistema procesa automáticamente los asientos diferidos amortizando gastos anuales (ej. seguros) en su período de devengo correspondiente de forma ininterrumpida.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "book_deferred_entries_via_journal_entry",
        "description",
        "Al activar esta opción, se reserva la contabilidad diferida mediante Asientos de Diario (Journal Entry) correlativos, evitando crear apuntes directos \"fantasma\" imposibles de justificar ante una inspección sin documento puente.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "allow_pegged_currencies_exchange_rates",
        "description",
        "Al activar esta opción, se permite la conversión de moneda vinculada implícita usando el Euro cruzado con Dólar como moneda pivote oficial para facturar a países cuyas monedas exóticas no tienen tipo de cambio directo publicado por el Banco de España.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "auto_reconcile_payments",
        "description",
        "Al mantener esta opción desactivada, se previene la conciliación automática a ciegas por algoritmos, obligando a casar cobros/pagos de forma explícita para no alterar la antigüedad real de la deuda ni cometer errores en los informes de morosidad de la Ley Crea y Crece.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "exchange_gain_loss_posting_date",
        "description",
        "Al configurar esta opción como 'Fecha de conciliación' (Reconciliation Date), se imputa la ganancia o pérdida por fluctuación de divisa en el momento real del cobro/conciliación (respetando el devengo del PGC) y evitando modificar retroactivamente trimestres de IVA ya declarados.\n\n(Por defecto: Fecha de conciliación)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "repost_allowed_types",
        "description",
        "Al activar esta opción, se autoriza al núcleo del sistema a recalcular los costes de valoración de inventario de forma nativa apoyándose en el Libro Mayor Inmutable para realizar los ajustes automáticos sin borrar el rastro de auditoría fiscal.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "enable_loyalty_point_program",
        "description",
        "Al mantener esta opción desactivada, se oculta el programa de puntos de fidelidad de comercio minorista (B2C), logrando una interfaz más limpia y corporativa para empresas que operan estrictamente en entornos B2B.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "fetch_payment_schedule_in_payment_request",
        "description",
        "Al activar esta opción, se incluye automáticamente el desglose de vencimientos en las solicitudes de pago (exigencia de la Ley Crea y Crece), forzando a que las comunicaciones de reclamación de cobro muestren los plazos acordados contractualmente.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "calculate_depr_using_total_days",
        "description",
        "Al activar esta opción, se calcula la depreciación considerando los días totales del período (incluyendo años bisiestos), lo que garantiza que las amortizaciones mensuales y anuales cuadren milimétricamente con los cierres de ejercicio y el Modelo 200.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "book_asset_depreciation_entry_automatically",
        "description",
        "Al activar esta opción, el sistema genera mensualmente los asientos de amortización en el Libro Diario de forma automática (Grupo 68 contra Grupo 28 del PGC), asegurando que el gasto se impute en el período de devengo y evitando olvidos humanos.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "role_to_notify_on_depreciation_failure",
        "description",
        "Al mantener este campo vacío, se evita asignar el rol de forma genérica. Las alertas de error en amortizaciones deben ser revisadas por el perfil técnico de contabilidad para prevenir que un fallo distorsione los balances antes de liquidar impuestos.\n\n(Por defecto: Vacío)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "ignore_account_closing_balance",
        "description",
        "Al mantener esta opción desactivada, se obliga al sistema a basar los informes financieros en los Asientos de Cierre reales, protegiendo el rigor del PGC al exigir que el cierre del ejercicio (cuenta 129) se realice de forma estricta y secuencial cada año.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "use_legacy_controller_for_pcv",
        "description",
        "Al mantener esta opción desactivada, se asegura la ejecución del motor moderno de cierre de período en segundo plano (background), previniendo caídas del servidor (timeouts) a 31 de diciembre por alto volumen de asientos contables.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "general_ledger_remarks_length",
        "description",
        "Al configurar esta longitud en 0, se desactiva el truncado de comentarios en el Libro Mayor contable, garantizando la máxima claridad y trazabilidad de las descripciones operativas exigidas por la AEAT ante cualquier inspección.\n\n(Por defecto: Desactivado / 0)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "receivable_payable_remarks_length",
        "description",
        "Al configurar esta longitud en 0, se desactiva el truncado de glosas en Cuentas por Cobrar y Pagar, permitiendo que el desglose de comentarios aparezca íntegro para auditar el motivo de cualquier ajuste o abono.\n\n(Por defecto: Desactivado / 0)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "receivable_payable_fetch_method",
        "description",
        "Al configurar este campo como 'Cursor con búfer' (Buffered Cursor), se optimiza la carga de informes financieros complejos cargando los registros en memoria antes de renderizar, evitando bloqueos de conexión en el servidor.\n\n(Por defecto: Cursor con búfer)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "default_ageing_range",
        "description",
        "Al establecer este rango de antigüedad de deuda (ej. 30, 60, 90 días), se facilitará la fiscalización y el control de la morosidad comercial en España, donde el límite legal máximo de pago se sitúa entre los 30 y los 60 días.\n\n(Por defecto: 30, 60, 90)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "ignore_is_opening_check_for_reporting",
        "description",
        "Al mantener esta opción desactivada, se valida de manera estricta el check 'Es apertura' en el Diario, imprescindible para que el Balance de Sumas y Saldos y los Libros Oficiales segreguen correctamente el Asiento de Apertura del ejercicio según el PGC.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "show_balance_in_coa",
        "description",
        "Al activar esta opción, se muestran los saldos en el catálogo de cuentas (Chart of Accounts), facilitando a los responsables financieros verificar instantáneamente la coherencia de los importes antes de generar los balances oficiales para Hacienda.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "enable_party_matching",
        "description",
        "Al mantener esta opción desactivada, se previene la asignación algorítmica automática de cobros/pagos por similitud de nombres. La conciliación bancaria (Norma 43) y el Modelo 347 exigen una imputación manual exacta para evitar descuadres fiscales.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "create_pr_in_draft_status",
        "description",
        "Al activar esta opción, las solicitudes de pago se crean en estado Borrador (Draft) forzando una revisión administrativa de importes, vencimientos y mandatos bancarios (SEPA) antes de exigir cobros (Ley Crea y Crece).\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Accounts Settings",
        "use_legacy_budget_controller",
        "description",
        "Al mantener esta opción desactivada, se fuerza la utilización del controlador de presupuesto moderno, asegurando un control en tiempo real de las partidas contables sin saturar la base de datos (vital para auditorías de subvenciones).\n\n(Por defecto: Desactivado)",
        "Text"
    )

    create_or_update_property_setter(
        "POS Settings",
        "invoice_type",
        "description",
        "Al configurar este campo como 'Factura de Venta' (Sales Invoice), cada ticket de TPV genera un registro único, correlativo e inmutable en el acto. Esto es un requisito técnico indispensable para cumplir con VeriFactu y TicketBAI, que prohíben la consolidación o agrupación diferida de tickets.\n\n(Por defecto: Factura de Venta)",
        "Text"
    )
    create_or_update_property_setter(
        "POS Settings",
        "post_change_gl_entries",
        "description",
        "Al activar esta opción, se contabiliza estrictamente el importe del cambio (vueltas) entregado en efectivo. Esto garantiza que el saldo contable de la cuenta de Caja (Grupo 570 del PGC) cuadre de forma exacta con el arqueo físico del cajón, evitando descuadres frente a inspecciones.\n\n(Por defecto: Activado)",
        "Text"
    )

    create_or_update_property_setter(
        "Selling Settings",
        "fallback_to_default_price_list",
        "description",
        "Al activar esta opción, se evita la creación accidental de ventas a coste cero. Si un artículo no tiene precio en la tarifa actual, obtendrá el oficial por defecto, garantizando que siempre exista una base imponible válida para el cálculo del IVA.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "editable_price_list_rate",
        "description",
        "Al mantener esta opción desactivada, se bloquea la alteración manual del precio base del catálogo. Cualquier rebaja deberá registrarse como un Descuento explícito y transparente en la factura, cumpliendo con los requisitos de desglose del SII.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "maintain_same_sales_rate",
        "description",
        "Al activar esta opción, se prohíbe alterar el precio facturado respecto al contrato/pedido original, protegiendo la integridad y trazabilidad de los importes a lo largo del ciclo de venta (Pedido -> Albarán -> Factura).\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "validate_selling_price",
        "description",
        "Al activar esta opción, el sistema bloquea la venta a pérdidas (precio de venta menor al coste). La Ley de Ordenación del Comercio Minorista en España prohíbe genéricamente la venta a pérdida salvo excepciones muy concretas, evitando sanciones o inspecciones fiscales por dumping.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "editable_bundle_item_rates",
        "description",
        "Al activar esta opción, el precio de un paquete (Bundle) se calcula estrictamente sumando el de sus componentes. Esto es obligatorio para que el sistema desglose correctamente el IVA si el paquete mezcla productos con tipos impositivos distintos (ej. 21% y 10%).\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "allow_negative_rates_for_items",
        "description",
        "Al mantener esta opción desactivada, se prohíbe el uso de precios negativos en las líneas de factura. La AEAT exige que las devoluciones se hagan mediante Facturas Rectificativas y las rebajas mediante campos de Descuento, ya que una línea negativa rompe la validación del XML de Facturae.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "so_required",
        "description",
        "Al configurar esta opción en 'No', se permite emitir Facturas directas sin necesidad de un Pedido previo. Esto es clave en España para empresas de servicios o retail donde la formalización de un Pedido no es requisito mercantil para devengar el IVA.\n\n(Por defecto: No)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "dn_required",
        "description",
        "Al configurar esta opción en 'No', se permite emitir Facturas directas sin emitir un Albarán previo, agilizando la facturación y cumpliendo igualmente con el devengo del IVA (RD 1619/2012).\n\n(Por defecto: No)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "sales_update_frequency",
        "description",
        "Al configurar este campo como 'Cada Transacción' (Each Transaction), los datos financieros y de proyecto se actualizan en riguroso tiempo real. Esto es imperativo para evitar discrepancias temporales en auditorías y cumplir con la inmediatez de comunicación que exige TicketBAI/VeriFactu.\n\n(Por defecto: Cada Transacción)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "allow_multiple_items",
        "description",
        "Al mantener esta opción desactivada, el sistema agrupa automáticamente las unidades del mismo artículo en una sola línea. Esto simplifica la lectura de la factura y previene errores de cuadre en los subtotales exigidos por la AEAT y el archivo Facturae.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "allow_against_multiple_purchase_orders",
        "description",
        "Al mantener esta opción desactivada, se mantiene una trazabilidad 1:1 estricta entre el Pedido de compra del Cliente y nuestro Pedido de Venta, facilitando auditorías de control interno sobre la facturación.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "hide_tax_id",
        "description",
        "Al mantener esta opción desactivada, NUNCA se ocultará el NIF/CIF del cliente. El Reglamento de Facturación de España (RD 1619/2012) exige de forma ineludible que el Número de Identificación Fiscal figure visiblemente en toda factura legal.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "allow_sales_order_creation_for_expired_quotation",
        "description",
        "Al mantener esta opción desactivada, se bloquea la aceptación de Presupuestos caducados. Esto protege el margen comercial frente a subidas de coste de adquisición y asegura que la oferta económica en vigor se respete fielmente.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "dont_reserve_sales_order_qty_on_sales_return",
        "description",
        "Al activar esta opción, las devoluciones no reservan falsamente inventario en el pedido original. Esto garantiza que el stock disponible en el almacén refleje la realidad física, requisito indispensable para la correcta valoración del inventario contable.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "enable_cutoff_date_on_bulk_delivery_note_creation",
        "description",
        "Al activar esta opción, se añade un filtro de fecha límite al crear Albaranes en lote. Esto es fundamental para no cruzar periodos fiscales accidentalmente, evitando registrar movimientos de almacén en un trimestre de IVA (Modelo 303) equivocado.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "set_zero_rate_for_expired_batch",
        "description",
        "Al mantener esta opción desactivada, los lotes caducados mantienen su valor de adquisición original. Reducir artificialmente su coste a cero alteraría de forma ilegal la contabilidad de valoración de inventario (Principio de Prudencia del PGC).\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "allow_zero_qty_in_quotation",
        "description",
        "Al mantener esta opción desactivada, se prohíbe emitir ofertas comerciales por cantidad cero. Esto asegura que todo documento pre-contractual tenga coherencia técnica y económica.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "allow_zero_qty_in_sales_order",
        "description",
        "Al mantener esta opción desactivada, se prohíbe crear Pedidos por cantidad cero. Evita documentos fantasma o contratos de tarifa que no estén correctamente formalizados.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "blanket_order_allowance",
        "description",
        "Al configurar este margen en 0%, se restringe de forma estricta entregar más mercancía de la pactada en un contrato marco. Garantiza que toda facturación adicional esté justificada por un nuevo contrato/pedido.\n\n(Por defecto: 0)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "enable_tracking_sales_commissions",
        "description",
        "Al activar esta opción, se rastrean formalmente las comisiones comerciales. Esto permite asentar las bases para la correcta liquidación y retención de IRPF (Modelos 111/190) aplicable a comisionistas y agentes externos según la AEAT.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "enable_discount_accounting",
        "description",
        "Al activar esta opción, los descuentos comerciales se dirigen a una cuenta contable específica (ej. subgrupos 706, 708 o 709 del PGC). Esto asegura la máxima transparencia analítica y evita descontar directamente ingresos de la cuenta de ventas genérica.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "enable_utm",
        "description",
        "Al mantener esta opción desactivada, se simplifica la interfaz operativa. Los parámetros UTM (seguimiento de marketing online) no tienen ninguna repercusión fiscal frente a la AEAT, por lo que su desactivación mantiene la facturación libre de ruido estadístico.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "allow_delivery_of_overproduced_qty",
        "description",
        "Al mantener esta opción desactivada, el sistema bloquea la entrada en almacén de mercancía no pedida formalmente en procesos de subcontratación. Esto evita descuadres en la valoración del inventario (Principio de Prudencia del PGC) al impedir que afloren stocks sin justificación documental.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Selling Settings",
        "deliver_secondary_items",
        "description",
        "Al activar esta opción, el sistema contabiliza la entrada de subproductos o residuos (artículos secundarios). Esto es fundamental bajo el PGC para valorar correctamente la merma o dar valor de venta a la chatarra, asegurando el rigor de las cuentas de existencias.\n\n(Por defecto: Activado)",
        "Text"
    )

    create_or_update_property_setter(
        "Buying Settings",
        "po_required",
        "description",
        "Al configurar esta opción en 'No', se permite contabilizar Facturas de Compra (ej. suministros o servicios) sin necesidad de Pedido previo. Esto es esencial para la agilidad administrativa, ya que la AEAT solo exige la factura formal para deducir el gasto y el IVA soportado.\n\n(Por defecto: No)",
        "Text"
    )
    create_or_update_property_setter(
        "Buying Settings",
        "pr_required",
        "description",
        "Al configurar esta opción en 'No', se permite contabilizar Facturas de Compra directas sin necesidad de un Albarán de recepción (Purchase Receipt) previo. Útil para compras de servicios intangibles.\n\n(Por defecto: No)",
        "Text"
    )
    create_or_update_property_setter(
        "Buying Settings",
        "project_update_frequency",
        "description",
        "Al configurar este campo como 'Cada Transacción', los costes de compra se imputan a los proyectos en tiempo real. Esto garantiza un control exhaustivo de la rentabilidad y desviaciones presupuestarias, vital para auditorías de subvenciones.\n\n(Por defecto: Cada Transacción)",
        "Text"
    )
    create_or_update_property_setter(
        "Buying Settings",
        "allow_multiple_items",
        "description",
        "Al mantener esta opción desactivada, el sistema agrupa automáticamente los artículos duplicados. Esto simplifica la conciliación de la factura recibida frente al albarán, reduciendo errores humanos.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Buying Settings",
        "allow_negative_rates_for_items",
        "description",
        "Al mantener esta opción desactivada, se prohíbe introducir líneas con precio negativo. Según la normativa de Hacienda, las devoluciones en compras deben registrarse obligatoriamente mediante una Factura Rectificativa (Abono) del proveedor.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Buying Settings",
        "set_valuation_rate_for_rejected_materials",
        "description",
        "Al activar esta opción, los materiales rechazados (control de calidad) generan un asiento contable provisional. Esto asegura que el inventario físico inmovilizado esté correctamente valorado en los libros (Principio de Prudencia del PGC) hasta su devolución al proveedor.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Buying Settings",
        "disable_last_purchase_rate",
        "description",
        "Al activar esta opción, se prohíbe heredar automáticamente el precio de la última compra. Esto obliga al departamento de compras a verificar la tarifa actual del proveedor, evitando sobrevaloraciones erróneas del inventario frente a fluctuaciones.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Buying Settings",
        "bill_for_rejected_quantity_in_purchase_invoice",
        "description",
        "Al mantener esta opción desactivada, NUNCA se facturarán ni devengará IVA por cantidades rechazadas. Esto evita tener que reclamar Facturas Rectificativas al proveedor por mercancía defectuosa no aceptada.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Buying Settings",
        "use_transaction_date_exchange_rate",
        "description",
        "Al activar esta opción, el sistema fuerza el uso del tipo de cambio (divisa) de la fecha de la Factura, ignorando el del Pedido. Requisito estricto de la Ley de IVA (Art. 79.11) para determinar correctamente la base imponible en importaciones o compras extracomunitarias.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Buying Settings",
        "allow_zero_qty_in_supplier_quotation",
        "description",
        "Al mantener esta opción desactivada, se prohíbe emitir documentos comerciales fantasma (cantidad cero) ensuciando las auditorías de control interno de compras.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Buying Settings",
        "allow_zero_qty_in_request_for_quotation",
        "description",
        "Al mantener esta opción desactivada, se prohíbe emitir documentos comerciales fantasma (cantidad cero) ensuciando las auditorías de control interno de compras.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Buying Settings",
        "allow_zero_qty_in_purchase_order",
        "description",
        "Al mantener esta opción desactivada, se prohíbe emitir documentos comerciales fantasma (cantidad cero) ensuciando las auditorías de control interno de compras.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Buying Settings",
        "blanket_order_allowance",
        "description",
        "Al configurar este margen en 0%, se restringe de forma estricta la recepción de más mercancía de la pactada en un contrato marco con el proveedor, protegiendo las desviaciones presupuestarias.\n\n(Por defecto: 0)",
        "Text"
    )

    create_or_update_property_setter(
        "Stock Settings",
        "item_naming_by",
        "description",
        "El código del artículo asegura una referencia única y unívoca, requisito esencial en la Factura Electrónica (Facturae y VeriFactu) de la AEAT para evitar ambigüedades con descripciones similares.\n\n(Por defecto: Código del Producto)",
        "Text"
    )
    create_or_update_property_setter(
        "Stock Settings",
        "valuation_method",
        "description",
        "El PGC (Norma de Valoración 10) permite métodos de valoración como el FIFO o el Precio Medio Ponderado (PMP). Mantenerlo fijo y coherente es crítico para el correcto cálculo del margen de beneficios.\n\n(Por defecto: FIFO)",
        "Text"
    )
    create_or_update_property_setter(
        "Stock Settings",
        "auto_insert_price_list_rate_if_missing",
        "description",
        "Al mantener esta opción desactivada, se impide que se generen tarifas fantasma o no autorizadas automáticamente. Todo precio base debe ser formalmente aprobado en una Lista de Precios oficial.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Stock Settings",
        "allow_to_edit_stock_uom_qty_for_sales",
        "description",
        "Al mantener esta opción desactivada, el usuario no puede manipular la cantidad base del stock. Se evita que una venta rompa la equivalencia real en el almacén, corrompiendo la valoración del inventario.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Stock Settings",
        "allow_to_edit_stock_uom_qty_for_purchase",
        "description",
        "Al mantener esta opción desactivada, el usuario no puede manipular la cantidad base del stock al recepcionar compras. Garantiza la integridad física y contable del almacén.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Stock Settings",
        "allow_uom_with_conversion_rate_defined_in_item",
        "description",
        "Al activar esta opción, solo se permiten Unidades de Medida que tengan un factor de conversión validado en la ficha del artículo. Esto es vital para el PGC, ya que comprar en 'Cajas' sin saber cuántas 'Unidades' contienen provoca existencias negativas ficticias.\n\n(Por defecto: Activado)",
        "Text"
    )

    create_or_update_property_setter(
        "Stock Settings",
        "allow_negative_stock",
        "description",
        "Mantener esto desactivado es UNA OBLIGACIÓN LEGAL BAJO EL PGC. Vender material que no figura en tu almacén destruye el cálculo del Coste de Bienes Vendidos (COGS) y corrompe irremediablemente la valoración del inventario para Hacienda.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Stock Settings",
        "over_delivery_receipt_allowance",
        "description",
        "Al mantener la tolerancia al 0%, se bloquea la entrada de mercancía física al almacén que no esté respaldada documentalmente por un Pedido. El Principio de Prudencia del PGC prohíbe que afloren stocks no justificados.\n\n(Por defecto: 0%)",
        "Text"
    )
    create_or_update_property_setter(
        "Stock Settings",
        "mr_qty_allowance",
        "description",
        "Al mantener la tolerancia al 0%, el almacén no puede transferir más existencias internas de las que se han solicitado formalmente, garantizando el control de mermas.\n\n(Por defecto: 0%)",
        "Text"
    )
    create_or_update_property_setter(
        "Stock Settings",
        "over_picking_allowance",
        "description",
        "Al mantener la tolerancia al 0%, no se pueden empaquetar más artículos de los pedidos por el cliente. Control estricto de expedición.\n\n(Por defecto: 0%)",
        "Text"
    )
    create_or_update_property_setter(
        "Stock Settings",
        "allow_internal_transfer_at_arms_length_price",
        "description",
        "Al mantener esta opción desactivada, se fuerza a que los movimientos internos entre almacenes propios se hagan al precio de coste. Modificar el precio en tránsitos internos es una práctica prohibida por el PGC (no se pueden generar beneficios ficticios a uno mismo).\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Stock Settings",
        "validate_material_transfer_warehouses",
        "description",
        "Al activar esta opción, se bloquean los movimientos de almacén donde el origen y el destino sean el mismo. Evita transacciones basura que ensucian el Libro Mayor de Inventario.\n\n(Por defecto: Activado)",
        "Text"
    )
    create_or_update_property_setter(
        "Stock Settings",
        "allow_existing_serial_no",
        "description",
        "Un Número de Serie debe ser estrictamente unívoco para garantizar la trazabilidad legal del producto. Permitir que se 'refabrique' el mismo número genera duplicidad en el inventario y caos en auditorías de garantías.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Stock Settings",
        "do_not_use_batchwise_valuation",
        "description",
        "Al mantener esta opción desactivada, el sistema valora cada lote por su coste de entrada real (rigor máximo). Si se activa, se mezcla en una media general, perdiendo precisión analítica en el PGC.\n\n(Por defecto: Desactivado)",
        "Text"
    )
    create_or_update_property_setter(
        "Stock Settings",
        "pick_serial_and_batch_based_on",
        "description",
        "FIFO es el método estándar más recomendado por la AEAT para expediciones de lotes. Garantiza que la mercancía más antigua salga primero, evitando obsolescencias de stock.\n\n(Por defecto: FIFO)",
        "Text"
    )
    create_or_update_property_setter(
        "Stock Settings",
        "allow_negative_stock_for_batch",
        "description",
        "Al igual que con el stock general, el stock negativo en lotes está PROHIBIDO por la normativa contable española. Genera costes de ventas (COGS) irreales y descuadres en el cierre de ejercicio.\n\n(Por defecto: Desactivado)",
        "Text"
    )

    # 5. Document Naming Series (Spanish Localization)
    create_or_update_property_setter("Quotation", "naming_series", "options", "PRE-.YY..MM..DD..####", "Text")
    create_or_update_property_setter("Quotation", "naming_series", "default", "PRE-.YY..MM..DD..####", "Text")

    create_or_update_property_setter("Sales Order", "naming_series", "options", "PED-.YY..MM..DD..####", "Text")
    create_or_update_property_setter("Sales Order", "naming_series", "default", "PED-.YY..MM..DD..####", "Text")

    create_or_update_property_setter("Sales Invoice", "naming_series", "options", "FAC-.YY..MM..DD..####\nFR-.YY..MM..DD..####", "Text")
    create_or_update_property_setter("Sales Invoice", "naming_series", "default", "FAC-.YY..MM..DD..####", "Text")

    create_or_update_property_setter("Delivery Note", "naming_series", "options", "ALB-.YY..MM..DD..####\nALB-DEV-.YY..MM..DD..####", "Text")
    create_or_update_property_setter("Delivery Note", "naming_series", "default", "ALB-.YY..MM..DD..####", "Text")

    # 5.1 Document Naming Series (Buying)
    create_or_update_property_setter("Material Request", "naming_series", "options", "SOL-MAT-.YY..MM..DD..####", "Text")
    create_or_update_property_setter("Material Request", "naming_series", "default", "SOL-MAT-.YY..MM..DD..####", "Text")

    create_or_update_property_setter("Purchase Order", "naming_series", "options", "PED-COM-.YY..MM..DD..####", "Text")
    create_or_update_property_setter("Purchase Order", "naming_series", "default", "PED-COM-.YY..MM..DD..####", "Text")

    create_or_update_property_setter("Purchase Invoice", "naming_series", "options", "FAC-COM-.YY..MM..DD..####\nFR-COM-.YY..MM..DD..####", "Text")
    create_or_update_property_setter("Purchase Invoice", "naming_series", "default", "FAC-COM-.YY..MM..DD..####", "Text")

    create_or_update_property_setter("Purchase Receipt", "naming_series", "options", "ALB-COM-.YY..MM..DD..####\nALB-COM-DEV-.YY..MM..DD..####", "Text")
    create_or_update_property_setter("Purchase Receipt", "naming_series", "default", "ALB-COM-.YY..MM..DD..####", "Text")

    create_or_update_property_setter("Supplier Quotation", "naming_series", "options", "PRE-PROV-.YY..MM..DD..####", "Text")
    create_or_update_property_setter("Supplier Quotation", "naming_series", "default", "PRE-PROV-.YY..MM..DD..####", "Text")

    create_or_update_property_setter("Request for Quotation", "naming_series", "options", "SOL-PRE-.YY..MM..DD..####", "Text")
    create_or_update_property_setter("Request for Quotation", "naming_series", "default", "SOL-PRE-.YY..MM..DD..####", "Text")

    # 5.2 Document Naming Series (Stock)
    create_or_update_property_setter("Stock Entry", "naming_series", "options", "MOV-ALM-.YY..MM..DD..####", "Text")
    create_or_update_property_setter("Stock Entry", "naming_series", "default", "MOV-ALM-.YY..MM..DD..####", "Text")

    # 6. Add Verifactu Settings to Settings Workspace
    try:
        settings_ws = frappe.get_doc("Workspace", "ERPNext Settings")
        has_verifactu = False
        for link in settings_ws.get("links", []):
            if link.get("link_to") == "Verifactu Settings":
                has_verifactu = True
                break
        
        if not has_verifactu:
            settings_ws.append("links", {
                "label": "Verifactu Settings",
                "type": "Link",
                "link_type": "DocType",
                "link_to": "Verifactu Settings"
            })
            settings_ws.save(ignore_permissions=True)
            frappe.db.commit()
    except Exception as e:
        frappe.log_error(title="Error adding Verifactu Settings to Workspace", message=str(e))

    frappe.clear_cache(doctype="Accounts Settings")
    frappe.clear_cache(doctype="Global Defaults")
    frappe.clear_cache(doctype="System Settings")
    frappe.clear_cache(doctype="POS Settings")
    frappe.clear_cache(doctype="Selling Settings")
    frappe.clear_cache(doctype="Buying Settings")
    frappe.clear_cache(doctype="Stock Settings")

