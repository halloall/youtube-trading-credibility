"""Offline tests for the 美投讲美股 free written-post claim pass."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from claims.runner import run_extract
from claims.schema import validate_claim
from claims.storage import load_index

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "claims" / "extract_meitou.py"
FIXTURE = ROOT / "tests" / "claims" / "fixtures" / "article_blog.json"


def _load():
    spec = importlib.util.spec_from_file_location("extract_meitou", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _fixture(tmp_path: Path) -> Path:
    data = tmp_path / "data"
    _write(
        data / "youtube" / "sources.yaml",
        "channels:\n"
        "  - name: 美投讲美股\n"
        "    channel_id: UCBUH38E0ngqvmTqdchWunwQ\n"
        "    slug: meitou\n"
        "  - name: Brooks Trading Course\n"
        "    channel_id: UC2-JF8X_LDFEtSa3Ohfwvpg\n"
        "    slug: brooks-trading-course\n",
    )
    article = json.loads(FIXTURE.read_text(encoding="utf-8"))
    item_one = {
        "item_id": "MEITOU_WHISPER_1",
        "channel_id": "UCBUH38E0ngqvmTqdchWunwQ",
        "channel_name": "美投讲美股",
        "channel_slug": "meitou",
        "title": "QQQ pullback rule",
        "published_at": "2026-12-20T16:00:00Z",
        "url": "https://www.jdbinvesting.com/whisper/QQQ/QQQ-rule-1",
        "source_type": "sitemap",
        "language": "zh-Hans",
        "char_count": len(article["text"]),
        "text": article["text"],
    }
    item_two = {
        "item_id": "MEITOU_TOFU_2",
        "channel_id": "UCBUH38E0ngqvmTqdchWunwQ",
        "channel_name": "美投讲美股",
        "channel_slug": "meitou",
        "title": "Market recap",
        "published_at": "2026-12-21T16:00:00Z",
        "url": "https://www.jdbinvesting.com/tofu/ABC-TOFU",
        "source_type": "sitemap",
        "language": "zh-Hans",
        "char_count": 17,
        "text": "今天市场上涨，成交活跃。",
    }
    brooks = {
        "item_id": "BROOKS_BLOG_1",
        "channel_id": "UC2-JF8X_LDFEtSa3Ohfwvpg",
        "channel_name": "Brooks Trading Course",
        "channel_slug": "brooks-trading-course",
        "title": "Brooks post",
        "published_at": "2026-12-20T16:00:00Z",
        "url": "https://www.brookstradingcourse.com/analysis/fixture/",
        "source_type": "sitemap",
        "language": "en",
        "char_count": len(article["text"]),
        "text": article["text"],
    }
    for item in (item_one, item_two, brooks):
        _write(
            data / "blog" / item["channel_slug"] / f"{item['item_id']}.json",
            json.dumps(item, ensure_ascii=False, indent=2) + "\n",
        )
    rows = [
        {
            "item_id": item["item_id"],
            "channel_id": item["channel_id"],
            "channel_name": item["channel_name"],
            "channel_slug": item["channel_slug"],
            "title": item["title"],
            "published_at": item["published_at"],
            "url": item["url"],
            "source_type": "sitemap",
            "language": item["language"],
            "char_count": item["char_count"],
        }
        for item in (item_one, item_two, brooks)
    ]
    _write(data / "blog" / "index.jsonl", "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    return data


def test_meitou_ingest_writes_blog_claims_with_url_date_quote_and_docs(tmp_path: Path):
    mod = _load()
    data = _fixture(tmp_path)
    report = tmp_path / "report.json"
    docs = tmp_path / "claims-meitou.md"
    first = mod.ingest(data, report, docs, now="2027-01-01T03:00:00Z")
    assert first["posts_total"] == 2
    assert first["posts_already_with_claims"] == 0
    assert first["posts_extracted"] == 2
    assert first["by_kind"]["whisper"]["posts"] == 1
    assert first["by_kind"]["tofu"]["posts"] == 1
    assert first["claims_created"] > 0
    rows = load_index(data)
    assert len(rows) == first["claims_total"] == first["claims_created"]
    for row in rows:
        assert row["channel_slug"] == "meitou"
        assert row["channel"] == "美投讲美股"
        assert row["source_type"] == "blog"
        assert row["source_url"] in {
            "https://www.jdbinvesting.com/whisper/QQQ/QQQ-rule-1",
            "https://www.jdbinvesting.com/tofu/ABC-TOFU",
        }
        assert row["published_at"] in {"2026-12-20T16:00:00Z", "2026-12-21T16:00:00Z"}
        claim = json.loads((data / "claims" / "meitou" / f"{row['claim_id']}.json").read_text(encoding="utf-8"))
        assert validate_claim(claim) == []
        assert claim["quoted_text"].strip()
        stored = json.loads((data / "blog" / "meitou" / f"{row['source_id']}.json").read_text(encoding="utf-8"))["text"]
        assert "".join(claim["quoted_text"].split()) in "".join(stored.split())
    processed = json.loads((data / "claims" / "processed.json").read_text(encoding="utf-8"))
    assert set(processed["preserved_sources"]) == {"blog:MEITOU_WHISPER_1", "blog:MEITOU_TOFU_2"}
    assert all(k in processed["sources"] for k in processed["preserved_sources"])
    assert "## Per-post table" in docs.read_text(encoding="utf-8")
    assert "MEITOU_WHISPER_1" in docs.read_text(encoding="utf-8")
    assert "https://www.jdbinvesting.com/tofu/ABC-TOFU" in docs.read_text(encoding="utf-8")
    report_doc = json.loads(report.read_text(encoding="utf-8"))
    assert report_doc["posts_total"] == 2
    assert len(report_doc["posts"]) == 2

    second = mod.ingest(data, report, docs, now="2027-01-01T03:05:00Z")
    assert second["posts_already_processed"] == 2
    assert second["posts_already_with_claims"] == 1
    assert second["posts_extracted"] == 0
    assert second["claims_created"] == 0
    assert second["claims_total"] == first["claims_total"]


def test_preserved_meitou_sources_survive_excluded_config_run(tmp_path: Path):
    data = _fixture(tmp_path)
    sources_file = data / "youtube" / "sources.yaml"
    config_true = tmp_path / "config_true.yaml"
    config_true.write_text(
        "version: 1\n"
        "default_scan: true\n"
        "channels:\n"
        "  - name: 美投讲美股\n"
        "    slug: meitou\n"
        "    channel_id: UCBUH38E0ngqvmTqdchWunwQ\n"
        "    scan: true\n"
        "  - name: Brooks Trading Course\n"
        "    slug: brooks-trading-course\n"
        "    channel_id: UC2-JF8X_LDFEtSa3Ohfwvpg\n"
        "    scan: true\n",
        encoding="utf-8",
    )
    first = run_extract(
        source="blog",
        data_dir=data,
        sources_file=sources_file,
        config_path=config_true,
        now="2027-01-01T03:00:00Z",
    )
    assert first["counters"]["sources_processed"] == 3
    rows = load_index(data)
    assert any(r["channel_slug"] == "meitou" for r in rows)
    assert any(r["channel_slug"] == "brooks-trading-course" for r in rows)

    processed_path = data / "claims" / "processed.json"
    processed = json.loads(processed_path.read_text(encoding="utf-8"))
    processed["preserved_sources"] = [
        "blog:MEITOU_WHISPER_1",
        "blog:MEITOU_TOFU_2",
    ]
    processed_path.write_text(json.dumps(processed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    config_false = tmp_path / "config_false.yaml"
    config_false.write_text(
        "version: 1\n"
        "default_scan: true\n"
        "channels:\n"
        "  - name: 美投讲美股\n"
        "    slug: meitou\n"
        "    channel_id: UCBUH38E0ngqvmTqdchWunwQ\n"
        "    scan: false\n"
        "  - name: Brooks Trading Course\n"
        "    slug: brooks-trading-course\n"
        "    channel_id: UC2-JF8X_LDFEtSa3Ohfwvpg\n"
        "    scan: false\n",
        encoding="utf-8",
    )
    second = run_extract(
        source="blog",
        data_dir=data,
        sources_file=sources_file,
        config_path=config_false,
        now="2027-01-01T03:10:00Z",
    )
    assert second["counters"]["sources_excluded"] == 3
    rows_after = load_index(data)
    assert rows_after
    assert all(r["channel_slug"] == "meitou" for r in rows_after)
    processed_after = json.loads(processed_path.read_text(encoding="utf-8"))
    assert processed_after["preserved_sources"] == ["blog:MEITOU_TOFU_2", "blog:MEITOU_WHISPER_1"]
    assert "blog:MEITOU_WHISPER_1" in processed_after["sources"]
    assert "blog:MEITOU_TOFU_2" in processed_after["sources"]
    assert not any(k.startswith("blog:BROOKS") for k in processed_after["sources"])
