"""FastAPI service exposing Turkish invoice extraction for raw text and PDF uploads."""

import io
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from src.extractor import ExtractionOutput, extract_invoice
from src.gemini_client import DEFAULT_GEMINI_MODEL, extract_invoice_gemini
from src.llm_client import DEFAULT_MODEL
from src.pdf_reader import read_pdf_text
from src.schemas import InvoiceData

MAX_PDF_BYTES = 10 * 1024 * 1024  # 10 MB upload limit

app = FastAPI(
    title="Turkish Invoice Information Extractor",
    version="0.1.0",
    description="Extracts validated JSON fields from Turkish invoice text or PDF files.",
)


class TextExtractRequest(BaseModel):
    """Request body for extracting invoice fields from plain text."""

    text: str = Field(description="Raw Turkish invoice text")
    provider: Literal["ollama", "gemini"] = Field(default="ollama")
    model: str | None = Field(default=None)
    prompt_version: Literal["v1", "v2"] = Field(default="v2")


class ExtractResponse(BaseModel):
    """Standard extraction response wrapping validated InvoiceData and metadata."""

    data: InvoiceData
    provider: str
    model: str
    attempts: int
    duration_sec: float


class PDFExtractResponse(ExtractResponse):
    """Extraction response extended with PDF reading and OCR metadata."""

    pdf_method: str
    page_count: int
    ocr_pages: int


def _run_extraction(
    invoice_text: str,
    provider: Literal["ollama", "gemini"],
    model: str | None,
    prompt_version: Literal["v1", "v2"],
) -> ExtractionOutput:
    """Dispatch extraction to the requested provider and translate runtime errors to HTTP 502."""
    try:
        if provider == "gemini":
            return extract_invoice_gemini(
                invoice_text,
                model=model or DEFAULT_GEMINI_MODEL,
                prompt_version=prompt_version,
            )
        return extract_invoice(
            invoice_text,
            model=model or DEFAULT_MODEL,
            prompt_version=prompt_version,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"LLM provider error: {exc}") from exc


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check endpoint."""
    return {"status": "ok", "default_model": DEFAULT_MODEL}


@app.post(
    "/extract/text",
    response_model=ExtractResponse,
    responses={
        400: {"description": "Empty or invalid invoice text"},
        502: {"description": "Upstream LLM provider error"},
    },
)
def extract_from_text(req: TextExtractRequest) -> ExtractResponse:
    """Extract structured invoice data from plain text (runs in FastAPI threadpool)."""
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Invoice text must not be empty")
    out = _run_extraction(req.text, req.provider, req.model, req.prompt_version)
    return ExtractResponse(
        data=out.data,
        provider=req.provider,
        model=out.model,
        attempts=out.attempts,
        duration_sec=round(out.total_duration_sec, 3),
    )


@app.post(
    "/extract/pdf",
    response_model=PDFExtractResponse,
    responses={
        400: {"description": "Unsupported file type, empty upload, or unreadable PDF"},
        413: {"description": "PDF exceeds 10 MB upload limit"},
        422: {"description": "No readable text found in PDF"},
        502: {"description": "Upstream LLM provider error"},
    },
)
def extract_from_pdf(
    file: UploadFile = File(...),
    provider: Literal["ollama", "gemini"] = Query(default="ollama"),
    model: str | None = Query(default=None),
    prompt_version: Literal["v1", "v2"] = Query(default="v2"),
    enable_ocr: bool = Query(default=True),
) -> PDFExtractResponse:
    """Extract structured invoice data from an uploaded digital or scanned PDF."""
    filename = (file.filename or "").lower()
    if not filename.endswith(".pdf") and file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    raw_bytes = file.file.read(MAX_PDF_BYTES + 1)
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded PDF file is empty")
    if len(raw_bytes) > MAX_PDF_BYTES:
        raise HTTPException(status_code=413, detail="PDF file exceeds 10 MB limit")

    try:
        pdf_res = read_pdf_text(io.BytesIO(raw_bytes), enable_ocr=enable_ocr)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to read PDF: {exc}") from exc

    if not pdf_res.text.strip():
        raise HTTPException(status_code=422, detail="No readable text found in PDF")

    out = _run_extraction(pdf_res.text, provider, model, prompt_version)
    return PDFExtractResponse(
        data=out.data,
        provider=provider,
        model=out.model,
        attempts=out.attempts,
        duration_sec=round(out.total_duration_sec, 3),
        pdf_method=pdf_res.method,
        page_count=pdf_res.page_count,
        ocr_pages=pdf_res.ocr_pages,
    )
