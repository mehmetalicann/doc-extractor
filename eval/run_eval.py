"""Run invoice extraction evaluation across eval/data/ and append results to eval/results.md."""

import argparse
from datetime import date
import json
from pathlib import Path
import time
from typing import Any

from eval.metrics import FIELDS, score_prediction
from src.extractor import extract_invoice
from src.gemini_client import DEFAULT_GEMINI_MODEL, extract_invoice_gemini
from src.llm_client import DEFAULT_MODEL

EVAL_DIR = Path(__file__).parent
DATA_DIR = EVAL_DIR / "data"
RESULTS_PATH = EVAL_DIR / "results.md"

TABLE_HEADER = (
    "# Eval Sonuçları\n\n"
    "| Tarih | Model | Prompt | Örnek | Alan Ort. (%) | Tam Eşleşme (%) | Geçersiz JSON (%) | Ort. Süre (sn) | "
    "vendor | buyer | invoice_no | date | items | tax_amount | total_amount |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n"
)


def append_results_row(row: str) -> None:
    """Append a dated markdown row to eval/results.md without deleting previous runs."""
    if not RESULTS_PATH.exists():
        RESULTS_PATH.write_text(TABLE_HEADER, encoding="utf-8")
    with RESULTS_PATH.open("a", encoding="utf-8") as fh:
        fh.write(row + "\n")


def run_evaluation(
    model: str,
    prompt_version: str,
    provider: str = "ollama",
    delay: float = 0.0,
) -> None:
    """Execute extraction on every case in eval/data/ and report field metrics + top errors."""
    case_dirs = sorted(p for p in DATA_DIR.iterdir() if p.is_dir())
    if not case_dirs:
        raise FileNotFoundError(f"No eval cases found under {DATA_DIR}")

    field_hits = {field: 0 for field in FIELDS}
    exact_matches = 0
    invalid_count = 0
    latencies: list[float] = []
    error_details: list[dict[str, Any]] = []

    for case_dir in case_dirs:
        raw_text = (case_dir / "input.txt").read_text(encoding="utf-8")
        expected = json.loads((case_dir / "expected.json").read_text(encoding="utf-8"))

        t0 = time.perf_counter()
        predicted: dict[str, Any] | None = None
        err_msg: str | None = None
        try:
            if provider == "gemini":
                out = extract_invoice_gemini(
                    raw_text,
                    model=model,
                    use_few_shot=True,
                    prompt_version=prompt_version,
                )
            else:
                out = extract_invoice(
                    raw_text,
                    model=model,
                    use_few_shot=True,
                    prompt_version=prompt_version,
                )
            predicted = out.data.model_dump()
        except (RuntimeError, ValueError) as exc:
            invalid_count += 1
            err_msg = str(exc)
        elapsed = time.perf_counter() - t0
        latencies.append(elapsed)
        if delay > 0:
            time.sleep(delay)

        scores = score_prediction(predicted, expected)
        for field, ok in scores.items():
            field_hits[field] += int(ok)
        if all(scores.values()):
            exact_matches += 1
        else:
            mismatches = {
                f: {"expected": expected.get(f), "predicted": None if predicted is None else predicted.get(f)}
                for f, ok in scores.items()
                if not ok
            }
            error_details.append({"case_id": case_dir.name, "error": err_msg, "mismatches": mismatches})

    n = len(case_dirs)
    per_field_pct = {f: (field_hits[f] / n) * 100.0 for f in FIELDS}
    avg_field_pct = sum(per_field_pct.values()) / len(FIELDS)
    exact_pct = (exact_matches / n) * 100.0
    invalid_pct = (invalid_count / n) * 100.0
    avg_time = sum(latencies) / n

    row = (
        f"| {date.today().isoformat()} | `{model}` | `{prompt_version}` | {n} | "
        f"{avg_field_pct:.1f}% | {exact_pct:.1f}% | {invalid_pct:.1f}% | {avg_time:.2f} | "
        + " | ".join(f"{per_field_pct[f]:.1f}%" for f in FIELDS)
        + " |"
    )
    append_results_row(row)

    print(f"\n=== Eval Summary ({model} / {prompt_version}, n={n}) ===")
    print(f"Avg Field Accuracy : {avg_field_pct:.1f}%")
    print(f"Document ExactMatch: {exact_pct:.1f}% ({exact_matches}/{n})")
    print(f"Invalid JSON Rate  : {invalid_pct:.1f}% ({invalid_count}/{n})")
    print(f"Avg Latency        : {avg_time:.2f}s")
    for f in FIELDS:
        print(f"  - {f:13s}: {per_field_pct[f]:.1f}% ({field_hits[f]}/{n})")

    error_details.sort(key=lambda item: len(item["mismatches"]), reverse=True)
    print("\n=== Top 3 Most Error-Prone Cases ===")
    if not error_details:
        print("No errors!")
    for item in error_details[:3]:
        print(f"\n[{item['case_id']}] failed_fields={len(item['mismatches'])}")
        if item["error"]:
            print(f"  runtime_error: {item['error']}")
        for field, diff in item["mismatches"].items():
            print(f"  * {field}: expected={diff['expected']!r} | predicted={diff['predicted']!r}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run invoice extraction eval suite.")
    parser.add_argument("--provider", choices=("ollama", "gemini"), default="ollama")
    parser.add_argument("--model", default=None, help="Model name (defaults by provider)")
    parser.add_argument("--prompt-version", default="v2", help="Prompt version label for results.md")
    parser.add_argument("--delay", type=float, default=0.0, help="Seconds to wait between requests")
    args = parser.parse_args()
    model = args.model or (DEFAULT_GEMINI_MODEL if args.provider == "gemini" else DEFAULT_MODEL)
    run_evaluation(
        model=model,
        prompt_version=args.prompt_version,
        provider=args.provider,
        delay=args.delay,
    )


if __name__ == "__main__":
    main()
