"""Unit tests for Pydantic schemas, prompt versions, retry logic, and eval metrics."""

import pytest
from pydantic import ValidationError

from eval.metrics import items_equal, normalize_date, normalize_number, normalize_text, score_prediction
from src.extractor import extract_invoice
from src.llm_client import LLMResult
from src.prompts import build_extraction_prompt
from src.schemas import InvoiceData


def test_invoice_schema_validates_iso_date_and_non_negative_amounts() -> None:
    valid = InvoiceData(vendor="Test A.Ş.", date="2026-12-18", total_amount=150.5)
    assert valid.date == "2026-12-18"

    with pytest.raises(ValidationError):
        InvoiceData(vendor="Test A.Ş.", date="18.12.2026")

    with pytest.raises(ValidationError):
        InvoiceData(vendor="Test A.Ş.", total_amount=-10.0)


def test_eval_metrics_normalization_and_item_order() -> None:
    assert normalize_number("1.250,00 TL") == 1250.0
    assert normalize_number("840,50 ₺") == 840.5
    assert normalize_date("14.11.2026") == "2026-11-14"
    assert normalize_date("05/03/2026") == "2026-03-05"
    assert normalize_text("İZMİR  BİLİŞİM") == "izmir bilişim"

    pred_items = [
        {"name": "Kurulum", "quantity": 1, "unit_price": 500, "total": 500},
        {"name": "Lisans", "quantity": 2, "unit_price": 1000, "total": 2000},
    ]
    exp_items = [
        {"name": "lisans", "quantity": 2.0, "unit_price": 1000.0, "total": 2000.0},
        {"name": "kurulum", "quantity": 1.0, "unit_price": 500.0, "total": 500.0},
    ]
    assert items_equal(pred_items, exp_items)

    scores = score_prediction(
        {"vendor": "Vadi A.Ş.", "buyer": None, "invoice_no": None, "date": "2026-03-05", "items": pred_items, "tax_amount": 500.0, "total_amount": 3000.0},
        {"vendor": "vadi a.ş.", "buyer": None, "invoice_no": None, "date": "05.03.2026", "items": exp_items, "tax_amount": "500,00 TL", "total_amount": 3000},
    )
    assert all(scores.values())


def test_extract_invoice_retries_with_validation_feedback() -> None:
    calls = 0

    def mock_chat(messages, **_kwargs) -> LLMResult:
        nonlocal calls
        calls += 1
        if calls == 1:
            return LLMResult('{"vendor": "X", "date": "18.12.2026", "total_amount": 100}', "mock", 50, 20, 0.05, 400.0)
        assert "failed validation" in messages[-1]["content"]
        return LLMResult('{"vendor": "X", "date": "2026-12-18", "total_amount": 100.0}', "mock", 70, 20, 0.05, 400.0)

    out = extract_invoice("X 18.12.2026 100 TL", chat_fn=mock_chat)
    assert out.attempts == 2
    assert out.data.date == "2026-12-18"
    assert out.total_prompt_tokens == 120


def test_extract_invoice_rejects_empty_text() -> None:
    with pytest.raises(ValueError):
        extract_invoice("   ")


def test_prompt_versions_preserve_v1_and_add_v2_rules() -> None:
    sys_v1, _ = build_extraction_prompt("Fatura", version="v1")
    sys_v2, _ = build_extraction_prompt("Fatura", version="v2")
    assert "Never calculate" not in sys_v1
    assert "Never calculate" in sys_v2
