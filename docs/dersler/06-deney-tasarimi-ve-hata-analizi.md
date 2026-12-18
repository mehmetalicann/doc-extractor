# Adım 6: Deney Tasarımı, Hata Analizi ve Yerel vs. Bulut Model Karşılaştırması

## Bu konu hangi problemi çözüyor?

Bir `eval` ölçümü aldıktan sonra (örneğin Adım 5'te %98.8 alan doğruluğu, %91.7 tam eşleşme) sistemi rastgele "prompt'u baştan yazayım, modeli de değiştireyim, bir de `temperature` oynayayım" diyerek iyileştirmeye çalışmak, neyin işe yaradığını ve neyin başka örnekleri bozduğunu gizler. Benzer şekilde yerel bir 7B modeli (`qwen2.5:7b`) ile bulut tabanlı bir modeli (Google Gemini ücretsiz katmanı) yalnızca tek bir örneğe bakarak kıyaslamak yanıltıcıdır. Hata analizi (`error analysis`), hata türü sınıflandırması (`failure mode taxonomy`) ve **tek seferde tek değişken değiştirme** (`control one variable`) ilkeleriyle yürütülen kontrollü deneyler, hem prompt iyileştirmelerinin gerçekten gerileme yaratmadığını kanıtlar hem de yerel/bulut modelleri doğruluk, hız, gizlilik ve hız limiti (rate limit) ekseninde nesnel kıyaslamamızı sağlar.

## Temel kavramlar

- **Hata Analizi (`Error Analysis`):** İyileştirme yapmadan önce başarısız örneklerin çıktısını satır satır inceleyip "neden bozuldu?" sorusuna somut cevap aramaktır. Hatanın **veri/girdi katmanından** mı (OCR gürültüsü), **talimat katmanından** mı (eksik veya muğlak prompt kuralı), yoksa **model kapasitesinden** mi kaynaklandığı ayrıştırılır. Bizim Adım 5 ölçümümüzde kalan 2 hatanın ikisi de talimat katmanından geliyordu (`"1 Sefer"` biriminin isimde kalması ve eksik `unit_price`'ın bölünerek hesaplanması).

- **Hata Türü Taksonomisi (`Failure Mode Taxonomy`):** Gözlemlenen hataları ortak isimler altında gruplamaktır: **Belirtim/Talimat Hatası** (prompt kuralının eksik olması), **Bağlam/Halüsinasyon Hatası** (belgede olmayan değeri uydurmak/hesaplamak), **Yapısal Hata** (bozuk JSON veya şema ihlali) ve **Mantık/Hesap Hatası**. Her hata grubuna özel, hedefli bir düzeltme tasarlanır.

- **Tek Değişken Kuralı (`Control One Variable`):** Bir deney turunda yalnızca **tek bir unsur** değiştirilir (örneğin önce sadece `prompt v1 → v2` değiştirilip aynı `qwen2.5:7b` üzerinde ölçülür; sonra `prompt v2` sabit tutulup yalnızca model `qwen2.5:7b → Gemini` değiştirilir). Aynı anda hem prompt hem model değişirse skor artışının hangisinden geldiği bilinemez.

- **Gerileme Kontrolü (`Regression Testing`):** Bir uç durumu düzeltmek için eklenen kural, daha önce doğru çalışan 22 faturadan birini bozabilir. Bu yüzden her değişiklik tüm sabit `eval/data/` seti üzerinde koşturulup eski `eval/results.md` satırlarıyla kıyaslanır; hedef, hedeflenen hatayı giderirken toplam skorda gerileme yaşamamaktır.

- **Yerel Model vs. Bulut API Dengesi (`Local vs. Cloud Trade-offs`):** Yerel `qwen2.5:7b` ücretsizdir, veri dışarı çıkmaz (fatura gizliliği için idealdir) ve hız limiti (`RPM/RPD`) yoktur; ancak GPU donanımına bağımlıdır ve ortalama gecikme kart gücüne göre değişir (~5.8 sn). Google Gemini API ücretsiz katmanı ise güçlü model kapasitesi ve yüksek hız sunar, ancak veriler dış sunucuya gider ve dakika/günlük hız limitlerine (`RPM`/`RPD`, genelde ücretsiz katmanda düşük RPM olduğundan istekler arası kısa bekleme veya 429 retry gerekir) tabidir.

## Günlük hayattan benzetme

Bir yarış arabasının tur süresini iyileştirmek isteyen mühendis aynı anda hem lastiği, hem motor yazılımını, hem de sürücüyü değiştirmez; çünkü süre iyileşse bile hangisinin işe yaradığını anlayamaz. Önce telemetriye (`eval`) bakıp virajda kayma olduğunu (`error analysis`) tespit eder, sadece lastiği değiştirip (`prompt v1 → v2`) aynı pistte (`eval/data/`) tekrar tur atar. Sonra lastiği sabit tutup yalnızca sürücüyü/motoru (`qwen2.5:7b` vs `Gemini`) değiştirerek tabloya yazar.

## Minimal örnek

```python
import os
from dotenv import load_dotenv
from google import genai
from src.schemas import InvoiceData

load_dotenv()  # Reads GEMINI_API_KEY from local .env (gitignored)
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

response = client.models.generate_content(
    model="gemini-2.5-flash",  # Exact available free-tier model verified at runtime
    contents="Satıcı: Vadi A.Ş. | Tarih: 05.03.2026 | Toplam: 1.250,00 TL",
    config={
        "response_mime_type": "application/json",
        "response_schema": InvoiceData,
        "temperature": 0.0,
    },
)
print(response.parsed)
```

## Bu projede nerede kullanacağız?

- **Adım 6 — Deney 1 (`prompt v1 → v2`):** Adım 5'teki 2 somut hatayı (`inv_06` birim ayrımı ve `inv_18` eksik birim fiyatın bölünerek uydurulmaması) hedefleyen **tek değişkenli** `prompt v2` güncellemesini yazıp aynı `qwen2.5:7b` modelinde 24 faturayı tekrar ölçeceğiz.
- **Adım 6 — Deney 2 (`qwen2.5:7b` vs. Gemini Ücretsiz Katman):** `prompt v2` sabit kalırken `google-genai` SDK ve `.env` içindeki `GEMINI_API_KEY` ile ücretsiz Gemini modelini aynı 24 faturada (RPM hız limitine saygılı bekleme/retry ile) çalıştırıp `eval/results.md` tablosunda yan yana kıyaslayacağız.
- **Adım 8 (`README.md`):** `eval/results.md` içindeki bu 3 satırlık deney ilerlemesini (`qwen2.5 v1`, `qwen2.5 v2`, `Gemini v2`) portfolyo README'sinin değerlendirme bölümüne taşıyacağız.

## Sık yapılan hatalar ve tuzaklar

- **Aynı anda hem prompt'u hem modeli değiştirmek:** Deney değişkenleri birbirine karıştığı için hangi değişikliğin ne kadar katkı sağladığı ölçülemez.
- **Sadece hatalı 2 örneğe göre aşırı özelleşmiş (`overfit`) prompt yazmak:** Prompt'a "Orkide Aranjmanı görünce `unit_price: null` yaz" gibi ezber kurallar koymak yerine, genel ilke ("Faturada açıkça yazmayan `unit_price` değerini `total / quantity` ile hesaplama, `null` bırak") yazılmalıdır.
- **Ücretsiz bulut API hız limitlerini (`429 RESOURCE_EXHAUSTED`) göz ardı etmek:** 24 isteği arka arkaya beklemesiz atmak ücretsiz katmanda hız limitine takılır; istekler arası kısa bekleme veya `429` yeniden deneme mekanizması şarttır.
- **API anahtarını koda veya Git'e yazmak:** `GEMINI_API_KEY` yalnızca `.gitignore` ile korunan `.env` dosyasından `python-dotenv` ile okunmalıdır.

## Mülakatta sorulabilecek 3 soru

1. **Prompt iyileştirmelerinde "tek değişken kuralı" (`control one variable`) neden kritiktir?**
   *Cevap:* LLM davranışı karmaşıktır; aynı anda sistem istemi, `few-shot` örnekleri ve model değiştirilirse skor değişiminin gerçek nedeni ayrıştırılamaz. Tek seferde tek değişiklik yapıp sabit `eval` setinde ölçmek, hem nedenselliği kanıtlar hem de beklenmedik gerilemeleri (regression) anında yakalar.

2. **Hata analizi yaparken 2 örnekte hata gördün; prompt'u bu örneklere `overfit` etmeden nasıl iyileştirirsin?**
   *Cevap:* Önce hatayı genel bir hata türüne (`failure mode`) indirgeriz (ör. "eksik birim fiyatı aritmetikle tahmin etme" veya "adet dışındaki ölçü birimlerini ürün adında bırakma"). Ardından belirli ürün/firma adından bahsetmeyen, tüm faturalara genellenebilir net bir kural ekleyip tüm 24 örneklik `eval` setinde gerileme kontrolü yaparız.

3. **Bir fatura bilgi çıkarım servisinde yerel kuantize 7B model mi yoksa bulut API (Gemini vb.) mi seçersin?**
   *Cevap:* Karar ürün kısıtlarına bağlıdır: müşteri faturalarında veri gizliliği, sıfır API maliyeti ve hız limiti olmaması öncelikliyse yerel `qwen2.5:7b` (bizim eval'de %98.8 alan doğruluğu verdi) güçlü bir seçimdir. GPU sunucusu işletmek istenmiyorsa veya çok karmaşık/çok dilli karma belgelerde daha yüksek hız/kapasite gerekiyorsa, veri gizliliği sözleşmesiyle bulut API tercih edilir; nihai karar her zaman aynı `eval` tablosundaki doğruluk, gecikme ve maliyet verisine dayanmalıdır.

## Kaynaklar

- [Google Gemini API — Structured Outputs](https://ai.google.dev/gemini-api/docs/structured-output)
- [Google Gemini API — Rate Limits & Free Tier](https://ai.google.dev/gemini-api/docs/rate-limits)
- [Google GenAI Python SDK (PyPI)](https://pypi.org/project/google-genai/)
- [Anthropic Engineering — Demystifying Evals for AI Agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- [Confident AI — LLM Evaluation & Iterative Experimentation](https://www.confident-ai.com/blog/llm-evaluation-metrics-everything-you-need-for-llm-evaluation)
