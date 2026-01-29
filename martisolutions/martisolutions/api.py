import frappe

from .ai_chat.send_message import SendMessage


@frappe.whitelist(allow_guest=True)
def send_message(message, webhook_url=None, http_method='POST', use_test=None, user_id=None, session_id=None, attachments=None):
    """Thin wrapper that delegates to the ai_chat SendMessage class."""
    sender = SendMessage()
    return sender.send(message, webhook_url=webhook_url, http_method=http_method, use_test=use_test, user_id=user_id, session_id=session_id, attachments=attachments)
