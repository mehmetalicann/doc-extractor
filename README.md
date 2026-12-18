# Turkish Invoice Information Extractor (`doc-extractor`)

## 1. Problem and Goal

Extracting structured accounting fields from Turkish invoices (varying date formats, `1.250,00 TL` currency formatting, multi-line tables, and scanned PDFs) is brittle with regular expressions and expensive or privacy-sensitive with cloud-only LLM APIs. This project builds a production-ready FastAPI service that extracts 7 core fields (`vendor`, `buyer`, `invoice_no`, `date`, `items`, `tax_amount`, `total_amount`) into schema-validated JSON using a free local 7B model (`qwen2.5:7b` on an 8 GB VRAM GPU) with an optional Google Gemini cloud provider. **Success criterion:** ≥ 85% field-level accuracy on a held-out 24-invoice synthetic evaluation set — **achieved 100.0% field-level accuracy and 100.0% document exact match**.

## 2. Demo

### Request (`POST /extract/text`)

```bash
curl -X POST http://localhost:8000/extract/text \
  -H "Content-Type: application/json" \
  -d '{
    "text": "SATICI: Boğaziçi Yazılım A.Ş.\nALICI: Karadeniz Lojistik Ltd. Şti.\nFATURA NO: BGD-2026-0088 | TARİH: 21.11.2026\n1) API Entegrasyon Hizmeti - 2 Adet x 1.500,00 TL = 3.000,00 TL\nKDV (%20): 600,00 TL | GENEL TOPLAM: 3.600,00 TL",
    "provider": "ollama",
    "prompt_version": "v2"
  }'
```

### Response (`200 OK`)

```json
{
  "data": {
    "vendor": "Boğaziçi Yazılım A.Ş.",
    "buyer": "Karadeniz Lojistik Ltd. Şti.",
    "invoice_no": "BGD-2026-0088",
    "date": "2026-11-21",
    "items": [
      {
        "name": "API Entegrasyon Hizmeti",
        "quantity": 2.0,
        "unit_price": 1500.0,
        "total": 3000.0
      }
    ],
    "tax_amount": 600.0,
    "total_amount": 3600.0
  },
  "provider": "ollama",
  "model": "qwen2.5:7b",
  "attempts": 1,
  "duration_sec": 3.42
}
```

## 3. Architecture

```mermaid
flowchart LR
    Client["Client (REST / Swagger)"] --> API["FastAPI (src/api.py)"]
    API -->|"/extract/pdf"| PDF["PDF Reader (pdfplumber)"]
    PDF -->|"Chars >= 30 (Digital)"| Prompt["Prompt Builder (v2 + XML + Few-Shot)"]
    PDF -->|"Chars < 30 (Scanned)"| OCR["RapidOCR (200 DPI ONNX)"]
    OCR --> Prompt
    API -->|"/extract/text"| Prompt
    Prompt -->|"Default (Local, Free)"| Ollama["Ollama qwen2.5:7b (JSON Schema)"]
    Prompt -->|"Optional (Cloud)"| Gemini["Gemini 3.5 Flash Lite (response_schema)"]
    Ollama --> Validate["Pydantic v2 InvoiceData Validator"]
    Gemini --> Validate
    Validate -->|"ValidationError (<=3 retries)"| Ollama
    Validate -->|"Valid JSON"| Client
```

## 4. Tech Stack and Why

- **Ollama + `qwen2.5:7b` (`Q4_K_M`)**: Fits 100% on an 8 GB VRAM RTX 4060 (`4.8 GB` footprint, `num_ctx=4096`) with strong Turkish comprehension and zero API cost/privacy leakage.
- **`ollama==0.6.5` & `pydantic==2.14.4`**: Native grammar-constrained Structured Outputs via `InvoiceData.model_json_schema()` and fast `model_validate_json()` validation with `ge=0` and ISO date checks.
- **`google-genai==3.11.1` (`gemini-3.5-flash-lite`)**: Official Google GenAI SDK used for objective local-vs-cloud benchmarking with `response_schema=InvoiceData` and free-tier `429` backoff.
- **`pdfplumber==0.11.11`**: MIT-licensed, layout-aware (`layout=True`) native PDF extractor that preserves multi-column invoice tables better than `pypdf` without `PyMuPDF`'s AGPL-3.0 constraints.
- **`rapidocr-onnxruntime==1.4.4`**: Lightweight, pure-`pip` ONNX OCR fallback for scanned PDFs requiring zero external Windows binaries (no Tesseract/Poppler `.exe` or multi-GB PyTorch).
- **`fastapi==0.168.2` & `uvicorn==0.55.0`**: Auto-documented OpenAPI (`/docs`) REST layer using synchronous `def` routes so blocking LLM/PDF/OCR work runs safely in FastAPI's threadpool.
- **`pytest==9.2.0`**: Offline unit and `TestClient` + `monkeypatch` API tests (`11 passed in ~2s`) decoupled from live LLM availability.
- **Docker (`python:3.12-slim`)**: Reproducible container packaging with layer caching, `.dockerignore` secret isolation, non-root `appuser`, and `host.docker.internal` bridging to host Ollama.

## 5. Setup and Run

### Local (Windows PowerShell / `.venv`)

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Pull the local 7B model in Ollama
ollama pull qwen2.5:7b

# 4. (Optional) Configure environment variables for Gemini comparison
Copy-Item .env.example .env
# Edit .env and set GEMINI_API_KEY=...

# 5. Run unit and API tests (offline)
pytest -v

# 6. Start the FastAPI server (Swagger UI at http://127.0.0.1:8000/docs)
uvicorn src.api:app --reload
```

### Run the Evaluation Suite

```powershell
# Local Ollama benchmark (24 synthetic Turkish invoices)
python -m eval.run_eval --provider ollama --model qwen2.5:7b --prompt-version v2

# Optional Gemini free-tier benchmark (with RPM-safe delay)
python -m eval.run_eval --provider gemini --model gemini-3.5-flash-lite --prompt-version v2 --delay 4.5
```

### Docker (Connecting to Host Ollama)

```powershell
# Build and start via Docker Compose (maps port 8000 and bridges host.docker.internal:11434)
docker compose up --build

# Or build and run directly
docker build -t doc-extractor:local .
docker run --rm -p 8000:8000 -e OLLAMA_HOST=http://host.docker.internal:11434 doc-extractor:local
```

## 6. Evaluation

Measured on 24 held-out synthetic Turkish invoices (`eval/data/inv_01`–`inv_24`, zero overlap with `few-shot` examples) using deterministic normalization (`1.250,00 TL` → `1250.0` with ±0.01 tolerance, ISO `YYYY-MM-DD` dates, Turkish `İ/I` casing, order-insensitive line-item matching):

| Date | Model | Prompt | Cases | Avg Field (%) | Exact Match (%) | Invalid JSON (%) | Avg Latency (s) | `vendor` | `buyer` | `invoice_no` | `date` | `items` | `tax_amount` | `total_amount` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-18 | `qwen2.5:7b` | `v1` | 24 | 98.8% | 91.7% | 0.0% | 5.82 | 100.0% | 100.0% | 100.0% | 100.0% | 91.7% | 100.0% | 100.0% |
| 2026-12-18 | `qwen2.5:7b` | `v2` | 24 | **100.0%** | **100.0%** | 0.0% | 6.30 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2026-12-18 | `gemini-3.5-flash-lite` | `v2` | 24 | **100.0%** | **100.0%** | 0.0% | **3.71** | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |

**Takeaway:** A single-variable prompt iteration (`v1 → v2`) fixed both baseline line-item errors without regressions, bringing local `qwen2.5:7b` to 100% exact match. `gemini-3.5-flash-lite` matched accuracy at ~1.7× lower latency (`3.71s` vs `6.30s`), while local Ollama remains the default for invoice privacy and zero rate limits.

## 7. What I Tried That Didn't Work

- **Zero-shot prompting on sparse invoices**: Without `few-shot` examples, `qwen2.5:7b` missed `quantity: 2` in `"Şehir İçi Kurye Gönderimi (2 paket) Toplam: 480,00 TL"` and hallucinated `unit_price: 480.0`. Adding 2 diverse `few-shot` examples (one with explicit `null` fields) fixed this at the cost of ~525 extra input tokens.
- **Implicit unit/arithmetic assumptions in `prompt v1`**: On `inv_06` (`"1 Sefer"`), the model left the unit inside the item name because examples only showed `"Adet"`; on `inv_18`, it mentally divided `1900 / 2` to invent `unit_price: 950.0`. Adding two general rules in `prompt v2` resolved both without overfitting.
- **Broad `except Exception` in `eval/run_eval.py`**: Initially, an Ollama startup `ConnectionError` was misclassified as `"Invalid JSON"`. Narrowing the handler to `(RuntimeError, ValueError)` ensures transport outages fail fast instead of polluting `eval/results.md`.
- **Deprecated Gemini model ID (`gemini-2.5-flash`)**: Returned `404 NOT_FOUND` for new free-tier API keys; a 1-call smoke test caught this early and switched to `gemini-3.5-flash-lite`.
- **Lightweight ONNX OCR diacritics**: On scanned Turkish PDFs, `RapidOCR`'s default multilingual model extracted all amounts/dates/items accurately but flattened `ş/ı` to ASCII `s/i` (`Bilişim A.Ş.` → `Bilisim A.S.`).

## 8. Next Steps

- Expand the `eval` suite with real-world noisy scanned PDFs (skewed scans, multi-page invoices, discounts, and withholding tax / *tevkifat* lines) and track OCR-end-to-end accuracy.
- Add structured logging, request IDs, and Prometheus/OpenTelemetry latency metrics to `src/api.py`.
- Evaluate newer 8B local models (e.g., `qwen3:8b`) and optional Turkish-specialized OCR weights against the same `eval/results.md` benchmark.
