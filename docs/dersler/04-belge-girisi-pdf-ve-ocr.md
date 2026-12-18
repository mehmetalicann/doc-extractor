# Adım 4: Belge Girişi (PDF Metin Çıkarma ve Taranmış PDF için OCR)

## Bu konu hangi problemi çözüyor?

Şimdiye kadar fatura extractor'ımıza metni doğrudan Python string'i olarak verdik; ancak gerçek dünyada faturalar e-posta ekinde **PDF** olarak gelir. Üstelik her PDF aynı değildir: yazılımların doğrudan ürettiği **dijital PDF'lerde** metin katmanı hazırken, kâğıttan tarayıcı veya telefonla çekilip PDF'e dönüştürülen **taranmış PDF'lerde** metin katmanı hiç yoktur, yalnızca görüntü vardır. Doğru katmanı seçip metni okuma sırasını bozmadan (özellikle tablo ve kalem satırlarını koruyarak) çıkarmadan, LLM'e verecek temiz bir girdi elde edemeyiz.

## Temel kavramlar

- **Dijital PDF vs. Taranmış PDF (Digital-Born vs. Scanned PDF):** Dijital PDF dosyaları içinde karakter kodları, yazı tipleri ve $(x, y)$ koordinat bilgileri saklanır; bu nedenle doğrudan metin katmanından hatasız okunabilirler. Taranmış PDF'ler ise sayfa başına gömülü birer bitmap görüntüden ibarettir; standart metin çıkarıcılar bu dosyalarda boş string veya birkaç gürültülü karakter döndürür.

- **PDF Metin Çıkarma Kütüphaneleri (`pypdf`, `pdfplumber`, `PyMuPDF`):** `pypdf` hafif ve saf Python'dur ancak çok sütunlu fatura düzenlerinde okuma sırasını karıştırabilir. `pdfplumber` (MIT lisansı, `pdfminer.six` tabanlı) her karakterin $(x, y)$ koordinatını ve tablo çizgilerini inceleyerek fatura kalem tablolarını düzenli çıkarmada çok güçlüdür. `PyMuPDF` (`fitz`, C tabanlı, AGPL-3.0 lisansı) ise çok hızlıdır ve gerektiğinde sayfaları doğrudan piksel görüntüsüne (`Pixmap`) dönüştürebilir.

- **Optik Karakter Tanıma (OCR - Optical Character Recognition):** Görüntü pikselleri içindeki harf ve rakamları tespit edip makine tarafından okunabilir metne çeviren yöntemdir. `Tesseract` (`pytesseract`) geleneksel ve temiz belgelerde başarılıdır ancak Windows'ta harici `.exe` ve dil paketi kurulumu ister; `EasyOCR` ise büyük PyTorch bağımlılıkları çeker. `RapidOCR` (`rapidocr-onnxruntime`) ONNX Runtime üzerinde çalıştığı için harici sistem kurulumu gerektirmeden yalnızca `pip` ile `.venv` içine kurulabilir ve CPU'da hızlı çalışır.

- **Çözünürlük (DPI) ve Görüntü Kalitesi:** Taranmış bir PDF sayfasını OCR'a vermeden önce yeterince net bir raster görüntüye çevirmek gerekir; genelde **200–300 DPI** aralığı Türkçe faturalardaki `ğ, ş, ı, ö, ü, ç` harfleri ile virgül/nokta ayrımını (`1.250,00` vs `1.250.00`) korumak için idealdir. Çok düşük DPI (`72`) küçük puntolu kalem rakamlarını bozar, aşırı yüksek DPI (`600+`) ise belleği ve OCR süresini gereksiz yere büyütür.

- **Hibrit Çıkarım ve Yedek Strateji (Hybrid Extraction & Fallback):** Üretim sistemlerinde her PDF'e doğrudan ağır OCR çalıştırmak hem yavaş hem de dijital PDF'te hata riski ekleyen bir yaklaşımdır. Bunun yerine önce hızlı dijital metin çıkarma (`pdfplumber`) denenir; yalnızca çıkarılan metin boşsa veya anlamlı karakter eşiğinin (ör. sayfa başına < 30 karakter) altındaysa sayfa görüntüye çevrilip OCR motoruna yönlendirilir.

## Günlük hayattan benzetme

Elinde iki tür belge olduğunu düşün: biri **Word'den çıktı alınmış dijital PDF**, diğeri **fotokopisi çekilip fotoğrafı atılmış taranmış PDF**. Dijital PDF, bilgisayarda `Ctrl+C / Ctrl+V` yapabildiğin bir belge gibidir (`pdfplumber` ile doğrudan harfleri kopyalarız). Taranmış PDF ise metni düz bir resme dönüşmüş kâğıt gibidir; fareyle metni seçemezsin. Bu durumda önce gözlerinle resmi okuyup metni tek tek yazıya dökmen (`OCR`) gerekir — üstelik elindeki kâğıdın yazısı net ve büyük çekilmişse (`300 DPI`), `8` ile `B` veya `,` ile `.` işaretini karıştırmazsın.

## Minimal örnek

```python
import pdfplumber


def extract_pdf_text(pdf_path: str) -> str:
    """Extract native text page by page using layout-aware pdfplumber."""
    pages_text: list[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        for index, page in enumerate(pdf.pages, start=1):
            text = (page.extract_text(layout=True) or "").strip()
            pages_text.append(f"--- Sayfa {index} ---\n{text}")
    return "\n\n".join(pages_text)


if __name__ == "__main__":
    print(extract_pdf_text("sample_invoice.pdf"))
```

## Bu projede nerede kullanacağız?

- **Adım 4 (Şimdi):** `src/pdf_reader.py` modülünü kuracağız; dijital PDF'ler için `pdfplumber` (sayfa ve düzen/tablo dostu `extract_text`), metin katmanı olmayan taranmış PDF'ler için ise isteğe bağlı/otomatik **OCR** (`pypdfium2` + `rapidocr-onnxruntime` gibi sistem bağımlılıksız `.venv` içi bir hat veya opsiyonel OCR sağlayıcısı) desteği ekleyeceğiz.
- **Adım 4 Testi:** Gerçek veri yasağına uyarak kodla sentetik Türkçe fatura PDF'leri (hem dijital metinli hem de görüntüye dönüştürülmüş "taranmış" sentetik PDF) üretip `PDF -> metin -> extract_invoice() -> InvoiceData` boru hattını uçtan uca çalıştıracağız.
- **Adım 7 (FastAPI):** API'ye dosya yükleme (`POST /extract/pdf`) uç noktasını bağlarken doğrudan `src/pdf_reader.py` modülünü çağıracağız.

## Sık yapılan hatalar ve tuzaklar

- **Her PDF'te metin katmanı olduğunu varsaymak:** `page.extract_text()` boş döndüğünde bunu hata yakalamadan LLM'e göndermek boş/halüsinasyonlu JSON üretir; mutlaka karakter sayısı eşiğiyle taranmış PDF tespiti yapılmalıdır.
- **Fatura tablolarında okuma sırasının bozulması:** `layout=False` veya koordinat farkındalığı zayıf araçlar, sol sütundaki ürün adlarını birleştirip sağ sütundaki fiyatları ayrı bir blok olarak aşağıya atabilir; `pdfplumber` içinde `layout=True` veya tablo çıkarımı düzeni korur.
- **OCR'da Türkçe sayı ve noktalama hataları:** Düşük çözünürlükte OCR motoru `1.250,00` tutarındaki virgülü noktaya çevirebilir veya `İ`/`I` harflerini karıştırabilir; bu yüzden 200–300 DPI render almak ve sonrasında LLM + Pydantic katmanına göndermek önemlidir.
- **Windows'ta harici sistem kurulumuna bağımlı kalmak:** `pytesseract` + `pdf2image` kullanmak için sistem PATH'ine hem Tesseract `.exe` hem Poppler kurmak gerekir; konteyner/Docker ve `.venv` taşınabilirliği için harici binary istemeyen paketler (`pdfplumber`, `pypdfium2`, `rapidocr-onnxruntime`) büyük kolaylık sağlar.

## Mülakatta sorulabilecek 3 soru

1. **Dijital bir PDF ile taranmış bir PDF'i programatik olarak nasıl ayırt edersin ve neden doğrudan tüm PDF'lere OCR uygulamayız?**
   *Cevap:* Önce native PDF çıkarıcı (`pdfplumber` veya `PyMuPDF`) ile sayfadaki metin uzunluğunu kontrol ederiz; metin yoksa veya anlamlı karakter eşiğinin altındaysa sayfa taranmış kabul edilip OCR'a yönlendirilir. Tüm PDF'lere OCR uygulamak hem işlem süresini ve CPU/bellek maliyetini katlar hem de dijital PDF'teki %100 kesin karakterleri gereksiz OCR gürültüsüne maruz bırakır.

2. **Fatura gibi çok sütunlu ve tablolu belgelerde `pypdf`, `pdfplumber` ve `PyMuPDF` arasında nasıl seçim yaparsın?**
   *Cevap:* `pypdf` sayfa birleştirme/bölme için iyidir ama karmaşık fatura tablolarında sütun sırasını bozabilir. `pdfplumber` her karakterin $(x, y)$ koordinatını ve çizgileri izleyerek satır-sütun yapısını en temiz çıkaran MIT lisanslı araçtır; yüksek hız veya sayfa render'ı ön plandaysa `PyMuPDF` (AGPL-3.0 lisansına dikkat edilerek) veya `pypdfium2` tercih edilir.

3. **OCR çıktısını doğrudan Regex ile ayrıştırmak yerine neden ardından LLM'e veriyoruz?**
   *Cevap:* Farklı firmaların fatura şablonları, sütun adları ve OCR'dan gelen küçük yazım kaymaları sabit Regex kurallarını kolayca kırar. LLM ise bağlama bakarak "Sayın ..." bloğunun alıcı, üstteki unvanın satıcı olduğunu anlar ve ufak OCR gürültülerini tolere ederek Pydantic şemasına eşleyebilir.

## Kaynaklar

- [PyMuPDF Resmi Dokümantasyonu — OCR ve Metin Çıkarma](https://pymupdf.readthedocs.io/en/latest/recipes-ocr.html)
- [pdfplumber Resmi Deposu ve Dokümantasyonu](https://github.com/jsvine/pdfplumber)
- [RapidOCR Resmi Deposu (`rapidocr-onnxruntime`)](https://github.com/RapidAI/RapidOCR)
- [pypdf Resmi Dokümantasyonu](https://pypdf.readthedocs.io/en/stable/)
