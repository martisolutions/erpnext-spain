import json
import re
from typing import Any


class ChatError(Exception):
    """Base exception for ai_chat errors."""
    pass


class FormattedHTTPException(ChatError):
    """Format HTTP/JSON error payloads into a readable string.

    Usage:
        msg = FormattedHTTPException.format_response(response)

    `response` may be a string like '417 - {"exception":...}' or a dict.
    """

    @staticmethod
    def format_response(response: Any) -> str:
        status = None
        body_obj = None

        # If string, try to split leading status (e.g. '417 - {...}')
        if isinstance(response, str):
            s = response.strip()
            m = re.match(r'^(\d{3})\s*-\s*(\{.*)$', s, re.S)
            if m:
                status = m.group(1)
                try:
                    body_obj = json.loads(m.group(2))
                except Exception:
                    body_obj = m.group(2)
            else:
                # try parse whole string as JSON
                try:
                    body_obj = json.loads(s)
                except Exception:
                    return s

        # If already a dict-like object
        if body_obj is None and isinstance(response, dict):
            body_obj = response

        # If still a string, return as-is
        if isinstance(body_obj, str):
            return body_obj

        if not isinstance(body_obj, dict):
            return str(body_obj)

        # Extract useful fields
        exc_text = body_obj.get('exception') or ''
        exc_type = body_obj.get('exc_type') or ''

        # 'exc' often contains a list with traceback strings
        exc_detail = ''
        exc_field = body_obj.get('exc')
        if isinstance(exc_field, list):
            exc_detail = "\n".join(exc_field)
        elif isinstance(exc_field, str):
            exc_detail = exc_field

        # Try to extract server message if present
        server_msg = ''
        for key in ('_server_messages', 'servermessages', 'server_messages', 'server_messages'):
            if key in body_obj:
                server_msg = body_obj.get(key)
                break
        if server_msg:
            try:
                # server_msg is often a JSON string list
                if isinstance(server_msg, str):
                    parsed = json.loads(server_msg)
                else:
                    parsed = server_msg
                if isinstance(parsed, list) and parsed:
                    first = parsed[0]
                    if isinstance(first, str):
                        try:
                            j = json.loads(first)
                            server_msg = j.get('message') or j.get('title') or str(j)
                        except Exception:
                            server_msg = first
                    elif isinstance(first, dict):
                        server_msg = first.get('message') or first.get('title') or str(first)
            except Exception:
                server_msg = str(server_msg)

        parts = []
        if status:
            parts.append(status)

        header = ''
        if exc_type:
            header = exc_type
        if exc_text:
            header = (header + ': ' + exc_text) if header else exc_text
        if header:
            parts.append(header)

        if server_msg:
            parts.append(server_msg)

        if exc_detail:
            parts.append('Traceback:')
            parts.append(exc_detail)

        return "\n".join(parts) if parts else json.dumps(body_obj, ensure_ascii=False)
