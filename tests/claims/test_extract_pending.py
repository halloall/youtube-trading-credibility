"""Offline test for the stored-transcript extraction gap snapshot."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "claims" / "extract_pending.py"


def _load_script():
    spec = importlib.util.spec_from_file_location("extract_pending", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )


def test_extract_pending_uses_catalog_processed_and_scan_config(tmp_path: Path):
    data = tmp_path / "data"
    catalog_rows = [
        {
            "video_id": "OLD_A",
            "channel_id": "UC_A",
            "channel_name": "Channel A",
            "title": "Old A",
            "published_at": "2025-01-01T00:00:00Z",
            "transcript_status": "ok",
            "transcript_source": "auto",
        },
        {
            "video_id": "OLD_B",
            "channel_id": "UC_B",
            "channel_name": "Channel B",
            "title": "Old B",
            "published_at": "2025-02-01T00:00:00Z",
            "transcript_status": "ok",
            "transcript_source": "auto",
        },
        {
            "video_id": "PEND_A1",
            "channel_id": "UC_A",
            "channel_name": "Channel A",
            "title": "Pending A1",
            "published_at": "2025-03-01T00:00:00Z",
            "transcript_status": "ok",
            "transcript_source": "auto",
        },
        {
            "video_id": "PEND_A2",
            "channel_id": "UC_A",
            "channel_name": "Channel A",
            "title": "Pending A2",
            "published_at": "2024-12-01T00:00:00Z",
            "transcript_status": "ok",
            "transcript_source": "whisper",
        },
        {
            "video_id": "PEND_B1",
            "channel_id": "UC_B",
            "channel_name": "Channel B",
            "title": "Pending B1",
            "published_at": "2025-04-01T00:00:00Z",
            "transcript_status": "ok",
            "transcript_source": "auto",
        },
        {
            "video_id": "NOT_OK",
            "channel_id": "UC_A",
            "channel_name": "Channel A",
            "title": "Not ok",
            "published_at": "2026-01-01T00:00:00Z",
            "transcript_status": "failed",
            "transcript_source": None,
        },
    ]
    _write_jsonl(data / "youtube" / "catalog.jsonl", catalog_rows)
    processed = {
        "updated_at": "2025-02-02T00:00:00Z",
        "sources": {
            "video:OLD_A": {"source_type": "video", "source_id": "OLD_A"},
            "video:OLD_B": {"source_type": "video", "source_id": "OLD_B"},
            "blog:POST": {"source_type": "blog", "source_id": "POST"},
        },
    }
    processed_path = data / "claims" / "processed.json"
    processed_path.parent.mkdir(parents=True, exist_ok=True)
    processed_path.write_text(json.dumps(processed), encoding="utf-8")

    sources_file = data / "youtube" / "sources.yaml"
    sources_file.write_text(
        "channels:\n"
        "  - name: Channel A\n"
        "    channel_id: UC_A\n"
        "    slug: channel-a\n"
        "  - name: Channel B\n"
        "    channel_id: UC_B\n"
        "    slug: channel-b\n",
        encoding="utf-8",
    )
    config_file = tmp_path / "claims_sources.yaml"
    config_file.write_text(
        "version: 1\n"
        "default_scan: true\n"
        "channels:\n"
        "  - name: Channel A\n"
        "    slug: channel-a\n"
        "    channel_id: UC_A\n"
        "    scan: true\n"
        "  - name: Channel B\n"
        "    slug: channel-b\n"
        "    channel_id: UC_B\n"
        "    scan: false\n",
        encoding="utf-8",
    )
    transcript_dir = data / "youtube" / "transcripts" / "UC_A"
    _write_jsonl(
        transcript_dir / "2025-03.jsonl",
        [{"video_id": "PEND_A1", "text": "Buy SPY on the daily chart."}],
    )
    _write_jsonl(
        transcript_dir / "2025-04.jsonl",
        [{"video_id": "PEND_B1", "text": "Market recap."}],
    )

    output = data / "claims" / "extract_pending.json"
    module = _load_script()
    rc = module.main(
        [
            "--data-dir",
            str(data),
            "--output",
            str(output),
            "--sources-file",
            str(sources_file),
            "--sources-config",
            str(config_file),
            "--now",
            "2025-05-01T00:00:00Z",
        ]
    )
    assert rc == 0
    doc = json.loads(output.read_text(encoding="utf-8"))

    assert doc["generated_at"] == "2025-05-01T00:00:00Z"
    assert doc["catalog_ok_transcripts"] == 5
    assert doc["processed_video_sources"] == 2
    assert doc["newest_extracted_published_at"] == "2025-02-01T00:00:00Z"
    assert doc["newer_than_newest_extracted"]["count"] == 2
    assert set(doc["newer_than_newest_extracted"]["video_ids"]) == {"PEND_A1", "PEND_B1"}
    assert doc["missing_total"] == 3
    assert doc["missing_allowed"] == 2
    assert doc["missing_excluded"] == 1
    assert doc["missing_without_transcript"] == 1
    assert doc["allowed_video_ids"] == ["PEND_A1", "PEND_A2"]
    assert doc["excluded_video_ids"] == ["PEND_B1"]

    by_channel = {row["channel_slug"]: row for row in doc["by_channel"]}
    assert by_channel["channel-a"] == {
        "channel": "Channel A",
        "channel_id": "UC_A",
        "channel_slug": "channel-a",
        "missing": 2,
        "allowed": 2,
        "excluded": 0,
        "scan_allowed_all": True,
    }
    assert by_channel["channel-b"] == {
        "channel": "Channel B",
        "channel_id": "UC_B",
        "channel_slug": "channel-b",
        "missing": 1,
        "allowed": 0,
        "excluded": 1,
        "scan_allowed_all": False,
    }

    missing = {row["video_id"]: row for row in doc["missing"]}
    assert set(missing) == {"PEND_A1", "PEND_A2", "PEND_B1"}
    assert missing["PEND_A1"]["scan_allowed"] is True
    assert missing["PEND_A1"]["transcript_available"] is True
    assert missing["PEND_A2"]["scan_allowed"] is True
    assert missing["PEND_A2"]["transcript_available"] is False
    assert missing["PEND_B1"]["scan_allowed"] is False
    assert missing["PEND_B1"]["transcript_available"] is True
    assert missing["PEND_B1"]["transcript_source"] == "auto"
