"""PDF text extraction with layout-aware native reading and optional OCR fallback."""

from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import pdfplumber


@dataclass(frozen=True)
class PDFReadResult:
    """Extracted PDF text along with page count and extraction method metadata."""

    text: str
    page_count: int
    method: str
    ocr_pages: int


def read_pdf_text(
    pdf_source: str | Path | BinaryIO,
    enable_ocr: bool = True,
    min_chars_per_page: int = 30,
    dpi: int = 200,
) -> PDFReadResult:
    """Extract text from a PDF using pdfplumber, optionally falling back to OCR."""
    pages_text: list[str] = []
    ocr_pages = 0

    with pdfplumber.open(pdf_source) as pdf:
        page_count = len(pdf.pages)
        for page in pdf.pages:
            text = (page.extract_text(layout=True) or "").strip()
            if len(text) < min_chars_per_page and enable_ocr:
                ocr_text = _ocr_page(page, dpi=dpi)
                if ocr_text:
                    text = ocr_text
                    ocr_pages += 1
            if text:
                pages_text.append(text)

    if ocr_pages == 0:
        method = "native"
    elif ocr_pages == page_count and page_count > 0:
        method = "ocr"
    else:
        method = "hybrid"

    return PDFReadResult(
        text="\n\n".join(pages_text),
        page_count=page_count,
        method=method,
        ocr_pages=ocr_pages,
    )


_ocr_engine = None


def _get_ocr_engine():
    """Lazily initialize RapidOCR so digital PDFs avoid ONNX startup overhead."""
    global _ocr_engine
    if _ocr_engine is None:
        from rapidocr_onnxruntime import RapidOCR

        _ocr_engine = RapidOCR()
    return _ocr_engine


def _ocr_page(page: pdfplumber.page.Page, dpi: int = 200) -> str:
    """Render a scanned PDF page to an image and run RapidOCR to recover text."""
    import numpy as np

    pil_image = page.to_image(resolution=dpi).original
    engine = _get_ocr_engine()
    result, _ = engine(np.array(pil_image))
    if not result:
        return ""
    return "\n".join(line[1] for line in result).strip()
