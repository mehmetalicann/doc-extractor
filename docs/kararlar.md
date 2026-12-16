# Karar günlüğü

| Tarih | Karar | Gerekçe | Alternatif |
|---|---|---|---|

| 2026-12-16 | Yerel model olarak `qwen2.5:7b` (`Q4_K_M`) seçildi | 8 GB VRAM bütçesinde `%100 GPU` (4.8 GB) olarak sığıyor, Türkçe ve yapılandırılmış JSON üretiminde güçlü | `qwen3:8b`, `llama3.1:8b` |
| 2026-12-16 | Python istemcisi olarak resmi `ollama==0.6.5` paketi `.venv` içine kuruldu | PyPI'daki güncel sürüm, Pydantic `model_json_schema()` ile doğrudan uyumlu ve hafif | `requests`/`httpx` ile ham REST çağrısı veya `openai` SDK |
