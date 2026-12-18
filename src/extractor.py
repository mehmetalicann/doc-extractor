"""Structured invoice extraction pipeline with Pydantic validation and retry loop."""

from collections.abc import Callable
from dataclasses import dataclass
from pydantic import ValidationError

from src.llm_client import LLMResult, chat_messages
from src.prompts import build_extraction_prompt
from src.schemas import InvoiceData


@dataclass(frozen=True)
class ExtractionOutput:
    """Validated invoice data paired with cumulative usage metrics."""

    data: InvoiceData
    attempts: int
    total_prompt_tokens: int
    total_output_tokens: int
    total_duration_sec: float
    model: str


def format_validation_errors(exc: ValidationError) -> str:
    """Format Pydantic ValidationError details into concise LLM feedback lines."""
    lines = []
    for err in exc.errors():
        loc = " -> ".join(str(part) for part in err["loc"]) or "root"
        lines.append(f"- Field '{loc}': {err['msg']}")
    return "\n".join(lines)


def extract_invoice(
    invoice_text: str,
    model: str | None = None,
    use_few_shot: bool = True,
    max_retries: int = 3,
    prompt_version: str = "v2",
    chat_fn: Callable[..., LLMResult] = chat_messages,
) -> ExtractionOutput:
    """Extract and validate Turkish invoice data, retrying on validation errors."""
    if not invoice_text or not invoice_text.strip():
        raise ValueError("invoice_text must not be empty")
    if max_retries < 1:
        raise ValueError("max_retries must be at least 1")

    system_prompt, user_prompt = build_extraction_prompt(
        invoice_text, use_few_shot=use_few_shot, version=prompt_version
    )
    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}]
    schema = InvoiceData.model_json_schema()

    total_in = total_out = 0
    total_sec = 0.0
    last_error: Exception | None = None

    for attempt in range(1, max_retries + 1):
        result = chat_fn(messages=messages, model=model, temperature=0.0, response_format=schema)
        total_in += result.prompt_tokens
        total_out += result.output_tokens
        total_sec += result.eval_duration_sec

        try:
            validated = InvoiceData.model_validate_json(result.content)
            return ExtractionOutput(
                data=validated,
                attempts=attempt,
                total_prompt_tokens=total_in,
                total_output_tokens=total_out,
                total_duration_sec=total_sec,
                model=result.model,
            )
        except ValidationError as exc:
            last_error = exc
            if attempt == max_retries:
                break
            error_text = format_validation_errors(exc)
            messages.append({"role": "assistant", "content": result.content})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "Your previous JSON failed validation:\n"
                        f"{error_text}\n"
                        "Return only a corrected JSON object matching the schema."
                    ),
                }
            )

    raise RuntimeError(f"Extraction failed after {max_retries} attempts: {last_error}") from last_error
