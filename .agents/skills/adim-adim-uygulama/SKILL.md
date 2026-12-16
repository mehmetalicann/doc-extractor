---
name: adim-adim-uygulama
description: Implements one project step while teaching it - plan first, wait for approval, write small code chunks, run them and explain each chunk, then quiz the user. Use whenever writing or changing code in this project.
---

# Öğreterek uygulama

## Talimatlar
1. **Plan:** Bu adımda oluşturulacak/değişecek dosyaları, her birinin görevini ve ilgili ders notunu (`docs/dersler/...`) listeleyen kısa bir uygulama planı çıkar. Kullanıcı onaylamadan devam etme.
2. **Küçük parçalar:** Kodu tek seferde değil, 20–40 satırlık parçalar hâlinde yaz. Her parçadan sonra:
   - Ne yaptığını 2–4 cümleyle anlat.
   - Ders notundaki hangi kavrama karşılık geldiğini belirt.
   - Mümkünse çalıştır ve çıktıyı göster.
3. **Mini alıştırma:** Her adımda kullanıcıya isteğe bağlı küçük bir değişiklik görevi ver (ör. "temperature'ı 0.8 yap, çıktı nasıl değişti?"). Kullanıcı yaparsa kodunu incele.
4. **Hata olursa:** Hatayı düzeltmeden önce hatanın sebebini öğretici şekilde açıkla.
5. **Kapanış:** 3–5 soruluk mini sınav yap, cevapları düzelt. Sonra `docs/ilerleme.md` (adım tamamlandı + öğrenilenler) ve `docs/kararlar.md` (seçim, gerekçe, alternatif) dosyalarını güncelle, commit mesajı öner.

## Kısıtlar
- Plan onayı olmadan dosya oluşturma veya paket kurma.
- Açıklanmamış "sihirli" kod bırakma; her kütüphane çağrısının neden orada olduğu söylenmeli.