# Adım 1: LLM Temelleri ve İlk Çağrı (Token, Context Window, Inference Parametreleri)

## Bu konu hangi problemi çözüyor?

Bir Büyük Dil Modelini (Large Language Model - LLM) sadece "metin yazan sihirli bir kutu" gibi çağırmak, özellikle fatura bilgi çıkarımı gibi doğruluk ve tutarlılık isteyen mühendislik görevlerinde öngörülemez sonuçlar doğurur. Aynı fatura iki farklı çalıştırmada farklı yanıtlar üretebilir, uzun belgelerin başı veya sonu bağlam sınırında kesilebilir ya da çıktı yarıda kalabilir. LLM'in metni nasıl parçaladığını (tokenization), nasıl ardışık tahmin yaptığını ve çıkarım parametrelerinin (`temperature`, `top_p`, `num_ctx`, `num_predict`) çıktı davranışını nasıl yönettiğini anlamak, deterministik, ölçülebilir ve maliyet/hız açısından kontrollü API çağrıları kurmamızı sağlar.

## Temel kavramlar

- **Token ve Tokenizasyon (Token & Tokenization):** LLM'ler ham metni karakter veya tam kelime olarak değil, `token` adı verilen alt-kelime (subword) parçalarına ayırıp her parçaya bir tam sayı kimliği (token ID) atayarak işler. `BPE` (Byte-Pair Encoding) gibi algoritmalar sık geçen kelimeleri tek token yaparken, Türkçe eklemeli kelimeleri veya fatura numaralarını birden fazla alt parçaya bölebilir. Bu nedenle 100 kelimelik Türkçe bir fatura metni, İngilizceye kıyasla daha fazla token tüketebilir.

- **Sıradaki Token Tahmini (Autoregressive Next-Token Prediction):** Modern nedensel (causal) LLM'ler, verilen girdi dizisine bakarak sözlükteki tüm olası token'lar için ham puanlar (`logits`) üretir ve olasılık dağılımından bir sonraki token'ı seçer. Seçilen token girdinin sonuna eklenir ve model aynı işlemi `EOS` (End-of-Sequence - dizinin sonu) token'ını üretene veya uzunluk sınırına ulaşana kadar döngüyle tekrarlar. Yani her yanıt, kelime kelime değil token token ardışık olarak inşa edilir.

- **Bağlam Penceresi (Context Window / `num_ctx`):** Modelin tek bir istekte aynı anda dikkate alabildiği maksimum toplam token sayısıdır (girdi mesajları + üretilen yanıt token'ları). Ollama API'sinde `num_ctx` parametresiyle kontrol edilir; sınır aşılırsa eski token'lar pencereden düşer ve model faturanın üst kısmındaki satıcı bilgisini "unutabilir". Bağlam penceresi modelin kısa süreli hafızası gibi çalışır.

- **Sıcaklık (`temperature`):** Modelin ürettiği ham `logits` değerlerini `Softmax` olasılıklarına çevirmeden önce bölen bir ölçekleme katsayısıdır (`Scaled Logits = Logits / T`). `temperature = 0.0` (veya `0.0–0.2`) olasılık dağılımını keskinleştirerek neredeyse her zaman en yüksek olasılıklı token'ı seçtirir ve çıktıyı deterministik (tutarlı) hâle getirir; `0.8` ve üzeri değerler dağılımı düzleştirerek yaratıcılığı artırır ancak halüsinasyon ve format bozulma riskini büyütür.

- **Top-K ve Top-P Örnekleme (Top-K & Nucleus Sampling):** Çıktı seçilirken düşük olasılıklı saçma token'ları elemek için kullanılan iki filtreleme yöntemidir. `top_k` aday havuzunu en olası `K` adet token ile sınırlar; `top_p` (nucleus sampling) ise olasılıkları toplamı `P` eşiğine (ör. `0.9`) ulaşan en küçük token kümesini seçer. Bilgi çıkarımı gibi kesin görevlerde genellikle düşük `temperature` (`0`) kullandığımız için bu örnekleme filtrelerinin etkisi ikincil kalır.

- **Çıktı Sınırı ve Çalışma Metrikleri (`num_predict`, `prompt_eval_count`, `eval_count`):** Ollama `/api/chat` çağrısında `num_predict` üretilecek maksimum yanıt token sayısını sınırlar (çıktının sonsuz döngüye girmesini engeller). Yanıt nesnesi (`ChatResponse`) ise girdi token sayısını (`prompt_eval_count`), üretilen token sayısını (`eval_count`) ve nanosaniye cinsinden süreleri (`prompt_eval_duration`, `eval_duration`) döndürür; böylece saniyedeki token hızını (`tokens/s`) ve maliyet/performans dengesini doğrudan ölçebiliriz.

## Günlük hayattan benzetme

LLM'i, önüne gelen metni okuyup sonraki kelimeyi tamamlayan çok hızlı bir sekreter gibi düşün. **Bağlam penceresi (`num_ctx`)**, sekreterin masasına aynı anda açabildiği dosya sayfası sayısıdır; fatura bu masadan büyükse ilk sayfalar masadan düşer. **Temperature**, sekreterin ne kadar "doğaçlama" yapacağını belirler: `temperature = 0` iken sekreter hiç yorum katmadan en net, birebir kayıtlı bilgiyi yazar (fatura için istediğimiz budur); `temperature = 1.0` iken aynı cümleyi her seferinde farklı eş anlamlılarla süsleyerek yazar. **`num_predict`** ise sekreterin yanıt için kullanabileceği maksimum satır sınırını koyar.

## Minimal örnek

```python
from ollama import chat

response = chat(
    model="qwen2.5:7b",
    messages=[
        {"role": "system", "content": "Sadece istenen bilgiyi kısa yaz."},
        {"role": "user", "content": "Fatura No: FTR-2026-0042, Toplam: 1.450,00 TL"},
    ],
    options={
        "temperature": 0.0,
        "num_ctx": 4096,
        "num_predict": 128,
    },
)

print(response.message.content)
print(f"Girdi token: {response.prompt_eval_count}, Çıktı token: {response.eval_count}")
```

## Bu projede nerede kullanacağız?

- **Adım 1 (Şimdi):** Ollama Python SDK'sının `chat()` (ve `Client`) arayüzünü saran temiz bir yerel istemci modülü yazıp `temperature`, `num_ctx`, `num_predict` ve token/süre (`tokens/s`) metriklerini ölçeceğiz; `temperature=0.0` ile `0.8` arasındaki tutarlılık farkını sentetik bir Türkçe fatura metni üzerinde bizzat gözlemleyeceğiz.
- **Adım 2–3:** Bilgi çıkarımında tekrarlanabilirliği (reproducibility) garanti etmek için çıkarım çağrılarımızda `temperature=0.0` sabitleyecek, bağlam penceresini fatura boyutuna uygun (`num_ctx=4096`) tutacağız.
- **Adım 5–6:** `prompt_eval_count`, `eval_count` ve `eval_duration` metriklerini `eval` tablomuza ekleyerek hız ve token tüketimi açısından yerel model ile Gemini API'sini kıyaslayacağız.

## Sık yapılan hatalar ve tuzaklar

- **Bilgi çıkarımında yüksek `temperature` bırakmak:** Varsayılan `temperature` (Ollama'da modele göre `0.7–0.8` civarı olabilir) fatura gibi deterministik görevlerde aynı belgeden farklı değerler veya bozuk alan adları üretilmesine yol açar; çıkarım işlerinde `0.0` kullanılmalıdır.
- **`num_predict` değerini çok küçük vermek:** Yanıt token sınırı dar tutulursa (ör. `64` token), çok kalemli bir faturanın JSON'u kapanmadan yarıda kesilir ve `JSONDecodeError` hatası alınır.
- **`/api/generate` ile `/api/chat` ayrımını karıştırmak:** `/api/generate` tek bir ham metin tamamlama (completion) uç noktasıdır; `system` / `user` / `assistant` rolleri ve chat şablonları için modern uygulamalarda `/api/chat` (`ollama.chat`) tercih edilir.
- **Token sayısı yerine karakter/kelime sayısına güvenmek:** Türkçe karakterler ve fatura tablolarındaki sayı/noktalama işaretleri beklenenden fazla token üretir; uzun PDF'lerde mutlaka `prompt_eval_count` takip edilmelidir.
- **Streaming modunda metrik aramak:** `stream=True` kullanıldığında `prompt_eval_count` ve `eval_count` ara parçalarda boştur, yalnızca akışın son parçasında (`done=True`) dolar.

## Mülakatta sorulabilecek 3 soru

1. **`temperature = 0` ayarlarsak LLM her zaman %100 aynı çıktıyı üretir mi?**
   *Cevap:* Teoride en yüksek olasılıklı token'ı (greedy decoding) seçtirdiği için büyük ölçüde deterministiktir; ancak pratikte GPU kayan nokta hesaplamalarındaki paralellik farkları, kuantizasyon veya dağıtık sunuculardaki batch sıralaması nedeniyle çok nadir de olsa küçük farklar görülebilir. Yine de `temperature = 0` (ve varsa sabit `seed`) tutarlılık için standart uygulamadır.

2. **Türkçe bir metin aynı uzunluktaki İngilizce bir metne göre neden daha fazla token harcar?**
   *Cevap:* Çoğu LLM tokenizer'ı (BPE gibi) ağırlıklı olarak İngilizce derlemlerle eğitildiği için İngilizce yaygın kelimeler tek token iken, Türkçe sondan eklemeli kelimeler ve `ğ, ş, ı, ö, ü, ç` karakterleri daha küçük alt parçalara bölünür. Bu durum hem `context window` tüketimini hem de çıkarım süresini artırır.

3. **`num_ctx` ile `num_predict` arasındaki fark nedir?**
   *Cevap:* `num_ctx` modelin girdi + çıktı toplamında hafızasında tutabileceği maksimum bağlam penceresidir (VRAM'deki KV Cache boyutunu doğrudan belirler). `num_predict` ise yalnızca modelin tek bir yanıtta üreteceği maksimum yeni token sayısını sınırlar.

## Kaynaklar

- [Ollama API Dokümantasyonu (`/api/chat` ve Parametreler)](https://docs.ollama.com/api)
- [Ollama Python Kütüphanesi (`ollama-python`)](https://github.com/ollama/ollama-python)
- [Hugging Face LLM Course — Tokenization & How LLMs Work](https://huggingface.co/learn/llm-course)
- [Google Gemini API — Generation Parameters & Tokens](https://ai.google.dev/gemini-api/docs/text-generation)
