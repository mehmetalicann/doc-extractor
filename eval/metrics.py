"""Normalization and field-level accuracy metrics for invoice extraction evals."""

from datetime import datetime
import re
from typing import Any

FIELDS = ("vendor", "buyer", "invoice_no", "date", "items", "tax_amount", "total_amount")
DATE_PATTERNS = ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y")


def normalize_text(value: str | None) -> str | None:
    """Normalize Turkish text by handling İ/I casing and collapsing whitespace."""
    if value is None:
        return None
    cleaned = value.replace("İ", "i").replace("I", "ı").lower()
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or None


def normalize_number(value: str | int | float | None) -> float | None:
    """Convert Turkish currency strings like '1.250,00 TL' or numbers to float."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    cleaned = re.sub(r"[^\d,.-]", "", str(value))
    if not cleaned:
        return None
    if "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def normalize_date(value: str | None) -> str | None:
    """Normalize common Turkish date formats to ISO YYYY-MM-DD."""
    if value is None:
        return None
    raw = str(value).strip()
    for fmt in DATE_PATTERNS:
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return raw


def numbers_equal(pred: Any, exp: Any, tol: float = 0.01) -> bool:
    """Compare two numeric values after normalization with a small rounding tolerance."""
    p_num = normalize_number(pred)
    e_num = normalize_number(exp)
    if p_num is None and e_num is None:
        return True
    if p_num is None or e_num is None:
        return False
    return abs(p_num - e_num) <= tol


def _normalize_item(item: dict[str, Any]) -> tuple[str, float | None, float | None, float | None]:
    return (
        normalize_text(item.get("name")) or "",
        normalize_number(item.get("quantity")),
        normalize_number(item.get("unit_price")),
        normalize_number(item.get("total")),
    )


def _item_sort_key(item: tuple[str, float | None, float | None, float | None]) -> tuple[str, float, float, float]:
    return (
        item[0],
        -1.0 if item[1] is None else item[1],
        -1.0 if item[2] is None else item[2],
        -1.0 if item[3] is None else item[3],
    )


def items_equal(pred_items: list[dict[str, Any]] | None, exp_items: list[dict[str, Any]] | None) -> bool:
    """Compare two line-item lists order-insensitively with numeric tolerance."""
    p_list = sorted((_normalize_item(i) for i in (pred_items or [])), key=_item_sort_key)
    e_list = sorted((_normalize_item(i) for i in (exp_items or [])), key=_item_sort_key)
    if len(p_list) != len(e_list):
        return False
    for p_item, e_item in zip(p_list, e_list):
        if p_item[0] != e_item[0]:
            return False
        if not all(numbers_equal(p_item[k], e_item[k]) for k in (1, 2, 3)):
            return False
    return True


def score_prediction(predicted: dict[str, Any] | None, expected: dict[str, Any]) -> dict[str, bool]:
    """Return a per-field boolean accuracy map for all 7 invoice fields."""
    if predicted is None:
        return {field: False for field in FIELDS}

    return {
        "vendor": normalize_text(predicted.get("vendor")) == normalize_text(expected.get("vendor")),
        "buyer": normalize_text(predicted.get("buyer")) == normalize_text(expected.get("buyer")),
        "invoice_no": normalize_text(predicted.get("invoice_no")) == normalize_text(expected.get("invoice_no")),
        "date": normalize_date(predicted.get("date")) == normalize_date(expected.get("date")),
        "items": items_equal(predicted.get("items"), expected.get("items")),
        "tax_amount": numbers_equal(predicted.get("tax_amount"), expected.get("tax_amount")),
        "total_amount": numbers_equal(predicted.get("total_amount"), expected.get("total_amount")),
    }
