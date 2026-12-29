"""Offline tests for the transcript quality check (Phase 2)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from youtube.quality import (
    analyze_transcript,
    check_quality,
    count_cjk,
    flags_for_video,
    load_quality_flags,
)

LATIN_FRESH = " ".join(
    f"Sentence {i} explains a normal trading idea with plenty of words for the video duration."
    for i in range(40)
)
CJK_SENTENCE = "今天讲解一个交易策略，我们看比特币四小时图的走势，等待价格回调之后再进场。"
CJK_FRESH = " ".join(
    f"第{i}段讲解一个交易策略，我们看比特币四小时图的走势，等待价格回调之后再进场。"
    for i in range(40)
)


def _row(video_id: str, text: str, duration: float, segments: list[dict] | None = None) -> dict:
    return {
        "video_id": video_id,
        "channel_id": "UC_TEST",
        "channel_name": "Test Channel",
        "title": video_id,
        "published_at": "2026-12-29T00:00:00Z",
        "duration": duration,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "language": "en",
        "transcript_source": "auto",
        "fetched_at": "2026-12-29T00:00:00Z",
        "text": text,
        "segments": segments if segments is not None else [{"start": 0.0, "end": duration, "text": "x"}],
    }


def _write_transcripts(data_dir: Path, rows: list[dict]) -> Path:
    channel_dir = data_dir / "transcripts" / "UC_TEST"
    channel_dir.mkdir(parents=True, exist_ok=True)
    path = channel_dir / "2026-12.jsonl"
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )
    return path


def test_fresh_latin_and_cjk_transcripts_are_not_flagged():
    fresh_latin = analyze_transcript(_row("FRESH_LATIN", LATIN_FRESH, 600))
    assert fresh_latin["flags"] == []
    assert fresh_latin["quality"] == "ok"
    assert fresh_latin["chars"] > fresh_latin["floor_chars"]

    fresh_cjk = analyze_transcript(_row("FRESH_CJK", CJK_FRESH, 600))
    assert fresh_cjk["flags"] == []
    assert fresh_cjk["text_kind"] == "cjk"
    assert fresh_cjk["cjk_chars"] > 0
    assert fresh_cjk["words"] > 0


def test_too_short_latin_and_cjk_flags():
    # 600 s = 10 min: Latin floor = 1200 chars, CJK floor = 400 chars.
    short_latin = analyze_transcript(_row("SHORT_LATIN", "Buy SPY on 15m breakout. " * 3, 600))
    assert "too_short" in short_latin["flags"]
    assert "empty" not in short_latin["flags"]

    short_cjk = analyze_transcript(_row("SHORT_CJK", CJK_SENTENCE * 2, 600))
    assert "too_short" in short_cjk["flags"]

    # Thresholds are configurable.
    relaxed = analyze_transcript(
        _row("SHORT_CJK", CJK_SENTENCE * 2, 600), cjk_chars_per_minute=1.0
    )
    assert "too_short" not in relaxed["flags"]


def test_truncated_when_last_segment_ends_more_than_60s_before_duration():
    text = LATIN_FRESH
    truncated = analyze_transcript(
        _row("TRUNC", text, 600, [{"start": 0.0, "end": 500.0, "text": "x"}])
    )
    assert "truncated" in truncated["flags"]
    assert truncated["end_gap_seconds"] == 100.0

    near_end = analyze_transcript(
        _row("NEAR", text, 600, [{"start": 0.0, "end": 559.0, "text": "x"}])
    )
    assert "truncated" not in near_end["flags"]


def test_empty_when_fewer_than_50_chars():
    empty = analyze_transcript(_row("EMPTY", "Short text.", 60))
    assert "empty" in empty["flags"]
    assert empty["quality"] == "empty"
    assert empty["chars"] < 50


def test_repetitive_when_same_sentence_repeats_many_times():
    repeated = analyze_transcript(_row("REPEAT", " ".join(["Buy SPY on 15m breakout now."] * 8), 60))
    assert "repetitive" in repeated["flags"]
    assert repeated["repeat_count"] == 8
    assert repeated["repeated_sentence"] == "Buy SPY on 15m breakout now."

    cjk_repeated = analyze_transcript(_row("REPEAT_CJK", " ".join([CJK_SENTENCE] * 6), 60))
    assert "repetitive" in cjk_repeated["flags"]

    # A short filler repeated a few times in normal speech is not flagged.
    filler = analyze_transcript(
        _row("FILLER", LATIN_FRESH + " " + " ".join(["Look at that."] * 6), 600)
    )
    assert "repetitive" not in filler["flags"]


def test_check_quality_writes_reports_and_never_edits_transcripts(tmp_path: Path):
    data_dir = tmp_path / "youtube"
    rows = [
        _row("FRESH", LATIN_FRESH, 600),
        _row("SHORT", "Buy SPY on 15m breakout. " * 3, 600),
        _row("TRUNC", LATIN_FRESH, 600, [{"start": 0.0, "end": 300.0, "text": "x"}]),
        _row("EMPTY", "Hi.", 1),
        _row("REPEAT", " ".join(["Buy SPY on 15m breakout now."] * 8), 60),
    ]
    transcript_path = _write_transcripts(data_dir, rows)
    catalog_path = data_dir / "catalog.jsonl"
    catalog_path.write_text(
        json.dumps({"video_id": "FRESH", "duration": 600}) + "\n", encoding="utf-8"
    )
    transcript_hash = hashlib.sha256(transcript_path.read_bytes()).hexdigest()
    catalog_hash = hashlib.sha256(catalog_path.read_bytes()).hexdigest()
    before_files = sorted(p.relative_to(data_dir) for p in data_dir.rglob("*") if p.is_file())

    report = check_quality(data_dir, now="2026-12-29T00:00:00Z")

    # No transcript or catalog change, and only the three output files were added.
    assert hashlib.sha256(transcript_path.read_bytes()).hexdigest() == transcript_hash
    assert hashlib.sha256(catalog_path.read_bytes()).hexdigest() == catalog_hash
    after_files = sorted(p.relative_to(data_dir) for p in data_dir.rglob("*") if p.is_file())
    added = sorted(set(after_files) - set(before_files))
    assert [str(p) for p in added] == [
        "quality_flags.json",
        "quality_report.json",
        "quality_report.md",
    ]

    assert report["total_transcripts"] == 5
    assert report["by_reason"] == {"empty": 1, "too_short": 1, "truncated": 1, "repetitive": 1}
    assert report["signals"]["short_for_duration"]["count"] == 1
    assert report["signals"]["repetitive_text"]["count"] == 1
    assert report["signals"]["short_for_duration"]["target_in_stored_transcripts"] is False
    assert len(report["worst_offenders"]) <= 10
    assert report["worst_offenders"][0]["video_id"] in {"SHORT", "EMPTY", "REPEAT"}

    flags = json.loads((data_dir / "quality_flags.json").read_text(encoding="utf-8"))
    assert set(flags) == {"SHORT", "TRUNC", "EMPTY", "REPEAT"}
    assert flags["SHORT"]["quality"] == "too_short"
    assert flags["SHORT"]["flags"] == ["too_short"]
    assert flags["TRUNC"]["flags"] == ["truncated"]
    assert flags["EMPTY"]["flags"] == ["empty"]
    assert flags["REPEAT"]["flags"] == ["repetitive"]

    loaded = load_quality_flags(data_dir)
    assert flags_for_video(loaded, "SHORT") == ["too_short"]
    assert flags_for_video(loaded, "FRESH") == []
    assert flags_for_video(loaded, "MISSING") == []

    md = (data_dir / "quality_report.md").read_text(encoding="utf-8")
    assert "Totals by channel and reason" in md
    assert "too_short" in md
    assert "EMPTY" in md

    written_report = json.loads((data_dir / "quality_report.json").read_text(encoding="utf-8"))
    assert written_report["by_reason"] == report["by_reason"]


def test_since_filters_transcripts_by_stored_date(tmp_path: Path):
    data_dir = tmp_path / "youtube"
    old_row = _row("OLD", LATIN_FRESH, 600)
    old_row["fetched_at"] = "2026-11-01T12:00:00Z"
    new_row = _row("NEW_SHORT", "Buy SPY on 15m breakout. " * 3, 600)
    new_row["fetched_at"] = "2026-12-20T12:00:00Z"
    _write_transcripts(data_dir, [old_row, new_row])

    report = check_quality(data_dir, since="2026-12-01", now="2026-12-29T00:00:00Z")
    assert report["since"] == "2026-12-01"
    assert report["total_transcripts"] == 1
    assert report["by_reason"]["too_short"] == 1
    flags = json.loads((data_dir / "quality_flags.json").read_text(encoding="utf-8"))
    assert set(flags) == {"NEW_SHORT"}

    all_report = check_quality(data_dir, now="2026-12-29T00:00:00Z")
    assert all_report["since"] is None
    assert all_report["total_transcripts"] == 2


def test_check_quality_on_empty_data_dir_writes_zero_report(tmp_path: Path):
    data_dir = tmp_path / "youtube"
    data_dir.mkdir()
    report = check_quality(data_dir, now="2026-12-29T00:00:00Z")
    assert report["total_transcripts"] == 0
    assert report["flagged_transcripts"] == 0
    assert report["by_reason"] == {"empty": 0, "too_short": 0, "truncated": 0, "repetitive": 0}
    assert (data_dir / "quality_report.json").exists()
    assert (data_dir / "quality_report.md").exists()
    assert json.loads((data_dir / "quality_flags.json").read_text(encoding="utf-8")) == {}
    assert count_cjk("abc 中文") == 2
