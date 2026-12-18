# Adım 8: Konteynerleştirme (`Docker`) ve Portfolyo Dokümantasyonu

## Bu konu hangi problemi çözüyor?

Bir AI servisi senin bilgisayarında Python 3.12 ve `.venv` ile kusursuz çalışsa bile, başka bir geliştiricinin makinesinde veya bir sunucuda işletim sistemi farkları, eksik sistem kütüphaneleri (ör. OpenCV'nin ihtiyaç duyduğu Linux paylaşımlı kütüphaneleri) veya farklı paket sürümleri yüzünden ilk adımda patlayabilir ("benim bilgisayarımda çalışıyordu" problemi). Ayrıca iyi yazılmış ama kurulumu, mimarisi ve ölçüm sonuçları belgelenmemiş bir proje portfolyoda değerini gösteremez. **Docker** ile uygulamanın tüm çalışma zamanını tek bir taşınabilir imajda paketlemek ve **portfolyo kalitesinde `README.md`** ile mimariyi, kararları ve `eval` sonuçlarını sunmak projeyi üretime ve teknik mülakatlara hazır hâle getirir.

## Temel kavramlar

- **İmaj (`Image`) ve Konteyner (`Container`):** Docker imajı, uygulamanın çalışması için gereken Python sürümünü, bağımlılıklarını ve kodunu içeren salt okunur bir şablondur (`Dockerfile` tarifinden üretilir). Konteyner ise bu imajın çalışan canlı bir örneğidir; durdurulup yeniden başlatıldığında her makinede birebir aynı ortamı sunar.

- **İnce Taban İmaj (`python:3.12-slim`) ve Katman Önbellekleme (`Layer Caching`):** Tam Debian Python imajı yerine `python:3.12-slim` seçmek imaj boyutunu ve saldırı yüzeyini küçültürken `glibc` uyumlu tekerlekleri (`wheel`) sorunsuz kurar (`alpine` ise `musl` yüzünden `onnxruntime`/`opencv` derleme hataları çıkarabilir). `Dockerfile` içinde önce yalnızca `requirements.txt` kopyalanıp `pip install` çalıştırılır, ardından `src/` kopyalanır; böylece kod değiştiğinde Docker paket katmanını önbellekten (`cache`) anında yeniden kullanır.

- **`.dockerignore` ve Kök Olmayan Kullanıcı (`Non-Root User`):** `.dockerignore`, yerel `.venv/`, `.git/`, `.env` ve `__pycache__/` klasörlerinin Docker build bağlamına girmesini engeller — hem build hızlanır hem de gizli API anahtarları imaj katmanına asla sızmaz. Konteyner içinde ayrı bir sistem kullanıcısı (`USER appuser`) tanımlamak ise olası bir uygulama açığında saldırganın konteynerde `root` yetkisi kazanmasını önler.

- **Konteynerden Host Ollama'ya Bağlanma (`host.docker.internal`):** Docker konteyneri içinde `localhost` (`127.0.0.1`), Windows bilgisayarını değil **konteynerin kendisini** gösterir; bu yüzden konteynerden `http://localhost:11434` adresine istek atmak `Connection Refused` hatası verir. Windows Docker Desktop üzerinde ana bilgisayarda (host) çalışan Ollama sunucusuna ulaşmak için konteynere `-e OLLAMA_HOST=http://host.docker.internal:11434` (veya `docker-compose.yml` ile `extra_hosts: ["host.docker.internal:host-gateway"]`) verilir.

- **Portfolyo Dokümantasyonu (`README.md`):** Teknik bir portfolyo `README.md` dosyası yalnızca "nasıl kurulur" listesi değildir; çözülen problemi ve başarı ölçütünü (≥ %85 hedef → %100.0 sonuç), Mermaid mimari diyagramını, örnek istek/yanıtı, her teknoloji seçiminin tek satırlık gerekçesini (`docs/kararlar.md`'den), `eval/results.md` karşılaştırma tablosunu ve "neler denendi / ne işe yaramadı" derslerini net biçimde sunar.

## Günlük hayattan benzetme

Projeni başka birine göndermeyi, bir kahve dükkânını başka bir şehre taşımaya benzetebilirsin. Sadece kahve makinesini (`src/`) kargolayıp "oradaki elektrik, su ve fincanlarla idare edersin" dersen uyumsuzluk çıkar. **Docker konteyneri**, makineyi, doğru voltaj adaptörünü ve tüm malzemeleri tek bir standart **kargo konteynerine** koymaktır; hangi limana indirirsen indir kapısını açtığın anda aynı şekilde çalışır. **`README.md`** ise konteynerin dışına asılan net kullanım kılavuzu ve menü panosudur.

## Minimal örnek

```python
import os


def resolve_ollama_host() -> str:
    """Return Ollama endpoint; use host.docker.internal when running inside Docker."""
    return os.getenv("OLLAMA_HOST", "http://localhost:11434")


if __name__ == "__main__":
    print("Active Ollama host:", resolve_ollama_host())
```

## Bu projede nerede kullanacağız?

- **Adım 8 (Docker):** `Dockerfile` (`python:3.12-slim`, katman önbellekleme, non-root `appuser`, `uvicorn src.api:app --host 0.0.0.0 --port 8000`), `.dockerignore` (`.venv`, `.env`, `.git`, `eval/data` hariç) ve `docker-compose.yml` (`OLLAMA_HOST=http://host.docker.internal:11434` + opsiyonel `.env` enjeksiyonu) oluşturup Docker Desktop açıksa `docker build` ve `/health` doğrulaması yapacağız.
- **Adım 8 (`portfolyo-readme`):** `portfolyo-readme` skill'inin 8 zorunlu bölümüyle İngilizce portfolyo [`README.md`](file:///c:/Users/MehmetAliCan/Desktop/doc-extractor/README.md) dosyasını yazıp Türkçe 5 maddelik özetini sunacağız.

## Sık yapılan hatalar ve tuzaklar

- **`.env` dosyasını imajın içine `COPY` etmek:** `.dockerignore` içine `.env` eklenmezse gizli `GEMINI_API_KEY` Docker imaj katmanına gömülür; gizli anahtarlar imaja değil çalışma zamanında `--env-file .env` veya `-e` ile verilmelidir.
- **Konteyner içinde `OLLAMA_HOST=http://localhost:11434` bırakmak:** Konteyner kendi içine bağlanmaya çalışır ve Ollama'ya erişemez; host Ollama için `http://host.docker.internal:11434` kullanılmalıdır.
- **`uvicorn` için `--host 127.0.0.1` vermek:** Konteyner içinde `127.0.0.1` dış port eşlemesini (`-p 8000:8000`) engeller; sunucu mutlaka `--host 0.0.0.0` ile dinlemelidir.
- **`opencv-python` kullanan slim imajda eksik sistem kütüphanesini unutmak:** `rapidocr-onnxruntime`'ın çektiği `opencv-python` Linux `slim` imajında `libgl1` ve `libglib2.0-0` ister; bunlar `Dockerfile` içinde `--no-install-recommends` ile kurulmazsa OCR import anında `ImportError` verir.

## Mülakatta sorulabilecek 3 soru

1. **`Dockerfile` içinde neden önce `COPY requirements.txt` + `RUN pip install`, sonra `COPY src/` yazarız?**
   *Cevap:* Docker her satırı bir katman olarak önbelleğe alır (`layer caching`). Kod dosyaları sık değişirken `requirements.txt` nadiren değişir; bağımlılık kurulumunu üst katmana koyduğumuzda kod değişikliklerinden sonra `pip install` tekrar çalışmaz ve build saniyeler içinde biter.

2. **Docker konteyneri içindeki FastAPI servisinden bilgisayarında (host) çalışan Ollama'ya neden `localhost:11434` ile bağlanamazsın?**
   *Cevap:* Her konteynerin kendi izole ağ ad alanı (network namespace) vardır; konteyner içindeki `localhost` konteynerin kendisini işaret eder. Windows/macOS Docker Desktop'ta host makinedeki servise erişmek için `http://host.docker.internal:11434` (Linux'ta `host-gateway` eşlemesiyle) kullanılır.

3. **Bir AI mühendisliği projesinin `README.md` dosyasında sadece kurulum adımları neden yeterli değildir?**
   *Cevap:* AI sistemleri deterministik olmayan bileşenler içerir; bir mühendis veya işe alım ekibi projenin gerçekten çalıştığını görmek için **ölçülebilir başarı metriğini (`eval` tablosu)**, **mimari akışı**, **model/araç seçimlerinin gerekçelerini** ve **neyin işe yaramayıp nasıl düzeltildiğini** (`v1 → v2` hata analizi gibi) görmek ister.

## Kaynaklar

- [Docker Resmi Dokümantasyonu — Best Practices for Writing Dockerfiles](https://docs.docker.com/build/building/best-practices/)
- [FastAPI Resmi Dokümantasyonu — FastAPI in Containers (Docker)](https://fastapi.tiangolo.com/deployment/docker/)
- [Docker Desktop Networking — Connecting to Host (`host.docker.internal`)](https://docs.docker.com/desktop/features/networking/)
