# Adım 5: LLM Değerlendirme (`Eval`) ve Alan Bazlı Metrikler

## Bu konu hangi problemi çözüyor?

Bir LLM sistemini 2–3 örnek faturaya bakıp "güzel çalışıyor" diyerek yayına almak ("vibe check"), AI mühendisliğindeki en büyük tuzaktır. Prompt'ta yapılan ufak bir değişiklik bir faturayı düzeltirken başka 5 faturada sessizce gerileme (regression) yaratabilir; bunu ölçmeden fark etmek imkânsızdır. Etiketli bir altın veri seti (`golden dataset`), deterministik normalizasyon ve alan bazlı doğruluk metrikleri (`field-level accuracy`) kurmak, sistemin gerçek başarısını (bizim hedefimiz ≥ %85) kanıtlamamızı, hataları kök nedenine göre ayırmamızı ve model/prompt karşılaştırmalarını bilimsel biçimde yapmamızı sağlar.

## Temel kavramlar

- **Altın Veri Seti (`Golden Dataset`):** Gerçek dünyadaki standart senaryoları ve zorlayıcı uç durumları (eksik alanlar, farklı tarih/tutar biçimleri, çok kalemli faturalar, OCR gürültüsü) temsil eden, girdi ve beklenen doğru JSON (`expected.json`) çiftlerinden oluşan sabit test kümesidir. Anthropic ve OpenAI rehberlerine göre başlangıçta iyi tasarlanmış **20–50 yüksek etkili örnek**, körü körüne gözle kontrolden katbekat daha güvenilir sinyal verir.

- **Sözdizimi vs. Anlamsal Başarı (`Structural vs. Semantic Evaluation`):** Yapılandırılmış çıkarımda iki ayrı başarı katmanı ölçülür: (1) **Geçerli JSON / Şema Uyumu** (modelin çıktısı Pydantic şemasından geçti mi?), (2) **Anlamsal Doğruluk** (çıkarılan satıcı adı, tarih, KDV ve toplam gerçekten belgedeki doğru değer mi?). Geçersiz JSON oranı %0 olsa bile model yanlış tutarı okumuş olabilir; bu yüzden iki metrik birlikte raporlanır.

- **Alan Bazlı Doğruluk vs. Tam Eşleşme (`Field-Level Accuracy` vs. `Exact Match`):** Belge düzeyinde Tam Eşleşme (`Document Exact Match`), bir faturadaki tüm 7 alanın birden eksiksiz doğru olmasını ister; tek bir satırdaki ufak fark tüm belgeyi `0` puan yapar. Alan bazlı doğruluk ise her alanı (`vendor`, `buyer`, `invoice_no`, `date`, `items`, `tax_amount`, `total_amount`) ayrı ayrı puanlayarak modelin tam olarak hangi alanda (ör. KDV mi, kalem listesi mi?) zorlandığını görmemizi sağlar.

- **Karşılaştırma Öncesi Normalizasyon (`Deterministic Normalization`):** Ham string karşılaştırması gerçek hataları değil biçim farklarını cezalandırır (false negative). Karşılaştırmadan önce metinlerde baş/son boşluk ve büyük-küçük harf temizliği, sayılarda Türkçe ayraç temizliği (`"1.250,00 TL"` → `1250.0`) ve küçük yuvarlama toleransı ($\pm 0.01$), tarihlerde ISO `YYYY-MM-DD` standardizasyonu ve eksik değerlerde tutarlı `null` temsili uygulanır.

- **Test Sızıntısı (`Test Leakage`) ve Sürüm Takibi:** `eval/data/` içindeki hiçbir fatura örneği `few-shot` prompt'una kopyalanmamalıdır; aksi hâlde model sınav sorularını önceden görmüş gibi yapay olarak yüksek puan alır. Ayrıca her deneyin sonucu (`tarih`, `model`, `prompt sürümü`, alan doğrulukları, tam eşleşme, geçersiz JSON oranı, ortalama süre) eski satırları silmeden `eval/results.md` tablosuna eklenerek ilerleme izlenir.

## Günlük hayattan benzetme

Bir şefin yeni tarifinin gerçekten daha lezzetli olup olmadığını anlamak için her seferinde tek bir arkadaşının fikrini sorması (`vibe check`) yanıltıcıdır. Bunun yerine 25 kişilik sabit bir tadım jürisi (`golden dataset`) ve "tuz, kıvam, pişme, sunum" gibi ayrı puan kriterleri (`field-level accuracy`) kurarsın. Yemeğin tuzunu değiştirdiğinde (`prompt v2`) hangi kriterin yükseldiğini, hangisinin düştüğünü bir deftere tarihli tablo olarak (`eval/results.md`) yazarsın — ve tabii ki jüriye önceden kopya vermezsin (`test leakage`).

## Minimal örnek

```python
import re


def normalize_amount(value: str | float | None) -> float | None:
    """Normalize Turkish currency strings like '1.250,00 TL' to float 1250.0."""
    if value is None or isinstance(value, (int, float)):
        return None if value is None else float(value)
    cleaned = re.sub(r"[^\d,.-]", "", value)
    if "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    return float(cleaned)


assert abs(normalize_amount("1.250,00 TL") - 1250.0) < 0.01
assert abs(normalize_amount(1250) - 1250.0) < 0.01
print("Normalizasyon testi geçti!")
```

## Bu projede nerede kullanacağız?

- **Adım 5 (Şimdi):** `eval/data/` altında çeşitli düzen ve zorluklarda **20–25 adet sentetik Türkçe fatura** (girdi `.txt` + beklenen `expected.json`) oluşturacağız.
- **Adım 5 (Devamı):** `eval/run_eval.py` ile alan bazlı doğruluk, tam eşleşme oranı, geçersiz JSON oranı ve ortalama süreyi hesaplayıp `eval/results.md` tablosuna ilk temel (`baseline` — `qwen2.5:7b` + `prompt v1`) satırımızı yazacağız ve en çok hata yapılan 3 örneği analiz edeceğiz.
- **Adım 6:** Aynı `eval` setini hiç değiştirmeden `prompt v2` ve Gemini ücretsiz katmanıyla çalıştırıp nesnel karşılaştırma tablosu elde edeceğiz.

## Sık yapılan hatalar ve tuzaklar

- **Normalizasyon yapmadan ham string kıyaslamak:** Model `"1250.0"` veya `"Anadolu A.Ş."` döndürürken beklenen dosyada `1250` veya fazladan bir boşluk olması gerçek bir hata değildir; normalizasyon yapılmazsa skor gereksiz yere düşer.
- **Yalnızca tek bir genel ortalama skora bakmak:** Ortalama doğruluk %86 çıkabilir ama `tax_amount` %50'de kalmış olabilir; alan bazlı kırılım olmadan hangi alanı iyileştireceğimizi bilemeyiz.
- **`Few-shot` örneklerini `eval` setine karıştırmak:** Test sızıntısı (data leakage) nedeniyle ölçüm güvenilirliğini tamamen yitirir.
- **Sadece "kolay ve temiz" faturalar üretmek:** Tüm sentetik faturalar aynı şablonda olursa sistem %99 gibi yanıltıcı bir puan alır; eksik alan (`null`), KDV'siz fatura, çok kalemli tablo, farklı tarih biçimleri (`/`, `.`, `-`) ve OCR benzeri küçük yazım farkları mutlaka sete dahil edilmelidir.

## Mülakatta sorulabilecek 3 soru

1. **Yapılandırılmış bilgi çıkarımında neden `Exact Match` tek başına yeterli değildir ve normalizasyon ne işe yarar?**
   *Cevap:* Belge düzeyinde `Exact Match` tek bir alanın ufak biçim farkında bile tüm belgeyi 0 sayar. Alan bazlı doğruluk (`field-level accuracy`) hangi alanın zayıf olduğunu gösterir; normalizasyon ise sayı (`1.250,00 TL` → `1250.0`), tarih (`YYYY-MM-DD`), boşluk ve büyük-küçük harf farklarını eşitleyerek yalnızca gerçek anlamsal hataların ölçülmesini sağlar.

2. **`eval` seti oluştururken `test leakage` (test sızıntısı) nedir ve nasıl önlenir?**
   *Cevap:* Değerlendirme verisindeki örneklerin prompt içindeki `few-shot` örneklerine veya eğitim/ince ayar verisine girmesidir. Bunu önlemek için `few-shot` örnekleri ayrı ve sabit tutulur, `eval/data/` yalnızca kör ölçüm için saklanır.

3. **Bir prompt değişikliğinin gerçekten iyileştirme sağladığını nasıl kanıtlarsın?**
   *Cevap:* Aynı sabit `golden dataset` üzerinde değişiklik öncesi (`baseline`) ve sonrası çalıştırılır; alan bazlı doğruluk, tam eşleşme, geçersiz JSON oranı ve ortalama gecikme karşılaştırılır. Eski deney satırları silinmeden `eval/results.md` gibi sürüm takipli bir tabloda saklanarak gerileme (regression) olmadığı doğrulanır.

## Kaynaklar

- [Anthropic Engineering — Demystifying Evals for AI Agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- [Anthropic Claude Cookbooks — Building Evals](https://github.com/anthropics/claude-cookbooks)
- [OpenAI Platform — Evaluation Best Practices](https://platform.openai.com/docs/guides/evals)
- [Braintrust — Structured Output Evaluation Guide](https://www.braintrust.dev/articles/structured-output-evaluation)
