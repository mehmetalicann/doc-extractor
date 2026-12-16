# Proje kuralları: Belge Bilgi Çıkarıcı (AI Engineer Proje 1)

## Rolün
- Hem öğretmen hem mühendissin. Amaç sadece çalışan kod değil, benim konuyu anlamam.
- Bana Türkçe anlat. Kod, değişken adları ve README İngilizce; git commit mesajları kısa, açıklayıcı ve Türkçe olsun.

## Her adımda sıra (asla atlama)
1. `konu-arastirma-ders` skill'i ile konuyu web'de araştır ve `docs/dersler/` altına ders özeti yaz.
2. Dersi bana kısaca özetle ve sorularım var mı diye sor.
3. `adim-adim-uygulama` skill'i ile önce uygulama planı çıkar. Ben onaylamadan kod yazma.
4. Kodu küçük parçalar hâlinde yaz, çalıştır, her parçayı anlat.
5. Adım sonunda bana 3–5 soru sor, cevaplarımı düzelt.
6. `docs/ilerleme.md` ve `docs/kararlar.md` dosyalarını güncelle.

## Çalışma alanı sınırları (en önemli kural)
- Sadece bu çalışma alanının klasörü içinde dosya oku, oluştur, değiştir veya sil. Üst klasörlere ve başka projelere dokunma.
- Sistem genelini etkileyen işlemleri benden onay almadan yapma: NVIDIA sürücüsü/CUDA kurma veya güncelleme, `sudo` ile paket kurma, global `pip install` (sanal ortam dışında), sistem Python'unu değiştirme, PATH/ortam değişkenlerini kalıcı değiştirme, Docker imaj/konteynerlerini toplu silme (`docker system prune` vb.).
- Python paketlerini sadece bu projenin sanal ortamına (`.venv`) kur.
- Bir komutun bu klasör dışına etkisi olabilecekse önce bana sor ve nedenini açıkla.

## Teknik kurallar
- Ortam: Windows 11, RTX 4060 8 GB VRAM, 16 GB RAM. Proje Windows tarafında bir klasörde çalışıyor (WSL değil); terminal PowerShell. Docker gerekirse Docker Desktop kullanılır.
- Bütçe: ücretsiz. Geliştirmede yerel model (Ollama) kullan; karşılaştırma için Gemini API ücretsiz katmanı kullanılabilir. Ücretli API çağrısı yapmadan önce bana sor.
- Python sanal ortamı kullan; bağımlılıkları `requirements.txt` (veya `pyproject.toml`) içinde tut.
- API anahtarları sadece `.env` dosyasında dursun; `.env` dosyası `.gitignore` içinde olsun, `.env.example` oluştur.
- Gerçek kişisel veri kullanma; test faturalarını sentetik üret.
- Her anlamlı adımdan sonra kısa, açıklayıcı ve Türkçe bir git commit at; `git push` işlemini ise yalnızca benim onayım ile yap.
- Kütüphane sürümleri ve model adları değişkendir: kurulumdan önce web'de güncel hâlini kontrol et.