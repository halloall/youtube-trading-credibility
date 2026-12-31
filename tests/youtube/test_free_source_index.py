"""Offline tests for the free source index (no network, no X requests)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "youtube" / "build_free_source_index.py"


def _load():
    spec = importlib.util.spec_from_file_location("build_free_source_index", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _fixture(tmp_path: Path) -> Path:
    data = tmp_path / "data"
    names = [
        ("XTrader猫姐美股", "UCxtrader"),
        ("Money or Life 美股频道", "UCmoney"),
        ("美投讲美股", "UCmeitou"),
        ("StockTalkwithJay美股", "UCjay"),
        ("牛顿师兄", "UCniudun"),
        ("Brooks Trading Course", "UCbrooks"),
        ("ARK Invest", "UCark"),
        ("美股投资网", "UCtradesmax"),
    ]
    channels_yaml = "channels:\n" + "".join(
        f"  - name: {name}\n    id: {cid}\n" for name, cid in names
    )
    _write(data / "youtube" / "channels.yaml", channels_yaml)
    _write(
        data / "youtube" / "x_accounts.yaml",
        "accounts:\n"
        "- creator: XTrader猫姐美股\n"
        "  handle: '@maojietrading'\n"
        "  link: https://x.com/maojietrading\n"
        "  source: tracked_bio\n"
        "- creator: ARK Invest\n"
        "  handle: '@ARKInvest'\n"
        "  link: https://x.com/ARKInvest\n"
        "  source: tracked_bio\n",
    )
    _write(
        data / "youtube" / "sources.yaml",
        "channels:\n"
        "  - name: 牛顿师兄\n"
        "    channel_id: UCniudun\n"
        "    sources:\n"
        "      - type: none\n"
        '        note: "Paid group only; X @fredzhang23, no free blog."\n',
    )
    _write(data / "youtube" / "catalog.jsonl", "")
    catalog_rows = [
        {
            "video_id": "vid1",
            "channel_id": "UCxtrader",
            "channel_name": "XTrader猫姐美股",
            "title": "chart rule recap",
            "published_at": "2026-12-24T00:00:00Z",
            "url": "https://www.youtube.com/watch?v=vid1",
            "description": "X https://x.com/maojietrading",
            "transcript_status": "ok",
        },
        {
            "video_id": "vid2",
            "channel_id": "UCmeitou",
            "channel_name": "美投讲美股",
            "title": "market recap",
            "published_at": "2026-12-20T00:00:00Z",
            "url": "https://www.youtube.com/watch?v=vid2",
            "description": "no x link here",
            "transcript_status": "unavailable",
        },
    ]
    _write(
        data / "youtube" / "catalog.jsonl",
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in catalog_rows),
    )
    transcript = {
        "video_id": "vid1",
        "channel_id": "UCxtrader",
        "channel_name": "XTrader猫姐美股",
        "title": "chart rule recap",
        "published_at": "2026-12-24T00:00:00Z",
        "url": "https://www.youtube.com/watch?v=vid1",
        "segments": [
            {"start": 65.2, "end": 70.1, "text": "请看图表，这里的均线和止损位很清楚"},
            {"start": 100.0, "end": 101.0, "text": "谢谢大家"},
            {"start": 130.0, "end": 132.0, "text": "第二条规则：突破后做多"},
        ],
    }
    _write(
        data / "youtube" / "transcripts" / "UCxtrader" / "2026-12.jsonl",
        json.dumps(transcript, ensure_ascii=False) + "\n",
    )
    blog_rows = [
        {
            "item_id": "whisper1",
            "channel_id": "UCmeitou",
            "channel_name": "美投讲美股",
            "channel_slug": "meitou",
            "title": "public market move article",
            "published_at": "2026-12-23T00:00:00Z",
            "url": "https://www.jdbinvesting.com/whisper/ANT/ANT-de0z5-W",
            "source_type": "sitemap",
            "source_url": "https://www.jdbinvesting.com/sitemap.xml",
            "language": "zh-Hans",
            "match": "different_content",
            "char_count": 500,
        },
        {
            "item_id": "tofu1",
            "channel_id": "UCmeitou",
            "channel_name": "美投讲美股",
            "channel_slug": "meitou",
            "title": "existing transcript page",
            "published_at": "2026-12-20T00:00:00Z",
            "url": "https://www.jdbinvesting.com/tofu/ABC-TOFU",
            "source_type": "sitemap",
            "source_url": "https://www.jdbinvesting.com/sitemap.xml",
            "language": "zh-Hans",
            "match": "same_content",
            "char_count": 900,
        },
    ]
    _write(
        data / "blog" / "index.jsonl",
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in blog_rows),
    )
    _write(data / "blog" / "meitou" / "whisper1.json", json.dumps({"text": "public article text"}, ensure_ascii=False))
    return data


def test_index_marks_each_item_kind_and_does_not_guess_missing_handle(tmp_path):
    mod = _load()
    data = _fixture(tmp_path)
    rows, summary = mod.build_index(data, max_transcript_lines_per_channel=10)
    kinds = {r["item_kind"] for r in rows}
    assert kinds == {"x_post_to_fetch_in_browser", "web_post_fetched", "thumbnail", "transcript_line"}
    assert "美投讲美股" in summary["x_profiles_missing_in_repo"]
    x_rows = [r for r in rows if r["item_kind"] == "x_post_to_fetch_in_browser"]
    assert not any(r["channel_name"] == "美投讲美股" for r in x_rows)
    assert {r["channel_name"]: r["profile_url"] for r in x_rows} == {
        "XTrader猫姐美股": "https://x.com/maojietrading",
        "牛顿师兄": "https://x.com/fredzhang23",
        "ARK Invest": "https://x.com/ARKInvest",
    }
    niudun = next(r for r in x_rows if r["channel_name"] == "牛顿师兄")
    assert niudun["source_file"].endswith("data/youtube/sources.yaml")
    assert niudun["source_line"] == 6
    assert niudun["source_basis"] == "sources_yaml_note"
    assert all(r["status"] == "owner_browser_required" for r in x_rows)


def test_index_thumbnails_web_posts_and_transcript_lines(tmp_path):
    mod = _load()
    data = _fixture(tmp_path)
    rows, summary = mod.build_index(data, max_transcript_lines_per_channel=10)
    thumbs = {r["video_id"]: r for r in rows if r["item_kind"] == "thumbnail"}
    assert thumbs["vid1"]["thumbnail_url"] == "https://i.ytimg.com/vi/vid1/hqdefault.jpg"
    assert thumbs["vid1"]["status"] == "url_only_no_download"
    assert thumbs["vid2"]["thumbnail_url"] == "https://i.ytimg.com/vi/vid2/hqdefault.jpg"
    web = [r for r in rows if r["item_kind"] == "web_post_fetched"]
    assert [r["item_id"] for r in web] == ["whisper1"]
    assert web[0]["stored_path"] == "data/blog/meitou/whisper1.json"
    lines = [r for r in rows if r["item_kind"] == "transcript_line"]
    assert [r["timestamp"] for r in lines] == ["01:05", "02:10"]
    assert lines[0]["text"] == "请看图表，这里的均线和止损位很清楚"
    assert "看图" in lines[0]["cue_terms"] and "均线" in lines[0]["cue_terms"]
    assert lines[0]["status"] == "stored_transcript"
    assert summary["rows_by_kind"]["thumbnail"] == 2
    assert summary["rows_by_kind"]["web_post_fetched"] == 1


def test_transcript_cap_and_check_mode(tmp_path):
    mod = _load()
    data = _fixture(tmp_path)
    rows, summary = mod.build_index(data, max_transcript_lines_per_channel=1)
    lines = [r for r in rows if r["item_kind"] == "transcript_line"]
    assert len(lines) == 1
    assert summary["channels"][0]["matched_lines"] == 2
    assert summary["channels"][0]["indexed_lines"] == 1
    out = tmp_path / "index.jsonl"
    assert mod.main(["--data-dir", str(data), "--out", str(out)]) == 0
    assert mod.main(["--data-dir", str(data), "--out", str(out), "--check"]) == 0
    out.write_text("stale\n", encoding="utf-8")
    assert mod.main(["--data-dir", str(data), "--out", str(out), "--check"]) == 1


def _write_x_capture(data: Path, payload: dict, name: str = "capture.json") -> None:
    _write(
        data / "youtube" / "x_posts" / name,
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
    )


def test_x_capture_reader_turns_posts_into_x_post_rows(tmp_path):
    mod = _load()
    data = _fixture(tmp_path)
    _write_x_capture(
        data,
        {
            "collected_at": "2026-12-31T17:10:00-05:00",
            "profiles": [
                {
                    "handle": "maojietrading",
                    "profile_name": "XTrader猫姐美股交易",
                    "channel": "XTrader猫姐美股",
                    "status": "ok",
                    "posts": [
                        {"id": "1904554849297224060", "kind": "pinned", "text": "Pinned: conservative stock account return."},
                        {"id": "2138661401283739693", "kind": "post", "text": "Year-end structure note."},
                    ],
                }
            ],
        },
    )
    rows, summary = mod.build_index(data, max_transcript_lines_per_channel=10)
    xr = [r for r in rows if r["item_kind"] == "x_post"]
    assert [(r["handle"], r["channel_name"], r["post_id"], r["post_kind"]) for r in xr] == [
        ("maojietrading", "XTrader猫姐美股", "1904554849297224060", "pinned"),
        ("maojietrading", "XTrader猫姐美股", "2138661401283739693", "post"),
    ]
    assert xr[0]["status_url"] == "https://x.com/maojietrading/status/1904554849297224060"
    assert xr[1]["text"] == "Year-end structure note."
    assert xr[0]["capture_file"].endswith("data/youtube/x_posts/capture.json")
    assert xr[0]["capture_line"] is not None
    assert summary["x_capture"] == {"capture_files": 1, "profiles": 1, "posts_read": 2}
    assert summary["rows_by_kind"]["x_post"] == 2
    assert summary["channels"][0]["x_posts"] == 2


def test_x_capture_suspended_profile_adds_status_row_and_no_post_rows(tmp_path):
    mod = _load()
    data = _fixture(tmp_path)
    _write_x_capture(
        data,
        {
            "profiles": [
                {
                    "handle": "fredzhang23",
                    "profile_name": None,
                    "channel": "牛顿师兄",
                    "status": "suspended",
                    "note": "X says: Account suspended.",
                    "posts": [],
                },
                {
                    "handle": "TradesMax",
                    "profile_name": None,
                    "channel": "美股投资网",
                    "status": "suspended",
                    "posts": [{"id": "should-not-appear", "kind": "post", "text": "ignored"}],
                },
            ],
        },
    )
    rows, summary = mod.build_index(data, max_transcript_lines_per_channel=10)
    status = [r for r in rows if r["item_kind"] == "x_profile_status"]
    assert {(r["handle"], r["channel_name"], r["status"]) for r in status} == {
        ("fredzhang23", "牛顿师兄", "suspended"),
        ("TradesMax", "美股投资网", "suspended"),
    }
    assert all(r["profile_url"] == f"https://x.com/{r['handle']}" for r in status)
    assert not [r for r in rows if r["item_kind"] == "x_post"]
    assert summary["rows_by_kind"]["x_profile_status"] == 2
    assert summary["rows_by_kind"]["x_post"] == 0


def test_x_capture_missing_fields_do_not_crash_build(tmp_path):
    mod = _load()
    data = _fixture(tmp_path)
    _write_x_capture(
        data,
        {
            "profiles": [
                {
                    "handle": "maojietrading",
                    "posts": [
                        {"id": "p1"},
                        {"kind": "pinned", "text": "missing id"},
                        "not-a-dict",
                    ],
                },
                {"channel": "美投讲美股"},
                {"handle": "XTrader猫姐美股", "status": "ok", "posts": None},
                "not-a-profile",
            ]
        },
        name="partial.json",
    )
    rows, summary = mod.build_index(data, max_transcript_lines_per_channel=10)
    xr = [r for r in rows if r["item_kind"] == "x_post"]
    assert len(xr) == 1
    assert xr[0]["post_id"] == "p1"
    assert xr[0]["post_kind"] == "post"
    assert xr[0]["text"] == ""
    assert xr[0]["status_url"] == "https://x.com/maojietrading/status/p1"
    assert summary["x_capture"]["capture_files"] == 1
    out = tmp_path / "x_index.jsonl"
    assert mod.main(["--data-dir", str(data), "--out", str(out)]) == 0
    assert mod.main(["--data-dir", str(data), "--out", str(out), "--check"]) == 0
