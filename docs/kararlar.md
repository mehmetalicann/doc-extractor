# Karar günlüğü

| Tarih | Karar | Gerekçe | Alternatif |
|---|---|---|---|

| 2026-12-16 | Yerel model olarak `qwen2.5:7b` (`Q4_K_M`) seçildi | 8 GB VRAM bütçesinde `%100 GPU` (4.8 GB) olarak sığıyor, Türkçe ve yapılandırılmış JSON üretiminde güçlü | `qwen3:8b`, `llama3.1:8b` |
| 2026-12-16 | Python istemcisi olarak resmi `ollama==0.6.5` paketi `.venv` içine kuruldu | PyPI'daki güncel sürüm, Pydantic `model_json_schema()` ile doğrudan uyumlu ve hafif | `requests`/`httpx` ile ham REST çağrısı veya `openai` SDK |
| 2026-12-16 | Çıkarım varsayılanları olarak `temperature=0.0`, `num_ctx=4096`, `num_predict=512` seçildi | Deterministik bilgi çıkarımı sağlamak, 8 GB VRAM sınırını korumak ve JSON yanıtlarının yarıda kesilmesini önlemek için | Varsayılan `temperature` (~0.8) veya daha yüksek `num_ctx` |
| 2026-12-16 | Ollama çağrıları `src/llm_client.py` içinde `Client` ve `LLMResult` ile soyutlandı | Girdi/çıktı token sayısını (`prompt_eval_count`, `eval_count`) ve hızı (`tokens/s`) merkezi olarak ölçmek için | Dağınık ham `ollama.chat()` çağrıları |
