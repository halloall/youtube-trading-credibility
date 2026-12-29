#!/usr/bin/env python3
"""Run the MACD triple-divergence backtest suite and write JSON/CSV/summary outputs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from backtest.suite import run_suite, trades_dataframe  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data",
        default=str(ROOT / "data/intraday/interval=5m/symbol=BTC-USD/part.parquet"),
        help="Path to the 5m BTC-USD Parquet file in the repo.",
    )
    parser.add_argument(
        "--json",
        default=str(ROOT / "docs/strategies/macd-triple-divergence-results.json"),
        help="Output path for the results JSON.",
    )
    parser.add_argument(
        "--trades",
        default=str(ROOT / "out/macd-triple-divergence-trades.csv"),
        help="Output path for the trade list CSV.",
    )
    parser.add_argument(
        "--summary",
        default=str(ROOT / "out/macd-triple-divergence-summary.md"),
        help="Output path for the Markdown summary (workflow run page).",
    )
    parser.add_argument(
        "--docs-md",
        default=None,
        help="Optional path for the full results Markdown document.",
    )
    args = parser.parse_args(argv)

    suite = run_suite(args.data)
    result = suite["result"]

    json_path = Path(args.json)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")

    trades_path = Path(args.trades)
    trades_path.parent.mkdir(parents=True, exist_ok=True)
    trades_dataframe(suite["trades"]).to_csv(trades_path, index=False)

    from backtest.report import build_results_markdown, build_summary_markdown

    summary = build_summary_markdown(result)
    summary_path = Path(args.summary)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(summary, encoding="utf-8")

    if args.docs_md:
        docs_path = Path(args.docs_md)
        docs_path.parent.mkdir(parents=True, exist_ok=True)
        docs_path.write_text(build_results_markdown(result), encoding="utf-8")

    print(f"Wrote JSON: {json_path}")
    print(f"Wrote trades CSV: {trades_path} ({len(suite['trades'])} rows)")
    print(f"Wrote summary: {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
