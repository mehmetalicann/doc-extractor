---
name: eval-olcum
description: Builds and runs an evaluation set for LLM extraction output - synthetic labeled data, field-level accuracy, model comparison, results table. Use when testing quality, comparing models or prompts, or when the user mentions eval, accuracy or measurement.
---

# Değerlendirme (eval)

## Talimatlar
1. `eval/data/` altında etiketli test verisi tut: her örnek için girdi metni/dosyası + beklenen JSON (`expected.json`).
2. Alan bazlı metrik hesapla: her alan için doğruluk, toplam tam eşleşme oranı, geçersiz JSON oranı, ortalama süre.
3. Sayılar ve tarihler için normalizasyon yap (ör. "1.250,00 TL" = 1250.0) ve bunu kullanıcıya açıkla.
4. Sonuçları `eval/results.md` dosyasına tarihli bir tablo olarak ekle (model, prompt sürümü, metrikler). Eski satırları silme; böylece ilerleme görünür.
5. Her ölçümden sonra en çok hata yapılan 3 örneği göster ve olası sebebini anlat.

## Kısıtlar
- Eval verisini prompt'a örnek olarak koyma (test sızıntısı); few-shot örnekleri ayrı tut.