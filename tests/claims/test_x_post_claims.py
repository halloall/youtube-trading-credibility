"""Offline tests for curated claims from public X post captures."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from claims.schema import validate_claim

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "claims" / "extract_x_posts.py"
CAPTURE = ROOT / "data" / "youtube" / "x_posts" / "2026-12-31_public_x_posts.json"


def _load():
    spec = importlib.util.spec_from_file_location("extract_x_posts", SCRIPT)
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
        data / "youtube" / "channels.yaml",
        "channels:\n"
        "  - name: XTrader猫姐美股\n"
        "    id: UCjuvy7VvwUGPtTnbpfYY1QQ\n"
        "  - name: 美股投资网\n"
        "    id: UCWyPo32TSKPr8Py7gb7NhYw\n",
    )
    _write(
        data / "youtube" / "sources.yaml",
        "channels:\n"
        "  - name: XTrader猫姐美股\n"
        "    channel_id: UCjuvy7VvwUGPtTnbpfYY1QQ\n"
        "    slug: xtrader-maojie\n"
        "  - name: 美股投资网\n"
        "    channel_id: UCWyPo32TSKPr8Py7gb7NhYw\n"
        "    slug: tradesmax\n",
    )
    raw = json.loads(CAPTURE.read_text(encoding="utf-8"))
    profiles = {p["handle"]: p for p in raw["profiles"]}
    xr = profiles["maojietrading"]
    stockwe = profiles["StockWe_Com"]
    payload = {
        "collected_at": raw["collected_at"],
        "profiles": [
            {
                "handle": "maojietrading",
                "profile_name": xr["profile_name"],
                "channel": xr["channel"],
                "status": "ok",
                "posts": [xr["posts"][0]],
            },
            {
                "handle": "StockWe_Com",
                "profile_name": stockwe["profile_name"],
                "channel": stockwe["channel"],
                "status": "ok",
                "posts": [stockwe["posts"][0]],
            },
            {
                "handle": "fredzhang23",
                "profile_name": None,
                "channel": "牛顿师兄",
                "status": "suspended",
                "posts": [],
            },
        ],
    }
    _write(
        data / "youtube" / "x_posts" / "fixture.json",
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
    )
    return data


def test_curated_claim_keeps_exact_quote_and_status_url(tmp_path):
    mod = _load()
    data = _fixture(tmp_path)
    claims, summary = mod.build_x_post_claims(data)
    assert summary["profiles"] == 3
    assert summary["posts_read"] == 2
    assert summary["claims_produced"] == 1
    assert summary["claims_not_testable"] == 1
    assert {p["decision"] for p in summary["posts"]} == {"claim", "not_trading_claim"}
    claim = claims[0]
    assert validate_claim(claim) == []
    assert claim["source_type"] == "post"
    assert claim["source_id"] == "1904554849297224060"
    assert claim["source_url"] == "https://x.com/maojietrading/status/1904554849297224060"
    assert claim["channel"] == "XTrader猫姐美股"
    raw_posts = json.loads((data / "youtube" / "x_posts" / "fixture.json").read_text(encoding="utf-8"))["profiles"][0]["posts"]
    assert claim["quoted_text"] in raw_posts[0]["text"]
    assert claim["claimed_result"] in raw_posts[0]["text"]
    assert claim["testability"] == "not_testable"
    # The promotional StockWe indicator post is not a trading claim.
    promo = next(p for p in summary["posts"] if p["handle"] == "StockWe_Com")
    assert promo["decision"] == "not_trading_claim"
    assert promo["claim_id"] is None
