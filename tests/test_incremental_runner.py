"""Offline tests for the claims batch runner (card -> spec -> backtest -> index)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq
import yaml

from backtest.incremental import RESULTS_INDEX_COLUMNS
from incremental.cards import parse_rule_card
from incremental.runner import RESULTS_INDEX_REL, STATE_REL, run_claims_batch

DEFAULT_ENTRY = "`adx` (op=>, period=14, value=25.0) — basis: ADX above 25."
DEFAULT_STOP = "`signal_bar_extreme` — basis: stop at the signal low."
DEFAULT_TARGET = (
    '`r_ladder` (breakeven_after_first=false, legs=[{"fraction": 1.0, "r_multiple": 2.0}])'
    " — basis: take profit at 2R."
)


def _claim(cid: str, *, testability: str = "testable", channel: str = "Test Channel") -> dict:
    return {
        "claim_id": cid,
        "channel": channel,
        "channel_id": "UCtest",
        "channel_slug": "test-channel",
        "source_type": "video",
        "source_id": "vid-" + cid[:6],
        "source_url": f"https://www.youtube.com/watch?v=vid-{cid[:6]}",
        "published_at": "2026-12-01T00:00:00Z",
        "title": f"Claim {cid}",
        "quoted_text": "quote " + cid,
        "rules_normalised": {},
        "testability": testability,
    }


def _card_text(
    cid: str,
    *,
    asset: str = "BTC",
    timeframe: str = "1d",
    side: str = "long",
    entry: str | list[str] | None = DEFAULT_ENTRY,
    stop: str | None = DEFAULT_STOP,
    target: str | None = DEFAULT_TARGET,
    exit_line: str | None = "none — closed by the stop or target.",
    rule_source: str = "mixed",
) -> str:
    lines = [
        f"# Rule card: {cid} — Claim {cid}",
        "",
        "- **Channel:** Test Channel",
        "",
        "## Rule detail",
        "",
        f"- **Asset:** {asset}",
        f"- **Timeframe:** {timeframe}",
        f"- **Side:** {side}",
        "- **Venue:** binance_btc",
        "- **Entry timing:** next_open",
        f"- **Rule source:** {rule_source}",
        "",
    ]
    if entry is not None:
        if isinstance(entry, list):
            lines.append("- **Entry:**")
            lines.extend(f"  - {item}" for item in entry)
        else:
            lines.append(f"- **Entry:** {entry}")
    if stop is not None:
        lines.append(f"- **Stop:** {stop}")
    if target is not None:
        lines.append(f"- **Target:** {target}")
    if exit_line is not None:
        lines.append(f"- **Exit:** {exit_line}")
    lines.extend(["", "## Ambiguity", "", "Nothing was unclear in the stored quote.", ""])
    return "\n".join(lines)


def _root(tmp_path: Path, claims: list[dict]) -> Path:
    root = tmp_path / "repo"
    for rel in (
        "data/claims",
        "data/backtest",
        "specs",
        "docs/strategies",
        "data/intraday/interval=5m/symbol=BTC-USD",
    ):
        (root / rel).mkdir(parents=True, exist_ok=True)
    (root / "data/intraday/interval=5m/symbol=BTC-USD/part.parquet").write_bytes(b"")
    with (root / "data/claims/index.jsonl").open("w", encoding="utf-8") as handle:
        for claim in claims:
            handle.write(json.dumps(claim, ensure_ascii=False) + "\n")
    return root


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _result(
    cid: str,
    *,
    channel: str | None,
    trades: int,
    signals: int,
    pf5: float,
    pf2: float,
    ret5: float,
    ret2: float,
) -> dict:
    has_trades = trades > 0
    low_metrics = {
        "trades": trades,
        "profit_factor": pf2 if has_trades else None,
        "total_return": ret2,
        "max_drawdown": 0.08,
        "wins": 20 if has_trades else 0,
        "win_rate": 0.5 if has_trades else None,
    }
    return {
        "claim_id": cid,
        "cost_bps_side": 5.0,
        "low_cost_bps_side": 2.0,
        "cost_scenarios": {
            "5": {
                "cost_bps_side": 5.0,
                "metrics": {
                    "trades": trades,
                    "profit_factor": pf5 if has_trades else None,
                    "total_return": ret5,
                    "max_drawdown": 0.1,
                    "wins": 20 if has_trades else 0,
                    "win_rate": 0.5 if has_trades else None,
                },
            },
            "2": {
                "cost_bps_side": 2.0,
                "metrics": low_metrics,
                "random_control": {"total_return": {"percentile": 0.9 if has_trades else None}},
                "walk_forward": {
                    "in_sample": {"metrics": {"trades": 20 if has_trades else 0, "total_return": 0.2 if has_trades else 0.0}},
                    "out_of_sample": {"metrics": {"trades": 10 if has_trades else 0, "total_return": 0.3 if has_trades else 0.0}},
                },
            },
        },
        "meta": {"claim_id": cid, "channel": channel, "generated_at": "2026-12-30T00:00:00+00:00"},
        "metrics": {
            "trades": trades,
            "wins": 20 if has_trades else 0,
            "win_rate": 0.5 if has_trades else None,
            "profit_factor": pf5 if has_trades else None,
            "total_return": ret5,
            "max_drawdown": 0.1,
            "signals_total": signals,
            "expectancy_account_pct": 1.2 if has_trades else None,
        },
        "benchmark": {"total_return": 0.1, "max_drawdown": 0.2, "annualized_return": 0.05},
        "random_control": {
            "runs": 200,
            "total_return": {"percentile": 0.8 if has_trades else None, "median": 0.0},
        },
        "walk_forward": {
            "in_sample": {"metrics": {"trades": 20 if has_trades else 0, "total_return": 0.2 if has_trades else 0.0}},
            "out_of_sample": {"metrics": {"trades": 10 if has_trades else 0, "total_return": 0.18 if has_trades else 0.0}},
        },
        "yearly": {},
        "trades": [],
    }


def _fake_execute_factory(
    calls: list[str],
    *,
    trades: int = 30,
    signals: int = 40,
    pf5: float = 1.8,
    pf2: float = 2.0,
    ret5: float = 0.4,
    ret2: float = 0.5,
):
    def execute(spec_path: Path, root: Path, random_runs: int, seed: int) -> dict:
        spec = yaml.safe_load(Path(spec_path).read_text(encoding="utf-8"))
        cid = spec["claim_id"]
        calls.append(cid)
        return _result(
            cid,
            channel=spec.get("channel"),
            trades=trades,
            signals=signals,
            pf5=pf5,
            pf2=pf2,
            ret5=ret5,
            ret2=ret2,
        )

    return execute


def test_new_claim_is_tested_once_and_second_run_is_noop(tmp_path: Path):
    cid = "aaaaaaaaaaaaaaaa"
    root = _root(tmp_path, [_claim(cid)])
    card_path = root / "docs" / "strategies" / f"{cid}.md"
    card_text = _card_text(cid)
    card_path.write_text(card_text, encoding="utf-8")
    calls: list[str] = []

    first = run_claims_batch(
        root,
        max_wall_minutes=0,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
    )
    assert first["no_op"] is False
    assert first["handled_claims"] == 1
    assert first["claims_tested"] == 1
    assert first["ran_claim_ids"] == [cid]
    assert first["new_results"] == [
        {
            "claim_id": cid,
            "trades": 30,
            "profit_factor_5bp": 1.8,
            "profit_factor_2bp": 2.0,
            "total_return_5bp": 0.4,
            "total_return_2bp": 0.5,
        }
    ]
    assert first["specs_written"] == [f"specs/{cid}.yaml"]
    assert calls == [cid]
    assert card_path.read_text(encoding="utf-8") == card_text

    spec = yaml.safe_load((root / f"specs/{cid}.yaml").read_text(encoding="utf-8"))
    assert spec["status"] == "ready"
    assert spec["asset"] == "BTC-USD"
    assert spec["venue"] == "binance_btc"
    assert spec["timeframe"] == "1d"
    assert spec["side"] == "long"
    assert spec["entry"][0]["block"] == "adx"
    assert spec["entry"][0]["op"] == ">"
    assert spec["entry"][0]["value"] == 25.0
    assert spec["stop"]["block"] == "signal_bar_extreme"
    assert spec["target"]["block"] == "r_ladder"
    assert spec["target"]["legs"] == [{"fraction": 1.0, "r_multiple": 2.0}]
    assert spec["exit"] == []
    assert spec["costs"]["fee_rate"] == 0.0005
    assert spec["costs"]["slippage_ticks"] == 1.0
    assert spec["costs"]["tick_size"] == 0.01
    assert spec["sizing"]["mode"] == "fixed_risk"
    assert spec["sizing"]["risk_pct"] == 1.0
    assert spec["sizing"]["max_leverage"] == 1.0
    assert spec["sizing"]["leverage_mode"] == "spot_1x"

    state = json.loads((root / STATE_REL).read_text(encoding="utf-8"))
    assert state["schema"] == "claims-batch-state-v1"
    assert state["claims"][cid]["status"] == "done"
    assert state["claims"][cid]["tested"] is True
    assert state["claims"][cid]["card_sha256"]
    assert state["claims"][cid]["spec_path"] == f"specs/{cid}.yaml"
    assert state["index_dirty"] is False

    result = json.loads((root / f"data/backtest/{cid}.json").read_text(encoding="utf-8"))
    assert result["claim_id"] == cid
    table = pq.read_table(root / RESULTS_INDEX_REL)
    assert table.column_names == list(RESULTS_INDEX_COLUMNS)
    rows = {row["claim_id"]: row for row in table.to_pylist()}
    assert rows[cid]["run_status"] == "done"
    assert rows[cid]["trades"] == 30
    assert rows[cid]["trades_2bp"] == 30
    assert rows[cid]["profit_factor_5bp"] == 1.8
    assert rows[cid]["profit_factor_2bp"] == 2.0
    assert rows[cid]["total_return_5bp"] == 0.4
    assert rows[cid]["total_return_2bp"] == 0.5
    summary = json.loads((root / "data/backtest/summary.json").read_text(encoding="utf-8"))
    assert summary["count"] == 1
    assert summary["done_count"] == 1

    watched = [
        STATE_REL,
        RESULTS_INDEX_REL,
        f"specs/{cid}.yaml",
        f"data/backtest/{cid}.json",
        "data/backtest/summary.json",
        "data/backtest/summary.md",
    ]
    before = {rel: _sha(root / rel) for rel in watched}
    second = run_claims_batch(
        root,
        max_wall_minutes=0,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
    )
    assert second["no_op"] is True
    assert second["changed"] is False
    assert second["handled_claims"] == 0
    assert second["claims_tested"] == 0
    assert second["ran_claim_ids"] == []
    assert calls == [cid]
    assert second["skipped_counts"].get("already_done") == 1
    after = {rel: _sha(root / rel) for rel in watched}
    assert before == after


def test_cards_only_writes_ready_spec_and_next_batch_run_tests_it(tmp_path: Path):
    cid = "eeeeeeeeeeeeeeee"
    root = _root(tmp_path, [_claim(cid)])
    (root / "docs/strategies" / f"{cid}.md").write_text(_card_text(cid), encoding="utf-8")
    calls: list[str] = []

    prepared = run_claims_batch(
        root,
        max_wall_minutes=0,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
        cards_only=True,
    )
    assert prepared["cards_only"] is True
    assert prepared["no_op"] is False
    assert prepared["handled_claims"] == 1
    assert prepared["claims_tested"] == 0
    assert prepared["ready_spec_claim_ids"] == [cid]
    assert prepared["blocked_claim_ids"] == []
    assert calls == []
    assert not (root / f"data/backtest/{cid}.json").exists()
    assert (root / f"specs/{cid}.yaml").is_file()
    spec = yaml.safe_load((root / f"specs/{cid}.yaml").read_text(encoding="utf-8"))
    assert spec["status"] == "ready"
    state = json.loads((root / STATE_REL).read_text(encoding="utf-8"))
    assert state["claims"][cid]["status"] == "spec_ready"
    assert state["claims"][cid]["tested"] is False
    rows = {row["claim_id"]: row for row in pq.read_table(root / RESULTS_INDEX_REL).to_pylist()}
    assert rows[cid]["run_status"] == "not_run"
    summary = json.loads((root / "data/backtest/summary.json").read_text(encoding="utf-8"))
    assert summary["not_run_count"] == 1

    again = run_claims_batch(
        root,
        max_wall_minutes=0,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
        cards_only=True,
    )
    assert again["cards_only"] is True
    assert again["no_op"] is True
    assert again["ready_spec_claim_ids"] == []
    assert again["skipped_counts"].get("already_ready_spec") == 1
    assert calls == []

    tested = run_claims_batch(
        root,
        max_wall_minutes=0,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
    )
    assert tested["cards_only"] is False
    assert tested["claims_tested"] == 1
    assert tested["ran_claim_ids"] == [cid]
    assert calls == [cid]
    assert (root / f"data/backtest/{cid}.json").is_file()
    state = json.loads((root / STATE_REL).read_text(encoding="utf-8"))
    assert state["claims"][cid]["status"] == "done"
    rows = {row["claim_id"]: row for row in pq.read_table(root / RESULTS_INDEX_REL).to_pylist()}
    assert rows[cid]["run_status"] == "done"


def test_incomplete_blocked_card_is_recorded_and_not_retried(tmp_path: Path):
    cid = "bbbbbbbbbbbbbbbb"
    root = _root(tmp_path, [_claim(cid)])
    (root / "docs/strategies" / f"{cid}.md").write_text(
        _card_text(cid, stop="none recorded."), encoding="utf-8"
    )
    calls: list[str] = []
    first = run_claims_batch(
        root,
        max_wall_minutes=0,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
    )
    assert first["no_op"] is False
    assert first["handled_claims"] == 1
    assert first["claims_tested"] == 0
    assert first["blocked_claim_ids"] == [cid]
    assert calls == []

    spec = yaml.safe_load((root / f"specs/{cid}.yaml").read_text(encoding="utf-8"))
    assert spec["status"] == "blocked"
    assert spec["blocker"] == "rule"
    assert "Rule card is incomplete" in spec["blocked_reason"]
    assert "Stop" in spec["blocked_reason"]

    state = json.loads((root / STATE_REL).read_text(encoding="utf-8"))
    assert state["claims"][cid]["status"] == "blocked"
    assert state["claims"][cid]["tested"] is False
    assert "Stop" in state["claims"][cid]["reason"]
    rows = {row["claim_id"]: row for row in pq.read_table(root / RESULTS_INDEX_REL).to_pylist()}
    assert rows[cid]["run_status"] == "blocked"
    assert rows[cid]["trades"] is None
    summary = json.loads((root / "data/backtest/summary.json").read_text(encoding="utf-8"))
    assert summary["blocked_count"] == 1

    watched = [
        STATE_REL,
        RESULTS_INDEX_REL,
        f"specs/{cid}.yaml",
        "data/backtest/summary.json",
        "data/backtest/summary.md",
    ]
    before = {rel: _sha(root / rel) for rel in watched}
    second = run_claims_batch(
        root,
        max_wall_minutes=0,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
    )
    assert second["no_op"] is True
    assert second["handled_claims"] == 0
    assert second["blocked_claim_ids"] == []
    assert calls == []
    assert second["skipped_counts"].get("already_blocked") == 1
    after = {rel: _sha(root / rel) for rel in watched}
    assert before == after


def test_missing_card_is_skipped_with_clear_reason(tmp_path: Path):
    cid = "cccccccccccccccc"
    root = _root(tmp_path, [_claim(cid)])
    calls: list[str] = []
    result = run_claims_batch(
        root,
        max_wall_minutes=0,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
    )
    assert result["no_op"] is True
    assert result["handled_claims"] == 0
    assert result["claims_tested"] == 0
    assert calls == []
    assert result["skipped_counts"] == {"missing_rule_card": 1}
    assert result["missing_rule_card_claim_ids"] == [cid]
    entry = result["skipped"][0]
    assert entry["claim_id"] == cid
    assert entry["reason"] == "missing_rule_card"
    assert f"docs/strategies/{cid}.md" in entry["detail"]
    assert not (root / f"specs/{cid}.yaml").exists()
    assert not (root / STATE_REL).exists()
    assert not (root / RESULTS_INDEX_REL).exists()
    assert not (root / "data/backtest/summary.json").exists()


def test_no_signal_claim_is_recorded_and_not_retried(tmp_path: Path):
    cid = "dddddddddddddddd"
    root = _root(tmp_path, [_claim(cid)])
    (root / "docs/strategies" / f"{cid}.md").write_text(_card_text(cid), encoding="utf-8")
    calls: list[str] = []
    first = run_claims_batch(
        root,
        max_wall_minutes=0,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls, trades=0, signals=0),
    )
    assert first["no_op"] is False
    assert first["handled_claims"] == 1
    assert first["claims_tested"] == 1
    assert first["no_signal_claim_ids"] == [cid]
    assert first["ran_claim_ids"] == []
    assert calls == [cid]

    spec = yaml.safe_load((root / f"specs/{cid}.yaml").read_text(encoding="utf-8"))
    assert spec["status"] == "no_signal"
    assert spec["signal_count"] == 0
    state = json.loads((root / STATE_REL).read_text(encoding="utf-8"))
    assert state["claims"][cid]["status"] == "no_signal"
    assert state["claims"][cid]["tested"] is True
    rows = {row["claim_id"]: row for row in pq.read_table(root / RESULTS_INDEX_REL).to_pylist()}
    assert rows[cid]["run_status"] == "no_signal"
    assert rows[cid]["trades"] == 0
    summary = json.loads((root / "data/backtest/summary.json").read_text(encoding="utf-8"))
    assert summary["no_signal_count"] == 1

    watched = [
        STATE_REL,
        RESULTS_INDEX_REL,
        f"specs/{cid}.yaml",
        f"data/backtest/{cid}.json",
        "data/backtest/summary.json",
        "data/backtest/summary.md",
    ]
    before = {rel: _sha(root / rel) for rel in watched}
    second = run_claims_batch(
        root,
        max_wall_minutes=0,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls, trades=0, signals=0),
    )
    assert second["no_op"] is True
    assert second["no_signal_claim_ids"] == []
    assert calls == [cid]
    assert second["skipped_counts"].get("already_no_signal") == 1
    after = {rel: _sha(root / rel) for rel in watched}
    assert before == after


def test_wall_cap_defers_remaining_cards_and_next_run_resumes(tmp_path: Path):
    first_id = "1111111111111111"
    second_id = "2222222222222222"
    root = _root(tmp_path, [_claim(first_id), _claim(second_id)])
    for cid in (first_id, second_id):
        (root / "docs/strategies" / f"{cid}.md").write_text(_card_text(cid), encoding="utf-8")
    calls: list[str] = []
    ticks = iter([0.0, 0.0, 120.0, 120.0, 120.0])
    capped = run_claims_batch(
        root,
        max_wall_minutes=1.0,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
        monotonic_fn=lambda: next(ticks),
    )
    assert capped["no_op"] is False
    assert capped["handled_claims"] == 1
    assert capped["ran_claim_ids"] == [first_id]
    assert capped["deferred_claim_ids"] == [second_id]
    assert calls == [first_id]
    state = json.loads((root / STATE_REL).read_text(encoding="utf-8"))
    assert set(state["claims"]) == {first_id}

    resumed = run_claims_batch(
        root,
        max_wall_minutes=0,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
    )
    assert resumed["no_op"] is False
    assert resumed["handled_claims"] == 1
    assert resumed["ran_claim_ids"] == [second_id]
    assert calls == [first_id, second_id]
    rows = {row["claim_id"]: row for row in pq.read_table(root / RESULTS_INDEX_REL).to_pylist()}
    assert rows[first_id]["run_status"] == "done"
    assert rows[second_id]["run_status"] == "done"

    third = run_claims_batch(
        root,
        max_wall_minutes=0,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
    )
    assert third["no_op"] is True
    assert calls == [first_id, second_id]


def test_parse_rule_card_reads_multi_block_json_and_defaults():
    cid = "eeeeeeeeeeeeeeee"
    text = "\n".join(
        [
            f"# Rule card: {cid} — Multi block",
            "",
            "- **Channel:** Test Channel",
            "",
            "## Rule detail",
            "",
            "- **Asset:** SPY",
            "- **Timeframe:** 1d",
            "- **Side:** long",
            "- **Entry timing:** close_of_bar",
            "- **Rule source:** mixed",
            "",
            "- **Entry:**",
            "  - `rsi_threshold` (op=<, period=2, value=9.0) — basis: RSI(2) below 9.",
            "  - `price_vs_ma` (ma_type=sma, period=200, relation=above) — basis: SPY above its 200-day moving average.",
            "- **Stop:** `signal_bar_extreme` — basis: stop at the signal bar low.",
            '- **Target:** `r_ladder` (breakeven_after_first=false, legs=[{"fraction": 1.0, "r_multiple": 2.0}]) — basis: take profit at 2R.',
            "- **Exit:** `rsi_exit` (op=>, period=2, value=80.0) — basis: sell when RSI(2) is above 80.",
            "",
            "## Ambiguity",
            "",
            "Unclear parts were settled with these documented defaults (`interpretation: default`):",
            "",
            "- `ma_periods = 50, 200` — named default in the specification.",
            "- `default_stop = signal_bar_extreme` — named default `DEFAULT_STOP` in `src/backtest/defaults.py`.",
            "",
        ]
    )
    card = parse_rule_card(text, claim_id=cid)
    assert card.missing_fields() == []
    assert card.errors == []
    assert card.channel == "Test Channel"
    assert card.asset == "SPY"
    assert card.timeframe == "1d"
    assert card.side == "long"
    assert card.entry_timing == "close_of_bar"
    assert [block["block"] for block in card.entry] == ["rsi_threshold", "price_vs_ma"]
    assert card.entry[0]["op"] == "<"
    assert card.entry[0]["period"] == 2
    assert card.entry[0]["value"] == 9.0
    assert card.entry[1]["relation"] == "above"
    assert card.stop == {"block": "signal_bar_extreme", "basis": "stop at the signal bar low."}
    assert card.target["block"] == "r_ladder"
    assert card.target["breakeven_after_first"] is False
    assert card.target["legs"] == [{"fraction": 1.0, "r_multiple": 2.0}]
    assert card.exit[0]["block"] == "rsi_exit"
    assert card.exit[0]["op"] == ">"
    assert card.interpretation == "default"
    assert card.defaults == {"ma_periods": [50, 200], "default_stop": "signal_bar_extreme"}
