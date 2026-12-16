"""Compare zero-shot vs. few-shot prompt outputs on synthetic Turkish invoices."""

import json
from src.llm_client import generate_chat
from src.prompts import build_extraction_prompt

TEST_INVOICES = {
    "standard_invoice": """
SATICI: Marmara Bilgi Sistemleri Ltd. Şti. | VKN: 9876543210
ALICI: Delta Mimarlık A.Ş.
FATURA NO: MBS-2026-0412 | DÜZENLEME TARİHİ: 14.11.2026
1. Yıllık Bakım Sözleşmesi - 1 Adet x 2.450,00 TL = 2.450,00 TL
2. Ek Depolama (500 GB) - 2 Adet x 350,00 TL = 700,00 TL
Ara Toplam: 3.150,00 TL | KDV (%20): 630,00 TL | GENEL TOPLAM: 3.780,00 TL
""",
    "sparse_invoice": """
Ege Kargo ve Dağıtım
Tarih: 02/12/2026
Şehir İçi Kurye Gönderimi (2 paket) Toplam: 480,00 TL
Not: Müşteri talebi üzerine fatura numarası sonra kesilecektir.
""",
}


def main() -> None:
    """Run both prompt modes on each test invoice and check JSON validity."""
    for name, text in TEST_INVOICES.items():
        print(f"\n================ {name} ================")
        for use_few_shot in (False, True):
            mode = "few-shot" if use_few_shot else "zero-shot"
            system_prompt, user_prompt = build_extraction_prompt(text, use_few_shot=use_few_shot)
            result = generate_chat(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.0,
                num_ctx=4096,
                num_predict=512,
            )
            try:
                parsed = json.loads(result.content)
                valid_json = True
                pretty = json.dumps(parsed, ensure_ascii=False)
            except json.JSONDecodeError:
                valid_json = False
                pretty = result.content.strip()

            print(
                f"[{mode}] valid_json={valid_json} | "
                f"in={result.prompt_tokens} tok, out={result.output_tokens} tok\n{pretty}"
            )


if __name__ == "__main__":
    main()
