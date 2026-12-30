"""Export claim JSON files to Parquet (zstd) for analysis and larger datasets."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from youtube.util import parse_utc

from .storage import list_claim_files, load_index


def _load_claims(data_dir: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index_row in load_index(data_dir):
        slug = str(index_row.get("channel_slug") or "unknown")
        claim_id = str(index_row.get("claim_id") or "")
        path = data_dir / "claims" / slug / f"{claim_id}.json"
        if not path.exists():
            continue
        try:
            claim = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(claim, dict) and claim.get("claim_id"):
            rows.append(claim)
            seen.add(str(claim["claim_id"]))
    for path in list_claim_files(data_dir):
        try:
            claim = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(claim, dict) and claim.get("claim_id") and str(claim["claim_id"]) not in seen:
            rows.append(claim)
            seen.add(str(claim["claim_id"]))
    rank = {"testable": 0, "partly_testable": 1, "not_testable": 2}
    rows.sort(
        key=lambda c: (
            rank.get(str(c.get("testability") or "not_testable"), 2),
            -float(c.get("confidence") or 0.0),
            str(c.get("channel") or ""),
            str(c.get("published_at") or ""),
            str(c.get("claim_id") or ""),
        )
    )
    return rows


def export_claims_parquet(
    data_dir: str | Path = "data",
    out_path: str | Path | None = None,
    *,
    compression_level: int = 17,
) -> dict[str, Any]:
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("pyarrow is required for the Parquet export: uv sync") from exc

    data_dir = Path(data_dir)
    out = Path(out_path) if out_path else data_dir / "claims" / "parquet" / "claims.parquet"
    rows = _load_claims(data_dir)

    def ts(value):
        if not value:
            return None
        dt = parse_utc(str(value))
        return dt

    schema = pa.schema(
        [
            ("claim_id", pa.string()),
            ("channel", pa.string()),
            ("channel_id", pa.string()),
            ("source_type", pa.string()),
            ("source_id", pa.string()),
            ("source_url", pa.string()),
            ("published_at", pa.timestamp("us", tz="UTC")),
            ("title", pa.string()),
            ("language", pa.string()),
            ("quoted_text", pa.string()),
            ("asset_class", pa.string()),
            ("assets", pa.list_(pa.string())),
            ("timeframe", pa.string()),
            ("direction", pa.string()),
            ("regime", pa.string()),
            ("entry_rule", pa.string()),
            ("exit_rule", pa.string()),
            ("stop_rule", pa.string()),
            ("target_rule", pa.string()),
            ("risk_rule", pa.string()),
            ("filters", pa.list_(pa.string())),
            ("costs_mentioned", pa.bool_()),
            ("claimed_result", pa.string()),
            ("claimed_win_rate_pct", pa.float64()),
            ("claimed_return_pct", pa.float64()),
            ("claimed_multiple", pa.float64()),
            ("claimed_trade_count", pa.int64()),
            ("claimed_period", pa.string()),
            ("claimed_numbers_json", pa.string()),
            ("testability", pa.string()),
            ("testability_rank", pa.int64()),
            ("testability_reason", pa.string()),
            ("policy_reason", pa.string()),
            ("merged_count", pa.int64()),
            ("confidence", pa.float64()),
            ("extractor", pa.string()),
            ("extractor_version", pa.string()),
            ("review", pa.string()),
        ]
    )

    def as_float(value):
        return float(value) if value is not None else None

    def as_int(value):
        return int(value) if value is not None else None

    table = pa.table(
        {
            "claim_id": [r.get("claim_id") for r in rows],
            "channel": [r.get("channel") for r in rows],
            "channel_id": [r.get("channel_id") for r in rows],
            "source_type": [r.get("source_type") for r in rows],
            "source_id": [r.get("source_id") for r in rows],
            "source_url": [r.get("source_url") for r in rows],
            "published_at": [ts(r.get("published_at")) for r in rows],
            "title": [r.get("title") for r in rows],
            "language": [r.get("language") for r in rows],
            "quoted_text": [r.get("quoted_text") for r in rows],
            "asset_class": [r.get("asset_class") for r in rows],
            "assets": [list(r.get("assets") or []) for r in rows],
            "timeframe": [r.get("timeframe") for r in rows],
            "direction": [r.get("direction") for r in rows],
            "regime": [r.get("regime") for r in rows],
            "entry_rule": [r.get("entry_rule") for r in rows],
            "exit_rule": [r.get("exit_rule") for r in rows],
            "stop_rule": [r.get("stop_rule") for r in rows],
            "target_rule": [r.get("target_rule") for r in rows],
            "risk_rule": [r.get("risk_rule") for r in rows],
            "filters": [list(r.get("filters") or []) for r in rows],
            "costs_mentioned": [bool(r.get("costs_mentioned")) for r in rows],
            "claimed_result": [r.get("claimed_result") for r in rows],
            "claimed_win_rate_pct": [as_float((r.get("claimed_numbers") or {}).get("win_rate_pct")) for r in rows],
            "claimed_return_pct": [as_float((r.get("claimed_numbers") or {}).get("return_pct")) for r in rows],
            "claimed_multiple": [as_float((r.get("claimed_numbers") or {}).get("multiple")) for r in rows],
            "claimed_trade_count": [as_int((r.get("claimed_numbers") or {}).get("trade_count")) for r in rows],
            "claimed_period": [(r.get("claimed_numbers") or {}).get("period") for r in rows],
            "claimed_numbers_json": [
                json.dumps(r.get("claimed_numbers") or {}, ensure_ascii=False) for r in rows
            ],
            "testability": [r.get("testability") for r in rows],
            "testability_rank": [
                {"testable": 0, "partly_testable": 1, "not_testable": 2}.get(
                    str(r.get("testability") or "not_testable"), 2
                )
                for r in rows
            ],
            "testability_reason": [r.get("testability_reason") for r in rows],
            "policy_reason": [r.get("policy_reason") for r in rows],
            "merged_count": [as_int(r.get("merged_count") or 1) for r in rows],
            "confidence": [as_float(r.get("confidence")) for r in rows],
            "extractor": [r.get("extractor") for r in rows],
            "extractor_version": [r.get("extractor_version") for r in rows],
            "review": [r.get("review") for r in rows],
        },
        schema=schema,
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, out, compression="zstd", compression_level=int(compression_level))
    return {
        "rows": len(rows),
        "path": str(out),
        "bytes": out.stat().st_size,
        "compression": f"zstd:{compression_level}",
    }
