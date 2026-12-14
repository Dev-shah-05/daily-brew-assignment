"""Run optimized Brew Buddy on eval/questions.txt and compare against baseline."""

import json
import sys
from pathlib import Path

from brew_buddy import answer, load_kb_entries

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent

# Gemini 3.5 Flash-Lite standard API pricing (USD per 1M tokens) and INR rate.
INPUT_USD_PER_1M = 0.30
OUTPUT_USD_PER_1M = 2.50
USD_TO_INR = 85.0


def summarize(results):
    """Compute averages and estimated cost per 1,000 questions in INR."""
    n = len(results)
    avg_in = sum(r["input_tokens"] for r in results) / n
    avg_out = sum(r["output_tokens"] for r in results) / n
    avg_lat = sum(r["latency_s"] for r in results) / n

    cost_usd_per_1k = (
        (avg_in * 1000 / 1_000_000) * INPUT_USD_PER_1M
        + (avg_out * 1000 / 1_000_000) * OUTPUT_USD_PER_1M
    )
    cost_inr_per_1k = cost_usd_per_1k * USD_TO_INR

    return {
        "avg_in": round(avg_in, 1),
        "avg_out": round(avg_out, 1),
        "avg_lat": round(avg_lat, 2),
        "cost_inr_1k": round(cost_inr_per_1k, 2),
    }


def main():
    questions_path = BASE_DIR / "eval" / "questions.txt"
    with open(questions_path, encoding="utf-8") as f:
        questions = [q.strip() for q in f if q.strip()]

    # Run optimized Brew Buddy on a cold cache (use_cache=False) for honest measurement.
    kb_entries = load_kb_entries()
    opt_results = [answer(q, use_cache=False, kb_entries=kb_entries) for q in questions]

    opt_path = BASE_DIR / "results_optimized.json"
    with open(opt_path, "w", encoding="utf-8") as f:
        json.dump(opt_results, f, indent=2, ensure_ascii=False)

    base_path = BASE_DIR / "results_baseline.json"
    with open(base_path, encoding="utf-8") as f:
        base_results = json.load(f)

    base_stats = summarize(base_results)
    opt_stats = summarize(opt_results)

    print("Cost formula (Gemini 3.5 Flash-Lite, 1 USD = ₹85):")
    print(
        f"  Cost per 1,000 Qs (₹) = ((avg_in / 1,000) * ${INPUT_USD_PER_1M:.2f} "
        f"+ (avg_out / 1,000) * ${OUTPUT_USD_PER_1M:.2f}) * {USD_TO_INR:.0f}\n"
    )
    print(
        f"{'Version':<12} | {'Avg In':>8} | {'Avg Out':>8} | {'Cost/1k (₹)':>12} | {'Avg Lat (s)':>11}"
    )
    print("-" * 62)
    print(
        f"{'Baseline':<12} | {base_stats['avg_in']:>8} | {base_stats['avg_out']:>8} | "
        f"₹{base_stats['cost_inr_1k']:>10.2f} | {base_stats['avg_lat']:>11.2f}"
    )
    print(
        f"{'Optimized':<12} | {opt_stats['avg_in']:>8} | {opt_stats['avg_out']:>8} | "
        f"₹{opt_stats['cost_inr_1k']:>10.2f} | {opt_stats['avg_lat']:>11.2f}"
    )

    in_reduction = ((base_stats["avg_in"] - opt_stats["avg_in"]) / base_stats["avg_in"]) * 100
    cost_reduction = (
        (base_stats["cost_inr_1k"] - opt_stats["cost_inr_1k"]) / base_stats["cost_inr_1k"]
    ) * 100
    print(f"\nInput token reduction: {in_reduction:.1f}%")
    print(f"Estimated cost reduction: {cost_reduction:.1f}%")


if __name__ == "__main__":
    main()
