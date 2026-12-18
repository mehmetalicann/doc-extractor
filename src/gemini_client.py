"""Google Gemini API structured invoice extractor using google-genai SDK."""

import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.extractor import ExtractionOutput
from src.prompts import build_extraction_prompt
from src.schemas import InvoiceData

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


def _get_gemini_client() -> genai.Client:
    """Load GEMINI_API_KEY from .env and return an authenticated GenAI client."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        raise RuntimeError("GEMINI_API_KEY is missing or still uses the placeholder in .env")
    return genai.Client(api_key=api_key)


def extract_invoice_gemini(
    invoice_text: str,
    model: str = DEFAULT_GEMINI_MODEL,
    use_few_shot: bool = True,
    prompt_version: str = "v2",
    max_retries: int = 3,
) -> ExtractionOutput:
    """Extract and validate Turkish invoice data via Gemini Structured Outputs."""
    if not invoice_text or not invoice_text.strip():
        raise ValueError("invoice_text must not be empty")

    client = _get_gemini_client()
    system_prompt, user_prompt = build_extraction_prompt(
        invoice_text, use_few_shot=use_few_shot, version=prompt_version
    )

    last_error: Exception | None = None
    for attempt in range(1, max_retries + 1):
        t0 = time.perf_counter()
        try:
            response = client.models.generate_content(
                model=model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=InvoiceData,
                    temperature=0.0,
                ),
            )
            elapsed = time.perf_counter() - t0
            validated = InvoiceData.model_validate_json(response.text)
            usage = getattr(response, "usage_metadata", None)
            in_tok = getattr(usage, "prompt_token_count", 0) or 0
            out_tok = getattr(usage, "candidates_token_count", 0) or 0
            return ExtractionOutput(
                data=validated,
                attempts=attempt,
                total_prompt_tokens=in_tok,
                total_output_tokens=out_tok,
                total_duration_sec=elapsed,
                model=model,
            )
        except Exception as exc:
            last_error = exc
            msg = str(exc)
            if ("429" in msg or "RESOURCE_EXHAUSTED" in msg) and attempt < max_retries:
                time.sleep(20 * attempt)
                continue
            if attempt == max_retries:
                break

    raise RuntimeError(f"Gemini extraction failed after {max_retries} attempts: {last_error}") from last_error
