# ERPNext Spain: implanta ERPNext en España más rápido, con menos riesgo y mejor adopción

erpnext-spain adapta ERPNext al contexto español para acelerar implantaciones productivas, reducir retrabajos y mejorar la experiencia de usuario desde el primer día.

Incluye:
- Traducciones al español para mejorar la experiencia de uso.
- Plan General Contable (PGC) para arrancar la contabilidad con una base sólida.
- Plantillas de impuestos en España (IVA e IGIC) listas para configurar por empresa.

## Valor para tu proyecto

- Menos tiempo de arranque: estructura contable y fiscal preparada para España.
- Menos errores en puesta en marcha: base coherente para un entorno nuevo.
- Mejor adopción de usuarios: terminología y textos en español.

## Requisitos

- ERPNext v16 (única versión soportada)
- Frappe v16
- Python 3.10 o superior

## Requisito principal: instalación limpia

Esta app está diseñada para instalarse sobre un entorno limpio de ERPNext v16.

Instalación limpia significa:
- Sin migraciones arrastradas desde otras localizaciones.
- Sin personalizaciones heredadas que alteren cuentas o plantillas fiscales base.
- Con ERPNext instalado primero y erpnext-spain después.

## Instalación (orden recomendado)

```bash
# Desde frappe-bench

# 1) Instalar ERPNext
bench get-app erpnext --branch version-16
bench --site <tu-sitio> install-app erpnext

# 2) Instalar erpnext-spain
bench get-app erpnext-spain <repo-url>
bench --site <tu-sitio> install-app erpnext_spain

# 3) Aplicar cambios
bench --site <tu-sitio> migrate
bench build
```

## Soporte

Para implantaciones, dudas técnicas o soporte de localización, contacta con:

soporte@martisolutions.tech

## Licencia

MPL-2.0
