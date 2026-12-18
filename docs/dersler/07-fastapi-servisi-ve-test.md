# Adım 7: LLM'i API Olarak Sunmak (FastAPI ve `pytest` Testleri)

## Bu konu hangi problemi çözüyor?

Şimdiye kadar geliştirdiğimiz fatura bilgi çıkarıcı yalnızca terminalden Python betikleriyle çalıştırılabiliyor; ancak gerçek bir web uygulaması, muhasebe yazılımı veya başka bir mikroservis bu boru hattını HTTP üzerinden çağırıp hem düz metin hem de PDF dosyası göndermek ister. Ayrıca LLM, PDF okuyucu ve OCR gibi harici/yavaş bileşenler içeren bir API'yi her kod değişikliğinde canlı Ollama veya Gemini'ye istek atarak test etmek hem yavaş hem kırılgan olur. **FastAPI** ile Pydantic tabanlı, otomatik belgelenmiş (`OpenAPI/Swagger`) bir REST servisi kurmak ve **`pytest` + `TestClient` + `monkeypatch`** ile deterministik, milisaniyeler içinde çalışan otomatik testler yazmak projeyi prototipten yayına hazır yazılıma taşır.

## Temel kavramlar

- **FastAPI ve Pydantic Sözleşmesi (`Request / Response Models`):** FastAPI, Python tip ipuçlarını ve bizim Adım 3'te yazdığımız `InvoiceData` gibi Pydantic v2 modellerini doğrudan HTTP istek/yanıt şeması olarak kullanır. Geçersiz bir istek geldiğinde otomatik olarak `422 Unprocessable Entity` döndürür ve `/docs` adresinde etkileşimli Swagger arayüzü üretir.

- **Senkron (`def`) vs. Asenkron (`async def`) Uç Noktalar:** FastAPI'de `async def` bir uç nokta doğrudan ana olay döngüsünde (`event loop`) çalışır; içine `pdfplumber`, `RapidOCR` veya senkron `ollama.Client` gibi engelleyici (blocking) I/O ve CPU işleri koyarsan tüm sunucu diğer isteklere kilitlenir. Buna karşılık normal `def` ile tanımlanan uç noktaları FastAPI otomatik olarak ayrı bir iş parçacığı havuzunda (`threadpool`) çalıştırır; bu yüzden senkron LLM/OCR çağrıları için `def` kullanmak en güvenli ve resmi öneridir.

- **Dosya Yükleme (`UploadFile`) ve Hata Yönetimi (`HTTPException`):** PDF yükleme uç noktalarında FastAPI `UploadFile` (`python-multipart` paketi gerekir) kullanır; dosya içeriğini bellekte veya geçici dosyada verimli tutar. Desteklenmeyen dosya türü (PDF dışı yükleme), boş metin veya dosya boyutu aşımı gibi durumlarda `HTTPException(status_code=400/422)` fırlatarak istemciye net JSON hata mesajı döndürülür.

- **`TestClient` ile Sunucusuz API Testi:** FastAPI'nin `httpx` tabanlı `TestClient(app)` aracı, gerçek bir ağ portu açmadan (`uvicorn` başlatmadan) `GET /health`, `POST /extract/text` ve `POST /extract/pdf` uç noktalarına sahte HTTP istekleri göndermemizi sağlar. Böylece CI/CD ortamında bile tüm API akışı hızlı ve izole biçimde test edilir.

- **Dış Bağımlılıkları Taklit Etme (`pytest` `monkeypatch`):** Birim ve API testlerinde canlı Ollama veya Gemini API'sine bağlanmak testi hem yavaşlatır hem de internet/GPU durumuna bağımlı kılar. `pytest`'in yerleşik `monkeypatch` fixture'ı ile `extract_invoice` veya `chat_messages` fonksiyonlarını test süresince sahte (mock) yanıt döndüren fonksiyonlarla değiştiririz; test bittiğinde `pytest` her şeyi otomatik geri alır.

## Günlük hayattan benzetme

Şimdiye kadar mutfakta çok iyi yemek yapan bir aşçın (`src/extractor.py` + `src/pdf_reader.py`) vardı ama müşteriler mutfağa doğrudan giremiyordu. **FastAPI**, restoranın düzenli **sipariş bankosu ve menüsüdür** (`/docs`): müşteriden siparişi (metin veya PDF) standart bir fişle alır, hatalı siparişi kapıda nazikçe reddeder (`HTTPException`) ve tabağı standart sunumla (`InvoiceData` JSON) teslim eder. **`pytest` + `monkeypatch`** ise restoran açılmadan önce gerçek ocak yakmadan yapılan **servis provasıdır**: garsonun sipariş fişini doğru okuyup doğru masaya götürdüğünü saniyeler içinde ve sıfır maliyetle test eder.

## Minimal örnek

```python
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI(title="Invoice Extractor API")


class TextRequest(BaseModel):
    text: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/echo")
def echo(req: TextRequest) -> dict[str, int]:
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Text must not be empty")
    return {"length": len(req.text)}


assert TestClient(app).get("/health").json() == {"status": "ok"}
```

## Bu projede nerede kullanacağız?

- **Adım 7 (Şimdi):** `src/api.py` içinde `GET /health`, `POST /extract/text` ve `POST /extract/pdf` uç noktalarını kuracağız; mevcut `InvoiceData`, `extract_invoice`, `extract_invoice_gemini` ve `read_pdf_text` modüllerimizi doğrudan API'ye bağlayacağız.
- **Adım 7 (Testler):** `tests/` klasöründe `pytest` ile şema/normalizasyon birim testlerini, retry döngüsü testlerini ve `TestClient` + `monkeypatch` ile tüm FastAPI uç noktalarının (başarılı metin/PDF, geçersiz dosya tipi, boş metin, sağlayıcı seçimi) otomatik testlerini yazıp çalıştıracağız.
- **Adım 8 (Docker):** `uvicorn src.api:app --host 0.0.0.0 --port 8000` komutunu Dockerfile içine koyarak servisi konteynerleştireceğiz.

## Sık yapılan hatalar ve tuzaklar

- **Engelleyici (`blocking`) LLM/PDF çağrısını `async def` içine koymak:** `ollama.Client` veya `pdfplumber` `await` desteklemediği için `async def` içinde çağrılırsa event loop'u dondurur; bu uç noktalar normal `def` olarak yazılmalıdır.
- **`python-multipart` kurmayı unutmak:** FastAPI'de `UploadFile` kullanan bir uç nokta tanımlandığında `python-multipart` kurulu değilse uygulama başlarken `RuntimeError` verir.
- **Testlerde canlı LLM çağırmak:** `pytest` içinde canlı Ollama/Gemini çağrısı yapmak testleri dakikalarca uzatır, ücretsiz API kotasını tüketir ve deterministik olmayan hatalara yol açar; birim/API testlerinde her zaman `monkeypatch` veya enjekte edilebilir `chat_fn` kullanılmalıdır.
- **Dosya boyutu ve uzantı kontrolü yapmamak:** PDF yerine rastgele bir dosya veya bozuk bayt dizisi yüklendiğinde ham `500 Internal Server Error` yerine kontrollü `400`/`422` HTTP hatası döndürmek gerekir.

## Mülakatta sorulabilecek 3 soru

1. **FastAPI'de `def` ile `async def` arasındaki temel fark nedir; senkron bir LLM istemcisi çağırırken hangisini seçersin?**
   *Cevap:* `async def` ana event loop üzerinde çalışır ve yalnızca `await` ile asenkron kütüphaneler çağrıldığında bloklamadan eşzamanlılık sağlar. Senkron `ollama.Client`, `pdfplumber` veya `RapidOCR` gibi engelleyici kodlar `async def` içinde çalıştırılırsa event loop kilitlenir; bu nedenle FastAPI'nin otomatik threadpool'a aldığı normal `def` tercih edilir.

2. **LLM tabanlı bir FastAPI servisini `pytest` ile nasıl güvenilir ve hızlı test edersin?**
   *Cevap:* `fastapi.testclient.TestClient` ile sunucu ayağa kaldırmadan HTTP katmanı test edilir; LLM çağrıları ise `monkeypatch` veya bağımlılık enjeksiyonu (`chat_fn`) ile sahte yanıt döndürecek şekilde taklit edilir. Böylece şema doğrulama, hata kodları (`400`/`422`), retry akışı ve PDF yükleme mantığı milisaniyeler içinde deterministik olarak doğrulanır; gerçek LLM kalitesi ise ayrı `eval/` setiyle ölçülür.

3. **Bir PDF yükleme uç noktasında (`POST /extract/pdf`) hangi hata durumlarını ele alırsın?**
   *Cevap:* Geçersiz içerik türü/uzantı (`400`), boş veya okunamayan/bozuk PDF (`400`/`422`), çıkarılan metnin boş olması (`422`), aşırı büyük dosya yüklemesi (`413`) ve LLM sağlayıcısına erişilememesi veya doğrulama hatası (`502`/`503`) durumlarını anlamlı `HTTPException` kodları ve temiz hata mesajlarıyla yönetirim.

## Kaynaklar

- [FastAPI Resmi Dokümantasyonu — Request Files (`UploadFile`)](https://fastapi.tiangolo.com/tutorial/request-files/)
- [FastAPI Resmi Dokümantasyonu — Testing (`TestClient`)](https://fastapi.tiangolo.com/tutorial/testing/)
- [FastAPI Resmi Dokümantasyonu — Concurrency (`def` vs `async def`)](https://fastapi.tiangolo.com/async/)
- [pytest Resmi Dokümantasyonu — `monkeypatch` Fixture](https://docs.pytest.org/en/stable/how-to/monkeypatch.html)
- [Uvicorn Resmi Dokümantasyonu](https://www.uvicorn.org/)
