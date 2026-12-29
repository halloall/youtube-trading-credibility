"""Transcript quality check: compare stored transcript text and segments with video duration.

Reads stored transcripts (never edits or deletes them), writes:
- quality_report.json: totals by channel and reason, separate signal counts, worst offenders
- quality_report.md: short readable report grouped by channel and reason
- quality_flags.json: per-video quality field and flags, keyed by video_id, for the claim extractor

Flags:
- empty: fewer than empty_min_chars characters (default 50)
- too_short: characters below a per-minute floor (default 40 chars/min for CJK text,
  120 chars per 60 seconds for Latin text)
- truncated: the last segment ends more than truncated_gap_seconds (default 60 s)
  before the video duration
- repetitive: the same sentence (>= 20 chars) repeats many times (default repeat_min_count 5)
  and makes up at least repeat_min_share (default 20%) of the transcript text
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .storage import load_all_transcripts
from .util import atomic_write_json, atomic_write_text, read_jsonl, utcnow_iso

DEFAULT_CJK_MIN_CHARS_PER_MINUTE = 40.0
DEFAULT_LATIN_MIN_CHARS_PER_60_SECONDS = 120.0
DEFAULT_EMPTY_MIN_CHARS = 50
DEFAULT_TRUNCATED_GAP_SECONDS = 60.0
DEFAULT_REPEAT_MIN_COUNT = 5
DEFAULT_REPEAT_MIN_CHARS = 20
DEFAULT_REPEAT_MIN_SHARE = 0.2
DEFAULT_TOP_N = 10

FLAG_ORDER = ("empty", "too_short", "truncated", "repetitive")
CJK_RATIO_THRESHOLD = 0.15


def count_cjk(text: str) -> int:
    """Count CJK unified ideograph characters in text."""
    return sum(
        1
        for ch in text
        if "\u3400" <= ch <= "\u4dbf"
        or "\u4e00" <= ch <= "\u9fff"
        or "\uf900" <= ch <= "\ufaff"
    )


def text_kind(text: str) -> str:
    """Classify transcript text as 'cjk' or 'latin' by CJK character share."""
    non_space = [ch for ch in text if not ch.isspace()]
    if not non_space:
        return "latin"
    ratio = count_cjk(text) / len(non_space)
    return "cjk" if ratio >= CJK_RATIO_THRESHOLD else "latin"


def count_words(text: str) -> int:
    return len(text.split())


def _last_segment_end(segments: Any) -> float | None:
    if not isinstance(segments, list) or not segments:
        return None
    ends: list[float] = []
    for seg in segments:
        if not isinstance(seg, dict):
            continue
        for key in ("end", "start"):
            value = seg.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                ends.append(float(value))
                break
    return max(ends) if ends else None


def split_repeat_units(text: str) -> list[str]:
    """Split text into sentence-like units for repetition detection.

    Splits on sentence punctuation and newlines. Long CJK runs without sentence
    punctuation are cut into 40-character chunks so repeated phrases still count.
    """
    raw_parts = re.split(r"(?<=[.!?。！？；;…])\s*|\n+", text)
    units: list[str] = []
    for part in raw_parts:
        part = " ".join(part.split())
        if not part:
            continue
        if (
            len(part) > 120
            and text_kind(part) == "cjk"
            and not re.search(r"[.!?。！？；;…]", part)
        ):
            units.extend(part[i : i + 40] for i in range(0, len(part), 40))
        else:
            units.append(part)
    return units


def find_repeated_sentence(
    text: str,
    *,
    min_count: int = DEFAULT_REPEAT_MIN_COUNT,
    min_chars: int = DEFAULT_REPEAT_MIN_CHARS,
    min_share: float = DEFAULT_REPEAT_MIN_SHARE,
) -> tuple[int, str | None, float]:
    """Return (highest repeat count, the repeated sentence or None, char share).

    A normal speech filler repeated a few times ("Look at that.") is not a
    bad-generation signal. The sentence must be long enough, repeat at least
    min_count times, and make up at least min_share of the transcript text.
    """
    counts: dict[str, int] = {}
    originals: dict[str, str] = {}
    for unit in split_repeat_units(text):
        if len(unit) < min_chars:
            continue
        key = unit.casefold()
        counts[key] = counts.get(key, 0) + 1
        originals.setdefault(key, unit)
    if not counts:
        return 0, None, 0.0
    key, count = max(counts.items(), key=lambda item: (item[1], len(item[0])))
    sentence = originals[key]
    share = (count * len(sentence)) / max(1, len(text))
    if count >= min_count and share >= min_share:
        return count, sentence, round(share, 4)
    return count, None, round(share, 4)


def analyze_transcript(
    row: dict[str, Any],
    *,
    fallback_duration: float | None = None,
    cjk_chars_per_minute: float = DEFAULT_CJK_MIN_CHARS_PER_MINUTE,
    latin_chars_per_60s: float = DEFAULT_LATIN_MIN_CHARS_PER_60_SECONDS,
    empty_min_chars: int = DEFAULT_EMPTY_MIN_CHARS,
    truncated_gap_seconds: float = DEFAULT_TRUNCATED_GAP_SECONDS,
    repeat_min_count: int = DEFAULT_REPEAT_MIN_COUNT,
    repeat_min_chars: int = DEFAULT_REPEAT_MIN_CHARS,
    repeat_min_share: float = DEFAULT_REPEAT_MIN_SHARE,
) -> dict[str, Any]:
    """Analyze one transcript row without changing it."""
    raw_text = str(row.get("text") or "")
    text = raw_text.strip()
    chars = len(text)
    words = count_words(text)
    cjk_chars = count_cjk(text)
    kind = text_kind(text)

    duration_raw = row.get("duration")
    duration: float | None = None
    if isinstance(duration_raw, (int, float)) and not isinstance(duration_raw, bool) and duration_raw > 0:
        duration = float(duration_raw)
    elif isinstance(fallback_duration, (int, float)) and not isinstance(fallback_duration, bool) and fallback_duration > 0:
        duration = float(fallback_duration)

    floor_chars: float | None = None
    chars_per_minute: float | None = None
    ratio_to_floor: float | None = None
    if duration is not None:
        per_minute = cjk_chars_per_minute if kind == "cjk" else latin_chars_per_60s
        floor_chars = per_minute * duration / 60.0
        chars_per_minute = chars / (duration / 60.0)
        ratio_to_floor = chars / floor_chars if floor_chars > 0 else None

    last_end = _last_segment_end(row.get("segments"))
    gap_seconds: float | None = None
    if duration is not None and last_end is not None:
        gap_seconds = duration - last_end

    repeat_count, repeated_sentence, repeat_share = find_repeated_sentence(
        text,
        min_count=repeat_min_count,
        min_chars=repeat_min_chars,
        min_share=repeat_min_share,
    )

    flags: list[str] = []
    if chars < empty_min_chars:
        flags.append("empty")
    if floor_chars is not None and chars < floor_chars:
        flags.append("too_short")
    if gap_seconds is not None and gap_seconds > truncated_gap_seconds:
        flags.append("truncated")
    if repeat_count >= repeat_min_count and repeated_sentence is not None:
        flags.append("repetitive")

    primary = "ok"
    for flag in FLAG_ORDER:
        if flag in flags:
            primary = flag
            break

    return {
        "video_id": str(row.get("video_id") or ""),
        "channel_id": row.get("channel_id"),
        "channel_name": str(row.get("channel_name") or row.get("channel") or "unknown"),
        "duration": duration,
        "chars": chars,
        "words": words,
        "cjk_chars": cjk_chars,
        "text_kind": kind,
        "chars_per_minute": round(chars_per_minute, 2) if chars_per_minute is not None else None,
        "floor_chars": round(floor_chars, 1) if floor_chars is not None else None,
        "ratio_to_floor": round(ratio_to_floor, 4) if ratio_to_floor is not None else None,
        "last_segment_end": round(last_end, 2) if last_end is not None else None,
        "end_gap_seconds": round(gap_seconds, 2) if gap_seconds is not None else None,
        "repeat_count": repeat_count,
        "repeat_share": repeat_share,
        "repeated_sentence": repeated_sentence,
        "flags": flags,
        "quality": primary,
    }


def _catalog_durations(data_dir: Path) -> dict[str, float]:
    path = data_dir / "catalog.jsonl"
    durations: dict[str, float] = {}
    if not path.exists():
        return durations
    for row in read_jsonl(path):
        vid = str(row.get("video_id") or "")
        value = row.get("duration")
        if vid and isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0:
            durations[vid] = float(value)
    return durations


def _empty_reason_counts() -> dict[str, int]:
    return {flag: 0 for flag in FLAG_ORDER}


def _stored_date(row: dict[str, Any]) -> str:
    """UTC date (YYYY-MM-DD) when the transcript was stored, falling back to published_at."""
    for field in ("fetched_at", "published_at"):
        value = row.get(field)
        text = str(value or "").strip()
        if len(text) >= 10:
            return text[:10]
    return ""


def check_quality(
    data_dir: str | Path,
    *,
    cjk_chars_per_minute: float = DEFAULT_CJK_MIN_CHARS_PER_MINUTE,
    latin_chars_per_60s: float = DEFAULT_LATIN_MIN_CHARS_PER_60_SECONDS,
    empty_min_chars: int = DEFAULT_EMPTY_MIN_CHARS,
    truncated_gap_seconds: float = DEFAULT_TRUNCATED_GAP_SECONDS,
    repeat_min_count: int = DEFAULT_REPEAT_MIN_COUNT,
    repeat_min_chars: int = DEFAULT_REPEAT_MIN_CHARS,
    repeat_min_share: float = DEFAULT_REPEAT_MIN_SHARE,
    top_n: int = DEFAULT_TOP_N,
    since: str | None = None,
    now: str | None = None,
    write: bool = True,
    signal_video_id: str = "946sFU0XHCc",
) -> dict[str, Any]:
    """Check every stored transcript under data_dir (the data/youtube directory).

    ``since`` (YYYY-MM-DD, UTC) limits the check to transcripts stored on or
    after that date, using fetched_at (falling back to published_at).
    """
    data_dir = Path(data_dir)
    rows = load_all_transcripts(data_dir)
    since_day: str | None = None
    if since:
        since_day = str(since).strip()[:10]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", since_day):
            raise ValueError(f"invalid --since date: {since!r} (expected YYYY-MM-DD)")
        rows = [row for row in rows if _stored_date(row) >= since_day]
    calendar_durations = _catalog_durations(data_dir)
    timestamp = now or utcnow_iso()

    entries: list[dict[str, Any]] = []
    for row in rows:
        vid = str(row.get("video_id") or "")
        entry = analyze_transcript(
            row,
            fallback_duration=calendar_durations.get(vid),
            cjk_chars_per_minute=cjk_chars_per_minute,
            latin_chars_per_60s=latin_chars_per_60s,
            empty_min_chars=empty_min_chars,
            truncated_gap_seconds=truncated_gap_seconds,
            repeat_min_count=repeat_min_count,
            repeat_min_chars=repeat_min_chars,
            repeat_min_share=repeat_min_share,
        )
        entries.append(entry)

    by_reason = _empty_reason_counts()
    by_channel: dict[str, dict[str, Any]] = {}
    for entry in entries:
        channel = entry["channel_name"]
        channel_entry = by_channel.setdefault(
            channel,
            {"total": 0, "flagged": 0, "by_reason": _empty_reason_counts()},
        )
        channel_entry["total"] += 1
        if entry["flags"]:
            channel_entry["flagged"] += 1
            for flag in entry["flags"]:
                channel_entry["by_reason"][flag] += 1
                by_reason[flag] += 1

    flagged_entries = [entry for entry in entries if entry["flags"]]
    flagged_ids = {entry["video_id"] for entry in flagged_entries}

    def _offender(entry: dict[str, Any]) -> dict[str, Any]:
        return {
            "video_id": entry["video_id"],
            "channel": entry["channel_name"],
            "duration": entry["duration"],
            "chars": entry["chars"],
            "words": entry["words"],
            "cjk_chars": entry["cjk_chars"],
            "chars_per_minute": entry["chars_per_minute"],
            "floor_chars": entry["floor_chars"],
            "ratio_to_floor": entry["ratio_to_floor"],
            "end_gap_seconds": entry["end_gap_seconds"],
            "flags": entry["flags"],
            "quality": entry["quality"],
        }

    comparable = [e for e in flagged_entries if e.get("ratio_to_floor") is not None]
    comparable.sort(
        key=lambda e: (
            float(e["ratio_to_floor"]),
            str(e["video_id"]),
        )
    )
    ordered_flagged = comparable + [
        e for e in flagged_entries if e.get("ratio_to_floor") is None
    ]
    worst_offenders = [_offender(entry) for entry in ordered_flagged[: max(0, int(top_n))]]

    signal_entry = next((e for e in entries if e["video_id"] == signal_video_id), None)
    too_short_entries = [e for e in entries if "too_short" in e["flags"]]
    repetitive_entries = [e for e in entries if "repetitive" in e["flags"]]

    report: dict[str, Any] = {
        "generated_at": timestamp,
        "since": since_day,
        "thresholds": {
            "cjk_min_chars_per_minute": cjk_chars_per_minute,
            "latin_min_chars_per_60_seconds": latin_chars_per_60s,
            "empty_min_chars": empty_min_chars,
            "truncated_gap_seconds": truncated_gap_seconds,
            "repeat_min_count": repeat_min_count,
            "repeat_min_chars": repeat_min_chars,
            "repeat_min_share": repeat_min_share,
        },
        "total_transcripts": len(entries),
        "flagged_transcripts": len(flagged_entries),
        "by_reason": by_reason,
        "by_channel": dict(sorted(by_channel.items())),
        "signals": {
            "short_for_duration": {
                "reason": "too_short",
                "count": len(too_short_entries),
                "video_ids": [e["video_id"] for e in sorted(too_short_entries, key=lambda x: str(x["video_id"]))],
                "target_video_id": signal_video_id,
                "target_in_stored_transcripts": signal_entry is not None,
                "target_detail": _offender(signal_entry) if signal_entry is not None else None,
            },
            "repetitive_text": {
                "reason": "repetitive",
                "count": len(repetitive_entries),
                "video_ids": [e["video_id"] for e in sorted(repetitive_entries, key=lambda x: str(x["video_id"]))],
            },
        },
        "worst_offenders": worst_offenders,
        "flagged": [
            _offender(entry)
            for entry in sorted(flagged_entries, key=lambda e: (str(e["channel_name"]), str(e["video_id"])))
        ],
    }

    flags_out: dict[str, dict[str, Any]] = {}
    for entry in sorted(entries, key=lambda e: str(e["video_id"])):
        vid = entry["video_id"]
        if not vid:
            continue
        if not entry["flags"]:
            continue
        flags_out[vid] = {
            "quality": entry["quality"],
            "flags": entry["flags"],
        }

    paths = {
        "report_json": str(data_dir / "quality_report.json"),
        "report_md": str(data_dir / "quality_report.md"),
        "flags_json": str(data_dir / "quality_flags.json"),
    }
    if write:
        atomic_write_json(data_dir / "quality_report.json", report)
        flag_lines = [
            f"{json.dumps(vid, ensure_ascii=False)}:{json.dumps(entry, ensure_ascii=False, separators=(',', ':'))}"
            for vid, entry in flags_out.items()
        ]
        atomic_write_text(data_dir / "quality_flags.json", "{\n" + ",\n".join(flag_lines) + "\n}\n")
        atomic_write_text(data_dir / "quality_report.md", render_report_markdown(report, flagged_ids))

    report["outputs"] = paths
    return report


def render_report_markdown(report: dict[str, Any], flagged_ids: set[str] | None = None) -> str:
    """Short readable report grouped by channel and reason."""
    lines: list[str] = []
    thresholds = report.get("thresholds") or {}
    lines.append("# Transcript quality report")
    lines.append("")
    lines.append(f"Generated: {report.get('generated_at')}")
    lines.append(
        f"Stored transcripts: {report.get('total_transcripts', 0)} | "
        f"Flagged: {report.get('flagged_transcripts', 0)}"
    )
    lines.append(
        "Thresholds: "
        f"CJK {thresholds.get('cjk_min_chars_per_minute')} chars/min, "
        f"Latin {thresholds.get('latin_min_chars_per_60_seconds')} chars/60s, "
        f"empty < {thresholds.get('empty_min_chars')} chars, "
        f"truncated gap > {thresholds.get('truncated_gap_seconds')} s, "
        f"repetitive >= {thresholds.get('repeat_min_count')} repeats and "
        f">= {thresholds.get('repeat_min_share')} char share"
    )
    lines.append("")
    lines.append("## Totals by channel and reason")
    lines.append("")
    header = (
        f"{'channel':<28} {'total':>6} {'flagged':>7} {'empty':>6} "
        f"{'too_short':>9} {'truncated':>9} {'repetitive':>10}"
    )
    lines.append(header)
    lines.append("-" * len(header))
    for channel, entry in (report.get("by_channel") or {}).items():
        reasons = entry.get("by_reason") or {}
        lines.append(
            f"{channel[:28]:<28} {entry.get('total', 0):>6} {entry.get('flagged', 0):>7} "
            f"{reasons.get('empty', 0):>6} {reasons.get('too_short', 0):>9} "
            f"{reasons.get('truncated', 0):>9} {reasons.get('repetitive', 0):>10}"
        )
    lines.append("")
    lines.append("## Totals by reason")
    lines.append("")
    for reason in FLAG_ORDER:
        lines.append(f"- {reason}: {(report.get('by_reason') or {}).get(reason, 0)}")
    lines.append("")
    lines.append("## Signals")
    lines.append("")
    signals = report.get("signals") or {}
    short_sig = signals.get("short_for_duration") or {}
    lines.append(
        f"- too_short (characters well below the duration floor): {short_sig.get('count', 0)}"
    )
    target = short_sig.get("target_video_id")
    if short_sig.get("target_in_stored_transcripts"):
        detail = short_sig.get("target_detail") or {}
        lines.append(
            f"  - target {target}: stored, {detail.get('chars')} chars for "
            f"{detail.get('duration')} s, flags={detail.get('flags')}"
        )
    else:
        lines.append(f"  - target {target}: not in stored transcripts")
    rep_sig = signals.get("repetitive_text") or {}
    lines.append(f"- repetitive (same sentence repeated many times): {rep_sig.get('count', 0)}")
    lines.append("")
    lines.append("## Worst offenders (flagged transcripts, lowest characters versus duration floor)")
    lines.append("")
    offenders = report.get("worst_offenders") or []
    if not offenders:
        lines.append("No transcripts with a known duration.")
    else:
        lines.append(
            f"{'video_id':<14} {'channel':<28} {'duration_s':>10} {'chars':>8} "
            f"{'chars/min':>10} {'flags'}"
        )
        lines.append("-" * 100)
        for item in offenders:
            lines.append(
                f"{str(item.get('video_id')):<14} {str(item.get('channel'))[:28]:<28} "
                f"{str(item.get('duration')):>10} {item.get('chars', 0):>8} "
                f"{str(item.get('chars_per_minute')):>10} {','.join(item.get('flags') or []) or 'ok'}"
            )
    lines.append("")
    return "\n".join(lines)


def load_quality_flags(data_dir: str | Path) -> dict[str, dict[str, Any]]:
    """Load quality_flags.json from a data/youtube directory. Missing file means no flags."""
    path = Path(data_dir) / "quality_flags.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(k): v for k, v in data.items() if isinstance(v, dict)}


def flags_for_video(quality_flags: dict[str, Any], video_id: str) -> list[str]:
    """Return the flag list for a video id from loaded quality flags."""
    entry = quality_flags.get(str(video_id)) if quality_flags else None
    if not isinstance(entry, dict):
        return []
    flags = entry.get("flags")
    if isinstance(flags, list):
        return [str(f) for f in flags]
    quality = entry.get("quality")
    if isinstance(quality, str) and quality and quality != "ok":
        return [quality]
    return []
