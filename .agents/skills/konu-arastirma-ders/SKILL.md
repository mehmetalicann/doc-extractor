---
name: konu-arastirma-ders
description: Researches an AI engineering topic on the web and writes a detailed Turkish lesson summary with sources into docs/dersler/. Use before every project step, or when the user asks to learn, explain or research a concept (LLM, prompt, structured output, eval, FastAPI, Docker, etc.).
---

# Konu araştırma ve ders özeti

## Amaç
Projenin o anki adımında kullanılacak konuyu, güncel ve güvenilir kaynaklardan araştırıp kalıcı bir ders notuna çevirmek.

## Talimatlar
1. Konuyu en az 3 kaynaktan araştır. Öncelik sırası: resmî dokümantasyon (Ollama, Pydantic, FastAPI, Google AI, Hugging Face), tanınmış eğitim kaynakları (DeepLearning.AI, Hugging Face Course), sonra kaliteli blog yazıları. Tarihi eski (2 yıldan eski) kaynakları güncel bilgiyle doğrula.
2. Dosyayı `docs/dersler/NN-konu-adi.md` olarak yaz (NN = adım numarası). Şu başlıkları kullan:
   - **Bu konu hangi problemi çözüyor?** (1 paragraf)
   - **Temel kavramlar** (basitten zora, her biri 2–4 cümle)
   - **Günlük hayattan benzetme** (kodsuz)
   - **Minimal örnek** (en fazla 15–20 satır, çalıştırılabilir Python)
   - **Bu projede nerede kullanacağız?** (projemizdeki somut yeri)
   - **Sık yapılan hatalar ve tuzaklar**
   - **Mülakatta sorulabilecek 3 soru** (cevaplarıyla)
   - **Kaynaklar** (başlık + URL listesi)
3. Ders dili Türkçe; teknik terimlerin İngilizcesini parantez içinde ver.
4. Yazdıktan sonra kullanıcıya 5–6 maddelik kısa bir özet ver.

## Kısıtlar
- Kaynaklardan uzun alıntı yapma, kendi cümlelerinle anlat.
- Emin olmadığın bilgiyi kesinmiş gibi yazma; "doğrulanmalı" diye işaretle.