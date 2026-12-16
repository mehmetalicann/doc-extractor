"""Verify schema-constrained Ollama extraction and validation retry feedback."""

from src.extractor import extract_invoice
from src.llm_client import LLMResult

SAMPLE_INVOICE = """
SATICI: Boğaziçi Yazılım ve Danışmanlık A.Ş.
ALICI: Karadeniz Lojistik Ltd. Şti.
FATURA NO: BGD-2026-0088 | TARİH: 21.11.2026
1) API Entegrasyon Hizmeti - 2 Adet x 1.500,00 TL = 3.000,00 TL
KDV (%20): 600,00 TL | GENEL TOPLAM: 3.600,00 TL
"""


def run_simulated_retry_demo() -> None:
    """Simulate a ValidationError on attempt 1 and verify feedback-guided recovery."""
    calls = 0

    def fake_chat(messages, **_kwargs) -> LLMResult:
        nonlocal calls
        calls += 1
        if calls == 1:
            bad = '{"vendor": "Test A.Ş.", "date": "21.11.2026", "total_amount": -50}'
            return LLMResult(bad, "mock", 100, 20, 0.1, 200.0)
        print("Retry feedback sent to model:\n" + messages[-1]["content"])
        good = '{"vendor": "Test A.Ş.", "date": "2026-11-21", "total_amount": 50.0}'
        return LLMResult(good, "mock", 130, 20, 0.1, 200.0)

    out = extract_invoice("Test A.Ş. 21.11.2026 50 TL", chat_fn=fake_chat)
    print(f"\n[Simulated Retry] attempts={out.attempts}, data={out.data}")


def main() -> None:
    """Run live Ollama structured extraction and the simulated retry test."""
    live_out = extract_invoice(SAMPLE_INVOICE)
    print(f"[Live Ollama] attempts={live_out.attempts}, in={live_out.total_prompt_tokens}, out={live_out.total_output_tokens}")
    print(live_out.data.model_dump_json(indent=2))
    print("\n" + "-" * 40)
    run_simulated_retry_demo()


if __name__ == "__main__":
    main()
