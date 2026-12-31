"""Offline tests for the litmustrade.live index/channel parser and the snapshot files."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PARSER_DIR = ROOT / "scripts" / "litmustrade"
if str(PARSER_DIR) not in sys.path:
    sys.path.insert(0, str(PARSER_DIR))

import litmustrade_parse as lp  # noqa: E402

INDEX_HTML = """
<section class="hsec"><h2 id="proof"><span class="hpill">Proof</span> <span class="hcount">2 channels</span></h2><ul class="wf hub">
<li data-q="rayner teo @tradingwithrayner rsi pullback"><a href="/c/tradingwithrayner/"><b>Rayner Teo</b><span class="hs"><span class="sep"> · </span>RSI pullback</span><small>49 trades · 80% wins</small><i aria-hidden="true">→</i></a></li>
<li data-q="stick @tradingpsychologystick turtle"><a href="/c/tradingpsychologystick/"><b>Trading Psychology Stick</b><span class="hs"><span class="sep"> · </span>Turtle / Donchian</span><small>88 trades · 44% wins · +108R · same test shared with 3 other channels</small><i aria-hidden="true">→</i></a></li>
</ul></section>
<section class="hsec"><h2 id="hype"><span class="hpill">Didn&#x27;t hold up</span> <span class="hcount">1 channel</span></h2><ul class="wf hub">
<li data-q="rumers"><a href="/c/the.rumers/"><b>The Rumers</b><span class="hs"><span class="sep"> · </span>Box Theory</span><small>1,533 trades · 32% wins · −232R</small></a></li>
</ul></section>
"""

CHANNEL_HTML = """
<div class="mono crumb"><a href="/">Litmus Trade</a> · <a href="/c/">Channels</a> · @tradingwithrayner</div>
<h1>Is Rayner Teo legit? We backtested the strategy.</h1>
<p class="meta">@tradingwithrayner · 2.2M subscribers · 10 of 786 videos read</p>
<div class="verdict"><span class="pill">Proof</span><span>The strategy held up.</span></div>
<p><b>The claim:</b> “88.89% winning rate strategy”</p>
<div class="kn"><div><span>Trades</span><strong>49</strong></div><div><span>Win rate</span><strong>80%</strong><small>claimed 89%</small></div><div><span>After costs</span><strong class="pos">profitable</strong></div><div><span>Versions profitable</span><strong>72 / 72</strong></div></div><p class="small" style="margin-top:4px">Main test: S&amp;P 500 (SPY, 1993-2026). Every test is in the table below.</p>
<h2>Every test we ran</h2><div class="tw"><table><thead><tr><th>Strategy</th><th>Market</th><th>Trades</th><th>Win rate</th><th>After costs</th><th>Versions profitable</th><th>Verdict</th></tr></thead><tbody>
<tr><td data-l="Strategy" class="st">RSI pullback</td><td data-l="Market">S&amp;P 500 (SPY, 1993-2026)</td><td data-l="Trades" class="n">49</td><td data-l="Win rate" class="n"><span>80% <span class="small">(claimed 89%)</span></span></td><td data-l="After costs" class="n">profitable</td><td data-l="Versions +" class="n">72/72</td><td data-l="Verdict" class="vd">Proof</td></tr>
<tr><td data-l="Strategy" class="st">RSI pullback</td><td data-l="Market">Nasdaq 100 (QQQ daily, 1999-2026)</td><td data-l="Trades" class="n">46</td><td data-l="Win rate" class="n">78%</td><td data-l="After costs" class="n">profitable</td><td data-l="Versions +" class="n">72/72</td><td data-l="Verdict" class="vd">Proof</td></tr>
<tr><td data-l="Strategy" class="st">Box Theory</td><td data-l="Market">Gold (12 months)</td><td data-l="Trades" class="n">184</td><td data-l="Win rate" class="n">33%</td><td data-l="After costs" class="n">−15.9R</td><td data-l="Versions +" class="n">2/36</td><td data-l="Verdict" class="vd">Didn&#x27;t hold up</td></tr>
</tbody></table></div>
"""


def test_parse_index_sections_labels_and_shared_note():
    rows = lp.parse_index(INDEX_HTML)
    assert [r["slug"] for r in rows] == ["tradingwithrayner", "tradingpsychologystick", "the.rumers"]
    assert [r["overall_verdict"] for r in rows] == ["Proof", "Proof", "Didn't hold up"]
    assert rows[0]["channel_name"] == "Rayner Teo"
    assert rows[0]["strategy_label"] == "RSI pullback"
    assert rows[0]["index_trades"] == 49
    assert rows[0]["index_wins_pct"] == 80.0
    assert rows[0]["shared_test_note"] is None
    assert rows[1]["shared_test_note"] == "same test shared with 3 other channels"
    assert rows[1]["index_r"] == "+108R"
    assert rows[2]["index_trades"] == 1533


def test_split_market_keeps_only_stated_parts():
    assert lp.split_market("S&P 500 (SPY, 1993-2026)") == ("S&P 500", None, "1993-2026")
    assert lp.split_market("Nasdaq 100 (QQQ daily, 1999-2026)") == ("Nasdaq 100", "daily", "1999-2026")
    assert lp.split_market("Gold daily (2015-2026)") == ("Gold", "daily", "2015-2026")
    assert lp.split_market("Gold (11 years, 2015-2026)") == ("Gold", None, "11 years, 2015-2026")
    assert lp.split_market("Gold (12 months)") == ("Gold", None, "12 months")
    assert lp.split_market("BTC (6 months)") == ("BTC", None, "6 months")


def test_parse_channel_facts_and_tests():
    index_row = lp.parse_index(INDEX_HTML)[0]
    ch = lp.parse_channel(CHANNEL_HTML, "tradingwithrayner", index_row)
    assert ch["handle"] == "tradingwithrayner"
    assert ch["subscribers"] == "2.2M"
    assert ch["overall_verdict"] == "Proof"
    assert ch["claim_quote"] == "88.89% winning rate strategy"
    assert ch["main_test_market"] == "S&P 500 (SPY, 1993-2026)"
    assert ch["trades"] == 49
    assert ch["claimed_win_rate"] == 89.0
    assert ch["measured_win_rate"] == 80.0
    assert ch["after_costs"] == "profitable"
    assert ch["versions_profitable"] == "72 / 72"
    tests = ch["tests"]
    assert len(tests) == 3
    first, second, third = tests
    assert first["strategy"] == "RSI pullback"
    assert first["market"] == "S&P 500" and first["years"] == "1993-2026" and first["timeframe"] is None
    assert first["trades"] == 49 and first["claimed_win_rate"] == 89.0 and first["measured_win_rate"] == 80.0
    assert first["verdict"] == "Proof"
    # No "(claimed ...)" in this row: claimed win rate stays None, never copied from the summary.
    assert second["claimed_win_rate"] is None
    assert second["timeframe"] == "daily" and second["years"] == "1999-2026" and second["measured_win_rate"] == 78.0
    assert third["market"] == "Gold" and third["years"] == "12 months" and third["timeframe"] is None
    assert third["claimed_win_rate"] is None and third["measured_win_rate"] == 33.0
    assert third["verdict"] == "Didn't hold up"


def test_snapshot_parquet_counts_and_hand_check():
    ch_path = ROOT / "data" / "litmustrade" / "channels.parquet"
    te_path = ROOT / "data" / "litmustrade" / "tests.parquet"
    ch = pd.read_parquet(ch_path)
    te = pd.read_parquet(te_path)
    assert len(ch) == 665
    assert ch["slug"].is_unique
    counts = ch["overall_verdict"].value_counts().to_dict()
    assert counts == {"Didn't hold up": 359, "Breakeven": 171, "Weak edge": 100, "Proof": 30, "Too few trades": 5}
    assert len(te) > 1000
    for col in ["channel_name", "slug", "handle", "subscribers", "overall_verdict", "strategy_label", "main_test_market",
                "trades", "claimed_win_rate", "measured_win_rate", "versions_profitable", "shared_test_note", "date_fetched"]:
        assert col in ch.columns
    for col in ["channel_slug", "claim_quote", "market", "timeframe", "years", "trades",
                "claimed_win_rate", "measured_win_rate", "verdict"]:
        assert col in te.columns
    assert ch["date_fetched"].notna().all()
    by_slug = ch.set_index("slug")["overall_verdict"].to_dict()
    assert by_slug["the.rumers"] == "Didn't hold up"
    assert by_slug["innercircletrader"] == "Didn't hold up"
    assert by_slug["tradewithpat"] == "Didn't hold up"
    assert by_slug["swingtradingandcoffee"] == "Weak edge"
    assert by_slug["financialwisdom"] == "Weak edge"
    assert by_slug["datatraders"] == "Weak edge"
    assert by_slug["simpleswingtrading"] == "Breakeven"
    assert by_slug["thetradingchannel"] == "Weak edge"
    assert set(te["channel_slug"]).issubset(set(ch["slug"]))


def test_next_to_test_selection_unique_tests_and_shared_groups():
    import next_to_test as ntt

    ch = pd.read_parquet(ROOT / "data" / "litmustrade" / "channels.parquet")
    te = pd.read_parquet(ROOT / "data" / "litmustrade" / "tests.parquet")
    result = ntt.select_next(ch, te)
    assert result["channels"] == 45
    assert result["unique_tests"] == 40
    assert result["channels_by_verdict"] == {"Proof": 30, "Weak edge": 15}
    assert result["unique_by_verdict"] == {"Proof": 25, "Weak edge": 15}
    groups = result["groups"]
    # Unique tests come first, Proof before Weak edge.
    shared = [g["shared"] for g in groups]
    assert shared == [False] * 37 + [True] * 3
    assert [g["verdict"] for g in groups[:37]] == ["Proof"] * 22 + ["Weak edge"] * 15
    by_name = {tuple(m["slug"] for m in g["members"]): g for g in groups if g["shared"]}
    assert len(by_name[("tradingpsychologystick", "thinkmarketsglobal", "tradingadeofficial", "financialstrategist04")]["members"]) == 4
    assert set(by_name[("statoasis", "shaunoverton")]["members"][0]) >= {"channel_name"}
    assert set(by_name[("learntotradeofficial", "kevincortese7751")]["members"][0]) >= {"channel_name"}
    # Quantified Strategies is a written source, so it is shown but not a candidate row.
    quantified = [m for g in groups for m in g["members"] if m["slug"] == "quantifiedstrategies"][0]
    assert quantified["our"]["status"] == "written source"


def test_apply_candidate_rows_is_idempotent_and_keeps_skipped():
    sys.path.insert(0, str(ROOT / "scripts" / "litmustrade"))
    import add_candidates as ac

    text = "candidates:\n- name: Old\n  id: UCOLD\nskipped:\n- name: The Trading Channel\n  reason: inactive since 2024\n"
    row = {
        "name": "New Proof", "handle": "@newproof", "link": "https://www.youtube.com/@newproof",
        "source": "litmustrade", "litmustrade_slug": "newproof",
        "note": "litmustrade: Proof; 2 tests; unique test",
    }
    updated, added = ac.apply_rows(text, [row])
    assert len(added) == 1
    assert "source: litmustrade" in updated
    assert updated.index("- name: New Proof") < updated.index("\nskipped:\n")
    assert updated.endswith("- name: The Trading Channel\n  reason: inactive since 2024\n")
    again, added_again = ac.apply_rows(updated, [row])
    assert again == updated and added_again == []


def test_proof_rule_audit_covers_all_25_unique_proof_tests():
    import proof_audit as pa

    ch = pd.read_parquet(ROOT / "data" / "litmustrade" / "channels.parquet")
    te = pd.read_parquet(ROOT / "data" / "litmustrade" / "tests.parquet")
    assert pa.validate_statements(ch, te) == []
    assert pa.quote_problems() == []
    audit = pa.build_audit(ch, te)
    assert audit["total"] == 25
    assert audit["runnable_litmustrade"] == 0
    assert audit["runnable"] == 8
    assert audit["not_stated"] == 17
    assert audit["specs_written"] == 8
    assert audit["specs_blocked"] == 0
    assert audit["specs_run"] == 8
    assert audit["compared"] == 8
    assert audit["agree"] == 6 and audit["disagree"] == 2 and audit["too_few_trades"] == 0
    assert audit["different_data"] == 0
    assert audit["not_runnable"] == 17
    assert audit["our_data_missing"] == 0
    assert audit["our_data_missing_labels"] == []
    assert all(t["our_data"] == "stored" for t in audit["tests"])
    assert all(t["our_data_label"] in {"SPY daily", "QQQ daily", "BTC-USD daily", "BTC-USD 4-hour", "TQQQ daily", "Nifty 50 1-min"} for t in audit["tests"])
    assert len(audit["top3_5bp"]) == 3 and len(audit["top3_2bp"]) == 3
    assert audit["top3_5bp"][0]["lead_slug"] == "tradingwithrayner"
    assert [t["lead_slug"] for t in audit["tests"]][:3] == ["tradingwithfyers", "marvin3209", "pursuitofedge"]
    assert all(t["status"] == "not runnable as stated" for t in audit["tests"])
    runnable = [t for t in audit["tests"] if t["creator_status"] == "runnable"]
    assert [t["lead_slug"] for t in runnable] == [
        "pursuitofedge",
        "tradingtofreedom7717",
        "algotradingwithjeff",
        "1minutemarketmastery",
        "criticaltrading",
        "projecttrade365",
        "tradingwithrayner",
        "statoasis",
    ]
    assert all(t["spec_status"] == "run" and t["spec_blocker"] == "none" for t in runnable)
    assert all(t["our"] is not None and t["our"]["trades"] >= 20 for t in runnable)
    assert all(t["comparison"] in ("agree", "disagree") for t in runnable)
    assert all("PF" in t["comparison_reason"] and "5 bp" in t["comparison_reason"] for t in runnable)
    assert all(t["creator_number_note"] for t in runnable)
    by_lead = {t["lead_slug"]: t for t in audit["tests"]}
    assert by_lead["pursuitofedge"]["comparison"] == "disagree"
    assert by_lead["1minutemarketmastery"]["comparison"] == "disagree"
    for lead in ("tradingtofreedom7717", "algotradingwithjeff", "criticaltrading", "projecttrade365", "tradingwithrayner", "statoasis"):
        assert by_lead[lead]["comparison"] == "agree"
    blocked = [t for t in audit["tests"] if t["creator_status"] == "not runnable"]
    assert len(blocked) == 17
    assert all(t["our"] is None and t["comparison"] == "not runnable" for t in blocked)
    assert all(t["creator_free"]["claim_id"] is None and t["creator_free"]["missing"] for t in blocked)
    assert all(t["creator_free"]["spec_status"] == "not written" for t in blocked)
    for t in audit["tests"]:
        cf = t["creator_free"]
        assert cf["source_kind"] == "creator_free"
        assert cf["source_url"].startswith("http") and cf["quote"]
    shared = {t["lead_slug"]: [c["slug"] for c in t["channels"]] for t in audit["tests"] if t["shared"]}
    assert shared == {
        "statoasis": ["statoasis", "shaunoverton"],
        "learntotradeofficial": ["learntotradeofficial", "kevincortese7751"],
        "tradingpsychologystick": [
            "tradingpsychologystick",
            "thinkmarketsglobal",
            "tradingadeofficial",
            "financialstrategist04",
        ],
    }
    by_lead = {t["lead_slug"]: t for t in audit["tests"]}
    assert by_lead["marvin3209"]["their"]["after_costs"] == "+1,636% compounded"
    assert by_lead["criticaltrading"]["their"]["after_costs"] == "+178% sum of trades"
    assert by_lead["pursuitofedge"]["missing"] == "the exact exit and stop-loss rules (paid report)"


def test_proof_rule_audit_renders_not_runnable_comparison():
    import proof_audit as pa

    ch = pd.read_parquet(ROOT / "data" / "litmustrade" / "channels.parquet")
    te = pd.read_parquet(ROOT / "data" / "litmustrade" / "tests.parquet")
    section = pa.build_proof_sections(ch, te)
    assert "## Proof tests: rules as litmustrade states them" in section
    assert "## Proof tests: the creators state the rules for free" in section
    assert "## Proof tests: our result against litmustrade" in section
    assert "**Runnable as litmustrade states them: 0 of 25.**" in section
    assert "**Creator states the rule fully for free: 8 of 25.**" in section
    assert "**Compared: 8 of 25 — agree 6, disagree 2, too few trades 0, different data 0, not runnable 17.**" in section
    assert "Our data: all 25 of 25 tests use a series we store" in section
    assert "TQQQ daily, BTC-USD 4-hour and NIFTY 50 1-minute" in section
    assert "| 25 | Turtle / Donchian |" in section
    assert "Buy the open 2% under the close 2 days ago" in section
    assert "not runnable as stated" in section
    assert "Creator's own number (why not comparable)" in section
    assert "Our 572 trades, 42.8% win rate, PF 0.0037 at 5 bp" in section
    doc = (ROOT / "docs" / "litmustrade-cross-check.md").read_text(encoding="utf-8")
    assert section.strip() in doc
