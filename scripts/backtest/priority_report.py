#!/usr/bin/env python3
"""Write the test priority queue report (default docs/test-priority.md)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from backtest.priority import build_queue, render_queue_markdown  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the test priority queue report.")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--out", default="", help="Markdown output path (default docs/test-priority.md)")
    parser.add_argument("--json", action="store_true", help="Print the JSON summary to stdout")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    doc = build_queue(root)
    out = Path(args.out) if args.out else root / "docs" / "test-priority.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_queue_markdown(doc), encoding="utf-8")
    summary = {
        "clusters_total": doc["clusters_total"],
        "clusters_eligible": doc["clusters_eligible"],
        "clusters_waiting": doc["clusters_waiting"],
        "skipped_black_band_repeat": doc["skipped_black_band_repeat"],
        "already_tested_clusters": doc["already_tested_clusters"],
        "incomplete_clusters": doc["incomplete_clusters"],
        "front_creators": doc["front_creators"],
        "credible_channels": doc["credible_channels"],
        "non_credible_channels": doc["non_credible_channels"],
        "non_credible_per_channel_cap": doc["non_credible_per_channel_cap"],
        "batch_cap": doc["batch_cap"],
        "owner_policy_quote": doc["owner_policy_quote"],
        "channels": [
            {
                "channel": c["channel"],
                "band": c["backtest_band"],
                "tested_claims": c["tested_claims"],
                "forward_red_any_horizon": c["forward_red_any_horizon"],
                "credible": c["credible"],
                "per_channel_cap": c["per_channel_cap"],
                "waiting": c["waiting"],
                "held_back_black_repeat": c["held_back_black_repeat"],
                "already_tested_clusters": c["already_tested_clusters"],
                "incomplete_clusters": c["incomplete_clusters"],
                "tier": c["priority_tier"],
            }
            for c in doc["channels"]
        ],
        "report": str(out),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
