"""Apply documented stated defaults to the numeric-rule blocked specs (2026-12-31 pass).

The specs in the "Mechanical rule missing a numeric threshold, period, stop or
target" group of ``docs/backtest-status.md`` are blocked because the creator
left a number unstated.  This script turns the eight specs that have a
documented default into ``status: ready`` specs and rewrites the
``blocked_reason`` of the other twenty-two to a one-line reason that names the
missing number, block or dataset.

Every default value is already documented in ``src/backtest/defaults.py``
(named constants), in ``docs/backtest-methods.md`` (plain defaults) or in a
ready rule card from the same creator/source.  Each spec records the choice in
its ``defaults`` map, its block ``basis`` text and its ``notes``, so the rule
card shows it under ``## Ambiguity``.  No threshold, cap, cost, fee, engine
block or data file is changed.

Run from the repo root::

    uv run python scripts/backtest/apply_stated_defaults.py

The claims batch runner rebuilds the ready spec YAML from the rendered rule
card on its first run for the seven claims that have a claim record; the
rules, blocks and default values stay the same on both paths.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml

DATA_START = "1900-01-01T00:00:00Z"
SIZING = {
    "mode": "fixed_risk",
    "risk_pct": 1.0,
    "initial_equity": 10000.0,
    "leverage_mode": "no_leverage",
    "max_leverage": 1.0,
}
COSTS = {"fee_rate": 0.0005, "slippage_ticks": 1.0, "tick_size": 0.01}

META_FIELDS = ("claim_id", "channel", "title", "source_url", "source_type", "published_at")


def _meta(root: Path, claim_id: str, fallback: dict[str, Any]) -> dict[str, Any]:
    path = root / "specs" / f"{claim_id}.yaml"
    raw: dict[str, Any] = {}
    if path.is_file():
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if isinstance(loaded, dict):
            raw = loaded
    meta: dict[str, Any] = {}
    for key in META_FIELDS:
        value = raw.get(key, fallback.get(key))
        if value is not None:
            meta[key] = value
    return meta


def _base(
    root: Path,
    fallback: dict[str, Any],
    *,
    defaults: dict[str, Any],
    direction_source: str,
    asset: str,
    venue: str,
    timeframe: str,
    side: str,
) -> dict[str, Any]:
    spec = _meta(root, fallback["claim_id"], fallback)
    spec.update(
        {
            "status": "ready",
            "rule_source": "mixed",
            "interpretation": "default",
            "defaults": defaults,
            "direction_source": direction_source,
            "asset": asset,
            "venue": venue,
            "timeframe": timeframe,
            "data": {"start": DATA_START, "end": None},
            "side": side,
            "entry_timing": "next_open",
        }
    )
    return spec


def _finish(
    spec: dict[str, Any],
    *,
    entry: list[dict[str, Any]],
    exit_: list[dict[str, Any]],
    stop: dict[str, Any],
    target: dict[str, Any],
    notes: list[str],
) -> dict[str, Any]:
    spec["entry"] = entry
    spec["exit"] = exit_
    spec["stop"] = stop
    spec["target"] = target
    spec["sizing"] = dict(SIZING)
    spec["costs"] = dict(COSTS)
    spec["notes"] = notes
    return spec


def build_ready(root: Path) -> dict[str, dict[str, Any]]:
    """Return the eight ready specs with the documented stated defaults."""
    ready: dict[str, dict[str, Any]] = {}

    def add(fallback: dict[str, Any], **kwargs: Any) -> None:
        spec = _base(
            root,
            fallback,
            defaults=kwargs["defaults"],
            direction_source=kwargs["direction_source"],
            asset=kwargs["asset"],
            venue=kwargs["venue"],
            timeframe=kwargs["timeframe"],
            side=kwargs["side"],
        )
        ready[fallback["claim_id"]] = _finish(
            spec,
            entry=kwargs["entry"],
            exit_=kwargs["exit_"],
            stop=kwargs["stop"],
            target=kwargs["target"],
            notes=kwargs["notes"],
        )

    # 1) Quantified Strategies SPY 1d: buy an SMA cross downward, fixed holding period.
    add(
        {
            "claim_id": "1a738d761dc090f6",
            "channel": "Quantified Strategies",
            "title": "50 Moving Average Trading Strategies for Entries and Exits",
            "source_url": "https://quantifiedstrategies.substack.com/p/moving-average-trading-strategies",
            "source_type": "blog",
            "published_at": "2025-12-10T09:53:00Z",
        },
        defaults={
            "ma_periods": [50, 200],
            "default_hold_bars": 5,
            "default_stop": "signal_bar_extreme",
            "entry_timing": "next_open",
        },
        direction_source="quoted",
        asset="SPY",
        venue="yahoo",
        timeframe="1d",
        side="long",
        entry=[
            {
                "block": "ma_cross",
                "ma_type": "sma",
                "fast_period": 50,
                "slow_period": 200,
                "direction": "bearish",
                "basis": (
                    'Default interpretation: study 9 says "Buy an SMA cross downward and exit after a fixed '
                    'holding period" but states no SMA periods; the documented 50/200 SMA spec default '
                    "(ready cards 3ace55e26575b86a and da08cc56fd3b8ff1) is used, buying when SMA(50) "
                    "crosses down through SMA(200)."
                ),
            }
        ],
        exit_=[
            {
                "block": "time_exit",
                "bars": 5,
                "basis": (
                    "Default interpretation: the post states a fixed holding period with no length; "
                    "DEFAULT_HOLD_BARS=5 in src/backtest/defaults.py closes the trade five bars after "
                    "entry whatever the price does."
                ),
            }
        ],
        stop={
            "block": "signal_bar_extreme",
            "basis": "Default interpretation: stop at the signal bar low when the claim gives no numeric stop.",
        },
        target={
            "block": "none",
            "basis": "Exit is set by the stated fixed holding period; no fixed price target.",
        },
        notes=[
            "Default interpretation: SMA periods 50/200 come from the documented spec default for a "
            "generic SMA cross (ready cards 3ace55e26575b86a, da08cc56fd3b8ff1); holding length 5 is "
            "named DEFAULT_HOLD_BARS in src/backtest/defaults.py; entry fills at the next open by default.",
            "Cluster repeat_count: 1; source videos: 1; latest claim date: 2025-12-10.",
        ],
    )

    # 2) PyQuant News MSFT 1d: short/long SMA cross, exit at the reverse cross.
    add(
        {
            "claim_id": "77c49dd516ddb9d9",
            "channel": "PyQuant News",
            "title": "PyQuant News: Alpaca stock trading with Python from setup to strategy",
            "source_url": (
                "https://www.pyquantnews.com/free-python-resources/"
                "alpaca-stock-trading-python-setup-strategy"
            ),
            "source_type": "blog",
            "published_at": "2026-08-25T08:03:16Z",
        },
        defaults={
            "ma_periods": [50, 200],
            "default_stop": "signal_bar_extreme",
            "entry_timing": "next_open",
        },
        direction_source="quoted",
        asset="MSFT",
        venue="yahoo",
        timeframe="1d",
        side="long",
        entry=[
            {
                "block": "ma_cross",
                "ma_type": "sma",
                "fast_period": 50,
                "slow_period": 200,
                "direction": "bullish",
                "basis": (
                    "Default interpretation: the example states a short-term/long-term simple "
                    "moving-average crossover with no numbers; the documented 50/200 SMA spec default "
                    "(ready PyQuant cards 3ace55e26575b86a and da08cc56fd3b8ff1) is used."
                ),
            }
        ],
        exit_=[
            {
                "block": "ma_cross_exit",
                "ma_type": "sma",
                "fast_period": 50,
                "slow_period": 200,
                "direction": "bearish",
                "basis": "Quote says the reverse cross is the sell signal; same 50/200 default SMA periods.",
            }
        ],
        stop={
            "block": "signal_bar_extreme",
            "basis": "Default interpretation: stop at the signal bar low when the claim gives no numeric stop.",
        },
        target={
            "block": "none",
            "basis": "Exit is set by the stated reverse-cross rule; no fixed price target.",
        },
        notes=[
            "Default interpretation: short-term/long-term SMA periods 50/200 come from the documented "
            "spec default used by ready PyQuant cards 3ace55e26575b86a and da08cc56fd3b8ff1; no stop "
            "is stated, so the default signal-bar extreme stop applies; entry fills at the next open "
            "by default.",
        ],
    )

    # 3) Algomatic Trading Database QQQ 1d: 10-day momentum, high of five days ago exit.
    add(
        {
            "claim_id": "f6f28751b9f7c62d",
            "channel": "Algomatic Trading Database",
            "title": "Strategy #5: Simple Momentum Strategy (Is 10 Days All You Need?)",
            "source_url": "https://algomatictrading.substack.com/p/strategy-5-simple-momentum-strategy",
            "source_type": "blog",
            "published_at": "2025-06-19T10:30:57Z",
        },
        defaults={
            "exit_lookback": 5,
            "position_sizing": "fixed_risk_1pct",
            "default_stop": "signal_bar_extreme",
            "entry_timing": "next_open",
        },
        direction_source="quoted",
        asset="QQQ",
        venue="yahoo",
        timeframe="1d",
        side="long",
        entry=[
            {
                "block": "momentum_cross",
                "lookback": 10,
                "value": 0.0,
                "direction": "bullish",
                "basis": (
                    "Stated entry: go long when 10-day momentum (close minus close ten bars earlier) "
                    "crosses above zero."
                ),
            }
        ],
        exit_=[
            {
                "block": "prev_high_exit",
                "lookback": 5,
                "basis": (
                    "Default interpretation: the post leaves the exit high lookback as placeholder X; "
                    "the same creator's Strategy #5 is stated in stored follow-up article "
                    "f93db0285d7a22e1 (ready card 9d140ae408cb2c8f) as exiting when the close rises "
                    "above the high of five days earlier."
                ),
            }
        ],
        stop={
            "block": "signal_bar_extreme",
            "basis": (
                "Default interpretation: stop at the signal bar low when the claim gives no numeric "
                "stop; the post's ATR-based position sizing is not implemented, so the documented "
                "fixed-risk 1% sizing default is used."
            ),
        },
        target={
            "block": "none",
            "basis": "Exit is set by the stated high-of-five-days-ago exit; no fixed price target.",
        },
        notes=[
            "Default interpretation: exit lookback 5 replaces placeholder X because the same Algomatic "
            "Strategy #5 is stated in stored follow-up article f93db0285d7a22e1 (ready card "
            "9d140ae408cb2c8f) to exit when the close rises above the high of five days earlier.",
            "Default interpretation: the post uses ATR-based dynamic sizing, which the engine does not "
            "implement; the documented fixed-risk 1% sizing default is used (same as ready card "
            "9d140ae408cb2c8f).",
            "Default interpretation: no stop is stated; the documented signal-bar extreme stop and "
            "next-open entry timing are used.",
            "Cluster repeat_count: None; source videos: 0; latest date: unknown.",
        ],
    )

    # 4) Quantified Strategies SPY 1d: new high then pullback.
    add(
        {
            "claim_id": "8079c398e6e3c308",
            "channel": "Quantified Strategies",
            "title": "83 Price Action Trading Strategies for Breakouts and Reversals",
            "source_url": "https://quantifiedstrategies.substack.com/p/price-action-trading-strategies",
            "source_type": "blog",
            "published_at": "2026-01-01T09:40:00Z",
        },
        defaults={
            "pullback_depth_pct": 3.0,
            "pullback_lookback": 20,
            "default_hold_bars": 5,
            "default_stop": "signal_bar_extreme",
            "entry_timing": "next_open",
        },
        direction_source="quoted",
        asset="SPY",
        venue="yahoo",
        timeframe="1d",
        side="long",
        entry=[
            {
                "block": "pullback_depth",
                "lookback": 20,
                "depth_pct": 3.0,
                "basis": (
                    "Default interpretation: the post says SPY makes a new high then pulls back but gives "
                    "no lookback, depth or trigger; PULLBACK_DEPTH_PCT=3.0 (3% retrace of the prior "
                    "20-bar high with an up close) and the 20-bar lookback default used by ready card "
                    "67fe9990807db390 are applied."
                ),
            }
        ],
        exit_=[
            {
                "block": "time_exit",
                "bars": 5,
                "basis": (
                    "Default interpretation: the post states no exit; DEFAULT_HOLD_BARS=5 in "
                    "src/backtest/defaults.py closes the trade five bars after entry."
                ),
            }
        ],
        stop={
            "block": "signal_bar_extreme",
            "basis": "Default interpretation: stop at the signal bar low when the claim gives no numeric stop.",
        },
        target={
            "block": "none",
            "basis": "Exit is set by the default 5-bar hold; no fixed price target.",
        },
        notes=[
            "Default interpretation: pullback_depth uses PULLBACK_DEPTH_PCT=3.0 from "
            "src/backtest/defaults.py and a 20-bar high lookback (same 20-bar pullback lookback as "
            "ready card 67fe9990807db390); DEFAULT_HOLD_BARS=5 sets the exit, signal-bar extreme the "
            "stop, and next_open the entry fill.",
        ],
    )

    # 5) 投机实验室 AMD 1d: J Law VCP (same video and rule as ready card 67fe9990807db390).
    add(
        {
            "claim_id": "248187a69d902636",
            "channel": "投机实验室",
            "title": (
                "100万美元组交易双冠王！！香港教师J Law把100万美元两年做到1600万，拿下美国投资锦标赛100万美元"
                "大级别组二连冠，破了Minervini的盈利纪录，他爱人用他的策略也同时得了亚军，绝了！！"
            ),
            "source_url": "https://www.youtube.com/watch?v=lEraW1ntbag",
            "source_type": "video",
        },
        defaults={
            "pullback_depth_pct": 3.0,
            "pullback_lookback": 20,
            "trend_ma_period": 20,
            "default_stop": "signal_bar_extreme",
            "entry_timing": "next_open",
        },
        direction_source="inferred",
        asset="AMD",
        venue="yahoo",
        timeframe="1d",
        side="long",
        entry=[
            {
                "block": "pullback_depth",
                "lookback": 20,
                "depth_pct": 3.0,
                "basis": (
                    "Default interpretation: VCP breakout-with-volume detail is reduced to a 3% pullback "
                    "within 20 bars of a 20-bar high close breakout with an up close, matching ready "
                    "card 67fe9990807db390 for the same video."
                ),
            },
            {
                "block": "price_vs_ma",
                "ma_type": "sma",
                "period": 20,
                "relation": "above",
                "basis": (
                    "Default interpretation: 20-day SMA support is the stated 10/20-day support default "
                    "(same as ready card 67fe9990807db390)."
                ),
            },
        ],
        exit_=[],
        stop={
            "block": "signal_bar_extreme",
            "basis": "Default interpretation: stop below the signal bar low when the base low is not fixed.",
        },
        target={
            "block": "r_ladder",
            "breakeven_after_first": False,
            "legs": [{"r_multiple": 4.0, "fraction": 1.0}],
            "basis": (
                "Quote states a 20-25% gain against a 5% stop; 4R takes the lower end of that quoted "
                "reward-to-risk range (same as ready card 67fe9990807db390)."
            ),
        },
        notes=[
            "Default interpretation: same video and same default rule as ready card 67fe9990807db390; "
            "the documented pullback_depth 20-bar/3% default, 20-day SMA filter, signal-bar extreme "
            "stop and next-open timing are reused. Asset AMD is stated by the claim.",
            "Default interpretation: the quote gives two alternative sells (prior resistance or 4R-5R) "
            "and no chosen fraction; 4R lower bound is quoted and full exit follows ready card "
            "67fe9990807db390.",
        ],
    )

    # 6) The Rumers TSLA 1d: buy the break, stop below the low, target the high.
    add(
        {
            "claim_id": "66fbcf8c11e589a2",
            "channel": "The Rumers",
            "title": "What You Never Learn About Candlesticks Until It's Too Late",
            "source_url": "https://www.youtube.com/watch?v=I3V94DfU4CY",
            "source_type": "video",
        },
        defaults={
            "default_target_r": 2.0,
            "default_stop": "signal_bar_extreme",
            "entry_timing": "next_open",
        },
        direction_source="quoted",
        asset="TSLA",
        venue="yahoo",
        timeframe="1d",
        side="long",
        entry=[
            {
                "block": "price_action",
                "pattern": "close_beyond_range",
                "basis": (
                    'Quote says "buying on the break"; modeled as a daily close above the prior bar '
                    "high (price_action close_beyond_range)."
                ),
            }
        ],
        exit_=[],
        stop={
            "block": "signal_bar_extreme",
            "basis": (
                "Quote says the stop goes below the low; modeled as the default signal-bar extreme "
                "(entry signal bar low)."
            ),
        },
        target={
            "block": "r_ladder",
            "breakeven_after_first": False,
            "legs": [{"r_multiple": 2.0, "fraction": 1.0}],
            "basis": (
                'Default interpretation: "target back to the high" has no stated lookback and a daily '
                "high-of-day target is not known at entry; DEFAULT_TARGET_R=2.0 is the documented "
                "plain 2R default."
            ),
        },
        notes=[
            'Default interpretation: the quote gives "buying on the break, stop goes below the low, '
            'target back to the high"; the break is modeled as price_action close_beyond_range, the '
            "stop as the default signal-bar extreme, the non-executable high target as the documented "
            "2R default (DEFAULT_TARGET_R=2.0), and entry at the next open by default.",
            "Context review 2026-12-30: field_source quote - That's the trade that I look for is "
            "buying on the break, stop goes below the low, and I look to target back to the high.",
        ],
    )

    # 7) The Rumers QQQ 1h short: first red candle break, support-zone target.
    add(
        {
            "claim_id": "962a2382a8d74440",
            "channel": "The Rumers",
            "title": "The ONLY WAY To Trade The 5-MINUTE TIME FRAME (99% of Retail Traders Fail)",
            "source_url": "https://www.youtube.com/watch?v=GeHohxHjhkc",
            "source_type": "video",
        },
        defaults={
            "default_target_r": 2.0,
            "default_stop": "signal_bar_extreme",
            "entry_timing": "next_open",
        },
        direction_source="quoted",
        asset="QQQ",
        venue="nasdaq_intraday",
        timeframe="1h",
        side="short",
        entry=[
            {
                "block": "price_action",
                "pattern": "close_beyond_range",
                "prev_color": "red",
                "basis": (
                    "Quote: wait for one red candlestick and enter short when price goes below its low; "
                    "modeled as a close below the prior red candle low, next bar open (same as ready "
                    "Rumers cards 6c1dc7bcac0e9d74 and 76c09414158d2a6f)."
                ),
            }
        ],
        exit_=[],
        stop={
            "block": "signal_bar_extreme",
            "basis": (
                "Default interpretation: stop slightly above the first red candlestick; modeled as the "
                "short signal bar high (same as ready Rumers cards from this channel)."
            ),
        },
        target={
            "block": "r_ladder",
            "breakeven_after_first": False,
            "legs": [{"r_multiple": 2.0, "fraction": 1.0}],
            "basis": (
                "Default interpretation: the video gives only a discretionary previously marked support "
                "zone as take-profit; DEFAULT_TARGET_R=2.0 is the documented plain 2R default (same "
                "choice as ready Rumers card 6c1dc7bcac0e9d74)."
            ),
        },
        notes=[
            "Default interpretation: the support-zone target has no numeric level or lookback, so "
            "DEFAULT_TARGET_R=2.0 is used; stop slightly above the red candle uses the documented "
            "signal-bar extreme default; next_open is the default fill timing.",
        ],
    )

    # 8) The Rumers ES 1h RSI reversal: 30/70 quoted, RSI period is "standard settings".
    # No ES futures 1h bars are stored (data/intraday/interval=1h/symbol=ES is Eversource Energy
    # stock, prices about 57-69), so the documented DEFAULT_ASSET=SPY 1h series is used.
    add(
        {
            "claim_id": "9d27f260b2d41899",
            "channel": "The Rumers",
            "title": "This One Indicator Spots Every Big Reversal (Simple & Proven)",
            "source_url": "https://www.youtube.com/watch?v=TksyFwpNQ1g",
            "source_type": "video",
        },
        defaults={
            "asset": "SPY",
            "timeframe": "1h",
            "rsi_period": 14,
            "default_stop": "signal_bar_extreme",
            "entry_timing": "next_open",
        },
        direction_source="quoted",
        asset="SPY",
        venue="nasdaq_intraday",
        timeframe="1h",
        side="long",
        entry=[
            {
                "block": "rsi_threshold",
                "period": 14,
                "op": "<=",
                "value": 30.0,
                "basis": (
                    'Video step 1: "When the RSI is oversold at 30 or below, we buy." Period default 14 '
                    "is the standard TradingView RSI setting, which the video says to leave "
                    '"as they are the standard way" without stating the number; threshold 30 is quoted.'
                ),
            }
        ],
        exit_=[
            {
                "block": "rsi_exit",
                "period": 14,
                "op": ">=",
                "value": 70.0,
                "basis": (
                    'Video step 1: "When the RSI is overbought at 70 or above, we sell." Same 14-period '
                    "default RSI; threshold 70 is quoted."
                ),
            }
        ],
        stop={
            "block": "signal_bar_extreme",
            "basis": (
                "Default interpretation: the RSI rule gives no numeric stop; the documented "
                "signal-bar extreme stop is used."
            ),
        },
        target={
            "block": "none",
            "basis": "Exit is set by the stated RSI 70 exit; no fixed price target.",
        },
        notes=[
            "Default interpretation: the video says to leave the RSI settings "
            '"as they are the standard way" and never states the period; RSI period 14 is the '
            "standard TradingView RSI default (spec default recorded in defaults). The quoted ES "
            "one-hour chart timeframe and 30/70 thresholds come from stored video TksyFwpNQ1g.",
            "Default interpretation: the original spec named ES (S&P 500 futures), but no ES futures "
            "1h bars are stored (the stored symbol ES is Eversource Energy stock, prices about 57-69); "
            "DEFAULT_ASSET=SPY in src/backtest/defaults.py is used with the stated 1h timeframe. "
            "No claim record exists in data/claims/index.jsonl for this spec; the rule is taken from "
            "the stored video transcript. Support/resistance and red/green candlestick entries "
            "described later in the video are optional filters already tested by ready cards "
            "76c09414158d2a6f and c6efdd89a6679b01.",
            "Cluster repeat_count: 1; source videos: 1; latest claim date: 2025-09-06.",
        ],
    )
    return ready


BLOCKED_REASONS: dict[str, str] = {
    "0d1e7f02ea4e3a74": (
        "No engine block measures VWAP extension in daily-ATR units (rolling_vwap_discount uses percent), "
        "and the video gives no ATR period or single target; the ATR(14) default and 2:1 target do not "
        "fix the missing entry block."
    ),
    "0e1ebac63e564586": (
        "The stored article gives only trade counts for the ES gap-down reversal and states no qualifying "
        "gap size, entry time, stop or exit; defaults.py has no gap threshold or gap-exit default."
    ),
    "10c6937ce7652fcf": (
        "The article gives no numeric gap-down threshold and the first-hour rebound study names NQ "
        "futures, not QQQ daily; no default supplies the missing gap size, asset or intraday timeframe."
    ),
    "1964df721b64778a": (
        "The article names no eligible weekday, IBS threshold, entry timing or previous-high lookback; "
        "defaults.py has no IBS-weekday default (only the 1-bar prev_high_exit lookback is documented)."
    ),
    "34eea1e183ebc253": (
        "No stored earnings-release dates or PEAD consolidation block exist, and the video leaves the box "
        "length, contraction thresholds, exit day (3-5), partial fraction (1/3-1/2), trailing MA "
        "(10/20/50) and usual-daily-move lookback open; defaults.py covers none of these."
    ),
    "34886288fa24e0e4": (
        "The VIX-breakout section states no breakout threshold or lookback window and the engine has no "
        "VIX-breakout entry block; defaults.py has no VIX default."
    ),
    "368b44bc7323a92d": (
        "The article defines distance from the 52-week high but gives no entry threshold, holding period, "
        "exit or rebalance rule; defaults.py has no ranking or threshold default that fills these."
    ),
    "3752d7c70de0ed63": (
        "The VIX-breakout section states no breakout threshold or lookback window for the SPY short and "
        "the engine has no VIX-breakout entry block; defaults.py has no VIX default."
    ),
    "50d350904572417b": (
        "The excerpt contrasts buying above and buying below an average without choosing one rule, "
        "period, direction or exit; no default selects between the two opposing strategies."
    ),
    "6bfc9527805424f0": (
        "The post gives no Hull MA period and the engine has no three-consecutive-bullish-days exit "
        "block; the documented MACD 12/26/9 and one-bar hook defaults cannot fill those gaps."
    ),
    "7c1be617e41ab824": (
        "The stored text gives only the SPY afternoon-momentum study title and no entry trigger, "
        "distance threshold, average period or exit; defaults.py has no matching default."
    ),
    "7c65c9220b6d7f42": (
        "The transcript gives no numeric separation threshold or timeframe for the 9 EMA extension; "
        "HMA_MIN_PERIOD is structural only and defaults.py has no EMA-distance default."
    ),
    "82b09a70151586df": (
        "The post gives no Bollinger period or width and no exit rule; src/backtest/defaults.py defines "
        "no Bollinger default (the block 20/2.0 values are engine parameter fallbacks, not documented "
        "claim defaults)."
    ),
    "9ff1a89390a267ad": (
        "The excerpt gives two alternative SMA crosses (downward or upward) with no chosen study, and no "
        "stored GOLD daily bars exist (only GLD); the 50/200-period and 5-bar-hold defaults cannot supply "
        "the missing dataset."
    ),
    "aabf672662394194": (
        "The post gives no Bollinger period or width and no middle-average exit threshold; defaults.py "
        "has no Bollinger or middle-band default."
    ),
    "b149452a848ff79c": (
        'The target is "10% of the day\'s decline", which is not anchored to the entry price, and the '
        "small-cap rally thresholds (80-100% run, record volume, prior-close break) are not defined for "
        "QQQ; defaults.py has no matching default."
    ),
    "b20b3bed1dd401f8": (
        'The post states neither the RSI lookback nor the oversold threshold ("sharply oversold"); '
        "defaults.py has no RSI period or threshold default, so the entry cannot be set even though the "
        "prev-high exit and default stop exist."
    ),
    "d107a6244f95cd06": (
        "The post gives no Bollinger period or width and no recovery exit threshold; defaults.py has no "
        "Bollinger default."
    ),
    "d66ee8fb44a53a92": (
        "The post gives no Bollinger period or width and no recovery exit threshold; defaults.py has no "
        "Bollinger default."
    ),
    "d984144ef4209d2f": (
        "The post gives the 3-day RSI, next-open entry and close-based recovery exit but no oversold "
        "threshold or recovery exit level; defaults.py has no RSI threshold default."
    ),
    "f3a68dbb70375802": (
        "The post states the 5-day RSI, 30 entry pullback, 50 exit and 200-day trend filter but leaves "
        "the entry confirmation trigger undefined; defaults.py has no confirmation default."
    ),
    "f7b257ac02d48bb2": (
        "The post states the 200-day trend filter but gives no Turtle breakout lookback and no exit rule; "
        "defaults.py has no breakout-lookback default and DEFAULT_HOLD_BARS alone cannot supply the entry."
    ),
}


def _dump(spec: dict[str, Any]) -> str:
    return yaml.safe_dump(spec, sort_keys=False, allow_unicode=True, width=110)


def _one_line(value: Any) -> str:
    return " ".join(str(value or "").split())


def _claim_record(root: Path, claim_id: str) -> dict[str, Any]:
    """Return the stored claim record (with quoted_text) or an empty dict."""
    index_path = root / "data" / "claims" / "index.jsonl"
    row: dict[str, Any] | None = None
    if index_path.is_file():
        with index_path.open(encoding="utf-8") as handle:
            for line in handle:
                text = line.strip()
                if not text:
                    continue
                try:
                    item = json.loads(text)
                except ValueError:
                    continue
                if isinstance(item, dict) and item.get("claim_id") == claim_id:
                    row = item
                    break
    if row is None:
        return {}
    slug = row.get("channel_slug")
    if slug:
        path = root / "data" / "claims" / str(slug) / f"{claim_id}.json"
        if path.is_file():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                loaded = None
            if isinstance(loaded, dict):
                return loaded
    return row


def blocked_card_text(root: Path, claim_id: str, spec: dict[str, Any]) -> str:
    """Render a blocked rule card in the format used by docs/strategies/<id>.md."""
    claim = _claim_record(root, claim_id)
    title = str(spec.get("title") or claim.get("title") or claim_id)
    channel = str(spec.get("channel") or claim.get("channel") or "unknown channel")
    source_url = str(spec.get("source_url") or claim.get("source_url") or "")
    source_type = str(spec.get("source_type") or claim.get("source_type") or "source")
    published = spec.get("published_at") or claim.get("published_at")
    published_text = str(published) if published else "date not recorded in stored metadata"
    quote = _one_line(claim.get("quoted_text") or "")
    reason = _one_line(spec.get("blocked_reason") or "")
    asset = str(spec.get("asset") or "n/a")
    timeframe = str(spec.get("timeframe") or "n/a")
    rule_source = str(spec.get("rule_source") or "quoted")
    lines = [f"# Rule card: {claim_id} — {title}", ""]
    lines.append(f"- **Rule (one line):** Blocked: {reason}")
    lines.append(f"- **Channel:** {channel}")
    if source_url:
        lines.append(f"- **Source:** [{title}]({source_url}) ({source_type}), published {published_text}")
    else:
        lines.append(f"- **Source:** {title} ({source_type}), published {published_text}")
    if quote:
        lines.append(f'- **Claim quote (stored):** "{quote}"')
    lines.append("")
    lines.append("## Rule detail")
    lines.append("")
    lines.append(f"- **Asset:** {asset}")
    lines.append(f"- **Timeframe:** {timeframe}")
    if spec.get("venue"):
        lines.append(f"- **Venue:** {spec['venue']}")
    lines.append(f"- **Rule source:** {rule_source}")
    lines.append("")
    lines.append(f"- **Blocked:** {reason}")
    lines.append("")
    lines.append("## Costs and results")
    lines.append("")
    lines.append(
        "- **Status:** Blocked. The runner writes a blocked spec with the reason above and does not run a backtest."
    )
    lines.append("")
    lines.append("## Ambiguity")
    lines.append("")
    lines.append(
        "A value the claim does not give is needed to make this rule executable, and it is not "
        f"covered by the defaults in `src/backtest/defaults.py`: {reason}"
    )
    lines.append("")
    lines.append("## Data and links")
    lines.append("")
    lines.append(f"- **Spec:** [specs/{claim_id}.yaml](../../specs/{claim_id}.yaml) (blocked; no backtest)")
    if source_url:
        lines.append(f"- **Source URL:** {source_url}")
    lines.append("")
    return "\n".join(lines)


def write_blocked_cards(root: str | Path = ".") -> list[str]:
    root_path = Path(root)
    cards_dir = root_path / "docs" / "strategies"
    cards_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    for claim_id in sorted(BLOCKED_REASONS):
        spec = yaml.safe_load((root_path / "specs" / f"{claim_id}.yaml").read_text(encoding="utf-8")) or {}
        if not isinstance(spec, dict):
            raise ValueError(f"specs/{claim_id}.yaml is not a YAML mapping")
        (cards_dir / f"{claim_id}.md").write_text(
            blocked_card_text(root_path, claim_id, spec), encoding="utf-8"
        )
        written.append(claim_id)
    return written


def _fmt_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    if value is None:
        return "none"
    return str(value)


def _block_line(block: dict[str, Any]) -> str:
    params = ", ".join(
        f"{key}={_fmt_value(value)}"
        for key, value in sorted(block.items())
        if key not in {"block", "basis"} and value is not None
    )
    head = f"`{block.get('block')}`"
    if params:
        head += f" ({params})"
    basis = _one_line(block.get("basis"))
    if basis:
        head += f" — basis: {basis}"
    return head


def ready_card_text(spec: dict[str, Any]) -> str:
    """Render a pre-run rule card that the claims batch runner can parse back."""
    claim_id = str(spec.get("claim_id") or "")
    title = str(spec.get("title") or claim_id)
    lines = [f"# Rule card: {claim_id} — {title}", ""]
    lines.append(f"- **Channel:** {spec.get('channel') or 'unknown channel'}")
    lines.append("")
    lines.append("## Rule detail")
    lines.append("")
    lines.append(f"- **Asset:** {spec.get('asset')}")
    lines.append(f"- **Timeframe:** {spec.get('timeframe')}")
    lines.append(f"- **Side:** {spec.get('side')}")
    lines.append(f"- **Venue:** {spec.get('venue')}")
    lines.append(f"- **Entry timing:** {spec.get('entry_timing') or 'next_open'}")
    lines.append(f"- **Rule source:** {spec.get('rule_source') or 'mixed'}")
    lines.append("")
    for label, key in (("Entry", "entry"), ("Stop", "stop"), ("Target", "target"), ("Exit", "exit")):
        raw = spec.get(key)
        blocks = [raw] if isinstance(raw, dict) else [item for item in (raw or []) if isinstance(item, dict)]
        if not blocks:
            if key == "exit":
                lines.append("- **Exit:** none — closed by the stop or target.")
            elif key == "target":
                lines.append("- **Target:** none — no separate price target.")
            else:
                lines.append(f"- **{label}:** none recorded.")
            continue
        if len(blocks) == 1:
            lines.append(f"- **{label}:** {_block_line(blocks[0])}")
        else:
            lines.append(f"- **{label}:**")
            for block in blocks:
                lines.append(f"  - {_block_line(block)}")
    lines.append("")
    lines.append("## Costs and results")
    lines.append("")
    lines.append("- **Status:** Ready. Pending backtest.")
    lines.append("")
    defaults = spec.get("defaults") or {}
    lines.append("## Ambiguity")
    lines.append("")
    lines.append("Unclear parts were settled with these documented defaults (`interpretation: default`):")
    lines.append("")
    for key in sorted(defaults):
        value = defaults[key]
        text_value = ", ".join(str(v) for v in value) if isinstance(value, list) else _fmt_value(value)
        lines.append(f"- `{key} = {text_value}` — spec default.")
    lines.append("")
    lines.append("## Data and links")
    lines.append("")
    lines.append(f"- **Spec:** [specs/{claim_id}.yaml](../../specs/{claim_id}.yaml)")
    lines.append("")
    return "\n".join(lines)


def write_ready_cards(root: str | Path = ".") -> list[str]:
    """Write pre-run rule cards for ready specs that have no result yet."""
    root_path = Path(root)
    cards_dir = root_path / "docs" / "strategies"
    cards_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    for claim_id in sorted(build_ready(root_path)):
        if (root_path / "data" / "backtest" / f"{claim_id}.json").is_file():
            continue
        spec = yaml.safe_load((root_path / "specs" / f"{claim_id}.yaml").read_text(encoding="utf-8")) or {}
        (cards_dir / f"{claim_id}.md").write_text(ready_card_text(spec), encoding="utf-8")
        written.append(claim_id)
    return written


def apply_stated_defaults(root: str | Path = ".") -> dict[str, list[str]]:
    root_path = Path(root)
    specs_dir = root_path / "specs"
    ready = build_ready(root_path)
    for claim_id, spec in ready.items():
        (specs_dir / f"{claim_id}.yaml").write_text(_dump(spec), encoding="utf-8")
    for claim_id, reason in BLOCKED_REASONS.items():
        path = specs_dir / f"{claim_id}.yaml"
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(raw, dict):
            raise ValueError(f"{path} is not a YAML mapping")
        if raw.get("status") == "blocked" or claim_id in ready:
            raw["blocked_reason"] = reason
            path.write_text(_dump(raw), encoding="utf-8")
    cards = write_blocked_cards(root_path)
    return {"ready": sorted(ready), "blocked": sorted(BLOCKED_REASONS), "blocked_cards": cards}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="Repository root (default: current directory).")
    parser.add_argument(
        "--ready-cards",
        action="store_true",
        help="Also write pre-run rule cards for ready specs that have no result yet.",
    )
    args = parser.parse_args(argv)
    result = apply_stated_defaults(args.root)
    print(f"ready specs written: {len(result['ready'])}")
    print(f"blocked reasons updated: {len(result['blocked'])}")
    print(f"blocked rule cards written: {len(result['blocked_cards'])}")
    if args.ready_cards:
        written = write_ready_cards(args.root)
        print(f"pre-run ready cards written: {len(written)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
