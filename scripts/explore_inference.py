"""Compare deterministic vs. creative inference parameters on a synthetic invoice."""

from src.llm_client import generate_chat

SAMPLE_INVOICE = """
SATICI: Anadolu Bulut Yazılım A.Ş. | VKN: 1234567890
ALICI: Yıldız Lojistik Ltd. Şti.
FATURA NO: FTR-2026-0198 | TARİH: 14.11.2026
KALEM: Yıllık Sunucu Bakım Hizmeti - 10.000,00 TL
KDV (%20): 2.000,00 TL | GENEL TOPLAM: 12.000,00 TL
""".strip()

SYSTEM_PROMPT = "Verilen faturadan satıcı, fatura no ve toplam tutarı tek kısa cümlede yaz."


def main() -> None:
    """Run two repetitions each for temperature 0.0 and 0.9 and print metrics."""
    for temp in (0.0, 0.9):
        print(f"\n=== temperature={temp} ===")
        for run_idx in (1, 2):
            result = generate_chat(
                prompt=SAMPLE_INVOICE,
                system_prompt=SYSTEM_PROMPT,
                temperature=temp,
                num_ctx=4096,
                num_predict=100,
            )
            print(
                f"[Run {run_idx}] in={result.prompt_tokens} tok, "
                f"out={result.output_tokens} tok, "
                f"{result.tokens_per_sec:.1f} tok/s -> {result.content}"
            )


if __name__ == "__main__":
    main()
