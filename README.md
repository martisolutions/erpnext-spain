# erpnext-spain — Frappe/ERPNext App

App de adaptacion de ERPNext al mercado espanol.

Este proyecto:
- Traduce correctamente muchas palabras y textos que aparecen sin traducir en instalaciones estandar.
- Implementa el Chart of Accounts espanol (Plan General Contable) para facilitar la puesta en marcha contable en Espana.

## Requisitos

- Frappe >= v15
- ERPNext >= v15
- Python >= 3.10

## Instalacion

```bash
# Desde el directorio frappe-bench
bench get-app erpnext-spain <repo-url>
bench --site <site> install-app erpnext_spain
bench migrate
bench build
```

Durante la instalacion se ejecutan automaticamente:
- Compilacion de traducciones al espanol.
- Copia del Plan General Contable al directorio de ERPNext.

## Estructura de la app

```text
erpnext_spain/
|- hooks.py
|- modules.txt
|- patches.txt
|- locale/
|- translations/
|- setup/
|  |- setup.py
|- erpnext_spain/
|  |- utils.py
|  |- charts/
|     |- es_plan_general_contable.json
```

## Hooks y ciclo de vida

Definidos en hooks.py:
- after_install: compila traducciones, copia el plan contable y limpia cache.
- before_migrate: recompila traducciones.
- after_migrate: limpia cache.

## Plantillas de impuestos ES (IVA e IGIC)

Se incluye un fixture plantilla para impuestos de Espana:

- [erpnext_spain/fixtures/tax_templates_es.example.json](erpnext_spain/fixtures/tax_templates_es.example.json)

Cobertura incluida:

- Ventas y Compras
- IVA 21%, 10%, 4%
- IGIC 8%
- Con y sin impuestos incluidos en el precio (Imp. Incl.)

Tambien se incluye una utilidad para crear o actualizar automaticamente todas las plantillas por empresa:

- [erpnext_spain/erpnext_spain/tax_setup.py](erpnext_spain/erpnext_spain/tax_setup.py)

Ejemplo de uso:

bench --site TU_SITE execute erpnext_spain.erpnext_spain.tax_setup.install_spanish_tax_templates --kwargs "{'company':'TU_EMPRESA','iva_sales_account':'477000 - H.P. IVA repercutido - TU','iva_purchase_account':'472000 - H.P. IVA soportado - TU','igic_sales_account':'477100 - H.P. IGIC repercutido - TU','igic_purchase_account':'472100 - H.P. IGIC soportado - TU'}"

## Contribucion

```bash
cd apps/erpnext-spain
pre-commit install
```

Pre-commit usa:
- ruff
- eslint
- prettier
- pyupgrade

## License

mpl-2.0

Initial commit by Marti Solutions
