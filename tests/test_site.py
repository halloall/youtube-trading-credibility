"""Offline tests for the Phase 6 generated public site."""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import unquote

import pytest
import yaml

from scripts.site.build_site import (
    BAND_WORDING,
    DISCLAIMER,
    SiteBuildError,
    build_site,
    main as build_main,
)


def _claim(
    claim_id: str,
    title: str,
    *,
    asset: str = "BTC-USD",
    timeframe: str = "1d",
    rule_source: str = "mixed",
    trades: int = 100,
    profit_factor: float | None = 1.5,
    total_return: float = 0.1,
    max_drawdown: float = 0.05,
    percentile: float | None = 0.9,
    winning: bool = True,
    counted: bool = True,
    duplicate_of: str | None = None,
    excluded_reason: str | None = None,
) -> dict:
    return {
        "claim_id": claim_id,
        "title": title,
        "asset": asset,
        "timeframe": timeframe,
        "rule_source": rule_source,
        "trades": trades,
        "profit_factor": profit_factor,
        "total_return": total_return,
        "max_drawdown": max_drawdown,
        "random_control_percentile": percentile,
        "matched_exit_random_control_percentile": percentile,
        "adjusted_percentile": 0.0,
        "out_of_sample_return": 0.0,
        "score": 50.0,
        "winning": winning,
        "counted": counted,
        "duplicate_of": duplicate_of,
        "excluded_reason": excluded_reason,
    }


def _summary_row(claim_id: str, title: str, **extra) -> dict:
    row = {
        "claim_id": claim_id,
        "channel": "Good Channel",
        "asset": "BTC-USD",
        "timeframe": "1d",
        "rule_source": "mixed",
        "status": "done",
        "trades": 100,
        "wins": 50,
        "win_rate": 0.5,
        "profit_factor": 1.5,
        "total_return": 0.1,
        "max_drawdown": 0.05,
        "random_control_percentile": 0.9,
        "matched_exit_random_control_percentile": 0.9,
        "out_of_sample_return": 0.0,
        "title": title,
    }
    row.update(extra)
    return row


def _make_root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    for path in (
        root / "data" / "scorecards",
        root / "data" / "backtest",
        root / "specs",
        root / "docs" / "strategies",
    ):
        path.mkdir(parents=True, exist_ok=True)

    g1 = _claim(
        "g111111111111111",
        "Good winning rule",
        trades=137,
        profit_factor=1.5285194810517833,
        total_return=0.1489257333222065,
        max_drawdown=0.04197520932798329,
        percentile=0.96,
    )
    g2 = _claim(
        "g222222222222222",
        "Good duplicate rule",
        asset="TSLA",
        trades=35,
        profit_factor=1.965,
        total_return=0.283,
        max_drawdown=0.13,
        percentile=0.755,
        counted=False,
        duplicate_of="g111111111111111",
        excluded_reason="duplicate",
    )
    b1 = _claim(
        "b111111111111111",
        "Black failed rule",
        asset="CL",
        rule_source="inferred",
        trades=120,
        profit_factor=0.4,
        total_return=-0.3,
        max_drawdown=0.4,
        percentile=0.2,
        winning=False,
    )
    b2 = _claim(
        "b222222222222222",
        "Black tiny rule",
        asset="ETH-USD",
        rule_source="quoted",
        trades=1,
        profit_factor=None,
        total_return=0.015,
        max_drawdown=0.001,
        percentile=0.825,
        counted=False,
        excluded_reason="fewer_than_20_trades",
    )

    index = {
        "computed_on": "2026-12-29",
        "min_claims": 3,
        "min_trades": 100,
        "multiple_testing_attempts": 4,
        "thresholds": {
            "red_score": 65.0,
            "black_score": 40.0,
            "min_winning_claims_red": 2,
            "duplicate_penalty": 5.0,
            "max_duplicate_penalty": 20.0,
        },
        "channel_count": 3,
        "channels": [
            {
                "name": "Good Channel",
                "channel_id": "UCgood",
                "tested_claims": 5,
                "total_trades": 500,
                "score": 75.0,
                "band": "red",
                "reason": "Red: score 75.00 is at least the 65 red threshold across 5 tested claims.",
                "winning_claims": 4,
                "duplicate_penalty": 0.0,
                "computed_on": "2026-12-29",
                "blocked_claims": [],
                "no_signal_claims": ["a111111111111111"],
                "claims": [g1, g2],
            },
            {
                "name": "Black Channel",
                "channel_id": "UCblack",
                "tested_claims": 2,
                "total_trades": 120,
                "score": 30.0,
                "band": "black",
                "reason": "Black: score 30.00 is below the 40 black threshold across 2 tested claims.",
                "winning_claims": 0,
                "duplicate_penalty": 5.0,
                "computed_on": "2026-12-29",
                "blocked_claims": [],
                "no_signal_claims": [],
                "claims": [b1, b2],
            },
            {
                "name": "Gray Channel",
                "channel_id": "UCgray",
                "tested_claims": 0,
                "total_trades": 0,
                "score": None,
                "band": "gray",
                "reason": "Gray: 0 tested claims (minimum 3) and 0 total trades (minimum 100) are too small a sample.",
                "winning_claims": 0,
                "duplicate_penalty": 0.0,
                "computed_on": "2026-12-29",
                "blocked_claims": ["c111111111111111"],
                "no_signal_claims": [],
                "claims": [],
            },
        ],
    }
    (root / "data" / "scorecards" / "index.json").write_text(
        json.dumps(index, ensure_ascii=False), encoding="utf-8"
    )

    rows = [
        _summary_row(
            "g111111111111111",
            "Good winning rule",
            win_rate=0.7664233576642335,
            trades=137,
            profit_factor=1.5285194810517833,
            total_return=0.1489257333222065,
            max_drawdown=0.04197520932798329,
            random_control_percentile=0.96,
        ),
        _summary_row(
            "g222222222222222",
            "Good duplicate rule",
            asset="TSLA",
            win_rate=0.2571428571428571,
            trades=35,
            profit_factor=1.965,
            total_return=0.283,
            max_drawdown=0.13,
            random_control_percentile=0.755,
        ),
        _summary_row(
            "b111111111111111",
            "Black failed rule",
            channel="Black Channel",
            asset="CL",
            rule_source="inferred",
            win_rate=0.34,
            trades=120,
            profit_factor=0.4,
            total_return=-0.3,
            max_drawdown=0.4,
            random_control_percentile=0.2,
        ),
        _summary_row(
            "b222222222222222",
            "Black tiny rule",
            channel="Black Channel",
            asset="ETH-USD",
            rule_source="quoted",
            win_rate=1.0,
            trades=1,
            profit_factor=None,
            total_return=0.015,
            max_drawdown=0.001,
            random_control_percentile=0.825,
        ),
        _summary_row(
            "a111111111111111",
            "No signal rule",
            channel="Good Channel",
            asset="SOL-USD",
            timeframe="4h",
            status="no_signal",
            signal_count=1,
            signals_rejected=1,
            trades=0,
            win_rate=None,
        ),
        _summary_row(
            "c111111111111111",
            "Blocked rule",
            channel="Gray Channel",
            asset="QQQ",
            timeframe="1m",
            rule_source="quoted",
            status="blocked",
            blocker="rule",
            blocked_reason="Transcript lacks exact thresholds.",
            needed_data=["QQQ 1m bars for the rule window."],
            trades=None,
            win_rate=None,
        ),
    ]
    (root / "data" / "backtest" / "summary.json").write_text(
        json.dumps({"columns": [], "count": len(rows), "specs": rows}, ensure_ascii=False),
        encoding="utf-8",
    )

    for row in rows:
        spec = {
            "claim_id": row["claim_id"],
            "title": row["title"],
            "status": row["status"],
            "rule_source": row.get("rule_source"),
            "asset": row.get("asset"),
            "timeframe": row.get("timeframe"),
        }
        if row["status"] == "blocked":
            spec.update(
                {
                    "blocker": row["blocker"],
                    "blocked_reason": row["blocked_reason"],
                    "needed_data": row["needed_data"],
                }
            )
        if row["status"] == "no_signal":
            spec.update({"signal_count": row["signal_count"]})
        (root / "specs" / f"{row['claim_id']}.yaml").write_text(
            yaml.safe_dump(spec, allow_unicode=True), encoding="utf-8"
        )

    cards = {
        "g111111111111111": "# Rule card g1\n\nThe rule card for the good rule.\n\n| Metric | Value |\n| --- | ---: |\n| Trades | 137 |\n",
        "g222222222222222": "# Rule card g2\n\nDuplicate card.\n",
        "b111111111111111": "# Rule card b1\n\nFailed card with `code` and **bold**.\n\n```sh\nuv run python x.py\n```\n",
        "b222222222222222": "# Rule card b2\n\nSmall-sample card.\n",
        "a111111111111111": "# Rule card a1\n\nNo-signal card.\n",
    }
    for claim_id, text in cards.items():
        (root / "docs" / "strategies" / f"{claim_id}.md").write_text(text, encoding="utf-8")
    (root / "docs" / "strategies" / "index.md").write_text(
        "# Rule cards by channel\n\n- [Strategy card](g111111111111111.md)\n",
        encoding="utf-8",
    )

    (root / "docs" / "scoring.md").write_text(
        "# Scoring rules\n\n"
        "Thresholds: black below 40; red at least 65 and at least 2 winning claims.\n\n"
        "Gray is the default when a channel has fewer than 3 tested claims or fewer than 100 total trades.\n\n"
        "Duplicate-rule penalty: 5 points per repeat, capped at 20 points.\n\n"
        "Multiple-testing correction: p_adj = max(0, 1 - N * (1 - p)).\n\n"
        "Costs: 0.05% fee per side, 1 tick adverse slippage per fill, 1% risk per trade, 1x cap.\n\n"
        "No result is investment advice.\n",
        encoding="utf-8",
    )
    return root


# ---------------------------------------------------------------------------
# Band wording
# ---------------------------------------------------------------------------

def test_band_wording_is_exact_and_red_is_the_good_list():
    assert BAND_WORDING == {
        "red": "Red = good, recommended creators.",
        "black": "Black = not recommended.",
        "gray": "Gray = too little data, so no verdict.",
    }
    assert "good" in BAND_WORDING["red"] and "recommended" in BAND_WORDING["red"]
    assert "not recommended" not in BAND_WORDING["red"]
    assert BAND_WORDING["black"] == "Black = not recommended."
    assert "good" not in BAND_WORDING["black"]
    assert DISCLAIMER == "No result is investment advice."


# ---------------------------------------------------------------------------
# Full build on a small fixture scorecard
# ---------------------------------------------------------------------------

def test_build_site_on_small_fixture(tmp_path: Path, capsys):
    root = _make_root(tmp_path)
    counts = build_site(root)
    out = root / "site"

    assert counts == {
        "channels": 3,
        "tested_claims": 7,
        "total_trades": 620,
        "tested_rule_rows": 4,
        "rule_cards": 5,
        "family_pages": 0,
        "part1_pages": 7,
        "part2_pages": 7,
        "pages": 28,
    }
    for name in (
        "index.html",
        "creators.html",
        "creators/ranking.html",
        "creators/forward-audit.html",
        "creators/evidence-gaps.html",
        "strategies.html",
        "methods.html",
        "style.css",
        ".nojekyll",
        "channels/UCgood.html",
        "channels/UCblack.html",
        "channels/UCgray.html",
        "strategies/g111111111111111.html",
        "strategies/a111111111111111.html",
        "strategies/index.html",
        "claims/g111111111111111.html",
        "claims/c111111111111111.html",
        "specs/g111111111111111.html",
        "specs/c111111111111111.html",
    ):
        assert (out / name).is_file(), name

    # Every page has the banner with the scorecard data and total tested claims.
    html_pages = list(out.rglob("*.html"))
    assert len(html_pages) == counts["pages"]
    for page in html_pages:
        text = page.read_text(encoding="utf-8")
        assert "Scorecard computed on" in text
        assert "2026-12-29" in text
        assert "<strong>7</strong> claims tested in total" in text
        assert "creators.html" in text and "strategies.html" in text
        assert "<script" not in text.lower()

    # Home page: only the two part entry points above the fold, nothing mixed.
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "Creators: who to follow" in home and "Strategies and ideas: what tested well" in home
    assert 'href="creators.html"' in home and 'href="strategies.html"' in home
    assert 'href="creators/ranking.html"' in home
    assert "Good Channel" not in home
    assert "channel-row" not in home
    assert "forward-returns" not in home
    assert home.find("creators.html") < home.find("strategies.html")
    assert "<h1>Red and black list</h1>" in home

    # Part 1 page: bands in order red, gray, black; each creator links to its strategies.
    creators = (out / "creators.html").read_text(encoding="utf-8")
    assert "Creators: who to follow" in creators
    assert creators.find('id="band-red"') < creators.find('id="band-gray"') < creators.find('id="band-black"')
    assert "Red = good, recommended creators." in creators
    assert "Black = not recommended." in creators
    assert "Gray = too little data, so no verdict." in creators
    assert "Good Channel" in creators and "channels/UCgood.html" in creators
    assert "75.00" in creators and "500" in creators
    assert "Red: score 75.00 is at least the 65 red threshold" in creators
    assert creators.count("Fewer than 5 tested claims:") == 2
    assert "Fewer than 5 tested claims: this band rests on 2 tested claims." in creators
    assert "Fewer than 5 tested claims: this band rests on 0 tested claims." in creators
    assert "No channels in this band yet." not in creators
    assert 'href="strategies/g111111111111111.html"' in creators
    assert 'href="strategies/b111111111111111.html"' in creators
    assert "Forward record (1 week, 1 month, 1 quarter, 1 year)" in creators
    assert "Strategies tested because of this creator" in creators
    assert 'href="creators/ranking.html"' in creators
    assert 'href="creators/forward-audit.html"' in creators
    assert "Forward calls: did they come true" in creators
    assert 'href="creators/evidence-gaps.html"' in creators
    assert "What would change the list" in creators

    # Part 1 evidence ranking page: title, method, weights, gate, tables, every channel.
    ranking = (out / "creators/ranking.html").read_text(encoding="utf-8")
    assert "<h1>Creators: ranked by evidence</h1>" in ranking
    assert "<h2>Method</h2>" in ranking
    assert "<h2>Weights</h2>" in ranking
    assert "<h2>Evidence gate and sample-size caveat</h2>" in ranking
    assert "<h2>Agreement with current labels</h2>" in ranking
    assert "60%" in ranking and "20%" in ranking and "10%" in ranking
    assert "Main ranked list (at least 3 counted tested rules)" in ranking
    assert "Too little evidence (fewer than 3 counted tested rules)" in ranking
    assert "Evidence only" in ranking and "Backtest shrink" in ranking
    assert "quadratic ramp" in ranking
    assert "Numbers behind the top 10 (Evidence only)" in ranking
    assert "Where the Evidence-only order disagrees with the labels, named plainly:" in ranking
    assert "few rules (0&lt;5)" in ranking
    assert "Good Channel" in ranking and "Black Channel" in ranking and "Gray Channel" in ranking
    assert "../channels/UCgood.html" in ranking
    assert 'href="../creators.html"' in ranking and 'href="../style.css"' in ranking
    assert 'href="forward-audit.html"' in ranking
    assert "Forward calls: did they come true" in ranking
    assert 'href="evidence-gaps.html"' in ranking
    assert "What would change the list" in ranking

    # Part 1 forward-call audit page: built and linked, with the definition and empty state.
    audit_page = (out / "creators/forward-audit.html").read_text(encoding="utf-8")
    assert "<h1>Forward calls: did they come true</h1>" in audit_page
    assert "Per-channel audit" in audit_page
    assert "20 example calls checked" in audit_page
    assert "Findings" in audit_page
    assert "No stored forward calls found." in audit_page
    assert "No fees or slippage are applied" in audit_page
    assert 'href="../creators.html"' in audit_page

    # Part 1 evidence-gap page: built and linked, tables only, empty state on the fixture.
    gaps_page = (out / "creators/evidence-gaps.html").read_text(encoding="utf-8")
    assert "<h1>What would change the list</h1>" in gaps_page
    assert "Every tracked channel" in gaps_page
    assert "Blocked rule cards by reason" in gaps_page
    assert "Too little evidence: distance to 3 counted rules and cheapest step" in gaps_page
    assert "Ranked work list" in gaps_page
    assert "What is needed from Just" in gaps_page
    assert "No tracked channel ranking data found." in gaps_page
    assert "No Too little evidence rows found." in gaps_page
    assert 'href="../creators.html"' in gaps_page
    assert "<svg" not in gaps_page.lower() and "<canvas" not in gaps_page.lower()

    # Part 2 page: tested strategies ordered by evidence score, with family, numbers, costs and creators.
    part2 = (out / "strategies.html").read_text(encoding="utf-8")
    assert "Strategies and ideas: what tested well" in part2
    assert "Evidence strength is the claim score from 0 to 100" in part2
    assert "config/strategy_families.yaml" in part2
    assert 'href="strategies/g222222222222222.html"' in part2
    assert 'href="strategies/g111111111111111.html"' in part2
    assert 'href="channels/UCgood.html"' in part2
    assert "What the rule is" in part2 and "Numbers that can be changed (value used)" in part2
    assert "What the number means" in part2
    assert "Mixed evidence: score 50.00 of 100, not counted (duplicate of g111111111111111)" in part2
    assert "Mixed evidence: score 50.00 of 100, counted, positive at 5 bp and 2 bp." in part2
    assert "not counted (fewer than 20 trades)" in part2
    assert "Strategies by family" in part2
    assert part2.find("strategies/g222222222222222.html") < part2.find("strategies/g111111111111111.html")
    assert part2.find("strategies/g111111111111111.html") < part2.find("strategies/b111111111111111.html")

    # Channel page: every metric, rule source, failure reason and rule card link.
    good = (out / "channels/UCgood.html").read_text(encoding="utf-8")
    for expected in (
        "BTC-USD",
        "1d",
        "137",
        "76.6%",
        "1.53",
        "14.89%",
        "4.20%",
        "96.0%",
        "mixed",
        "Counted; winning rule",
        "Failed / excluded: duplicate of g111111111111111",
        "No-signal rules (not scored)",
        "1 signal generated, but 1 rejected before a valid trade.",
        "../strategies/g111111111111111.html",
        "../strategies/a111111111111111.html",
        "Strategies tested because of this creator",
        "../creators.html",
    ):
        assert expected in good, expected
    assert "TSLA" in good and "35" in good

    black = (out / "channels/UCblack.html").read_text(encoding="utf-8")
    assert "Counted; failed (total return is not above 0)" in black
    assert "Failed / excluded: fewer than 20 trades" in black
    assert "inferred" in black and "quoted" in black
    assert "Fewer than 5 tested claims: this band rests on 2 tested claims." in black

    gray = (out / "channels/UCgray.html").read_text(encoding="utf-8")
    assert "No tested rules yet." in gray
    assert "Blocked rules (not tested)" in gray
    assert "Transcript lacks exact thresholds." in gray
    assert "QQQ 1m bars for the rule window." in gray

    # Methods page: built from docs/scoring.md with thresholds, defaults, costs, disclaimer.
    methods = (out / "methods.html").read_text(encoding="utf-8")
    for expected in (
        "Black threshold:",
        "score below 40",
        "Red threshold:",
        "score at least 65",
        "Gray default:",
        "Duplicate penalty:",
        "5.0 points",
        "capped at 20.0 points",
        "Multiple-testing correction:",
        "N = 4",
        "Costs:",
        "0.05% fee per side",
        "No result is investment advice.",
        "Gray is the default when a channel has fewer than 3 tested claims",
    ):
        assert expected in methods, expected

    # One small CSS file, no external fonts or trackers.
    css_files = list(out.rglob("*.css"))
    assert css_files == [out / "style.css"]
    css = (out / "style.css").read_text(encoding="utf-8")
    assert "@import" not in css and "http" not in css
    assert "fonts.googleapis" not in css
    assert len(css) < 5000

    # Rule card pages render markdown safely and link to claim and spec pages.
    card = (out / "strategies/b111111111111111.html").read_text(encoding="utf-8")
    assert "Rule card b1" in card and "<code>code</code>" in card and "<strong>bold</strong>" in card
    assert "uv run python x.py" in card
    assert "../claims/b111111111111111.html" in card
    assert "../specs/b111111111111111.html" in card
    assert "Creator who said it:" in card and "../channels/UCblack.html" in card
    assert "Family:" in card and "Numbers that can be changed (value used):" in card
    assert "../strategies.html" in card

    # Claim and spec pages link back to the rule card.
    claim = (out / "claims/g111111111111111.html").read_text(encoding="utf-8")
    assert "../strategies/g111111111111111.html" in claim
    assert "../specs/g111111111111111.html" in claim
    spec_page = (out / "specs/g111111111111111.html").read_text(encoding="utf-8")
    assert "../strategies/g111111111111111.html" in spec_page
    assert "../claims/g111111111111111.html" in spec_page
    blocked_claim = (out / "claims/c111111111111111.html").read_text(encoding="utf-8")
    assert "No rule card" in blocked_claim
    card_index = (out / "strategies/index.html").read_text(encoding="utf-8")
    assert "Rule cards by channel" in card_index
    assert 'href="g111111111111111.html"' in card_index

    # CLI prints published counts.
    other_out = tmp_path / "cli_site"
    assert build_main(["--root", str(root), "--output", str(other_out)]) == 0
    printed = capsys.readouterr().out
    assert "published channels=3 tested_claims=7 total_trades=620" in printed
    assert "part1_pages=7" in printed and "part2_pages=7" in printed
    assert "rule_cards=5" in printed and "pages=28" in printed
    assert "Part 1: 7 pages; Part 2: 7 pages" in printed
    assert (other_out / "index.html").is_file()


# ---------------------------------------------------------------------------
# Missing channel page must fail loudly
# ---------------------------------------------------------------------------

def test_missing_channel_page_fails_loudly(tmp_path: Path, monkeypatch):
    import site_builder

    root = _make_root(tmp_path)
    real_write = site_builder.write_channel_page

    def skip_gray(path: Path, page_html: str) -> None:
        if path.name == "UCgray.html":
            return
        real_write(path, page_html)

    monkeypatch.setattr(site_builder, "write_channel_page", skip_gray)
    with pytest.raises(SiteBuildError, match="missing channel page for:.*Gray Channel"):
        site_builder.build_site(root)


def test_channel_without_id_or_name_fails(tmp_path: Path):
    import site_builder

    root = _make_root(tmp_path)
    index_path = root / "data" / "scorecards" / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    index["channels"].append({"name": "", "channel_id": "", "band": "gray"})
    index_path.write_text(json.dumps(index), encoding="utf-8")

    with pytest.raises(SiteBuildError, match="channel has no channel_id or name"):
        site_builder.build_site(root)


def test_tracked_channel_without_scorecard_gets_page(tmp_path: Path):
    root = _make_root(tmp_path)
    youtube_dir = root / "data" / "youtube"
    youtube_dir.mkdir(parents=True, exist_ok=True)
    (youtube_dir / "channels.yaml").write_text(
        "channels:\n"
        "  - name: Inner Test Trader\n"
        "    id: UCinner00000000000000000\n"
        "  - name: Quiet Tracked Channel\n"
        "    id: UCquiet00000000000000000\n",
        encoding="utf-8",
    )
    forward_dir = root / "data" / "forward"
    forward_dir.mkdir(parents=True, exist_ok=True)
    forward = {
        "price_data_through": "2026-12-29",
        "minimum_calls_for_confidence": 30,
        "horizons": [
            {"key": "1w", "label": "1 week", "trading_days": 5},
            {"key": "1m", "label": "1 month", "trading_days": 21},
            {"key": "1q", "label": "1 quarter", "trading_days": 63},
            {"key": "1y", "label": "1 year", "trading_days": 252},
        ],
        "channels": [
            {
                "name": "Inner Test Trader",
                "channel_id": "UCinner00000000000000000",
                "calls": 3,
                "horizons": {
                    "1w": {"n": 3, "hit_rate": 0.6667, "average_excess_return": 0.01},
                    "1m": {"n": 2, "hit_rate": 0.5, "average_excess_return": -0.01},
                },
            }
        ],
    }
    (forward_dir / "summary.json").write_text(json.dumps(forward), encoding="utf-8")

    counts = build_site(root)
    out = root / "site"
    page_path = out / "channels" / "UCinner00000000000000000.html"
    quiet_path = out / "channels" / "UCquiet00000000000000000.html"
    assert page_path.is_file()
    assert quiet_path.is_file()
    assert counts["channels"] == 5  # 3 scorecard channels + 2 tracked channels

    page = page_path.read_text(encoding="utf-8")
    assert "Inner Test Trader" in page
    assert "No rule has been tested yet" in page
    assert "The channel is gray because there is no tested rule card yet." in page
    assert "Gray with no tested rule is an honest result, not a missing page." in page
    assert "Gray = too little data, so no verdict." in page
    assert "Forward track record (separate evidence)" in page
    assert "Total forward calls: 3" in page
    assert "n=3" in page and "66.7%" in page and "+1.00%" in page
    assert "badge-gray" in page

    quiet = quiet_path.read_text(encoding="utf-8")
    assert "Quiet Tracked Channel" in quiet
    assert "No rule has been tested yet" in quiet
    assert "No forward track record for this channel yet." in quiet

    # Existing scorecard channel pages stay as they are.
    assert (out / "channels" / "UCgood.html").is_file()
    methods = (out / "methods.html").read_text(encoding="utf-8")
    assert "Every tracked channel has a page" in methods
    assert "an honest result, not a missing page" in methods


def test_home_shows_forward_return_table_with_sample_sizes(tmp_path: Path):
    root = _make_root(tmp_path)
    forward_dir = root / "data" / "forward"
    forward_dir.mkdir(parents=True)
    forward = {
        "price_data_through": "2026-12-28",
        "minimum_calls_for_confidence": 30,
        "date_source_split": {"claim": 0, "video": 2, "post": 0, "none": 0},
        "horizons": [
            {"key": "1w", "label": "1 week", "trading_days": 5},
            {"key": "1m", "label": "1 month", "trading_days": 21},
            {"key": "1q", "label": "1 quarter", "trading_days": 63},
            {"key": "1y", "label": "1 year", "trading_days": 252},
        ],
        "channels": [
            {
                "name": "Good Channel",
                "calls": 2,
                "horizons": {
                    "1w": {
                        "n": 2,
                        "hit_rate": 0.5,
                        "average_excess_return": 0.0123,
                        "median_excess_return": 0.01,
                        "open_calls": 0,
                        "small_sample": True,
                        "confidence_note": "Too small to mean anything: only 2 scored calls at this horizon (minimum 30).",
                    },
                    "1m": {
                        "n": 0,
                        "hit_rate": None,
                        "average_excess_return": None,
                        "median_excess_return": None,
                        "open_calls": 2,
                        "small_sample": True,
                        "confidence_note": "Too small to mean anything: 0 scored calls at this horizon (minimum 30).",
                    },
                },
            }
        ],
    }
    (forward_dir / "summary.json").write_text(json.dumps(forward), encoding="utf-8")

    build_site(root)
    creators = (root / "site" / "creators.html").read_text(encoding="utf-8")
    assert "Forward returns after calls" in creators
    assert "No fees or slippage are applied." in creators
    assert "Good Channel" in creators
    assert "50.0% (n=2)" in creators
    assert "+1.23% (n=2)" in creators
    assert "Too small to trust: n=2 &lt; 30." in creators
    assert "Open calls: 2." in creators
    assert "Date source split: claim=0, video=2, post=0, none=0" in creators
    assert "measured in 2023, not today" in creators
    home = (root / "site" / "index.html").read_text(encoding="utf-8")
    assert "Forward returns after calls" not in home
    assert "creators.html" in home and "strategies.html" in home


def test_family_config_names_are_used_when_present(tmp_path: Path):
    root = _make_root(tmp_path)
    config_dir = root / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / "strategy_families.yaml").write_text(
        "schema: strategy-families-v1\n"
        "families:\n"
        "  - id: test-family\n"
        "    kind: rule\n"
        "    name: Test family name\n"
        "    rule: Go long when the test signal fires; exit on the test exit.\n"
        "    status_counts: {done: 2, no_signal: 0, blocked: 1}\n"
        "    members:\n"
        "      - g111111111111111\n"
        "      - g222222222222222\n"
        "      - c111111111111111\n"
        "    variables:\n"
        "      - name: asset\n"
        "        default: TSLA\n"
        "        values: [BTC-USD, TSLA]\n"
        "        members:\n"
        "          g111111111111111: BTC-USD\n"
        "          g222222222222222: TSLA\n"
        "      - name: entry.fast_period\n"
        "        default: 14\n"
        "        values: [14]\n"
        "        members:\n"
        "          g111111111111111: 14\n"
        "          g222222222222222: 14\n",
        encoding="utf-8",
    )
    counts = build_site(root)
    out = root / "site"
    assert counts["family_pages"] == 1
    assert counts["part2_pages"] == 8
    assert counts["pages"] == 29
    part2 = (out / "strategies.html").read_text(encoding="utf-8")
    assert "Test family name" in part2
    assert "The site tests 4 different rules grouped into 1 family." in part2
    assert '<a href="strategies/families/test-family.html">Test family name</a> (2)' in part2
    assert "Other or mixed" in part2  # claims not in the config keep the fallback family

    family_page = out / "strategies" / "families" / "test-family.html"
    assert family_page.is_file()
    page = family_page.read_text(encoding="utf-8")
    assert "Test family name" in page
    assert "Go long when the test signal fires; exit on the test exit." in page
    assert "<code>test-family</code>" in page
    assert "<dt>Members</dt><dd>3</dd>" in page
    assert "<dt>Done</dt><dd>2</dd>" in page
    assert "<dt>No signal</dt><dd>0</dd>" in page
    assert "<dt>Blocked</dt><dd>1</dd>" in page
    # Variable table: one row per variable, value used, other values, member links.
    assert "<code>asset</code>" in page and "<code>entry.fast_period</code>" in page
    assert "<td><code>TSLA</code></td>" in page
    assert "<code>BTC-USD</code>" in page
    assert '<a href="../g111111111111111.html">g111111111111111</a>' in page
    assert '<a href="../g222222222222222.html">g222222222222222</a>' in page
    assert "None: all members use the same value." in page
    # Member table links strategy pages, creator pages and spec pages for blocked members.
    assert '<a href="../g111111111111111.html">Good winning rule</a>' in page
    assert '<a href="../../channels/UCgood.html">Good Channel</a>' in page
    assert '<a href="../../specs/c111111111111111.html">Blocked rule</a>' in page
    assert "Blocked" in page and "1.53 / +14.89%" in page and "1.97 / +28.30%" in page
    # Back link, header links and relative assets work from the nested folder.
    assert 'href="../../strategies.html"' in page
    assert 'href="../../creators.html"' in page and 'href="../../index.html"' in page
    assert 'href="../../style.css"' in page


def test_family_pages_absent_without_config(tmp_path: Path):
    root = _make_root(tmp_path)
    counts = build_site(root)
    assert counts["family_pages"] == 0
    assert not (root / "site" / "strategies" / "families").exists()
    part2 = (root / "site" / "strategies.html").read_text(encoding="utf-8")
    assert "The site tests 4 different rules grouped into 1 family." in part2
    assert "strategies/families/" not in part2


def test_generated_card_links_have_matching_card_files(tmp_path: Path):
    root = _make_root(tmp_path)
    strategies = root / "docs" / "strategies"
    (strategies / "legacy-rule.md").write_text(
        "# Legacy rule\n\nSee [legacy results](legacy-results.md) and "
        "[legacy-results.json](legacy-results.json).\n",
        encoding="utf-8",
    )
    (strategies / "legacy-results.md").write_text(
        "# Legacy results\n\nRule card: [legacy-rule.md](legacy-rule.md).\n",
        encoding="utf-8",
    )
    build_site(root)
    out = root / "site"

    page = (out / "strategies" / "legacy-rule.html").read_text(encoding="utf-8")
    assert 'href="legacy-results.html"' in page
    assert 'href="legacy-results.json"' not in page
    assert "legacy-results.json" in page
    assert 'href="../claims/legacy-rule.html"' not in page
    assert 'href="../specs/legacy-rule.html"' not in page
    results = (out / "strategies" / "legacy-results.html").read_text(encoding="utf-8")
    assert 'href="legacy-rule.html"' in results

    pages = [out / "strategies.html", out / "strategies" / "index.html"]
    pages += sorted((out / "strategies").glob("*.html"))
    pages += sorted((out / "strategies" / "families").glob("*.html"))
    broken = []
    for page_path in pages:
        if not page_path.is_file():
            continue
        for href in re.findall(r'href="([^"]+)"', page_path.read_text(encoding="utf-8")):
            target = unquote(href.split("#", 1)[0].split("?", 1)[0])
            if not target or target.startswith(
                ("http://", "https://", "mailto:", "javascript:", "data:", "/", "#")
            ):
                continue
            if not (page_path.parent / target).resolve().exists():
                broken.append((str(page_path.relative_to(out)), href))
    assert broken == []


def test_channel_links_on_creators_and_forward_audit_have_matching_pages(
    tmp_path: Path, monkeypatch
):
    import site_builder

    root = _make_root(tmp_path)
    index_path = root / "data" / "scorecards" / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    gray = next(ch for ch in index["channels"] if ch["name"] == "Gray Channel")
    gray["name"] = "Financial Wisdom"
    gray["channel_id"] = "youtube-financialwisdom"
    index_path.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")

    forward_dir = root / "data" / "forward"
    forward_dir.mkdir(parents=True, exist_ok=True)
    forward = {
        "price_data_through": "2026-12-29",
        "minimum_calls_for_confidence": 30,
        "horizons": [
            {"key": "1w", "label": "1 week", "trading_days": 5},
            {"key": "1m", "label": "1 month", "trading_days": 21},
            {"key": "1q", "label": "1 quarter", "trading_days": 63},
            {"key": "1y", "label": "1 year", "trading_days": 252},
        ],
        "channels": [
            {
                "name": "Financial Wisdom",
                "channel_id": "UC3z9dDPBBClk-9IJJlXuMQg",
                "calls": 1,
                "horizons": {
                    "1w": {"n": 1, "hit_rate": 1.0, "average_excess_return": 0.01}
                },
            }
        ],
    }
    (forward_dir / "summary.json").write_text(json.dumps(forward), encoding="utf-8")

    horizon = {
        "n": 1,
        "hits": 1,
        "hit_rate": 1.0,
        "median_realised_return": 0.01,
        "no_data": 0,
    }
    audit_dataset = {
        "rows": [],
        "summary": {
            "price_data_through": "2026-12-29",
            "calls_audited": 1,
            "calls_with_no_stored_data": 0,
            "horizons": [],
            "totals": {
                "calls": 1,
                "calls_with_no_stored_data": 0,
                "horizons": {"1w": horizon},
            },
            "channels": [
                {
                    "channel": "Financial Wisdom",
                    "channel_id": "UC3z9dDPBBClk-9IJJlXuMQg",
                    "calls": 1,
                    "calls_with_no_stored_data": 0,
                    "horizons": {"1w": horizon},
                }
            ],
            "findings": {},
            "examples": [],
        },
    }
    monkeypatch.setattr(site_builder, "build_forward_audit", lambda root_path: audit_dataset)

    build_site(root)
    out = root / "site"

    creators = (out / "creators.html").read_text(encoding="utf-8")
    audit_page = (out / "creators" / "forward-audit.html").read_text(encoding="utf-8")
    assert 'href="channels/youtube-financialwisdom.html"' in creators
    assert 'href="../channels/youtube-financialwisdom.html"' in audit_page

    broken = []
    for page_path in (out / "creators.html", out / "creators" / "forward-audit.html"):
        for href in re.findall(r'href="([^"]+)"', page_path.read_text(encoding="utf-8")):
            target = unquote(href.split("#", 1)[0].split("?", 1)[0])
            if "channels/" not in target:
                continue
            if not (page_path.parent / target).resolve().exists():
                broken.append((str(page_path.relative_to(out)), href))
    assert broken == []


def test_default_interpretation_badge_and_counts(tmp_path: Path):
    root = _make_root(tmp_path)
    index_path = root / "data" / "scorecards" / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    good = next(ch for ch in index["channels"] if ch["name"] == "Good Channel")
    good["defaults_used"] = 1
    good["claims"][0]["interpretation"] = "default"
    good["claims"][0]["defaults"] = {"large_down_day_pct": 0.10}
    index_path.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    spec_path = root / "specs" / "g111111111111111.yaml"
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    spec["interpretation"] = "default"
    spec["defaults"] = {"large_down_day_pct": 0.10}
    spec_path.write_text(yaml.safe_dump(spec, allow_unicode=True), encoding="utf-8")

    build_site(root)
    out = root / "site"
    page = (out / "channels" / "UCgood.html").read_text(encoding="utf-8")
    assert "default interpretation" in page
    assert "Default interpretations: 1 of 5 tested claims use defaults." in page
    card = (out / "strategies" / "g111111111111111.html").read_text(encoding="utf-8")
    assert "default interpretation" in card
    assert "Default interpretations: 1 of 5 tested claims on this channel use defaults." in card
