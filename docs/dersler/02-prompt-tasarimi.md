# Adım 2: Prompt Tasarımı (System Prompt, Few-Shot ve Türkçe Fatura Alanları)

## Bu konu hangi problemi çözüyor?

Aynı LLM'e sadece "bu faturadan bilgileri çıkar" gibi belirsiz bir komut verildiğinde, model bazen alan adlarını kendi kafasına göre değiştirir (`toplam` yerine `genel_toplam` yazar), bazen metinde olmayan bir tarih veya KDV oranını tahmin ederek uydurur (hallucination), bazen de yanıtın başına ve sonuna sohbet cümleleri ekler. Özellikle Türkçe faturalarda farklı tarih biçimleri (`14.11.2026` vs `14/11/2026`), Türk Lirası sayı formatı (`1.250,00 TL`) ve satıcı/alıcı karışıklığı sık görülür. Sistematik prompt tasarımı (prompt engineering); rol tanımı, ayraçlar (delimiters), eksik alan kuralları ve örneklerle öğrenme (few-shot prompting) tekniklerini birleştirerek modelin çıktısını tutarlı, tekrarlanabilir ve alanlara sadık hâle getirir.

## Temel kavramlar

- **Sistem İstemi (System Prompt):** Sohbet API'lerinde modele tüm istek boyunca geçerli olacak ana rolü (persona), kuralları ve kısıtları veren üst düzey yönergedir. Veri çıkarımı görevinde modelin "yaratıcı bir sohbet botu" değil, "yalnızca belgedeki veriye sadık bir fatura ayrıştırıcı" gibi davranmasını sağlar. Sabit kurallar sistem isteminde, işlenecek değişken belge ise kullanıcı mesajında (`user`) tutulur.

- **Ayraçlar ve Yapısal Bölümleme (Delimiters):** Talimatlar ile işlenecek ham metni birbirinden kesin olarak ayırmak için kullanılan `"""`, `---` veya XML benzeri etiketlerdir (`<fatura>...</fatura>`, `<kurallar>...</kurallar>`). Model bu sayede faturanın içindeki bir ürün açıklamasını veya satır notunu yeni bir komut sanmaz ve bağlam karışıklığı (prompt confusion / injection riski) azalır. Uzun ve karmaşık belgelerde sınırları net göstermek doğruluğu belirgin şekilde artırır.

- **Sıfır Örnekli ve Az Örnekli Öğrenme (Zero-Shot vs. Few-Shot Prompting):** `Zero-shot` yaklaşımda modele hiç örnek vermeden yalnızca talimatla ne yapacağı söylenir; basit görevlerde hızlıdır ancak karmaşık şemalarda format sapmaları yaşanabilir. `Few-shot` yaklaşımda ise prompt içine 1–3 adet girdi-çıktı örneği (in-context learning) eklenerek modelin tam olarak hangi anahtarları, tarih biçimini ve sayı formatını kullanması gerektiği gösterilir. Özellikle uç durumların (ör. KDV'siz fatura veya eksik fatura numarası) nasıl ele alınacağını örneklemek çok etkilidir.

- **Halüsinasyonu Önleme ve `null` Kuralı (Grounding & Fallback Rules):** Dil modelleri yardımcı olma eğilimi nedeniyle belgede bulamadığı bir alanı boş bırakmak yerine mantıklı görünen bir değer uydurabilir. Prompt içinde "Metinde açıkça yer almayan hiçbir alanı tahmin etme; bulunamayan alanlar için `null` döndür" şeklinde açık bir geri çekilme (fallback) kuralı koymak uydurma oranını ciddi ölçüde düşürür.

- **Alan ve Format Normalizasyon Kuralları (Field Specification):** Türkçe faturalarda tarih (`GG.AA.YYYY`) ve tutar (`1.250,00 TL` — nokta binlik ayracı, virgül ondalık ayracı) standart değildir. Prompt içinde her alanın tam adını, tipini ve hedef formatını (ör. tarihleri `YYYY-MM-DD`, tutarları noktalı ondalık sayı `1250.00` olarak ver) açıkça tanımlamak hem model hatalarını hem de sonraki doğrulama yükünü azaltır.

- **Test Sızıntısını Önleme (Avoiding Test Leakage):** `Few-shot` örnekleri her zaman ayrı tasarlanmış birkaç temsili örnekten seçilmelidir. Değerlendirme (`eval/data/`) setimizdeki faturaları asla prompt içine örnek olarak koymamalıyız; aksi hâlde model test setini ezberlemiş gibi görünür ve gerçek dünya başarısını yanlış ölçmüş oluruz.

## Günlük hayattan benzetme

Yeni işe başlayan bir muhasebe stajyerine kâğıt faturaları Excel'e geçirmesini söylediğini düşün. Sadece "faturadaki bilgileri tabloya yaz" dersen (`zero-shot` zayıf prompt), stajyer kimi gün tarihi `14/11/26`, kimi gün `14 Kasım` yazar; fatura numarasını bulamayınca boş bırakmak yerine tahmini bir kod yazabilir. Bunun yerine eline **"Sadece koyu çerçeve içindeki belgeden oku, bulamadığın hücreyi boş (`null`) bırak, tarihleri `YYYY-AA-GG` yaz"** diyen bir talimat föyü (`system prompt` + `delimiters`) ve **2 adet doldurulmuş örnek fatura** (`few-shot`) verirsen, stajyer ilk günden itibaren hatasız ve aynı standartta çalışır.

## Minimal örnek

```python
from ollama import chat

SYSTEM = (
    "Sen bir Türkçe fatura ayrıştırıcısısın. Yalnızca <fatura> içindeki metinden "
    "vendor, invoice_no, date (YYYY-MM-DD) ve total_amount (sayı) çıkar; "
    "bulamadığın alanlara null yaz, tahmin etme."
)

FEW_SHOT = """Örnek Girdi: <fatura>Satıcı: Vadi A.Ş. Tarih: 05.03.2026 Toplam: 1.250,00 TL</fatura>
Örnek Çıktı: {"vendor": "Vadi A.Ş.", "invoice_no": null, "date": "2026-03-05", "total_amount": 1250.0}"""

invoice_text = "<fatura>Anadolu Yazılım A.Ş. | No: FTR-09 | 14.11.2026 | Genel Toplam: 2.400,50 TL</fatura>"
res = chat(
    model="qwen2.5:7b",
    messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"{FEW_SHOT}\n\nGirdi: {invoice_text}\nÇıktı:"}],
    options={"temperature": 0.0, "num_ctx": 4096},
)
print(res.message.content)
```

## Bu projede nerede kullanacağız?

- **Adım 2 (Şimdi):** Çıkarılacak 7 ana Türkçe fatura alanını (`vendor`, `buyer`, `invoice_no`, `date`, `items`, `tax_amount`, `total_amount`) tanımlayıp `system prompt` + `few-shot` şablonunu (`src/prompts.py`) oluşturacağız; `zero-shot` ile `few-shot` yaklaşımlarının çıktısını sentetik faturalar üzerinde karşılaştıracağız.
- **Adım 3:** Bu prompt tasarımını Pydantic şeması ve Ollama'nın `format` parametresiyle birleştirerek %100 geçerli JSON üreteceğiz.
- **Adım 5–6:** `eval` hatalarını analiz edip prompt'umuzu `v1`'den `v2`'ye iyileştireceğiz (ör. kalem listesi ve KDV ayrımındaki kenar durumları güçlendireceğiz).

## Sık yapılan hatalar ve tuzaklar

- **Belirsiz ve çelişkili talimatlar yazmak:** Bir satırda "sadece JSON döndür" deyip başka satırda "kısaca açıkla" demek veya `few-shot` örneğinde farklı alan adları kullanmak modeli karıştırır; tüm örnekler hedef şemayla birebir aynı olmalıdır.
- **Olumsuz yasaklar yerine net pozitif kural koymamak:** "Tarihi yanlış yazma" demek yerine "Tarihi daima `YYYY-MM-DD` formatında ver; metinde yoksa `null` yaz" demek çok daha etkilidir.
- **Çok fazla `few-shot` örneği yığmak:** 8–10 uzun örnek koymak `prompt_eval_count` değerini şişirir, 8 GB VRAM'deki `4096` token bağlam bütçesini daraltır ve gecikmeyi artırır; genellikle iyi seçilmiş 2–3 çeşitli örnek yeterlidir.
- **Satıcı (`vendor`) ile Alıcı (`buyer`) rollerini ayırmamak:** Türkçe faturalarda "Sayın ..." veya "Alıcı" bloğu bazen üstte bazen yanda yer alır; prompt'ta satıcının faturayı kesen, alıcının faturayı alan taraf olduğunu açıkça belirtmek karışıklığı önler.

## Mülakatta sorulabilecek 3 soru

1. **`System prompt` ile `user prompt` arasındaki fark nedir ve ayraç (`delimiter`) kullanmak neden önemlidir?**
   *Cevap:* `System prompt` modelin genel rolünü, kurallarını ve çıktı sınırlarını belirleyen kalıcı yönergedir; `user prompt` ise işlenecek o anki veriyi veya isteği taşır. Ayraçlar (`<document>`, `"""` vb.) bu iki katmanı netleştirerek modelin ham belge içindeki metni yeni bir talimat gibi yorumlamasını (prompt injection / talimat karışması) engeller.

2. **`Zero-shot` yerine ne zaman `few-shot prompting` tercih etmeliyiz ve örnek seçerken nelere dikkat edilir?**
   *Cevap:* Çıktı formatının katı olduğu (ör. Türkçe tarih/sayı normalizasyonu, iç içe fatura kalemleri) veya uç durumların tarifinin metinle zor anlatıldığı görevlerde `few-shot` tercih edilir. Örnekler az sayıda (genelde 1–3), birbirinden çeşitli (eksik alan, farklı düzen vb. içeren), hedef formatla %100 tutarlı olmalı ve test/eval verisinden sızdırılmamalıdır.

3. **Bilgi çıkarımında LLM'in halüsinasyon (uydurma) yapmasını prompt seviyesinde nasıl azaltırsın?**
   *Cevap:* Modelden yalnızca verilen belgeye sadık kalmasını istemek (grounding), metinde yer almayan alanlar için açıkça `null` veya "bilinmiyor" döndürmesine izin veren kural yazmak, `temperature=0.0` kullanmak ve bu davranışı `few-shot` örneklerinden birinde bizzat göstermek halüsinasyonu ciddi ölçüde azaltır.

## Kaynaklar

- [Google Gemini API — Prompting Strategies & Best Practices](https://ai.google.dev/gemini-api/docs/prompting-strategies)
- [OpenAI Platform — Prompt Engineering Guide](https://platform.openai.com/docs/guides/prompt-engineering)
- [Anthropic Docs — Prompt Engineering Overview & XML Tags](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview)
- [Hugging Face LLM Course — Prompt Engineering](https://huggingface.co/learn/llm-course)
