# Adım 0: Yerel LLM Çalıştırma, Kuantizasyon ve VRAM Hesabı

## Bu konu hangi problemi çözüyor?

Büyük Dil Modelleri (Large Language Models - LLM), milyarlarca ağırlık (weight) parametresinden oluştuğu için varsayılan tam hassasiyetli (FP16) hâlleriyle 8 GB VRAM'e sahip tüketici ekran kartlarına sığmaz; örneğin 7–8 milyar parametreli bir model yalnızca ağırlıklar için ~14–16 GB bellek ister. Ayrıca bulut API'lerine her istek göndermek hem bütçe maliyeti yaratır hem de fatura gibi hassas verilerin dış sunuculara çıkmasına yol açar. Yerel çıkarım motorları (local inference engine), kuantizasyon (quantization) ve doğru VRAM planlaması sayesinde 7–8B sınıfı modelleri ücretsiz, çevrimdışı ve %100 GPU hızında kendi bilgisayarımızda çalıştırabiliriz.

## Temel kavramlar

- **Parametre ve Ağırlık Hassasiyeti (Parameters & Precision):** Bir LLM'in öğrendiği bilgi, milyarlarca sayısal ağırlık (parameter) içinde tutulur ve bu sayılar genelde 16-bit kayan nokta (`FP16` veya `BF16`, parametre başına 2 bayt) formatında eğitilir. 8 milyar (8B) parametreli bir modelin yalnızca ağırlıkları `FP16` formatında yaklaşık `8 × 2 = 16 GB` bellek kaplar. Bu nedenle 8 GB VRAM'li bir RTX 4060'ta `FP16` modeli doğrudan GPU'ya sığdırmak mümkün değildir.

- **Kuantizasyon (Quantization):** Model ağırlıklarını yüksek hassasiyetli `FP16` formatından daha düşük bit genişliğine (örneğin 8-bit `Q8_0` veya 4-bit `Q4_K_M`) sıkıştırma tekniğidir. Ağırlıklar daha az bitle temsil edildiği için bellek kullanımı ve bellek bant genişliği ihtiyacı dramatik biçimde düşer, çıkarım hızı artar. Doğru seçilmiş 4-bit kuantizasyon (`Q4_K_M`, parametre başına ortalama ~4.85 bit), doğruluk kaybını minimumda tutarak 7–8B modelleri ~4.7–5.2 GB aralığına indirir.

- **GGUF ve Ollama (GGUF Format & Local Runner):** `GGUF` (`llama.cpp` ekosistemi tarafından kullanılan birleşik model formatı), kuantize edilmiş model ağırlıklarını, sözlük (tokenizer) bilgisini ve meta verileri tek dosyada toplar ve GPU ile CPU arasında katman paylaşımına (offloading) olanak tanır. Ollama ise GGUF modellerini indirmeyi, GPU'da sunucu olarak çalıştırmayı ve REST/Python API üzerinden çağırmayı tek komuta indiren yerel çalıştırma aracıdır.

- **KV Önbelleği ve Bağlam Penceresi (KV Cache & Context Window):** Model bir metni işlerken önceki token'ların dikkat (attention) hesaplamalarını tekrar yapmamak için Anahtar-Değer (`Key-Value`) tensörlerini VRAM'de saklar; buna `KV Cache` denir. Bağlam uzunluğu (`num_ctx`) büyüdükçe (örneğin 4.096'dan 32.768 token'a çıktıkça) KV Cache tüketimi doğrusal olarak artar ve bazen model ağırlıklarından bile fazla VRAM kaplayabilir. Ollama, 24 GB altı VRAM'e sahip GPU'larda varsayılan bağlam uzunluğunu 4.096 token (`4k`) olarak ayarlayarak belleği korur.

- **Toplam VRAM Hesabı ve GPU Offloading (Memory Budget & Offloading):** Bir modelin GPU'da sorunsuz çalışması için gereken toplam bellek kabaca `Toplam VRAM ≈ Model Ağırlıkları + KV Cache + Çalışma Zamanı Payı (Overhead ~0.5–1 GB)` formülüyle hesaplanır. Eğer toplam ihtiyaç fiziksel 8 GB VRAM'i aşarsa Ollama fazla katmanları otomatik olarak sistem RAM'ine ve CPU'ya taşır (`CPU offloading`); bu durumda model çalışmaya devam eder ancak token üretim hızı ciddi oranda düşer. `ollama ps` komutuyla modelin `%100 GPU` üzerinde çalışıp çalışmadığı doğrulanabilir.

- **7–8B JSON / Yapılandırılmış Çıktı Modelleri (Model Selection for 8 GB VRAM):** Güncel Ollama kütüphanesinde `qwen2.5:7b` (~4.7 GB `Q4_K_M`), `qwen3:8b` (~5.2 GB `Q4_K_M`) ve `llama3.1:8b` (~4.9 GB `Q4_K_M`) modelleri 8 GB VRAM bütçesine sığan başlıca adaylardır. Özellikle `Qwen2.5` ve `Qwen3` ailesi talimat takibi, çok dilli metin anlama (Türkçe dahil) ve Ollama'nın şema zorlamalı JSON çıktısı (`Structured Outputs`) özellikleriyle yüksek uyum gösterir (kesin performans kendi eval setimizle doğrulanacaktır).

## Günlük hayattan benzetme

8 GB VRAM'i çalışma masanın yüzeyi, sistem RAM'ini ise odanın köşesindeki kitaplık gibi düşün. `FP16` formatındaki dev bir ansiklopedi serisi (16 GB) masaya hiç sığmaz; her sayfaya bakmak için sürekli kitaplığa yürümek (CPU/RAM offloading) zorunda kalırsın ve işin çok yavaşlar. Kuantizasyon (`Q4_K_M`), bu ansiklopedideki her bilginin özünü koruyarak onu daha ince yazılı bir cep baskısına (~5 GB) dönüştürmektir. Böylece kitabın tamamı masana sığar; kalan ~3 GB'lık masa alanını da o an okuduğun not kâğıtlarına (`KV Cache`) ve kalem-defterine (`Runtime Overhead`) ayırarak işi kesintisiz ve çok hızlı tamamlarsın.

## Minimal örnek

```python
from ollama import chat

response = chat(
    model="qwen2.5:7b",
    messages=[
        {"role": "system", "content": "Kısa ve net cevap ver."},
        {"role": "user", "content": "Kuantizasyon neden VRAM tasarrufu sağlar?"},
    ],
    options={
        "temperature": 0,
        "num_ctx": 4096,
    },
)

print(response.message.content)
```

## Bu projede nerede kullanacağız?

- **Adım 0 (Şimdi):** RTX 4060 (8 GB VRAM) üzerinde tamamen GPU'da (`100% GPU`) çalışacak 7–8B `Q4_K_M` modelimizi (ör. `qwen2.5:7b` ve/veya `qwen3:8b`) indirip `ollama ps` ile VRAM kullanımını doğrulayacağız.
- **Adım 1–4:** Türkçe fatura metinlerini 4.096 token bağlam penceresi içinde işleyerek hızlı ve ücretsiz yerel çıkarım yapacağız; Pydantic JSON şemalarını Ollama'nın `format` parametresiyle modele bağlayacağız.
- **Adım 5–6:** Seçtiğimiz yerel kuantize modelin fatura alanlarındaki doğruluğunu ölçüp (≥ %85 hedefi), gerekirse alternatif 7–8B yerel modellerle ve ücretsiz Gemini API ile karşılaştıracağız.

## Sık yapılan hatalar ve tuzaklar

- **Sadece model dosya boyutuna bakıp VRAM yeter sanmak:** Diskte 5.2 GB görünen bir model, `num_ctx` değeri 16.384 veya 32.768 yapıldığında KV Cache yüzünden 8 GB VRAM'i aşar ve sessizce CPU'ya taşarak 5–10 kat yavaşlar.
- **Windows masaüstü ve arka plan uygulamalarını unutmak:** Windows'ta ekran kartı masaüstü arayüzünü, tarayıcıyı ve IDE'yi de beslediği için 8 GB VRAM'in tamamı boş değildir (genelde ~0.5–1 GB sistem tarafından kullanılır; gerçek boş alan `nvidia-smi` ile doğrulanmalıdır).
- **Paralel isteklerde KV Cache çarpanını hesaplamamak:** Ollama aynı anda birden fazla paralel istek işlerse her aktif bağlam için ek KV Cache ayrılır; geliştirme sırasında 8 GB kartta tek istekle ilerlemek daha güvenlidir.
- **Kuantizasyonu aşırı düşürmek:** `Q2_K` gibi çok agresif kuantizasyonlar VRAM'i 3 GB civarına indirse de Türkçe fatura kalemleri, tarih ve virgüllü sayı formatlarında doğruluk kaybına ve bozuk JSON üretimine yol açabilir.

## Mülakatta sorulabilecek 3 soru

1. **8 GB VRAM'li bir GPU'da 7B veya 8B parametreli bir LLM'i neden varsayılan FP16 formatıyla çalıştıramayız ve Q4_K_M bunu nasıl çözer?**
   *Cevap:* `FP16` formatında her parametre 2 bayt yer kaplar; 8B model sadece ağırlıklar için ~16 GB bellek ister, buna KV Cache ve runtime overhead eklenince 8 GB VRAM'in iki katını aşar. `Q4_K_M` kuantizasyonu ağırlıkları ortalama ~4.85 bit/parametre düzeyine sıkıştırarak ağırlık boyutunu ~4.8–5.2 GB'a indirir ve kalan ~3 GB'lık alanı KV Cache ile çalışma zamanı için bırakır.

2. **Model ağırlıkları 5 GB olmasına rağmen bağlam uzunluğunu (`num_ctx`) çok artırdığımızda neden Out-of-Memory veya CPU offloading yaşanır?**
   *Cevap:* Çünkü GPU belleğinde yalnızca model ağırlıkları değil, girilen ve üretilen tüm token'ların dikkat anahtar-değer tensörlerini tutan `KV Cache` de saklanır. `num_ctx` büyüdükçe KV Cache belleği doğrusal olarak artar ve ağırlıklar + KV Cache + overhead toplamı 8 GB sınırını geçtiğinde GPU taşması oluşur.

3. **Ollama'da bir modelin gerçekten tamamen GPU'da çalıştığını nasıl doğrularsın ve KV Cache belleğini azaltmak için hangi yöntemler vardır?**
   *Cevap:* Model çalışırken terminalde `ollama ps` komutu çalıştırılıp `PROCESSOR` sütununda `100% GPU` yazdığı doğrulanır. KV Cache tüketimini azaltmak için öncelikle `num_ctx` değerini görev için gereken makul seviyede (ör. `4096`) tutmak, daha uzun bağlam gerektiğinde ise Flash Attention (`OLLAMA_FLASH_ATTENTION=1`) ile birlikte KV Cache kuantizasyonu (`OLLAMA_KV_CACHE_TYPE=q8_0`) kullanmak etkilidir.

## Kaynaklar

- [Ollama Resmi Dokümantasyonu (Context Length, VRAM & GPU)](https://docs.ollama.com/)
- [Ollama Structured Outputs Blog Yazısı](https://ollama.com/blog/structured-outputs)
- [Ollama Python Kütüphanesi (GitHub)](https://github.com/ollama/ollama-python)
- [Ollama Model Kütüphanesi — Qwen2.5](https://ollama.com/library/qwen2.5)
- [Ollama Model Kütüphanesi — Qwen3](https://ollama.com/library/qwen3)
- [Hugging Face Transformers Quantization Dokümantasyonu](https://huggingface.co/docs/transformers/main_classes/quantization)
