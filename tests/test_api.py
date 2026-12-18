"""FastAPI endpoint tests using TestClient and pytest monkeypatch (no live LLM calls)."""

from fastapi.testclient import TestClient
from fpdf import FPDF

from src.api import app
from src.extractor import ExtractionOutput
from src.schemas import InvoiceData, InvoiceItem

client = TestClient(app)


def _sample_extraction_output(model: str = "qwen2.5:7b") -> ExtractionOutput:
    return ExtractionOutput(
        data=InvoiceData(
            vendor="Test Yazılım A.Ş.",
            buyer="Örnek Müşteri Ltd.",
            invoice_no="TST-2026-001",
            date="2026-12-18",
            items=[InvoiceItem(name="Danışmanlık", quantity=1.0, unit_price=1000.0, total=1000.0)],
            tax_amount=200.0,
            total_amount=1200.0,
        ),
        attempts=1,
        total_prompt_tokens=300,
        total_output_tokens=90,
        total_duration_sec=1.25,
        model=model,
    )


def _make_sample_pdf_bytes() -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 10, text="SATICI: Test Yazilim A.S. | Fatura No: TST-2026-001 | Toplam: 1.200,00 TL")
    return bytes(pdf.output())


def test_health_endpoint() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_extract_text_ollama_success(monkeypatch) -> None:
    monkeypatch.setattr("src.api.extract_invoice", lambda *_a, **_kw: _sample_extraction_output())
    resp = client.post("/extract/text", json={"text": "SATICI: Test Yazılım A.Ş. Toplam: 1.200,00 TL"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["provider"] == "ollama"
    assert body["data"]["vendor"] == "Test Yazılım A.Ş."
    assert body["data"]["total_amount"] == 1200.0


def test_extract_text_empty_returns_400() -> None:
    resp = client.post("/extract/text", json={"text": "   "})
    assert resp.status_code == 400


def test_extract_text_gemini_provider(monkeypatch) -> None:
    monkeypatch.setattr(
        "src.api.extract_invoice_gemini",
        lambda *_a, **_kw: _sample_extraction_output(model="gemini-3.5-flash-lite"),
    )
    resp = client.post("/extract/text", json={"text": "Fatura metni", "provider": "gemini"})
    assert resp.status_code == 200
    assert resp.json()["provider"] == "gemini"
    assert resp.json()["model"] == "gemini-3.5-flash-lite"


def test_extract_pdf_success(monkeypatch) -> None:
    monkeypatch.setattr("src.api.extract_invoice", lambda *_a, **_kw: _sample_extraction_output())
    pdf_bytes = _make_sample_pdf_bytes()
    resp = client.post(
        "/extract/pdf",
        files={"file": ("invoice.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["pdf_method"] == "native"
    assert body["page_count"] == 1
    assert body["data"]["invoice_no"] == "TST-2026-001"


def test_extract_pdf_rejects_non_pdf() -> None:
    resp = client.post(
        "/extract/pdf",
        files={"file": ("notes.txt", b"not a pdf", "text/plain")},
    )
    assert resp.status_code == 400
