frappe.provide("erpnext_spain.setup");

frappe.setup.on("before_load", function () {
    erpnext_spain.setup.slides_settings.map(frappe.setup.add_slide);
});

erpnext_spain.setup.slides_settings = [
    {
        name: "spain_config",
        title: __("Configuración de ERPNext España"),
        icon: "fa fa-bank",
        fields: [
            {
                fieldname: "spain_banks_description",
                fieldtype: "HTML",
                options: `
                    <div style="margin-bottom: 15px;">
                        <h4 style="margin-bottom: 10px; font-weight: 600;">Cuentas Bancarias</h4>
                        <p class="text-muted" style="font-size: 14px;">
                            Indica el nombre de los bancos con los que trabajas. Se crearán automáticamente las cuentas bajo el grupo 572 (Bancos).
                            Además, se configurarán automáticamente los impuestos (IVA 21%, 10%, 4%, etc.).
                        </p>
                    </div>
                `
            },
            {
                fieldname: "spain_banks_ui",
                fieldtype: "HTML",
                options: `
                    <div class="bank-table-container" style="border: 1px solid var(--border-color, #d1d8dd); border-radius: 4px; overflow: hidden;">
                        <div id="spain-bank-rows">
                            <!-- Rows will be injected here -->
                        </div>
                        <div style="padding: 10px; background: var(--bg-color, #f4f5f6);">
                            <button class="btn btn-xs btn-default" id="btn-add-spain-bank" type="button">
                                <i class="fa fa-plus"></i> ${__("Añadir Banco")}
                            </button>
                        </div>
                    </div>
                `
            },
            {
                fieldname: "spain_banks",
                fieldtype: "Code",
                hidden: 1
            }
        ],

        onload: function (slide) {
            this.bind_events(slide);
        },

        bind_events: function (slide) {
            let banks = [""];

            function render_banks() {
                let html = "";
                banks.forEach((bank, index) => {
                    html += `
                        <div class="bank-table-row" style="display: flex; padding: 10px; border-bottom: 1px solid var(--border-color, #d1d8dd); align-items: center;" data-index="${index}">
                            <input type="text" class="form-control input-xs spain-bank-name-input" placeholder="Ej: Banco Santander" value="${bank}" style="flex-grow: 1; margin-right: 10px;">
                            <button class="btn btn-xs btn-danger btn-remove-spain-bank" type="button"><i class="fa fa-trash"></i></button>
                        </div>
                    `;
                });
                $('#spain-bank-rows').html(html);

                // Update hidden field
                let valid_banks = banks.map(b => b.trim()).filter(b => b);
                slide.get_field("spain_banks").set_value(JSON.stringify(valid_banks));
            }

            render_banks();

            $('#spain-bank-rows').on('input', '.spain-bank-name-input', function () {
                let index = $(this).closest('.bank-table-row').data('index');
                banks[index] = $(this).val();
                let valid_banks = banks.map(b => b.trim()).filter(b => b);
                slide.get_field("spain_banks").set_value(JSON.stringify(valid_banks));
            });

            $('#spain-bank-rows').on('click', '.btn-remove-spain-bank', function () {
                let index = $(this).closest('.bank-table-row').data('index');
                banks.splice(index, 1);
                render_banks();
            });

            $('#btn-add-spain-bank').on('click', function () {
                banks.push("");
                render_banks();
            });
        }
    }
];
