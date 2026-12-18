"""Generate synthetic digital and scanned Turkish invoice PDFs and test end-to-end extraction."""

from pathlib import Path
import tempfile

from fpdf import FPDF
import pdfplumber

from src.extractor import extract_invoice
from src.pdf_reader import read_pdf_text

INVOICE_LINES = [
    "SATICI: Kuzey Bilişim Teknolojileri A.Ş.",
    "ALICI: Akdeniz Gıda Ltd. Şti.",
    "FATURA NO: KBT-2026-0315 | TARİH: 18.12.2026",
    "--------------------------------------------------",
    "1) Veri Yedekleme Paketi - 2 Adet x 1.200,00 TL = 2.400,00 TL",
    "2) Teknik Destek Hizmeti - 1 Adet x 600,00 TL = 600,00 TL",
    "--------------------------------------------------",
    "Ara Toplam: 3.000,00 TL",
    "KDV (%20): 600,00 TL",
    "GENEL TOPLAM: 3.600,00 TL",
]


def create_digital_pdf(output_path: Path) -> None:
    """Create a synthetic digital-born PDF with Turkish UTF-8 characters."""
    pdf = FPDF()
    pdf.add_page()
    arial = Path(r"C:\Windows\Fonts\arial.ttf")
    if arial.exists():
        pdf.add_font("ArialTR", fname=str(arial))
        pdf.set_font("ArialTR", size=12)
    else:
        pdf.set_font("Helvetica", size=12)
    for line in INVOICE_LINES:
        pdf.cell(0, 9, text=line, new_x="LMARGIN", new_y="NEXT")
    pdf.output(str(output_path))


def create_scanned_pdf(digital_pdf: Path, scanned_pdf: Path, img_path: Path) -> None:
    """Render a digital PDF page to PNG and wrap it into an image-only PDF."""
    with pdfplumber.open(digital_pdf) as pdf:
        pdf.pages[0].to_image(resolution=200).save(str(img_path))
    pdf = FPDF()
    pdf.add_page()
    pdf.image(str(img_path), x=0, y=0, w=210)
    pdf.output(str(scanned_pdf))


def main() -> None:
    """Run read_pdf_text + extract_invoice on both digital and scanned PDFs."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        digital_path = tmp_dir / "digital_invoice.pdf"
        scanned_path = tmp_dir / "scanned_invoice.pdf"
        create_digital_pdf(digital_path)
        create_scanned_pdf(digital_path, scanned_path, tmp_dir / "page.png")

        for label, path in (("DIGITAL PDF", digital_path), ("SCANNED PDF", scanned_path)):
            pdf_res = read_pdf_text(path, enable_ocr=True)
            extracted = extract_invoice(pdf_res.text)
            print(f"\n=== {label} | method={pdf_res.method} | ocr_pages={pdf_res.ocr_pages} ===")
            print(extracted.data.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
