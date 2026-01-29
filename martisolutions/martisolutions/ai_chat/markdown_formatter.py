import json
import re
import os
import frappe
from typing import Any


class MarkdownFormatter:
    """Convert webhook responses (strings/json) into a Markdown-friendly string.

    Behavior:
    - If input is valid JSON and contains a simple `text`/`message`/`answer` field, return that.
    - Otherwise, pretty-print the JSON inside a fenced code block with language `json`.
    - If input is plain text, return it unchanged.
    """

    SIMPLE_KEYS = ("text", "message", "answer", "output")

    @classmethod
    def _format_links(cls, s: str, erp_url: str) -> str:
        def _md_repl(m):
            label = m.group(1).strip()
            url = m.group(2).replace("https://tu_erp/", erp_url)
            # Use single quotes for HTML attributes to avoid conflict with _wrap_quotes
            return f"\n<strong><a href='{url}' style='color:blue'>{label}</a></strong>\n"

        # Handle markdown links [label](url)
        return re.sub(r'\[([^\]]+)\]\((https?://[^\s"\']+)\)', _md_repl, s)

    @classmethod
    def _wrap_quotes(cls, s: str) -> str:
        # Match double quotes that are NOT inside an HTML tag attribute
        # We look for quotes and check they aren't followed by a '>' without an opening '<'
        return re.sub(r'"([^"<>]+)"(?![^<]*>)', r'<span style="color:black">"\1"</span>', s)

    @classmethod
    def format(cls, text: str) -> str:
        if not isinstance(text, str):
            try:
                text = str(text)
            except Exception:
                return ""

        # load site config to replace placeholder ERP url
        try:
            site_conf = frappe.get_site_config() or {}
        except Exception:
            site_conf = {}
        erp_url = site_conf.get("erp_url") or os.environ.get("ERP_URL") or "https://tu_erp/"

        try:
            parsed = json.loads(text)
        except Exception:
            # plain text
            formatted = cls._format_links(text, erp_url)
            return cls._wrap_quotes(formatted)

        # JSON response
        def _process_value(val):
            if isinstance(val, str):
                formatted = cls._format_links(val, erp_url)
                return cls._wrap_quotes(formatted)
            if isinstance(val, dict):
                return {k: _process_value(v) for k, v in val.items()}
            if isinstance(val, list):
                return [_process_value(v) for v in val]
            return val

        if isinstance(parsed, dict):
            # Try simple keys first
            for key in cls.SIMPLE_KEYS:
                if key in parsed and isinstance(parsed[key], (str, int, float)):
                    return str(_process_value(str(parsed[key])))

            # Try nested output
            out = parsed.get("output")
            if isinstance(out, dict):
                for key in ("text", "message", "answer"):
                    if key in out and isinstance(out[key], (str, int, float)):
                        return str(_process_value(str(out[key])))

        # Fallback to pretty JSON code block
        try:
            # Process values inside JSON before stringifying (ERP URL replacement only)
            def _replace_erp_only(obj):
                if isinstance(obj, str):
                    return obj.replace("https://tu_erp/", erp_url)
                if isinstance(obj, dict):
                    return {k: _replace_erp_only(v) for k, v in obj.items()}
                if isinstance(obj, list):
                    return [_replace_erp_only(v) for v in obj]
                return obj
            
            pretty = json.dumps(_replace_erp_only(parsed), indent=2, ensure_ascii=False)
            return f"```json\n{pretty}\n```"
        except Exception:
            return str(parsed)
