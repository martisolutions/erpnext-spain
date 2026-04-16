import frappe
import json
import os
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from urllib.parse import urlencode

from .http_headers import build_headers
from .chat_exceptions import ChatError, FormattedHTTPException
from .markdown_formatter import MarkdownFormatter


class SendMessage:
    def __init__(self, site_conf=None):
        self.site_conf = site_conf or frappe.get_site_config() or {}

    def _get_martisolutions_settings(self):
        """Get Martisolutions Settings document."""
        try:
            if frappe.db.exists("Martisolutions Settings"):
                return frappe.get_doc("Martisolutions Settings")
        except Exception:
            pass
        return None

    def _resolve_webhook(self, webhook_url=None, use_test_flag=False):
        """
        Resolve webhook URL from Martisolutions Settings only.
        """
        settings = self._get_martisolutions_settings()
        if settings and settings.ai_webhook_url:
            webhook = settings.ai_webhook_url
        else:
            webhook = None
        
        if webhook and 'webhook' in webhook:
            if use_test_flag:
                webhook = webhook.replace('/webhook/', '/webhook-test/')
                webhook = webhook.replace('/webhook ', '/webhook-test ')
                webhook = webhook.replace('/webhook?', '/webhook-test?')
            else:
                webhook = webhook.replace('/webhook-test/', '/webhook/')
                webhook = webhook.replace('/webhook-test ', '/webhook ')
                webhook = webhook.replace('/webhook-test?', '/webhook?')
        return webhook

    def _resolve_use_test(self, use_test):
        if use_test is None:
            return bool(self.site_conf.get("martisolutions_n8n_use_test"))
        return str(use_test).lower() in ("1", "true", "yes")

    def _resolve_user(self, explicit_user):
        try:
            session_user = getattr(frappe, 'session', None) and getattr(frappe.session, 'user', None)
        except Exception:
            session_user = None
        return explicit_user or session_user or os.environ.get("MARTISOLUTIONS_N8N_DEFAULT_USER_ID") or self.site_conf.get("martisolutions_n8n_default_user_id") or "Guest"

    def _resolve_cf_access_credentials(self, settings=None):
        """Resolve CF Access credentials only from encrypted settings fields."""
        if not settings:
            raise ChatError("Martisolutions Settings not found")

        try:
            cf_client_id = settings.get_password("cf_access_client_id")
            cf_client_secret = settings.get_password("cf_access_client_secret")
        except Exception as e:
            raise ChatError(f"Could not read CF Access credentials from settings: {e}")

        if not cf_client_id or not cf_client_secret:
            raise ChatError("CF Access credentials are required in Martisolutions Settings")

        return cf_client_id, cf_client_secret

    def _is_debug_enabled(self, settings=None):
        return bool(getattr(settings, "debug_mode", 0)) if settings else False

    def _debug_log(self, settings=None, payload=None):
        if not self._is_debug_enabled(settings):
            return

        try:
            payload_str = json.dumps(payload or {}, ensure_ascii=False, default=str)
        except Exception:
            payload_str = str(payload)

        message = f"[martisolutions.debug] webhook request: {payload_str}"
        print(message)
        frappe.logger().info(message)

    def send(self, message, webhook_url=None, http_method='POST', use_test=None, user_id=None, session_id=None, attachments=None):
        method = (http_method or 'POST').upper()
        use_test_flag = self._resolve_use_test(use_test)
        settings = self._get_martisolutions_settings()
        webhook = self._resolve_webhook(webhook_url, use_test_flag)

        if not webhook:
            raise ChatError("Webhook URL not configured in Martisolutions Settings")

        cf_client_id, cf_client_secret = self._resolve_cf_access_credentials(settings)

        user_id = self._resolve_user(user_id)
        
        # If attachments is a string, try to parse it
        if isinstance(attachments, str):
            try:
                attachments = json.loads(attachments)
            except Exception:
                pass

        try:
            if method == 'GET' and not attachments:
                sep = '&' if '?' in webhook else '?'
                full_url = webhook + sep + urlencode({'message': message, 'user_id': user_id, 'session_id': session_id})
                headers = build_headers(cf_client_id, cf_client_secret, content_type="")
                # remove Content-Type for GET
                headers.pop('Content-Type', None)
                self._debug_log(settings, {
                    "method": "GET",
                    "url": full_url,
                    "user_id": user_id,
                    "session_id": session_id,
                    "message": message,
                    "attachments_count": 0,
                    "headers": list(headers.keys()),
                })
                frappe.logger().info("martisolutions: calling webhook with GET and CF Access headers")
                req = Request(full_url, headers=headers)
            else:
                payload = {
                    "message": message, 
                    "user_id": user_id, 
                    "session_id": session_id,
                    "attachments": attachments
                }
                data = json.dumps(payload).encode('utf-8')
                headers = build_headers(cf_client_id, cf_client_secret)
                
                # Ensure Content-Length is set correctly for POST
                headers["Content-Length"] = str(len(data))
                self._debug_log(settings, {
                    "method": "POST",
                    "url": str(webhook),
                    "user_id": user_id,
                    "session_id": session_id,
                    "message": message,
                    "attachments_count": len(attachments) if attachments else 0,
                    "payload_size": len(data),
                    "headers": list(headers.keys()),
                })
                
                frappe.logger().info(f"martisolutions: calling webhook {webhook} with POST, attachments={len(attachments) if attachments else 0} bytes={len(data)}")
                req = Request(str(webhook), data=data, headers=headers, method='POST')

            resp = urlopen(req, timeout=60) # Increased timeout to 60s for large files
            resp_text = resp.read().decode('utf-8')
            try:
                md = MarkdownFormatter.format(resp_text)
            except Exception:
                md = resp_text
            frappe.logger().info(f"martisolutions: webhook response ok, len={len(resp_text)}")
            return {"status": "ok", "response": md}

        except HTTPError as e:
            try:
                body = e.read().decode('utf-8')
            except Exception:
                body = None
            frappe.logger().error(f"martisolutions: webhook HTTPError {e.code} body={body}")
            # Provide both raw body and formatted user-friendly message
            formatted = FormattedHTTPException.format_response(f"{e.code} - {body or ''}")
            return {"status": "error", "code": e.code, "msg": body, "formatted": formatted}
        except URLError as e:
            frappe.logger().error(f"martisolutions: webhook URLError {e}")
            formatted = FormattedHTTPException.format_response(str(e))
            return {"status": "error", "reason": str(e), "formatted": formatted}
        except Exception as e:
            frappe.logger().error(f"martisolutions: unexpected error sending webhook: {e}")
            formatted = FormattedHTTPException.format_response(str(e))
            return {"status": "error", "reason": str(e), "formatted": formatted}
