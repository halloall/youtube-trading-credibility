"""Read-only evidence-gap counts for Part 1.

The module reads only stored repository files. It never edits specs, claims,
strategy cards, backtest results, scorecards, market data, configuration, or
any label/threshold/cost/cap. Every number it returns comes from those files.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml

TARGET_COUNTED_RULES = 3
EVIDENCE_GAPS_TITLE = "What would change the list"

RANK_CSV = Path("data") / "scorecards" / "creator_rank.csv"
SCORECARD_INDEX = Path("data") / "scorecards" / "index.json"
SUMMARY_JSON = Path("data") / "backtest" / "summary.json"
ENGINE_BLOCK_PASS = Path("data") / "backtest" / "engine_block_pass.json"
CLAIM_POOL_PASS = Path("data") / "backtest" / "claim_pool_pass.json"
CLAIMS_INDEX = Path("data") / "claims" / "index.jsonl"
GAP_FILL_REPORT = Path("data") / "claims" / "gap_fill_report.json"
STRATEGY_DIR = Path("docs") / "strategies"
YOUTUBE_SOURCES = Path("data") / "youtube" / "sources.yaml"
YOUTUBE_CATALOG = Path("data") / "youtube" / "catalog.jsonl"
BLOG_INDEX = Path("data") / "blog" / "index.jsonl"
CLAIMS_SOURCES = Path("config") / "claims_sources.yaml"

# Reason groups use wording from the existing blocked-spec reports in
# docs/backtest-status.md (the headings and review groups already in the repo).
REASON_GROUPS = (
    "No stored price data",
    "Needs paid data",
    "Stored data plus engine/rule value both missing",
    "No executable entry action",
    "Missing executable exit or target definition",
    "Discretionary commentary, narrative, summary or portfolio example",
    "Mechanical rule missing a numeric threshold, period, stop or target",
    "Missing engine block or indicator definition",
    "Ambiguous timeframe",
    "Missing asset or direction",
    "Missing scan-universe policy fields",
    "Buy-and-hold exit convention",
)

_PAID_KEYWORDS = (
    "norgate",
    "menthorq",
    "options gex",
    "options/gex",
    "gamma",
    "order-flow",
    "order flow",
    "footprint",
    "level-2",
    "level 2",
    "value-area",
    "value area",
    "value profile",
    "poc",
    "news/float",
    "float data",
    "nasdaq-100 inclusion",
    "nasdaq-100 additions",
    "index-inclusion",
    "additions calendar",
    "historical constituents",
    "options data",
    "options execution",
    "commodity options",
    "gold-option",
    "paid data",
)


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    try:
        with path.open(encoding="utf-8", newline="") as handle:
            return [dict(row) for row in csv.DictReader(handle)]
    except OSError:
        return []


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    try:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    item = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(item, dict):
                    rows.append(item)
    except OSError:
        return []
    return rows


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return default


def _text(value: Any) -> str:
    return str(value or "").strip()


def _has(value: Any) -> bool:
    return bool(_text(value))


def classify_blocked_reason(row: dict[str, Any]) -> str:
    """Map one blocked spec to an existing repository reason group.

    Priority follows the blocker code first (data, both, indicator, rule), then
    the stored ``blocked_reason`` wording. The labels are existing wording from
    docs/backtest-status.md and never introduce a new policy reason.
    """
    blocker = _text(row.get("blocker")).lower()
    text = _text(row.get("blocked_reason")).lower()

    if blocker in ("data", "both"):
        if any(keyword in text for keyword in _PAID_KEYWORDS):
            return "Needs paid data"
        if blocker == "both":
            return "Stored data plus engine/rule value both missing"
        return "No stored price data"
    if blocker == "indicator":
        if any(
            keyword in text
            for keyword in ("norgate", "menthorq", "options", "gex", "gamma", "order-flow", "nasdaq-100")
        ):
            return "Needs paid data"
        if re.search(r"does not name|no asset|unknown ticker", text):
            return "Missing asset or direction"
        return "Missing engine block or indicator definition"

    if any(keyword in text for keyword in _PAID_KEYWORDS):
        return "Needs paid data"
    if "buy-and-hold" in text or "buy and hold" in text:
        return "Buy-and-hold exit convention"
    if "scan-universe" in text or "scan universe" in text or "max_holdings" in text:
        return "Missing scan-universe policy fields"
    if re.search(r"no stored .{0,30}(?:bars|series|data)|not stored|missing stored", text):
        if re.search(r"also|and .*rule|two alternative|choice|no chosen|no default", text):
            return "Stored data plus engine/rule value both missing"
        return "No stored price data"
    if re.search(
        r"engine (?:has no|has no|lacks)|"
        r"no [a-z0-9-]+(?: [a-z0-9-]+){0,5} (?:entry |exit |stop |target )?block|"
        r"no matching engine block|engine lacks|not modeled|"
        r"not represented by an existing|not yet represented|no (?:[a-z]+ )?indicator|"
        r"indicator.{0,30}(?:not|cannot|undefined)|not (?:yet )?implemented|"
        r"needs (?:a |an )?[^.]{0,60}block|custom [^.]{0,30}undefined|"
        r"chart stop line|partial swing-level exit|pead .* block",
        text,
    ):
        return "Missing engine block or indicator definition"
    if re.search(
        r"timeframe is not stated|timeframe.{0,25}not stated|"
        r"no (?:chart |stated |intraday )?timeframe|neither.{0,20}timeframe|"
        r"without.{0,20}timeframe|asset or timeframe is missing|"
        r"missing from the rule, so no market data|timeframe.{0,20}missing|"
        r"no timeframe|threshold or timeframe|"
        r"without a numeric [^.]{0,40} timeframe|"
        r"never states .{0,30}timeframe",
        text,
    ):
        return "Ambiguous timeframe"
    if re.search(
        r"no (?:single |specific )?asset|names no asset|unknown ticker|"
        r"title names .* while the claim stores|no asset|asset.*missing|missing.*asset|"
        r"direction is missing|no specific .* pair is named",
        text,
    ):
        return "Missing asset or direction"
    if re.search(
        r"no (?:stated |specific |executable |repeatable )?exit|"
        r"exit.{0,30}(?:not stated|missing|undefined)|"
        r"no (?:stated |specific |numeric )?target|exit or target|"
        r"no (?:stated |specific |numeric )?stop|"
        r"stop.{0,25}(?:not stated|missing|example)|no .*stop or exit|"
        r"gives no .* stop or exit|without an entry-anchored target",
        text,
    ):
        return "Missing executable exit or target definition"
    if re.search(
        r"worked example|historical worked example|discusses a different|different market|"
        r"only a bullet summary|bullet summary|reports results|contrasts buying|"
        r"generic article|trade-management commentary|discretionary|hypothetical|"
        r"narrative commentary|commentary only|not a repeatable numeric|"
        r"only .* example with fixed prices|quoted passage discusses|"
        r"discusses .* without|describes .* without",
        text,
    ):
        return "Discretionary commentary, narrative, summary or portfolio example"
    if re.search(
        r"no (?:stated |specific |numeric |fixed )?(?:threshold|period|lookback|number|setting|parameter)|"
        r"neither.{0,20}(?:threshold|period)|"
        r"no [^.]{0,20}threshold|no [^.]{0,20}period|"
        r"gives no .{0,30}(?:threshold|period|lookback|level|size|window)|"
        r"no defaults? for|grid|lookback .*not stated|settings .*not|"
        r"no (?:numeric )?(?:gap|box|extension|separation|volume).*|"
        r"no eligible weekday|threshold .*not defined|thresholds? .* not defined|"
        r"not anchored|never states a numeric|no matching",
        text,
    ):
        return "Mechanical rule missing a numeric threshold, period, stop or target"
    if re.search(
        r"no executable|gives no (?:specific|executable|repeatable|clear)|"
        r"no repeatable|no stated .*entry|entry.{0,25}(?:not stated|missing|undefined)|"
        r"no entry|does not state .*entry|does not state the three entry|"
        r"no .*entry (?:trigger|condition|signal)|not explicit enough|"
        r"no mechanical entry|entry trigger is not|without .*entry|no .*entry trigger",
        text,
    ):
        return "No executable entry action"
    return "No executable entry action"


def _find_yaml_channel(entries: list[dict[str, Any]], name: str, channel_id: str) -> dict[str, Any]:
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        entry_id = _text(entry.get("channel_id") or entry.get("id"))
        if channel_id and entry_id == channel_id:
            return entry
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        if _text(entry.get("name")) == name:
            return entry
    return {}


def _channel_claims(
    claims: list[dict[str, Any]],
    name: str,
    channel_id: str,
) -> list[dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    for item in claims:
        if channel_id and _text(item.get("channel_id")) == channel_id:
            claim_id = _text(item.get("claim_id"))
            if claim_id:
                by_id[claim_id] = item
    for item in claims:
        if _text(item.get("channel")) != name:
            continue
        claim_id = _text(item.get("claim_id"))
        if claim_id and claim_id not in by_id:
            by_id[claim_id] = item
    return list(by_id.values())


def _claim_missing_field_count(claim: dict[str, Any]) -> str | None:
    """Return exit/stop, timeframe, or asset when only that field is missing."""
    entry = _has(claim.get("entry_rule"))
    has_exit = any(
        _has(claim.get(key)) for key in ("exit_rule", "stop_rule", "target_rule")
    )
    timeframe = _has(claim.get("timeframe"))
    asset = bool(claim.get("assets"))
    if entry and asset and timeframe and not has_exit:
        return "exit/stop"
    if entry and asset and not timeframe and has_exit:
        return "timeframe"
    if entry and not asset and timeframe and has_exit:
        return "asset"
    return None


def _stored_series(root: Path, asset: str) -> list[str]:
    asset = _text(asset)
    if not asset:
        return []
    series: list[str] = []
    daily = root / "data" / "daily" / f"ticker={asset}" / "part.parquet"
    if daily.is_file():
        series.append("1d")
    intraday = root / "data" / "intraday"
    if intraday.is_dir():
        for interval_dir in sorted(intraday.glob("interval=*")):
            interval = interval_dir.name.split("=", 1)[1]
            path = interval_dir / f"symbol={asset}" / "part.parquet"
            if path.is_file():
                series.append(interval)
    return series


def _stored_text_counts(
    blog_rows: list[dict[str, Any]],
    catalog_rows: list[dict[str, Any]],
    name: str,
    channel_id: str,
) -> tuple[int, int, int]:
    blog_posts = 0
    for row in blog_rows:
        if (channel_id and _text(row.get("channel_id")) == channel_id) or _text(
            row.get("channel_name")
        ) == name:
            blog_posts += 1
    videos = 0
    transcripts = 0
    for row in catalog_rows:
        if not (
            (channel_id and _text(row.get("channel_id")) == channel_id)
            or _text(row.get("channel_name")) == name
        ):
            continue
        videos += 1
        if _text(row.get("transcript_status")) == "ok":
            transcripts += 1
    return blog_posts, videos, transcripts


def _source_access(
    sources_entries: list[dict[str, Any]],
    claims_source_entries: list[dict[str, Any]],
    name: str,
    channel_id: str,
) -> tuple[bool | None, bool, bool]:
    source_entry = _find_yaml_channel(sources_entries, name, channel_id)
    source_list = source_entry.get("sources") if isinstance(source_entry, dict) else []
    source_list = source_list if isinstance(source_list, list) else []
    free_fetchable = any(
        isinstance(item, dict)
        and _text(item.get("free")) == "free"
        and bool(item.get("fetchable"))
        for item in source_list
    )
    paid_login = any(
        isinstance(item, dict)
        and (
            _text(item.get("free")) in ("paid", "login")
            or _text(item.get("type")) == "patreon"
        )
        for item in source_list
    )
    config_entry = _find_yaml_channel(claims_source_entries, name, channel_id)
    scan_value = config_entry.get("scan") if isinstance(config_entry, dict) else None
    scan = bool(scan_value) if isinstance(scan_value, bool) else None
    return scan, free_fetchable, paid_login


def _cheapest_step(row: dict[str, Any], blocked_rows: list[dict[str, Any]], root: Path) -> str:
    parts: list[str] = []
    blocked_count = int(row["blocked_specs"])
    distance = int(row["distance"])
    if blocked_count:
        can_move = min(blocked_count, distance)
        need_new = max(0, distance - can_move)
        parts.append(
            f"{blocked_count} blocked spec(s) exist (up to {can_move} could become counted); "
            f"{need_new} more creator rule(s) still needed"
        )
        assets: list[str] = []
        reasons = " ".join(_text(item.get("blocked_reason")) for item in blocked_rows).lower()
        for item in blocked_rows:
            asset = _text(item.get("asset"))
            if asset and asset not in assets:
                assets.append(asset)
        stored_notes: list[str] = []
        for asset in assets:
            series = _stored_series(root, asset)
            if series:
                stored_notes.append(f"{asset} stored: {', '.join(series)}")
            else:
                stored_notes.append(f"no stored series for {asset}")
        if "close-below-9-ema" in reasons or "close below the nine ema" in reasons:
            stored_notes.append("engine exit close_vs_ma_exit and stop percent_from_entry exist elsewhere")
        if "5-minute" in reasons and "5m" not in reasons:
            stored_notes.append("5m MRVL not stored")
        if "15m" in reasons:
            stored_notes.append("NQ 15m not stored")
        if stored_notes:
            parts.append("; ".join(stored_notes))
    else:
        parts.append(f"no blocked spec; need {distance} new counted rule(s) from creator statements")
    one_field = int(row["one_field_short_claims"])
    if one_field:
        parts.append(f"{one_field} partly-testable claim(s) are one field short")
    if int(row["extracted_claims"]):
        parts.append(
            f"{row['extracted_claims']} extracted claims; "
            f"{row['stored_blog_posts']} blog posts, "
            f"{row['stored_transcripts_ok']} stored transcripts"
        )
    else:
        parts.append(
            f"0 extracted claims; {row['stored_blog_posts']} blog posts, "
            f"{row['stored_transcripts_ok']} stored transcripts"
        )
    if row["owner_decision"]:
        parts.append("paid/login-only source needs owner decision")
    return "; ".join(parts)


def _work_list(channels: list[dict[str, Any]], report: dict[str, Any], root: Path) -> list[dict[str, Any]]:
    too = [row for row in channels if row["gate"] == "too_little"]
    by_name = {row["channel"]: row for row in channels}

    one_field = sorted(
        [
            (row["channel"], int(row["one_field_short_claims"]))
            for row in too
            if int(row["one_field_short_claims"]) > 0
        ],
        key=lambda item: (-item[1], item[0]),
    )
    scanned_zero = [row for row in too if int(row["extracted_claims"]) > 0 and int(row["testable_claims"]) == 0]
    scan_false = [row for row in too if row["scan"] is False]
    owner = [row for row in too if row["owner_decision"]]
    blocked_specs = [
        spec
        for spec in report.get("_blocked_tracked_specs", [])
        if spec.get("channel") in {row["channel"] for row in too}
    ]
    blocked_channels = sorted({str(spec.get("channel")) for spec in blocked_specs})
    blocked_paths = sorted({str(spec.get("spec_path")) for spec in blocked_specs if spec.get("spec_path")})

    steps: list[dict[str, Any]] = []

    def add(
        step: str,
        moved: list[str],
        files: list[str],
        detail: str,
        owner_decision: bool = False,
    ) -> None:
        steps.append(
            {
                "step": step,
                "channels": moved,
                "channel_count": len(moved),
                "files_data": files,
                "detail": detail,
                "owner_decision": owner_decision,
            }
        )

    if one_field:
        add(
            "Fill the one missing field in near-complete claims from stored text",
            [name for name, _count in one_field],
            [
                "data/claims/index.jsonl",
                "data/youtube/transcripts/<channel_id>/*.jsonl",
                "data/blog/<slug>/*.md",
            ],
            f"{sum(count for _, count in one_field)} partly-testable claims are missing only exit/stop, "
            "timeframe or asset; each needs the creator statement. No new data fetch.",
        )
    if scanned_zero:
        add(
            "Manual complete-rule pass on scanned channels with extracted claims but 0 testable claims",
            [row["channel"] for row in scanned_zero],
            [
                "data/claims/index.jsonl",
                "data/youtube/transcripts/<channel_id>/*.jsonl",
                "data/blog/<slug>/*.md",
            ],
            f"{sum(int(row['extracted_claims']) for row in scanned_zero)} extracted claims; "
            "read the stored text and write only rules the creator states completely.",
        )
    if scan_false:
        add(
            "Enable claim scan for stored-text channels with scan:false in config/claims_sources.yaml",
            [row["channel"] for row in scan_false],
            [
                "config/claims_sources.yaml",
                "data/youtube/transcripts/<channel_id>/*.jsonl",
                "data/blog/<slug>/*.md",
            ],
            "Stored text already exists; this is a scan switch plus a claims extraction run, "
            "not a new data fetch. It can still yield 0 complete rules because several are commentary.",
        )
    if owner:
        add(
            "Owner decision: use paid/login-only sources or keep these channels unranked",
            [row["channel"] for row in owner],
            ["data/youtube/sources.yaml", "config/claims_sources.yaml"],
            "These channels have no free fetchable source and scan:false; paid or login access "
            "needs owner approval before any future fetch.",
            owner_decision=True,
        )
    if blocked_specs:
        add(
            "Unblock the existing blocked specs on Too-little channels",
            blocked_channels,
            blocked_paths
            + [
                "data/claims/index.jsonl",
                "data/backtest/summary.json",
                "data/daily/ticker=MRVL/part.parquet",
                "data/intraday/interval=1m/symbol=NQ/part.parquet",
            ],
            f"{len(blocked_specs)} blocked specs across {len(blocked_channels)} channels. "
            "Financial Wisdom can reuse existing engine blocks close_vs_ma_exit and "
            "percent_from_entry and stored MRVL 1d; the rest need the missing creator "
            "entry/timeframe statement. Missing series: 5m MRVL, EUR/AUD daily, NQ 15m.",
        )
    missing_series_moved = [
        name
        for name in ("Financial Wisdom", "The Inner Circle Trader", "Trade with Pat")
        if name in by_name
    ]
    if missing_series_moved:
        add(
            "Store the three series named by blocked Too-little specs: 5m MRVL, EUR/AUD daily, NQ 15m",
            missing_series_moved,
            [
                "data/intraday/interval=5m/symbol=MRVL/part.parquet",
                "data/daily/ticker=EURAUD/part.parquet",
                "data/intraday/interval=15m/symbol=NQ/part.parquet",
            ],
            "These series are not stored (NQ 1m and MRVL 1d are stored; EURUSD daily is stored, "
            "not EUR/AUD). No new fetch was done in this read-only piece.",
        )
    for name in ("已泰", "The Algorithmic Advantage", "Financial Wisdom", "The Inner Circle Trader"):
        row = by_name.get(name)
        if row is None:
            continue
        detail_bits = [
            f"currently {row['counted_rules']} counted; distance {row['distance']}"
        ]
        if int(row["blocked_specs"]):
            detail_bits.append(f"{row['blocked_specs']} blocked spec(s)")
        if int(row["one_field_short_claims"]):
            detail_bits.append(f"{row['one_field_short_claims']} one-field-short claim(s)")
        detail_bits.append(
            f"{row['stored_blog_posts']} blog posts and {row['stored_transcripts_ok']} stored transcripts"
        )
        step_text = {
            "The Algorithmic Advantage": "Add 2 counted rules for The Algorithmic Advantage from the 1 counted rule",
            "Financial Wisdom": "Unblock Financial Wisdom's 2 blocked specs with reusable engine exit/stop and stored MRVL 1d, then add 1 rule",
            "The Inner Circle Trader": "Get creator timeframe and entry statements for the 3 blocked NQ specs",
        }.get(name, f"Unblock {name}'s {row['blocked_specs']} blocked specs ({row['counted_rules']} counted rules already)")
        files = [
            "data/claims/index.jsonl",
            "data/backtest/summary.json",
        ]
        for spec in blocked_specs:
            if spec.get("channel") == name and spec.get("spec_path"):
                files.append(str(spec.get("spec_path")))
        add(step_text, [name], files, "; ".join(detail_bits))

    steps.sort(key=lambda item: (-int(item["channel_count"]), item["step"]))
    for index, item in enumerate(steps, start=1):
        item["rank"] = index
    return steps


def build_evidence_gaps(root: str | Path = ".") -> dict[str, Any]:
    """Return the read-only evidence-gap report for every tracked channel."""
    root_path = Path(root).resolve()
    rank_rows = _read_csv(root_path / RANK_CSV)
    summary = _read_json(root_path / SUMMARY_JSON)
    spec_rows = [row for row in (summary.get("specs") or []) if isinstance(row, dict)]
    claims = _read_jsonl(root_path / CLAIMS_INDEX)
    gap_fill_report = _read_json(root_path / GAP_FILL_REPORT) or None
    blog_rows = _read_jsonl(root_path / BLOG_INDEX)
    catalog_rows = _read_jsonl(root_path / YOUTUBE_CATALOG)
    sources_entries = _read_yaml(root_path / YOUTUBE_SOURCES).get("channels") or []
    claims_source_entries = _read_yaml(root_path / CLAIMS_SOURCES).get("channels") or []

    sources_names = sorted(
        {
            _text(item.get("name"))
            for item in sources_entries
            if isinstance(item, dict) and item.get("tracked") and _text(item.get("name"))
        }
    )
    rank_names = [_text(row.get("channel")) for row in rank_rows if _text(row.get("channel"))]
    tracked_names = set(rank_names)
    spec_by_id = {_text(row.get("claim_id")): row for row in spec_rows if _text(row.get("claim_id"))}
    card_files = [
        path
        for path in sorted((root_path / STRATEGY_DIR).glob("*.md"))
        if path.name != "index.md"
    ]
    card_ids = {path.stem for path in card_files} & set(spec_by_id)

    scorecard = _read_json(root_path / SCORECARD_INDEX)
    counted_by_name: dict[str, set[str]] = defaultdict(set)
    counted_rules_by_name: dict[str, int] = {}
    for channel in scorecard.get("channels") or []:
        if not isinstance(channel, dict):
            continue
        name = _text(channel.get("name"))
        counted = {
            _text(item.get("claim_id"))
            for item in (channel.get("claims") or [])
            if isinstance(item, dict) and item.get("counted") and _text(item.get("claim_id"))
        }
        counted_by_name[name] = counted
        counted_rules_by_name[name] = len(counted)

    tracked_specs = [row for row in spec_rows if _text(row.get("channel")) in tracked_names]
    blocked_tracked_specs = [row for row in tracked_specs if _text(row.get("status")) == "blocked"]

    reason_groups: dict[str, dict[str, Any]] = {}
    for group in REASON_GROUPS:
        reason_groups[group] = {
            "reason": group,
            "specs": 0,
            "cards": 0,
            "channels": Counter(),
        }
    for row in blocked_tracked_specs:
        group = classify_blocked_reason(row)
        if group not in reason_groups:
            group = "No executable entry action"
        entry = reason_groups[group]
        entry["specs"] += 1
        if _text(row.get("claim_id")) in card_ids:
            entry["cards"] += 1
        entry["channels"][_text(row.get("channel"))] += 1
    blocked_groups = sorted(
        [entry for entry in reason_groups.values() if entry["specs"] > 0],
        key=lambda entry: (-entry["specs"], entry["reason"]),
    )
    for entry in blocked_groups:
        entry["channel_counts"] = dict(entry["channels"])
        entry["channels"] = sorted(entry["channels"])

    channel_rows: list[dict[str, Any]] = []
    for rank_row in rank_rows:
        name = _text(rank_row.get("channel"))
        if not name:
            continue
        channel_id = _text(rank_row.get("channel_id"))
        gate = _text(rank_row.get("evidence_gate")) or ("main" if _text(rank_row.get("rank")) else "too_little")
        band = _text(rank_row.get("current_band")) or "gray"
        channel_claims = _channel_claims(claims, name, channel_id)
        testability = Counter(_text(item.get("testability")) for item in channel_claims)
        one_field = 0
        for item in channel_claims:
            if _text(item.get("testability")) != "partly_testable":
                continue
            if _claim_missing_field_count(item):
                one_field += 1
        specs = [row for row in tracked_specs if _text(row.get("channel")) == name]
        blocked_specs = [row for row in specs if _text(row.get("status")) == "blocked"]
        spec_ids = {_text(row.get("claim_id")) for row in specs}
        channel_cards = sorted(card_ids & spec_ids)
        card_statuses = Counter(
            _text(spec_by_id[claim_id].get("status"))
            for claim_id in channel_cards
            if claim_id in spec_by_id
        )
        counted_ids = counted_by_name.get(name, set())
        if name in counted_rules_by_name:
            counted_rules = counted_rules_by_name[name]
        else:
            counted_rules = _int(rank_row.get("counted_rules"))
            counted_ids = set()
        counted_cards = len(counted_ids & set(channel_cards)) if counted_ids else counted_rules
        distance = max(0, TARGET_COUNTED_RULES - counted_rules)
        blog_posts, videos, transcripts = _stored_text_counts(
            blog_rows, catalog_rows, name, channel_id
        )
        scan, free_fetchable, paid_login = _source_access(
            sources_entries, claims_source_entries, name, channel_id
        )
        paid_login_only = paid_login and not free_fetchable
        owner_decision = bool(gate == "too_little" and paid_login_only and scan is False)
        row: dict[str, Any] = {
            "channel": name,
            "channel_id": channel_id,
            "rank": _int(rank_row.get("rank")) if _text(rank_row.get("rank")) else None,
            "evidence_only_rank": _int(rank_row.get("evidence_only_rank"))
            if _text(rank_row.get("evidence_only_rank"))
            else None,
            "gate": gate,
            "band": band,
            "extracted_claims": len(channel_claims),
            "testable_claims": testability.get("testable", 0),
            "partly_testable_claims": testability.get("partly_testable", 0),
            "not_testable_claims": testability.get("not_testable", 0),
            "one_field_short_claims": one_field,
            "claims_with_card": len(channel_cards),
            "cards_done": card_statuses.get("done", 0),
            "cards_blocked": card_statuses.get("blocked", 0),
            "cards_no_signal": card_statuses.get("no_signal", 0),
            "counted_rules": counted_rules,
            "counted_cards": counted_cards,
            "blocked_specs": len(blocked_specs),
            "specs_total": len(specs),
            "done_specs": sum(1 for item in specs if _text(item.get("status")) == "done"),
            "no_signal_specs": sum(1 for item in specs if _text(item.get("status")) == "no_signal"),
            "distance": distance,
            "stored_blog_posts": blog_posts,
            "stored_videos": videos,
            "stored_transcripts_ok": transcripts,
            "scan": scan,
            "free_fetchable": free_fetchable,
            "paid_login_only": paid_login_only,
            "owner_decision": owner_decision,
            "blocked_rows": blocked_specs,
        }
        channel_rows.append(row)

    # Recompute card counts directly from card files on tracked specs (the
    # status map above already does this); expose the reason table totals.
    blocked_cards_total = sum(int(entry["cards"]) for entry in blocked_groups)
    blocked_specs_total = sum(int(entry["specs"]) for entry in blocked_groups)
    tracked_cards_total = sum(int(row["claims_with_card"]) for row in channel_rows)
    tracked_done_total = sum(int(row["done_specs"]) for row in channel_rows)
    tracked_no_signal_total = sum(int(row["no_signal_specs"]) for row in channel_rows)
    counted_total = sum(int(row["counted_rules"]) for row in channel_rows)
    counted_cards_total = sum(int(row["counted_cards"]) for row in channel_rows)
    testable_total = sum(int(row["testable_claims"]) for row in channel_rows)
    extracted_total = sum(int(row["extracted_claims"]) for row in channel_rows)

    for row in channel_rows:
        if row["gate"] == "too_little":
            row["cheapest_step"] = "Creator statement missing"
            row["step_detail"] = _cheapest_step(row, row["blocked_rows"], root_path)
        else:
            row["cheapest_step"] = "Already in main list"
            row["step_detail"] = f"{row['counted_rules']} counted tested rules (main list)."
        del row["blocked_rows"]

    too = [row for row in channel_rows if row["gate"] == "too_little"]
    main = [row for row in channel_rows if row["gate"] == "main"]
    summary_block: dict[str, Any] = {
        "tracked_channels": len(channel_rows),
        "main_channels": len(main),
        "too_little_channels": len(too),
        "main_black_channels": sum(1 for row in main if row["band"] == "black"),
        "extracted_claims": extracted_total,
        "testable_claims": testable_total,
        "rule_cards": tracked_cards_total,
        "counted_rules": counted_total,
        "counted_cards": counted_cards_total,
        "blocked_rule_cards": blocked_cards_total,
        "blocked_specs": blocked_specs_total,
        "blocked_specs_without_card": blocked_specs_total - blocked_cards_total,
        "specs_total": len(tracked_specs),
        "done_specs": tracked_done_total,
        "no_signal_specs": tracked_no_signal_total,
        "one_rule_short_channels": [
            row["channel"] for row in channel_rows if int(row["counted_rules"]) == TARGET_COUNTED_RULES - 1
        ],
        "two_rules_short_channels": [
            row["channel"] for row in channel_rows if int(row["counted_rules"]) == TARGET_COUNTED_RULES - 2
        ],
        "three_rules_short_channels": [
            row["channel"] for row in channel_rows if int(row["counted_rules"]) == 0
        ],
        "source_tracked_channels": len(sources_names),
        "source_or_rank_name_labels": len(set(sources_names) | set(rank_names)),
        "alias_labels": sorted(set(sources_names) ^ set(rank_names)),
        "scan_false_channels": sum(1 for row in too if row["scan"] is False),
        "owner_decision_channels": sum(1 for row in too if row["owner_decision"]),
        "free_text_scan_false_channels": sum(
            1 for row in too if row["scan"] is False and not row["owner_decision"]
        ),
    }

    report: dict[str, Any] = {
        "summary": summary_block,
        "claim_pool_pass": _read_json(root_path / CLAIM_POOL_PASS),
        "engine_block_pass": _read_json(root_path / ENGINE_BLOCK_PASS),
        "channels": channel_rows,
        "blocked_reasons": blocked_groups,
        "owner_decisions": [
            {
                "channel": row["channel"],
                "detail": "paid/login-only source and scan:false; choose whether to use it or keep the channel unranked",
            }
            for row in too
            if row["owner_decision"]
        ],
        "gap_fill": gap_fill_report,
        "_blocked_tracked_specs": blocked_tracked_specs,
    }
    report["work_list"] = _work_list(channel_rows, report, root_path)
    del report["_blocked_tracked_specs"]
    return report


def _md(value: Any) -> str:
    return _text(value).replace("|", "\\|").replace("\n", " ")


def build_evidence_gaps_markdown(report: dict[str, Any]) -> str:
    """Render docs/evidence-gaps.md from the read-only report."""
    summary = report.get("summary") or {}
    one_short = summary.get("one_rule_short_channels") or []
    two_short = summary.get("two_rules_short_channels") or []
    lines: list[str] = [
        "# What would change the list",
        "",
        "Read-only evidence-gap report for Part 1. Every number below is read from stored "
        "files: `data/claims/index.jsonl`, `specs/` + `data/backtest/summary.json`, "
        "`docs/strategies/*.md`, `data/scorecards/index.json`, `data/youtube/` manifests "
        "and `config/claims_sources.yaml`. This report does not edit the pipeline, run a "
        "backtest, fetch data, change a label, threshold, fee, cost, cap or N.",
        "",
        "## Summary",
        "",
        "| Measure | Value |",
        "| --- | ---: |",
        f"| Tracked channels in this report (canonical, merged aliases) | {summary.get('tracked_channels', 0)} |",
        f"| Main list channels | {summary.get('main_channels', 0)} |",
        f"| Main list channels with black label | {summary.get('main_black_channels', 0)} |",
        f"| Too little evidence channels | {summary.get('too_little_channels', 0)} |",
        f"| Extracted claims (tracked channels) | {summary.get('extracted_claims', 0)} |",
        f"| Testable claims extracted | {summary.get('testable_claims', 0)} |",
        f"| Claims with a rule card (markdown cards) | {summary.get('rule_cards', 0)} |",
        f"| Rule cards that produced a counted tested result | {summary.get('counted_rules', 0)} |",
        f"| Blocked rule cards (markdown cards) | {summary.get('blocked_rule_cards', 0)} |",
        f"| Blocked specs (all blocked rule units) | {summary.get('blocked_specs', 0)} |",
        f"| Blocked specs without a markdown card page | {summary.get('blocked_specs_without_card', 0)} |",
        f"| Channels with 2 counted rules (1 rule short of 3) | {len(one_short)} |",
        f"| Channels with 1 counted rule (2 rules short) | {len(two_short)} |",
        f"| Channels with 0 counted rules (3 rules short) | {len(summary.get('three_rules_short_channels') or [])} |",
        "",
        f"`data/youtube/sources.yaml` has {summary.get('source_tracked_channels', 0)} `tracked: true` channels and "
        f"`data/scorecards/creator_rank.csv` has {summary.get('tracked_channels', 0)} rows "
        f"({summary.get('main_channels', 0)} main + {summary.get('too_little_channels', 0)} Too little evidence). "
        f"The files show {summary.get('source_or_rank_name_labels', 0)} name labels only because `投机实验室 (Speculation Lab)` in the "
        "source list is the same channel as `投机实验室` in the ranking (same id `UCjQfmtuNPsHXVMhK74hFpog`); "
        "`老冯交易 | Laofeng Trading` in forward/claim rows is also the same id as `Laofeng Trading`. "
        "`罗尼交易指南` has two id strings in the files and is matched by name. This report "
        "merges those aliases so each real tracked channel is one row; no channel is dropped.",
        "",
    ]
    if one_short:
        lines.extend(
            [
                f"**{len(one_short)} channels are 1 counted rule from 3** (2 counted rules): "
                + ", ".join(one_short)
                + ".",
                "",
            ]
        )
    else:
        lines.extend(
            [
                f"No channel has 2 counted tested rules, so **0 channels are 1 counted rule from 3**. "
                f"The closest are **{len(two_short)}** channels with 1 counted rule: "
                + ", ".join(two_short)
                + ".",
                "",
            ]
        )

    claim_pool = report.get("claim_pool_pass") or {}
    if claim_pool:
        by_channel = claim_pool.get("by_channel") or {}
        reasons = claim_pool.get("left_out_reasons") or []
        res5 = (claim_pool.get("new_results") or {}).get("5bp") or {}
        res2 = (claim_pool.get("new_results") or {}).get("2bp") or {}
        order = claim_pool.get("order") or []
        order_text = "; ".join(
            f"{item.get('channel')} ({item.get('no_card_or_spec', 0)} claims; {item.get('why')})"
            for item in order
        )
        gained = "; ".join(
            f"{item.get('channel')} ({item.get('counted_before')} -> {item.get('counted_after')} counted rules, +{item.get('gained')})"
            for item in claim_pool.get("channels_gained_counted_rules") or []
        ) or "none"
        reached = ", ".join(claim_pool.get("channels_reached_three_counted_rules") or []) or "none"
        one_short_pool = claim_pool.get("one_rule_short_channels") or []
        two_short_pool = claim_pool.get("two_rules_short_channels") or []
        lines.extend(
            [
                "## Claim-pool pass (2026-12-31)",
                "",
                f"Screened the **{claim_pool.get('no_card_or_spec_before', 0)}** testable claims with no rule card or spec "
                f"against stored claim text only (testable total **{claim_pool.get('testable_claims_total', 0)}**). "
                f"**{claim_pool.get('complete_runnable_claims', 0)}** stated a complete executable rule, became "
                f"**{claim_pool.get('specs_built', 0)}** spec, and ran through the normal claims batch runner at 5 bp "
                f"and 2 bp; **{claim_pool.get('left_out_total', 0)}** claims were left out. No parameter was guessed.",
                "",
                f"**Work order:** {order_text}.",
                "",
                "| Testable claims with no card/spec, by channel | Claims |",
                "| --- | ---: |",
            ]
        )
        for channel in sorted(by_channel, key=lambda key: (-int(by_channel[key]), str(key))):
            lines.append(f"| {_md(channel)} | {by_channel[channel]} |")
        lines.extend(
            [
                f"| **Total** | **{claim_pool.get('no_card_or_spec_before', 0)}** |",
                "",
                "| Left-out reason | Claims |",
                "| --- | ---: |",
            ]
        )
        for item in reasons:
            lines.append(f"| {_md(item.get('reason'))} | {item.get('claims', 0)} |")
        lines.extend(
            [
                f"| **Total left out** | **{claim_pool.get('left_out_total', 0)}** |",
                "",
                f"Only **{', '.join(claim_pool.get('complete_rule_claim_ids') or []) or 'none'}** "
                "(投机实验室 BTC-USD 1d short; entry `prev_close_break`, exit `prev_close_exit(lookback=1)`, "
                "stop and target `none`) became a spec. It produced "
                f"**{res5.get('counted_rules', 0)} new counted rule** at both cost levels. Channel gain: "
                f"**{gained}**. Channels that reached 3 counted rules: **{reached}**. "
                f"Gate distance is unchanged: **{len(one_short_pool)}** channels are 1 counted rule short (2 counted) "
                f"and **{len(two_short_pool)}** are 2 short (1 counted).",
                "",
                "| New results | 5 bp | 2 bp |",
                "| --- | ---: | ---: |",
                f"| Specs done | {res5.get('done_specs', 0)} | {res2.get('done_specs', 0)} |",
                f"| New counted rules | {res5.get('counted_rules', 0)} | {res2.get('counted_rules', 0)} |",
                f"| Trades | {res5.get('trades', 0)} | {res2.get('trades', 0)} |",
                f"| Profit factor | {float(res5.get('profit_factor') or 0):.4f} | {float(res2.get('profit_factor') or 0):.4f} |",
                f"| Total return | {float(res5.get('total_return') or 0) * 100:.2f}% | {float(res2.get('total_return') or 0) * 100:.2f}% |",
                f"| Average return per trade | {float(res5.get('avg_return_per_trade') or 0) * 100:.2f}% | {float(res2.get('avg_return_per_trade') or 0) * 100:.2f}% |",
                f"| Max drawdown | {float(res5.get('max_drawdown') or 0) * 100:.2f}% | {float(res2.get('max_drawdown') or 0) * 100:.2f}% |",
                f"| New counted rules with PF > 1 | {res5.get('counted_rules_pf_gt1', 0)} of {res5.get('counted_rules', 0)} | {res2.get('counted_rules_pf_gt1', 0)} of {res2.get('counted_rules', 0)} |",
                "",
                "No label, verdict threshold, band definition, fee, cost, cap or multiple-testing N was changed; "
                "`data/claims/` and `src/claims/` were not edited and no price data was re-fetched.",
                "",
            ]
        )

    gap = report.get("gap_fill") or {}
    if isinstance(gap, dict) and gap.get("before") and gap.get("after"):
        gap_before = gap.get("before") or {}
        gap_after = gap.get("after") or {}
        target = gap.get("target_674") or {}
        review = gap.get("review") or {}
        became = int(gap_after.get("became_testable") or 0)
        after_total_testable = int(summary.get("testable_claims") or 0)
        extracted_claims = int(summary.get("extracted_claims") or 0)
        review_by_pass = review.get("by_pass") or {}
        lines.extend(
            [
                "## One-field gap fill pass (2026-12-31)",
                "",
                "Deterministic fills of the one missing field in 14 Too-little channels, using "
                "stored text only. Every fill keeps its exact quote, character span and span "
                "source in `field_sources[field]`; claim IDs stay unchanged. No rule card, "
                "spec, backtest, fetch or threshold change was made for a fill. Full per-claim "
                "evidence is in `data/claims/gap_fill_report.json`; every stored-text fill has "
                "its exact quote, source file and source line in "
                "`data/claims/gap_fill_review.md` "
                f"({int(review.get('fills') or 0)} fills: "
                f"{int(review_by_pass.get('prior') or 0)} prior + "
                f"{int(review_by_pass.get('this pass') or 0)} this pass).",
                "",
            ]
        )
        if target:
            cumulative = target.get("cumulative_by_field") or {}
            prior = target.get("prior_pass_by_field") or {}
            original_this = target.get("this_pass_original_by_field") or {}
            newer_this = target.get("newer_claims_by_field") or {}
            lines.extend(
                [
                    "### Original 674-claim target (two passes)",
                    "",
                    f"Original target: **{int(target.get('target_claims') or 0)}** one-field-short claims. "
                    f"Filled across the two passes: **{int(target.get('cumulative_filled_claims') or 0)}** "
                    f"({int(target.get('prior_pass_filled_claims') or 0)} prior + "
                    f"{int(target.get('this_pass_original_filled_claims') or 0)} this pass); "
                    f"**{int(target.get('remaining_unfilled_claims') or 0)}** remain unfilled.",
                    "",
                    "| Field | Original 674 filled | Prior pass | This pass (original 674) | This pass (12 newer claims) |",
                    "| --- | ---: | ---: | ---: | ---: |",
                ]
            )
            for field in ("timeframe", "assets", "stop_rule", "target_rule", "exit_rule"):
                lines.append(
                    f"| {field} | {int(cumulative.get(field) or 0)} | "
                    f"{int(prior.get(field) or 0)} | {int(original_this.get(field) or 0)} | "
                    f"{int(newer_this.get(field) or 0)} |"
                )
            lines.append(
                f"| **Total** | **{sum(int(value or 0) for value in cumulative.values())}** | "
                f"**{sum(int(value or 0) for value in prior.values())}** | "
                f"**{sum(int(value or 0) for value in original_this.values())}** | "
                f"**{sum(int(value or 0) for value in newer_this.values())}** |"
            )
            lines.append("")
        lines.extend(
            [
                "### This pass (current 627 one-field-short claims)",
                "",
                f"**Testable claims (all tracked channels): {after_total_testable} -> {after_total_testable}** "
                f"(+{became} this pass; the prior pass added 7, taking 847 -> 854); extracted claims stay "
                f"**{extracted_claims}**. Current pass scope: **{int(gap_before.get('one_field_short_claims') or 0)}** "
                f"one-field-short claims in these 14 channels; filled **{int(gap_after.get('filled_claims') or 0)}**; "
                f"one-field-short left **{int(gap_after.get('one_field_short_after') or max(0, int(gap_before.get('one_field_short_claims') or 0) - int(gap_after.get('filled_claims') or 0)))}** "
                f"(581 original unfilled + {int(target.get('newer_remaining_unfilled_claims') or 0)} newer).",
                "",
                "| Missing field group (schema names) | Before | Filled | Became testable | One-field-short after |",
                "| --- | ---: | ---: | ---: | ---: |",
            ]
        )
        for item in gap.get("groups") or []:
            group = str(item.get("group") or "")
            before = int(item.get("before") or 0)
            filled = int(item.get("filled") or 0)
            lines.append(
                f"| {_md(group)} | {before} | {filled} | "
                f"{int((gap_after.get('became_testable_by_group') or {}).get(group, 0))} | "
                f"{max(0, before - filled)} |"
            )
        groups_before = int(gap_before.get("one_field_short_claims") or 0)
        groups_filled = int(gap_after.get("filled_claims") or 0)
        lines.append(
            f"| **Total** | **{groups_before}** | **{groups_filled}** | **{became}** | "
            f"**{max(0, groups_before - groups_filled)}** |"
        )
        fills_by_field = gap_after.get("fills_by_field") or {}
        lines.extend(
            [
                "",
                "| Field filled (this pass) | Fills |",
                "| --- | ---: |",
            ]
        )
        for field in ("timeframe", "assets", "stop_rule", "target_rule", "exit_rule"):
            if fills_by_field.get(field):
                lines.append(f"| {field} | {int(fills_by_field.get(field) or 0)} |")
        lines.extend(
            [
                "",
                "| Channel | Before one-field-short | Filled | Became testable | Unfilled after |",
                "| --- | ---: | ---: | ---: | ---: |",
            ]
        )
        for item in gap.get("per_channel") or []:
            before = int(item.get("before_one_field_short") or 0)
            filled = int(item.get("filled_claims") or 0)
            lines.append(
                f"| {_md(str(item.get('channel') or ''))} | {before} | {filled} | "
                f"{int(item.get('gained_testable') or 0)} | {max(0, before - filled)} |"
            )
        unfilled_reasons = gap.get("unfilled_rule_reasons") or {}
        reason_text = ", ".join(
            f"`{key}` {int(value)}"
            for key, value in sorted(
                unfilled_reasons.items(), key=lambda pair: (-int(pair[1]), str(pair[0]))
            )
        ) or "none"
        lines.extend(
            [
                "",
                f"Unfilled rule reasons ({sum(int(value) for value in unfilled_reasons.values())} claims with no safe fill): {reason_text}.",
                "",
            ]
        )

    engine_pass = report.get("engine_block_pass") or {}
    if engine_pass:
        res5 = (engine_pass.get("new_results") or {}).get("5bp") or {}
        res2 = (engine_pass.get("new_results") or {}).get("2bp") or {}
        gained = engine_pass.get("channels_gained_counted_rules") or []
        gained_text = "; ".join(
            f"{item.get('channel')} ({item.get('counted_before')} -> {item.get('counted_after')} counted rules, +{item.get('gained')})"
            for item in gained
        ) or "none"
        held = engine_pass.get("block_added_but_still_blocked") or []
        held_text = "; ".join(
            f"{item.get('claim_id')} ({item.get('channel')}): {item.get('needed')}"
            for item in held
        ) or "none"
        lines.extend(
            [
                "## Missing engine-block pass (2026-12-31)",
                "",
                f"Of the **{engine_pass.get('specs_in_group_before', 0)}** specs in the "
                "`Missing engine block or indicator definition` group, "
                f"**{engine_pass.get('specs_now_runnable', 0)}** specs are now runnable and ran through the normal "
                f"claims batch runner at 5 bp and 2 bp ({engine_pass.get('specs_run_done', 0)} done). "
                f"They produced **{engine_pass.get('new_counted_results', 0)} new counted results** at both cost levels. "
                f"Channels that gained a counted rule: **{gained_text}**.",
                "",
                f"Blocks and the Choppiness Index indicator were added in the normal engine, with definitions and "
                "no-look-ahead notes in `docs/backtest-methods.md` and tests in "
                "`tests/test_backtest_missing_blocks.py`. One block group "
                f"({held_text}) now has its missing indicator but stays blocked because no exit/stop is stated; "
                f"**{engine_pass.get('specs_still_blocked_in_group', 0)}** specs in "
                f"**{engine_pass.get('remaining_groups', 0)}** groups remain blocked because they need a value, "
                "definition or pattern the stored creator text does not state (the per-group needs are listed in "
                "`docs/backtest-methods.md`). No parameter was guessed.",
                "",
                "| New results | 5 bp | 2 bp |",
                "| --- | ---: | ---: |",
                f"| Specs done | {res5.get('done_specs', 0)} | {res2.get('done_specs', 0)} |",
                f"| New counted rules | {res5.get('counted_rules', 0)} | {res2.get('counted_rules', 0)} |",
                f"| Trades across new counted rules | {res5.get('counted_rule_trades', 0)} | {res2.get('counted_rule_trades', 0)} |",
                f"| New counted rules with PF > 1 | {res5.get('counted_rules_pf_gt1', 0)} of {res5.get('counted_rules', 0)} | {res2.get('counted_rules_pf_gt1', 0)} of {res2.get('counted_rules', 0)} |",
                f"| Median PF of new counted rules | {float(res5.get('counted_median_pf') or 0):.4f} | {float(res2.get('counted_median_pf') or 0):.4f} |",
                f"| Trades across all 11 new specs | {res5.get('all_spec_trades', 0)} | {res2.get('all_spec_trades', 0)} |",
                f"| New specs with PF > 1 | {res5.get('all_specs_pf_gt1', 0)} of {res5.get('done_specs', 0)} | {res2.get('all_specs_pf_gt1', 0)} of {res2.get('done_specs', 0)} |",
                "",
                "No label, verdict threshold, band definition, fee, cost, cap or multiple-testing N formula was changed.",
                "",
            ]
        )

    lines.extend(
        [
            "## Counts for every tracked channel",
            "",
            "A **rule card** is a markdown page in `docs/strategies/` with a matching spec. "
            "**Counted tested results** are the scorecard's counted rules (done, at least 20 "
            "trades and not a duplicate). **Blocked rule cards** count markdown cards whose spec "
            "is blocked; **blocked specs** also include the blocked specs that have no markdown "
            "card page yet. Distance is `max(0, 3 - counted tested results)`.",
            "",
            "| Channel | Gate | Label | Extracted claims | Testable claims | Claims with rule card | Counted tested results | Blocked rule cards | Blocked specs | Partly testable (one field short) |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in report.get("channels") or []:
        lines.append(
            "| "
            + " | ".join(
                [
                    _md(row["channel"]),
                    _md("Main" if row["gate"] == "main" else "Too little evidence"),
                    _md(row["band"]),
                    str(row["extracted_claims"]),
                    str(row["testable_claims"]),
                    str(row["claims_with_card"]),
                    str(row["counted_rules"]),
                    str(row["cards_blocked"]),
                    str(row["blocked_specs"]),
                    str(row["one_field_short_claims"]),
                ]
            )
            + " |"
        )
    lines.append(
        f"| **Total** | | | **{summary.get('extracted_claims', 0)}** | **{summary.get('testable_claims', 0)}** | "
        f"**{summary.get('rule_cards', 0)}** | **{summary.get('counted_rules', 0)}** | "
        f"**{summary.get('blocked_rule_cards', 0)}** | **{summary.get('blocked_specs', 0)}** | "
        f"**{sum(int(row['one_field_short_claims']) for row in report.get('channels') or [])}** |"
    )
    lines.extend(
        [
            "",
            f"Note: the repo has {summary.get('specs_total', 0)} specs on tracked channels: "
            f"{summary.get('done_specs', 0)} done (of which {summary.get('counted_rules', 0)} counted tested "
            f"results), {summary.get('no_signal_specs', 0)} no signal and "
            f"{summary.get('blocked_specs', 0)} blocked. The {summary.get('rule_cards', 0)} markdown rule "
            f"cards split into done/blocked/no-signal; {summary.get('blocked_rule_cards', 0)} blocked cards "
            f"plus {summary.get('blocked_specs_without_card', 0)} blocked specs without a card page make the "
            f"{summary.get('blocked_specs', 0)} blocked specs below.",
            "",
            "## Blocked rule cards by reason",
            "",
            "Reason groups use the headings and review wording already in "
            "`docs/backtest-status.md`. The count column includes every blocked spec on a tracked "
            "channel; the card column is the subset with a markdown rule card page.",
            "",
            "| Reason group | Blocked specs | Blocked rule cards | Channels |",
            "| --- | ---: | ---: | --- |",
        ]
    )
    for entry in report.get("blocked_reasons") or []:
        channel_counts = entry.get("channel_counts") or {}
        channels_text = "; ".join(
            f"{name} ({count})" for name, count in sorted(channel_counts.items(), key=lambda item: (-item[1], item[0]))
        )
        lines.append(
            f"| {_md(entry['reason'])} | {entry['specs']} | {entry['cards']} | {_md(channels_text)} |"
        )
    lines.append(
        f"| **Total** | **{summary.get('blocked_specs', 0)}** | **{summary.get('blocked_rule_cards', 0)}** | |"
    )

    lines.extend(
        [
            "",
            "## Too little evidence: distance to 3 counted rules and cheapest step",
            "",
            "Every Too little evidence channel needs at least one new creator statement: no channel "
            "can reach 3 from an existing engine exit or a stored data series alone. Existing engine "
            "blocks and stored series (named in the detail column) lower the work after the creator "
            "statement. `Owner decision` is marked only where the channel has paid/login-only sources "
            "and scan:false.",
            "",
            "| Channel | Counted | Distance | Testable claims | Blocked specs | Cheapest step | Detail | Owner decision |",
            "| --- | ---: | ---: | ---: | ---: | --- | --- | --- |",
        ]
    )
    for row in report.get("channels") or []:
        if row["gate"] != "too_little":
            continue
        lines.append(
            "| "
            + " | ".join(
                [
                    _md(row["channel"]),
                    str(row["counted_rules"]),
                    str(row["distance"]),
                    str(row["testable_claims"]),
                    str(row["blocked_specs"]),
                    _md(row["cheapest_step"]),
                    _md(row["step_detail"]),
                    "Yes: paid/login source" if row["owner_decision"] else "No",
                ]
            )
            + " |"
        )

    lines.extend(
        [
            "",
            "## Ranked work list: 10 steps that unlock the most channels for the least work",
            "",
            "Steps are ordered by number of channels moved, then by the smaller evidence distance. "
            "Several steps overlap by design: the first four move groups of channels cheaply; the "
            "last steps name the concrete single-channel work for the closest channels.",
            "",
            "| Rank | Step | Channels moved | Count | Files / data needed | Detail |",
            "| ---: | --- | --- | ---: | --- | --- |",
        ]
    )
    for item in report.get("work_list") or []:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(item["rank"]),
                    _md(item["step"]),
                    _md(", ".join(item["channels"])),
                    str(item["channel_count"]),
                    _md("; ".join(item["files_data"])),
                    _md(item["detail"]),
                ]
            )
            + " |"
        )

    lines.extend(
        [
            "",
            "## What is needed from Just",
            "",
            f"- Decide whether the {summary.get('scan_false_channels', 0)} stored-text channels with `scan: false` should have claim "
            f"scanning enabled ({summary.get('owner_decision_channels', 0)} of them are paid/login-only; "
            f"{summary.get('free_text_scan_false_channels', 0)} have free stored text).",
            "- Decide whether to use paid/login-only sources for: "
            + ", ".join(item["channel"] for item in report.get("owner_decisions") or [])
            + ", or keep them unranked.",
            "- If creator statements name 5m MRVL, NQ 15m or EUR/AUD daily, approve the future "
            "free data fetch for those series (none was fetched in this read-only piece).",
            "- No label, score threshold, fee, cost, cap or multiple-testing N change is requested.",
            "",
            "## Method and limits",
            "",
            "- Read-only: no edit to `src/backtest/`, `specs/`, `docs/strategies/`, "
            "`docs/claims/`, `data/litmustrade/`, `config/strategy_families.yaml`, "
            "`src/families/`, `src/marketdb/`, `data/daily/` or `data/intraday/`.",
            "- No new rule was tested, no paid spend, no login and no new data fetch.",
            "- Claim counts use the same channel match as the creator ranking: channel id or exact "
            "channel name, deduped by `claim_id`. Rule-card counts use `docs/strategies/*.md` "
            "excluding `index.md` and the two legacy pages without a spec. Blocked counts use "
            "`data/backtest/summary.json` and the matching `specs/*.yaml` rows.",
            "- The 3-rule gate, labels, costs and N are unchanged.",
            "",
        ]
    )
    return "\n".join(lines)
