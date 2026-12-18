# İlerleme: Proje 1, Belge Bilgi Çıkarıcı

Hedef: Türkçe fatura metinlerinden/PDF'lerinden alanları (satıcı, alıcı, fatura no, tarih, kalemler, KDV, toplam) doğrulanmış JSON olarak çıkaran, ölçülmüş ve yayına hazır bir servis. Başarı ölçütü: eval setinde alan bazlı doğruluk ≥ %85.

- [x] Adım 0: Ortam kurulumu (Windows'ta proje klasörü, Python sanal ortamı `.venv`, Ollama for Windows, 8 GB VRAM'e uygun JSON'da iyi bir 7–8B modelin web'de araştırılıp seçilmesi, git)
      Konu: Yerel LLM çalıştırma, kuantizasyon, VRAM hesabı
- [x] Adım 1: LLM temelleri ve ilk çağrı (Ollama API, token, context window, temperature)
      Konu: LLM nasıl çalışır, inference parametreleri
- [x] Adım 2: Prompt tasarımı (system prompt, few-shot, Türkçe fatura alanları)
      Konu: Prompt engineering temelleri
- [x] Adım 3: Yapılandırılmış çıktı (JSON şeması, Pydantic modeli, doğrulama, hata olunca yeniden deneme)
      Konu: Structured outputs, JSON mode, validation
- [x] Adım 4: Belge girişi (PDF'ten metin çıkarma; taranmış PDF için OCR seçeneği)
      Konu: Doküman işleme, metin çıkarma vs OCR
- [x] Adım 5: Sentetik eval seti (20–30 Türkçe fatura) ve ölçüm
      Konu: LLM değerlendirme, alan bazlı metrikler
- [x] Adım 6: İyileştirme ve karşılaştırma (prompt v2, yerel model vs Gemini ücretsiz katman)
      Konu: Deney tasarımı, hata analizi
- [x] Adım 7: FastAPI servisi + pytest testleri
      Konu: LLM'i API olarak sunmak, test
- [x] Adım 8: Docker + README (portfolyo-readme)
      Konu: Konteynerleştirme, dokümantasyon

## Öğrendiklerim
- **Adım 0:** `FP16` hassasiyetindeki 7–8B modeller ~14–16 GB VRAM gerektirdiği için 8 GB VRAM'e sığmaz; `Q4_K_M` kuantizasyonu ile ağırlıklar ~4.7–5.2 GB aralığına iner. GPU belleği yalnızca ağırlıklardan değil `KV Cache` (`num_ctx`) ve çalışma zamanı payından oluşur. RTX 4060 (8188 MiB) üzerinde `qwen2.5:7b` (`num_ctx=4096`) `4856 MiB` toplam kullanımla `%100 GPU` olarak çalıştı ve ~3.1 GB boş VRAM kaldı. (Alıştırma ve mini sınavlar proje sonuna ertelendi.)
- **Adım 1:** `src/llm_client.py` ile Ollama `Client.chat()` üzerinden token (`prompt_eval_count`, `eval_count`) ve hız (`tokens/s`) metrikleri ölçüldü. Kısa bir Türkçe fatura örneği chat şablonuyla `180` girdi token'ı tüketti ve yerel GPU'da ~`37–44 tok/s` hız verdi. `temperature=0.0` bile serbest metinde küçük ifade farkları gösterebildiği için sonraki adımlarda net prompt tasarımı ve JSON şema kilitlemenin önemi görüldü.
- **Adım 2:** `src/prompts.py` içinde 7 Türkçe fatura alanı, XML ayraçları (`<invoice>`, `<examples>`) ve `null` geri çekilme kuralı tanımlandı. `scripts/compare_prompts.py` deneyinde `sparse_invoice` üzerinde `zero-shot` `quantity: null` ve `unit_price: 480.0` hatası yaparken `few-shot` doğru şekilde `quantity: 2, unit_price: null, total: 480.0` çıkardı; bedeli ise +~525 girdi token'ı (`360→885`) oldu.
- **Adım 3:** `src/schemas.py` içinde Pydantic v2 `InvoiceData` / `InvoiceItem` modelleri (`ge=0`, `date.fromisoformat` `YYYY-MM-DD` kontrolü) oluşturuldu. `src/llm_client.py` `format=InvoiceData.model_json_schema()` ve mesaj geçmişi desteği alacak şekilde genişletildi; `src/extractor.py` ise `model_validate_json()` + `ValidationError` geri beslemeli `max_retries=3` döngüsüyle hem canlı Ollama'da ilk denemede geçerli çıktı üretti hem simüle hata testinde 2. denemede toparladı.
- **Adım 4:** `src/pdf_reader.py` ile hibrit belge okuma katmanı kuruldu: dijital PDF'ler `pdfplumber` (`layout=True`) ile doğrudan okunurken, karakter eşiği (<30) altındaki taranmış sayfalar 200 DPI görsele çevrilip tembel yüklenen (lazy) `RapidOCR` ile okundu. Sentetik dijital ve taranmış PDF testinde her iki akış da tüm tutar ve kalemleri eksiksiz `InvoiceData` olarak çıkardı; hafif ONNX OCR modelinde Türkçe diakritiklerin (`ş/ı -> s/i`) düzleşebildiği gerçek çıktı üzerinde gözlemlendi.
- **Adım 5:** `eval/data/` altında 24 çeşitli sentetik Türkçe fatura (test sızıntısız) ve `eval/metrics.py` içinde Türkçe sayı/tarih/metin normalizasyonu kuruldu. `qwen2.5:7b` (`prompt v1`) baseline ölçümünde **%98.8** alan ortalaması, **%91.7** (22/24) tam eşleşme, **%0.0** geçersiz JSON ve **5.82 sn** ortalama süre elde edildi; kalan 2 hata (`inv_06` `"1 Sefer"` biriminin isimde kalması ve `inv_18` eksik `unit_price`'ın modelce `1900/2` hesaplanması) Adım 6 `prompt v2` için somut hedef oldu.
- **Adım 6:** Tek değişken kuralıyla `src/prompts.py` içine 2 genel kural eklenerek `prompt v2` oluşturuldu. Deney 1'de `qwen2.5:7b` (`v2`) sıfır gerilemeyle **%100.0** alan ortalaması ve **%100.0** (24/24) tam eşleşmeye çıktı (`6.30 sn`). Deney 2'de `google-genai==3.11.1` + `gemini-3.5-flash-lite` (`v2`, ücretsiz katman) yine **%100.0** doğruluk verirken **3.71 sn** ortalama süreyle ~1.7 kat daha hızlı oldu; ancak gizlilik ve hız limiti olmaması sebebiyle varsayılan sağlayıcı yerel `qwen2.5:7b` olarak korundu.
- **Adım 7:** `src/api.py` içinde senkron `def` (FastAPI threadpool) uç noktalarıyla `GET /health`, `POST /extract/text` ve `POST /extract/pdf` (`UploadFile`, 10 MB/PDF doğrulama, `HTTPException`) servisi kuruldu. `tests/test_core.py` ve `tests/test_api.py` dosyalarında `TestClient` + `monkeypatch` ile çevrimdışı çalışan **11 pytest testi** 2.12 saniyede geçti.
- **Adım 8:** `python:3.12-slim` tabanlı, katman önbelleklemeli, `libgl1`/`libglib2.0-0` destekli, non-root `appuser` ile çalışan `Dockerfile`, `.dockerignore` (build bağlamı ~50 KB, `.env` ve `.venv` hariç) ve `host.docker.internal:11434` köprülü `docker-compose.yml` oluşturuldu; imaj başarıyla derlenip `/health` üzerinden doğrulandı. Ayrıca 8 bölümlü İngilizce portfolyo `README.md` yazıldı.