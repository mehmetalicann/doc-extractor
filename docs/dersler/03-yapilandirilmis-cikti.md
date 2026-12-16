# Adım 3: Yapılandırılmış Çıktı (JSON Şeması, Pydantic Doğrulama ve Yeniden Deneme)

## Bu konu hangi problemi çözüyor?

Adım 2'de yalnızca prompt ile modelden JSON istediğimizde çıktı çoğu zaman geçerli olsa bile hiçbir garanti yoktur: model bazen yanıtı ```` ```json ```` kod bloğu içine sarabilir, bazen beklenen `float` yerine `"1.250,00 TL"` string'i döndürebilir, bazen de zorunlu bir alanı atlayabilir veya negatif/mantıksız tutarlar üretebilir. Üretim sistemlerinde bir API veya veritabanı serbest metinle değil, katı tiplere ve iş kurallarına uyan verilerle çalışır. Yapılandırılmış çıktı (`Structured Outputs`), şema kısıtlı token üretimi (constrained decoding), Pydantic v2 doğrulaması ve hata geri bildirimli yeniden deneme (`validation retry loop`) mekanizmalarını birleştirerek LLM çıktısını güvenilir Python nesnelerine dönüştürür.

## Temel kavramlar

- **JSON Modu vs. Şema Zorlamalı Yapılandırılmış Çıktı (`JSON Mode` vs. `Structured Outputs`):** Basit `JSON mode` (`format="json"`), modelin yalnızca sözdizimsel olarak geçerli bir JSON üretmesini sağlar ancak hangi alan adlarının veya tiplerin kullanılacağını garanti etmez. `Structured Outputs` ise Ollama'da `format=Model.model_json_schema()` (veya Gemini'de `response_schema`) üzerinden tam bir **JSON Schema** vererek çıkarım katmanında token maskelemesi (grammar-based constrained decoding) uygular; böylece model şemaya aykırı token'ları fiziksel olarak üretemez.

- **Pydantic v2 `BaseModel` ve `Field`:** Python tip ipuçlarını (type hints) kullanarak veri modellerini tanımlamamızı sağlayan doğrulama kütüphanesidir (çekirdeği Rust tabanlı `pydantic-core` ile çok hızlıdır). `Field(description="...")` ile her alanın açıklamasını doğrudan JSON şemasının içine gömebilir, `ge=0` gibi sınırlar koyabiliriz. `Model.model_json_schema()` sınıfı otomatik olarak LLM'in anlayacağı standart JSON Schema sözlüğüne çevirir.

- **`model_validate_json()` ile Tek Adımda Ayrıştırma:** LLM'den gelen ham metni önce `json.loads()` yapıp sonra manuel `dict` kontrolü yazmak yerine `Model.model_validate_json(raw_str)` kullanılır. Bu metot hem JSON ayrıştırmayı hem de tip dönüşümlerini ve doğrulama kurallarını tek adımda çalıştırır; uyuşmazlık varsa ayrıntılı alan yolu (`loc`) ve mesaj (`msg`) içeren `ValidationError` fırlatır.

- **Alan ve Model Doğrulayıcılar (`@field_validator` ve `@model_validator`):** Sözdizimi doğru bir JSON, mantıksal olarak hâlâ hatalı olabilir (ör. `date` alanı `"2026-13-45"` olabilir veya kalem toplamı fatura toplamıyla çelişebilir). `@field_validator` tekil alanları (ör. tarih formatı `YYYY-MM-DD` kontrolü veya `1.250,00` temizliği) denetlerken, `@model_validator(mode="after")` birden fazla alan arasındaki tutarlılığı (ör. negatif olmayan tutarlar veya alanlar arası ilişki) doğrular.

- **Hata Geri Bildirimli Yeniden Deneme (Validation-Aware Retry Loop):** Şema kısıtlaması sözdizimini garanti etse bile anlamsal veya iş kuralı doğrulamaları (`ValidationError`) nadiren başarısız olabilir. Bu durumda isteği körü körüne tekrarlamak yerine, modelin ürettiği hatalı JSON'u ve `e.errors()` içinden okunan temiz hata listesini sohbet geçmişine (`messages`) ekleyip modelden yalnızca hatalı alanları düzeltmesini istemek (`max_retries=2–3`) başarı oranını ciddi biçimde yükseltir.

## Günlük hayattan benzetme

Prompt ile JSON istemeyi, birine boş bir kâğıt verip "lütfen bilgilerini düzenli yaz" demeye benzetebilirsin; kişi çoğunlukla düzenli yazsa da bazen başlıkları değiştirir veya kenara not düşer. **JSON Schema (`Structured Outputs`)** ise kişiye yalnızca belirli kutucuklara sadece sayı veya tarih yazabileceği **matbu bir resmi form** vermektir; kutucuk dışına taşması imkânsızdır. **Pydantic doğrulaması ve retry döngüsü** de gişedeki kontrol memurudur: form eksiksiz doldurulsa bile memur "tarih 30 Şubat olamaz" diyerek (`ValidationError`) formu ilgili kutucuğu işaretleyip düzeltmesi için geri uzatır.

## Minimal örnek

```python
from ollama import chat
from pydantic import BaseModel, Field, field_validator


class InvoiceSummary(BaseModel):
    vendor: str = Field(description="Seller company name")
    date: str | None = Field(default=None, description="ISO date YYYY-MM-DD")
    total_amount: float | None = Field(default=None, ge=0)

    @field_validator("date")
    @classmethod
    def check_iso_date(cls, value: str | None) -> str | None:
        if value is not None and len(value) != 10:
            raise ValueError("date must be in YYYY-MM-DD format")
        return value


res = chat(
    model="qwen2.5:7b",
    messages=[{"role": "user", "content": "Vadi A.Ş. | Tarih: 05.03.2026 | Toplam: 1.250,00 TL"}],
    format=InvoiceSummary.model_json_schema(),
    options={"temperature": 0.0, "num_ctx": 4096},
)
print(InvoiceSummary.model_validate_json(res.message.content))
```

## Bu projede nerede kullanacağız?

- **Adım 3 (Şimdi):** `src/schemas.py` içinde Türkçe fatura yapımızı (`InvoiceItem` ve `InvoiceData`) Pydantic v2 ile modelleyeceğiz; tarih (`YYYY-MM-DD`) ve sayısal alan doğrulayıcılarını ekleyeceğiz.
- **Adım 3 (Devamı):** `src/llm_client.py` ve yeni `src/extractor.py` içinde `format=InvoiceData.model_json_schema()` desteği ile birlikte `ValidationError` yakalayıp hatayı modele geri besleyen kontrollü yeniden deneme döngüsünü (`max_retries`) kuracağız.
- **Adım 5–7:** `eval` boru hattımız ve FastAPI servisimiz doğrudan bu doğrulanmış `InvoiceData` nesnesini tüketecek; böylece API yanıtlarımız da aynı Pydantic şemasıyla tipli ve belgelenmiş olacak.

## Sık yapılan hatalar ve tuzaklar

- **Şema zorlamanın doğruluğu da garantilediğini sanmak:** `Structured Outputs` JSON biçiminin ve tiplerin geçerli olmasını garantiler; ancak model faturadaki `1.250,00` sayısını yanlış okuyup `125.0` yazarsa veya `vendor` ile `buyer` yer değiştirirse şema buna hata vermez. Bu nedenle iyi prompt + `eval` ölçümü hâlâ vazgeçilmezdir.
- **Aşırı katı `@model_validator` ile gerçek faturaları reddetmek:** Örneğin bazı faturalarda indirim, yuvarlama farkı veya eksik KDV satırı yüzünden `sum(items) == total_amount` birebir tutmayabilir. Sert eşitlik hatası fırlatıp tüm çıktıyı çöpe atmak yerine, kritik şema kuralları ile esnek iş kurallarını dikkatli ayırmak gerekir.
- **Pydantic'te karmaşık/desteklenmeyen JSON Schema özellikleri kullanmak:** Çok derin iç içe özyinelemeli (recursive) tipler veya karmaşık `Union` yapıları bazı çıkarım motorlarının grammar derleyicisini yavaşlatabilir veya hata verebilir; düz ve net tipler (`str | None`, `float | None`, `list[InvoiceItem]`) en kararlı sonucu verir.
- **Sınırsız retry döngüsü kurmak:** Hata geri bildirimi genelde 1–2 denemede sorunu çözer; `max_retries` değerini yüksek tutmak (ör. 10) yerel GPU'da gereksiz gecikmeye ve bağlam şişmesine yol açar.

## Mülakatta sorulabilecek 3 soru

1. **`format="json"` (JSON Mode) ile `format=Model.model_json_schema()` (Structured Outputs) arasındaki temel fark nedir?**
   *Cevap:* `JSON Mode` yalnızca çıktının geçerli JSON sözdizimine sahip olmasını sağlar; alan adları eksik veya tipler yanlış olabilir. `Structured Outputs` ise JSON Schema'yı grammar tabanlı token maskelemeye çevirerek her adımda yalnızca şemaya uygun anahtar ve tiplere izin verir.

2. **Pydantic `BaseModel` kullanırken neden `json.loads()` yerine `model_validate_json()` tercih edilir ve `ValidationError` nasıl değerlendirilir?**
   *Cevap:* `model_validate_json()` Rust tabanlı `pydantic-core` üzerinden tek adımda JSON ayrıştırma + tip doğrulama + özel validator çalıştırma yapar. Başarısız olduğunda `e.errors()` ile hangi alanın (`loc`) neden (`msg`) reddedildiğini yapısal olarak verir; bu bilgiyi LLM'e geri besleyerek kendi hatasını düzeltmesini (retry) sağlarız.

3. **Yapılandırılmış çıktı (`Structured Outputs`) kullanıyorsak neden hâlâ doğrulama ve yeniden deneme (`retry`) mekanizmasına ihtiyaç duyarız?**
   *Cevap:* Çünkü JSON Schema yalnızca yapısal ve temel tip kısıtlarını (`str`, `float`, `required` vb.) zorlar; `YYYY-MM-DD` tarih geçerliliği, tutarlılık kuralları veya nadir durumlarda `num_predict` sınırında kesilen eksik yanıtlar gibi hatalar yine de uygulama katmanında Pydantic validator'ları ve sınırlı bir retry döngüsü gerektirir.

## Kaynaklar

- [Ollama Blog — Structured Outputs](https://ollama.com/blog/structured-outputs)
- [Ollama Python Kütüphanesi (`ollama-python`)](https://github.com/ollama/ollama-python)
- [Pydantic v2 Dokümantasyonu — Validators & JSON](https://docs.pydantic.dev/latest/concepts/validators/)
- [Google Gemini API — Structured Outputs](https://ai.google.dev/gemini-api/docs/structured-output)
