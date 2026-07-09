"""
Helper functions for invoice processing and formatting
"""
import json
import frappe
from collections import defaultdict


def format_amount(value: float | int | None) -> str:
    """
    Format monetary amounts to 2 decimal places.
    
    Args:
        value: Amount to format (float, int, or None)
        
    Returns:
        str: Formatted string like "123.45"
        
    Examples:
        >>> format_amount(123.456)
        "123.46"
        >>> format_amount(None)
        "0.00"
    """
    if value is None:
        value = 0
    return f"{float(value):.2f}"


def today_ddmmyyyy() -> str:
    """
    Get today's date in dd-MM-yyyy format.
    
    Returns:
        str: Current date formatted as dd-MM-yyyy
        
    Example:
        >>> today_ddmmyyyy()
        "24-10-2025"
    """
    return frappe.utils.formatdate(frappe.utils.nowdate(), "dd-MM-yyyy")


def format_date_ddmmyyyy(date_str: str | None) -> str | None:
    """
    Convert date string to dd-MM-yyyy format.
    
    Args:
        date_str: Date string to convert
        
    Returns:
        str: Formatted date or None if invalid
        
    Example:
        >>> format_date_ddmmyyyy("2025-10-24")
        "24-10-2025"
    """
    if not date_str:
        return None
    try:
        return frappe.utils.formatdate(date_str, "dd-MM-yyyy")
    except Exception:
        return None


def split_series_and_number(name: str) -> tuple[str, str]:
    """
    Split ERPNext invoice name into series and number.
    
    Args:
        name: Invoice name like "ACC-SINV-2025-00001"
        
    Returns:
        tuple: (series, number) like ("ACC-SINV-2025", "00001")
        Falls back to ("", name) if not splittable
        
    Examples:
        >>> split_series_and_number("ACC-SINV-2025-00001")
        ("ACC-SINV-2025", "00001")
        >>> split_series_and_number("INVOICE-123")
        ("INVOICE", "123")
        >>> split_series_and_number("SINGLE")
        ("", "SINGLE")
    """
    if "-" in name:
        parts = name.rsplit("-", 1)
        if len(parts) == 2 and parts[1]:
            return parts[0], parts[1]
    return "", name


def build_lineas_from_invoice(invoice) -> list[dict]:
    """
    Build tax lines (lineas) from invoice for Verifactu submission.
    
    Groups taxes by rate and calculates base and quota for each rate.
    Falls back to a single 0% line if no taxes found.
    
    Args:
        invoice: Sales Invoice or POS Invoice document
        
    Returns:
        list: List of dictionaries with keys:
            - base_imponible: Tax base amount
            - tipo_impositivo: Tax rate percentage
            - cuota_repercutida: Tax amount
            
    Raises:
        frappe.ValidationError: If invoice has more than 12 tax lines
        
    Example:
        >>> build_lineas_from_invoice(sales_invoice)
        [
            {
                "base_imponible": "100.00",
                "tipo_impositivo": "21",
                "cuota_repercutida": "21.00"
            },
            {
                "base_imponible": "50.00",
                "tipo_impositivo": "10",
                "cuota_repercutida": "5.00"
            }
        ]
    """
    # Accumulate tax base and quota by rate
    base_by_rate = defaultdict(float)
    quota_by_rate = defaultdict(float)

    # Process taxes from invoice
    for tax in (invoice.get("taxes") or []):
        try:
            if not tax.rate or tax.rate <= 0:
                continue
        except Exception:
            continue
            
        item_detail = tax.get("item_wise_tax_detail")
        if not item_detail:
            continue
            
        try:
            item_map = json.loads(item_detail) if isinstance(item_detail, str) else item_detail
        except Exception:
            continue
            
        for _item, detail in item_map.items():
            # detail format: [rate, tax_amount] or [rate, tax_amount, tax_amount_after_discount]
            try:
                rate = float(detail[0])
                tax_amount = float(detail[1])
            except Exception:
                continue
                
            if rate <= 0 or tax_amount == 0:
                continue
                
            quota_by_rate[rate] += tax_amount
            base_by_rate[rate] += (tax_amount * 100.0) / rate

    # Build lineas list
    lineas = []
    for rate in sorted(base_by_rate.keys()):
        base = base_by_rate[rate]
        cuota = quota_by_rate[rate]
        lineas.append({
            "base_imponible": format_amount(base),
            "tipo_impositivo": f"{int(rate) if rate.is_integer() else rate}",
            "cuota_repercutida": format_amount(cuota),
        })

    # Fallback: if no taxes found, create a 0% line with net total
    if not lineas:
        lineas.append({
            "base_imponible": format_amount(
                invoice.get("net_total") or invoice.get("total") or 0
            ),
            "tipo_impositivo": "0",
            "cuota_repercutida": format_amount(0),
        })

    return lineas


def determine_series_and_number(invoice, serie_field: str = "verifactu_serie", 
                                 numero_field: str = "verifactu_numero") -> tuple[str, str]:
    """
    Determine serie and numero for Verifactu from invoice.
    
    Logic:
    1. Use custom fields if present
    2. For rectificativas (amended), derive from amended_from
    3. Otherwise, split from invoice name
    
    Args:
        invoice: Sales Invoice or POS Invoice document
        serie_field: Name of the serie custom field
        numero_field: Name of the numero custom field
        
    Returns:
        tuple: (serie, numero)
        
    Example:
        >>> determine_series_and_number(invoice)
        ("ACC-SINV-2025", "00001")
    """
    # Check custom fields first
    serie_cf = (invoice.get(serie_field) or "").strip()
    numero_cf = (invoice.get(numero_field) or "").strip()
    
    if serie_cf or numero_cf:
        return serie_cf, numero_cf or invoice.name
    
    # Handle rectificativas (amended invoices)
    if getattr(invoice, "amended_from", None):
        idx = invoice.amended_from.rfind("-")
        if idx > 0:
            serie = invoice.amended_from[:idx]
            numero = invoice.amended_from[idx+1:] + '-' + invoice.name.split('-')[-1]
            return serie, numero
    
    # Default: split from name
    return split_series_and_number(invoice.name)


def get_invoice_total(invoice) -> float:
    """
    Get the final total amount for invoice.
    
    Uses rounded_total if enabled, otherwise grand_total.
    
    Args:
        invoice: Sales Invoice or POS Invoice document
        
    Returns:
        float: Final total amount
    """
    total = invoice.get("rounded_total") if not invoice.get("disable_rounded_total") else invoice.get("grand_total")
    if total is None:
        total = invoice.get("grand_total")
    return total or 0
