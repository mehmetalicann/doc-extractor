"""Thin Ollama chat client wrapper returning text and inference metrics."""

from dataclasses import dataclass
import os
from typing import Any, Sequence

from dotenv import load_dotenv
from ollama import Client

load_dotenv()
DEFAULT_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")


@dataclass(frozen=True)
class LLMResult:
    """Structured container for model output and token/latency metrics."""

    content: str
    model: str
    prompt_tokens: int
    output_tokens: int
    eval_duration_sec: float
    tokens_per_sec: float


def chat_messages(
    messages: Sequence[dict[str, str]],
    model: str | None = None,
    temperature: float = 0.0,
    num_ctx: int = 4096,
    num_predict: int = 512,
    response_format: dict[str, Any] | str | None = None,
) -> LLMResult:
    """Send a full message list to Ollama /api/chat with optional JSON schema format."""
    client = Client(host=DEFAULT_HOST)
    kwargs: dict[str, Any] = {
        "model": model or DEFAULT_MODEL,
        "messages": list(messages),
        "options": {"temperature": temperature, "num_ctx": num_ctx, "num_predict": num_predict},
    }
    if response_format is not None:
        kwargs["format"] = response_format

    response = client.chat(**kwargs)
    prompt_tokens = response.prompt_eval_count or 0
    output_tokens = response.eval_count or 0
    eval_sec = (response.eval_duration or 0) / 1e9
    speed = output_tokens / eval_sec if eval_sec > 0 else 0.0

    return LLMResult(
        content=response.message.content or "",
        model=response.model or (model or DEFAULT_MODEL),
        prompt_tokens=prompt_tokens,
        output_tokens=output_tokens,
        eval_duration_sec=eval_sec,
        tokens_per_sec=speed,
    )


def generate_chat(
    prompt: str,
    system_prompt: str = "",
    model: str | None = None,
    temperature: float = 0.0,
    num_ctx: int = 4096,
    num_predict: int = 512,
) -> LLMResult:
    """Call Ollama /api/chat with a single user prompt and return text plus metrics."""
    messages: list[dict[str, str]] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    return chat_messages(
        messages=messages,
        model=model,
        temperature=temperature,
        num_ctx=num_ctx,
        num_predict=num_predict,
    )
