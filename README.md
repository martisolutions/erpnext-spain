# Martisolutions — Frappe/ERPNext App

App personalizada para ERPNext que integra un **asistente de IA** vía webhook (n8n), añade el **Plan General Contable español** y proporciona una configuración centralizada y segura para credenciales.

---

## Tabla de contenidos

1. [Requisitos](#requisitos)
2. [Instalación](#instalación)
3. [Estructura de la app](#estructura-de-la-app)
4. [Módulo: Martisolutions Settings (DocType)](#módulo-martisolutions-settings-doctype)
5. [Módulo: AI Chat](#módulo-ai-chat)
   - [Widget frontend](#widget-frontend-ai_chat_widgetjs)
   - [API endpoint](#api-endpoint-apipy)
   - [SendMessage (núcleo)](#sendmessage-núcleo-send_messagepy)
   - [Formateo de respuestas](#formateo-de-respuestas-markdown_formatterpy)
   - [Headers HTTP](#headers-http-http_headerspy)
   - [Excepciones](#excepciones-chat_exceptionspy)
6. [Módulo: Plan General Contable Español](#módulo-plan-general-contable-español)
7. [Hooks y ciclo de vida](#hooks-y-ciclo-de-vida)
8. [Configuración](#configuración)
9. [Modo Debug](#modo-debug)
10. [Traducciones](#traducciones)
11. [Seguridad](#seguridad)

---

## Requisitos

- Frappe >= v15
- ERPNext >= v15
- Python >= 3.10
- `developer_mode: 1` en `site_config.json` (necesario para instalar el DocType personalizado)

---

## Instalación

```bash
# Desde el directorio frappe-bench
bench get-app martisolutions <repo-url>
bench --site <site> install-app martisolutions
bench migrate
bench build
```

Durante la instalación se ejecutan automáticamente:
- Compilación de traducciones al español.
- Copia del Plan General Contable al directorio de ERPNext.
- Creación del documento `Martisolutions Settings` con un UUID de instancia único.

---

## Estructura de la app

```
martisolutions/
├── hooks.py                          # Registro de hooks de Frappe
├── modules.txt                       # Módulo registrado: Martisolutions
├── patches.txt                       # Parches de migración
├── locale/                           # Catálogos de traducción compilados (.mo)
├── translations/                     # Fuentes de traducción (.po / .csv)
├── public/
│   └── js/
│       └── ai_chat_widget.js         # Widget de chat IA (frontend)
├── setup/
│   └── setup.py                      # Inicialización en install/migrate
└── martisolutions/                   # Paquete Python principal
    ├── api.py                        # Endpoint whitelisted de Frappe
    ├── utils.py                      # Callbacks after_install / after_migrate
    ├── ai_chat/
    │   ├── send_message.py           # Lógica principal de envío al webhook
    │   ├── http_headers.py           # Construcción de headers HTTP
    │   ├── markdown_formatter.py     # Formateo de respuestas del webhook
    │   └── chat_exceptions.py       # Excepciones personalizadas
    ├── charts/
    │   └── es_plan_general_contable.json  # Plan General Contable España
    └── doctype/
        └── martisolutions_settings/  # DocType de configuración (Single)
```

---

## Módulo: Martisolutions Settings (DocType)

**Tipo:** Single (una sola instancia por site)
**Ubicación:** `martisolutions/doctype/martisolutions_settings/`

Centraliza toda la configuración sensible de la app. Accesible desde el menú de Frappe buscando "Martisolutions Settings".

### Campos

| Fieldname | Tipo | Label | Descripción |
|---|---|---|---|
| `instance_id` | Data (read-only) | ID de Instancia | UUID v4 generado automáticamente en la primera instalación. Identifica de forma única esta instalación de Frappe. |
| `ai_webhook_url` | Data | URL del Webhook de IA | URL base del webhook n8n (o compatible) al que se envían los mensajes. |
| `debug_mode` | Check | Modo Debug | Activa trazas detalladas en consola y logs (sin exponer secretos). Ver [Modo Debug](#modo-debug). |
| `cf_access_client_id` | Password | CF-Access-Client-Id | Client ID de Cloudflare Access. Se almacena cifrado en la base de datos. |
| `cf_access_client_secret` | Password | CF-Access-Client-Secret | Client Secret de Cloudflare Access. Se almacena cifrado en la base de datos. |

### Comportamiento automático

El `instance_id` se genera con `uuid.uuid4()` la primera vez que se crea el documento (en `after_install` y `after_migrate`). Una vez generado, es de solo lectura y no cambia aunque se migre la app.

---

## Módulo: AI Chat

Proporciona un asistente de IA integrado en el escritorio de Frappe mediante un widget flotante. Los mensajes (y opcionalmente ficheros adjuntos) se envían a un webhook externo y la respuesta se muestra en el chat.

### Widget frontend (`ai_chat_widget.js`)

Fichero JavaScript cargado globalmente en el desk de Frappe (`app_include_js`).

**Características:**
- Icono flotante arrastrable (drag & drop) posicionado en la esquina inferior derecha.
- Ventana de chat de 350×500 px con scroll automático.
- Historial de mensajes persistido en `localStorage` por usuario (`ms_ai_chat_history_<username>`).
- Botón **+** con dropdown para adjuntar ficheros (PDF e imágenes) codificados en base64 (Data URL).
- Badge numérico que indica cuántos ficheros están en cola de envío.
- Checkbox **Test Mode**: cuando está marcado, el backend redirige la llamada al endpoint de prueba del webhook (`/webhook-test/` en lugar de `/webhook/`).
- Botón **Clear**: limpia el historial local y los ficheros en cola.
- Renderizado de respuestas con `frappe.markdown()` (soporte completo de Markdown).
- Llamada al endpoint `martisolutions.martisolutions.api.send_message` mediante `frappe.call`.

### API endpoint (`api.py`)

```python
@frappe.whitelist(allow_guest=True)
def send_message(message, webhook_url=None, http_method='POST',
                 use_test=None, user_id=None, session_id=None, attachments=None)
```

Wrapper delgado que instancia `SendMessage` y delega la llamada. Expuesto como API REST de Frappe en `/api/method/martisolutions.martisolutions.api.send_message`.

> **Nota:** `webhook_url` se acepta en la firma por compatibilidad pero **es ignorado internamente**. La URL siempre se lee de `Martisolutions Settings`. Ver [Seguridad](#seguridad).

### SendMessage (núcleo) (`send_message.py`)

Clase principal que gestiona el ciclo completo de envío:

#### Métodos internos

| Método | Descripción |
|---|---|
| `_get_martisolutions_settings()` | Obtiene el documento `Martisolutions Settings` o `None` si no existe. |
| `_resolve_webhook(webhook_url, use_test_flag)` | Resuelve la URL final del webhook. Lee **exclusivamente** de `settings.ai_webhook_url`. Si `use_test_flag=True`, sustituye `/webhook/` → `/webhook-test/`. |
| `_resolve_use_test(use_test)` | Determina si usar el endpoint de test. Consulta `site_config.martisolutions_n8n_use_test` como fallback. |
| `_resolve_user(explicit_user)` | Resuelve el `user_id`: parámetro explícito → sesión Frappe → variable de entorno → site_config → "Guest". |
| `_resolve_cf_access_credentials(settings)` | Lee `cf_access_client_id` y `cf_access_client_secret` de los campos Password del DocType usando `get_password()` (descifrado automático). Lanza `ChatError` si falta alguno. |
| `_is_debug_enabled(settings)` | Devuelve `True` si `settings.debug_mode == 1`. |
| `_debug_log(settings, payload)` | Si debug activo: imprime en `stdout` y en `frappe.logger()` un dict con método, URL, usuario, sesión, mensaje, nº adjuntos, tamaño del payload y **solo los nombres** de los headers (nunca los valores). |
| `send(...)` | Método público principal. Construye la petición HTTP (GET o POST), llama al webhook, procesa la respuesta con `MarkdownFormatter` y retorna `{"status": "ok", "response": ...}` o `{"status": "error", ...}`. |

#### Lógica de envío

- **GET** (sin adjuntos): los parámetros `message`, `user_id`, `session_id` se añaden como query string.
- **POST** (con o sin adjuntos): el cuerpo es JSON con `{message, user_id, session_id, attachments}`. Los adjuntos son Data URLs (base64).
- Timeout de 60 segundos.
- Errores `HTTPError` y `URLError` se capturan, se formatean con `FormattedHTTPException` y se devuelven como respuesta de error (no lanzan excepción al cliente).

### Formateo de respuestas (`markdown_formatter.py`)

`MarkdownFormatter.format(text)` convierte la respuesta del webhook en HTML Markdown:

- Si la respuesta es JSON con un campo `text`, `message`, `answer` u `output` (en ese orden de prioridad), devuelve ese valor.
- Si es JSON complejo, lo envuelve en un bloque de código fenced ` ```json `.
- Si es texto plano, lo retorna sin cambios.
- Convierte links Markdown `[label](url)` en `<a href="...">` con estilo azul.
- Sustituye `https://tu_erp/` por la URL real del ERP (leída de `site_config.erp_url` o variable de entorno `ERP_URL`).
- Envuelve texto entre comillas dobles con `<span style="color:black">` para resaltado visual.

### Headers HTTP (`http_headers.py`)

`build_headers(cf_client_id, cf_client_secret, content_type)` construye el diccionario de headers:

- `Content-Type`: `application/json` por defecto (vacío para GET).
- `User-Agent`: simula Chrome 120 en Windows para mayor compatibilidad con proxies.
- `CF-Access-Client-Id` y `CF-Access-Client-Secret`: solo se añaden si **ambos** valores están presentes.

### Excepciones (`chat_exceptions.py`)

| Clase | Descripción |
|---|---|
| `ChatError` | Excepción base para errores del módulo ai_chat. |
| `FormattedHTTPException` | Formatea respuestas de error HTTP/JSON en texto legible. Soporta el patrón `"417 - {json}"` devuelto por n8n. |

---

## Módulo: Plan General Contable Español

**Fichero:** `martisolutions/charts/es_plan_general_contable.json`

Plan de cuentas basado en el **Plan General Contable de España (PGC)**, compatible con el importador de `chart_of_accounts` de ERPNext.

- `country_code`: `es`
- `name`: `Spain Plan General Contable (PGC)`
- Estructura jerárquica completa con números de cuenta (grupos 1-9).

Durante la instalación (`after_install`), el fichero se copia automáticamente a:
```
erpnext/accounts/doctype/account/chart_of_accounts/verified/
```
Quedando disponible en el selector de "Plan de Cuentas" al crear una empresa española en ERPNext.

---

## Hooks y ciclo de vida

Definidos en `hooks.py`:

| Hook | Función | Descripción |
|---|---|---|
| `after_install` | `martisolutions.martisolutions.utils.after_install` | Compila traducciones, copia el PGC, crea `Martisolutions Settings`, limpia caché. |
| `before_migrate` | `martisolutions.martisolutions.utils.before_migrate` | Recompila traducciones antes de cada migración. |
| `after_migrate` | `martisolutions.martisolutions.utils.after_migrate` | Verifica/crea `Martisolutions Settings`, limpia caché. |
| `app_include_js` | `/assets/martisolutions/js/ai_chat_widget.js` | Carga el widget de chat en todas las páginas del desk. |

---

## Configuración

### Pasos iniciales

1. Instalar la app y ejecutar `bench migrate`.
2. En el desk de Frappe, ir a **Martisolutions Settings**.
3. Configurar:
   - **URL del Webhook de IA**: URL del workflow n8n (ej. `https://n8n.example.com/webhook/abc123`).
   - **CF-Access-Client-Id** y **CF-Access-Client-Secret**: credenciales de Cloudflare Access (si el webhook está protegido).

### Parámetros opcionales de `site_config.json`

| Clave | Tipo | Descripción |
|---|---|---|
| `martisolutions_n8n_use_test` | bool | Si `true`, todas las llamadas usan el endpoint `/webhook-test/` de n8n. |
| `martisolutions_n8n_default_user_id` | string | User ID por defecto cuando no hay sesión activa. |
| `erp_url` | string | URL base del ERP para sustituir links relativos en respuestas del webhook. |

---

## Modo Debug

Activa el checkbox **Modo Debug** en **Martisolutions Settings** para obtener trazas detalladas de cada petición al webhook.

### Qué se registra

Cuando está activo, antes de cada llamada HTTP se genera una entrada con:

```json
{
  "method": "POST",
  "url": "https://n8n.example.com/webhook/abc123",
  "user_id": "usuario@empresa.com",
  "session_id": "sess_xyz",
  "message": "texto del mensaje",
  "attachments_count": 0,
  "payload_size": 248,
  "headers": ["Content-Type", "User-Agent", "CF-Access-Client-Id", "CF-Access-Client-Secret", "Content-Length"]
}
```

> Los **valores** de `CF-Access-Client-Id` y `CF-Access-Client-Secret` **nunca** se registran, solo sus nombres.

### Dónde ver los logs

- **Consola del servidor**: salida `stdout` del proceso bench (`bench start` o `bench serve`).
- **Fichero de log**: `frappe-bench/sites/<site>/logs/worker.log` (prefijo `[martisolutions.debug]`).

---

## Traducciones

La app incluye traducciones al **español (es)** para todas las etiquetas y mensajes del módulo.

- Ficheros fuente: `martisolutions/translations/`
- Ficheros compilados (`.mo`): `martisolutions/locale/es/LC_MESSAGES/`

Las traducciones se recompilan automáticamente en cada `bench migrate` (`before_migrate` hook).

Para recompilar manualmente:

```bash
bench --site <site> execute frappe.gettext.translate.compile_translations \
  --kwargs "{'target_app':'martisolutions','locale':'es','force':True}"
```

---

## Seguridad

### Credenciales

- Las credenciales de Cloudflare Access se almacenan como campos `Password` en Frappe, lo que implica **cifrado en base de datos** mediante la clave del site.
- Se leen con `doc.get_password(fieldname)` (descifrado automático en memoria, nunca en texto plano en disco).
- **No existe** ningún fallback a variables de entorno ni a `site_config.json` para las credenciales CF. Si no están configuradas en el DocType, la llamada falla con un error claro.

### Endpoint API

- El endpoint `send_message` acepta el parámetro `webhook_url` por compatibilidad de firma, pero **lo ignora completamente**. La URL siempre proviene de `Martisolutions Settings`. Esto previene ataques de Server-Side Request Forgery (SSRF) donde un cliente malicioso podría redirigir las llamadas a URLs arbitrarias.

### Logs

- En modo debug, los logs incluyen el texto del mensaje del usuario. Desactivar `debug_mode` en producción si los mensajes contienen información sensible.
- Los valores de headers de autenticación nunca aparecen en logs, solo sus nombres.

---

## Contribución

```bash
cd apps/martisolutions
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade

### License

mpl-2.0
\nInitial commit by Marti Solutions
