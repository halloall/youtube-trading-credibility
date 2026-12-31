#!/usr/bin/env python3
"""Wider litmustrade cross-check v2: prepare cards/claims, then report results.

Stage ``prepare`` creates the claim record and rule card for each newly runnable
rule in the v2 sample. The normal claims batch runner (scripts/incremental/
run_batch.py) then builds the spec, runs at 5 bp and 2 bp, and writes results.

Stage ``report`` joins the stored litmustrade snapshot, the v2 sample list and
our results, and writes data/litmustrade/cross_check_v2.csv and
docs/litmustrade-cross-check-v2.md. No market data is fetched here and no cost,
threshold, label or multiple-testing setting is changed.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

SNAPSHOT = ROOT / "data" / "litmustrade"
TESTS_PATH = SNAPSHOT / "tests.parquet"
CHANNELS_PATH = SNAPSHOT / "channels.parquet"
SAMPLE_PATH = SNAPSHOT / "cross_check_v2_sample.yaml"
CSV_PATH = SNAPSHOT / "cross_check_v2.csv"
DOC_PATH = ROOT / "docs" / "litmustrade-cross-check-v2.md"
CLAIMS_INDEX = ROOT / "data" / "claims" / "index.jsonl"
MIN_TRADES = 20
SNAPSHOT_DATE = "2026-12-31"

# Claim ids already in the repo and run for the 8 free-stated Proof rules (v1).
EXISTING = {
    "pursuit_tqqq": ("f2f52b2c779f8afa", "pursuitofedge", "Buy the open 2% under the close 2 days ago", "TQQQ", "daily", "2010-2026", "+200% sum of trades"),
    "ttf_btc": ("721e05b319af70e5", "tradingtofreedom7717", "Price above the 200 EMA + Parabolic SAR below…", "Bitcoin", "4h", "2017-2026", "+36.5R"),
    "jeff_spy": ("d54d6563f0a2d75c", "algotradingwithjeff", "Connors RSI", "S&P 500", "daily", "1993-2026", "profitable"),
    "jonee_spy": ("be9d4d7f6dda0615", "1minutemarketmastery", "Close under EMA10", "S&P 500", "daily", "1993-2026", "+284% compounded"),
    "critical_spy": ("8679c582a5e702c0", "criticaltrading", "Williams %R", "S&P 500", "daily", "1993-2026", "+178% sum of trades"),
    "project_spy": ("5775dbac22d9b230", "projecttrade365", "RSI", "S&P 500", "daily", "1993-2026", "+117% sum of trades"),
    "rayner_spy": ("72aa7f42e88b0d5f", "tradingwithrayner", "RSI pullback", "S&P 500", "daily", "1993-2026", "profitable"),
    "statoasis_double7_spy": ("c4faf257803f5181", "statoasis", "Double 7s", "S&P 500", "daily", "1993-2026", "+199% sum of trades"),
}

# New runnable rules: 7 QQQ market variants of the Proof creator rules plus
# three public rules whose litmustrade pages are outside the v1 25-test list.
# The three public rules are spelled out in full below from creator sources.
NEW_RULES: dict[str, dict[str, Any]] = {
    "pursuit_qqq": {
        "base": "pursuit_tqqq",
        "asset": "QQQ",
        "market": "Nasdaq 100",
        "their": "profitable",
        "title_suffix": " — QQQ variant",
        "note": "Litmustrade's Nasdaq 100 row applies the creator's public LindQ buy-the-dip logic to QQQ; the same blocks are applied to QQQ.",
    },
    "jeff_qqq": {
        "base": "jeff_spy",
        "asset": "QQQ",
        "market": "Nasdaq 100",
        "their": "profitable",
        "title_suffix": " — QQQ variant",
        "note": "Litmustrade's Nasdaq 100 row applies the creator's public Connors RSI-2 rule to QQQ; the same blocks are applied to QQQ.",
    },
    "jonee_qqq": {
        "base": "jonee_spy",
        "asset": "QQQ",
        "market": "Nasdaq 100",
        "their": "+281% compounded",
        "title_suffix": " — QQQ variant",
        "note": "Litmustrade's Nasdaq 100 row applies the creator's public RSI(2)/EMA10 rule to QQQ; the same blocks are applied to QQQ.",
    },
    "critical_qqq": {
        "base": "critical_spy",
        "asset": "QQQ",
        "market": "Nasdaq 100",
        "their": "+204% sum of trades",
        "title_suffix": " — QQQ variant",
        "note": "Litmustrade's Nasdaq 100 row applies the creator's public Williams %R rule to QQQ; the same blocks are applied to QQQ.",
    },
    "project_qqq": {
        "base": "project_spy",
        "asset": "QQQ",
        "market": "Nasdaq 100",
        "their": "+131% sum of trades",
        "title_suffix": " — QQQ variant",
        "note": "Litmustrade's Nasdaq 100 row applies the creator's public Connors RSI-2 rule to QQQ; the same blocks are applied to QQQ.",
    },
    "rayner_qqq": {
        "base": "rayner_spy",
        "asset": "QQQ",
        "market": "Nasdaq 100",
        "their": "profitable",
        "title_suffix": " — QQQ variant",
        "note": "Litmustrade's Nasdaq 100 row applies the creator's public RSI(10) pullback rule to QQQ; the same blocks are applied to QQQ.",
    },
    "statoasis_double7_qqq": {
        "base": "statoasis_double7_spy",
        "asset": "QQQ",
        "market": "Nasdaq 100",
        "their": "+168% sum of trades",
        "title_suffix": " — QQQ variant",
        "note": "Litmustrade's Nasdaq 100 row applies the creator's public Double 7s rule to QQQ; the same blocks are applied to QQQ.",
    },
    "statoasis_sma200_spy": {
        "asset": "SPY",
        "market": "S&P 500",
        "their": "+150% compounded",
        "channel": "Ali Casey | StatOasis",
        "channel_id": "youtube-statoasis",
        "folder": "statoasis",
        "title": "Dollar Cost Averaging vs Lump Sum vs a 200-Day Moving Average: 273 S&P 500 Start Dates",
        "source_url": "https://statoasis.com/overfit/research/dollar-cost-averaging-vs-moving-averages-why-risk-management-wins-every-time",
        "source_type": "blog",
        "published_at": "2025-08-17T00:00:00Z",
        "quote": "200-day switch: hold 100% SPY while SPY closes above its 200-day simple moving average, otherwise 100% cash; every change is decided at the close and filled at the next open.",
        "entry_rule": "Hold SPY while its daily close is above its 200-day simple moving average; enter at the next open after a close above the average.",
        "exit_rule": "Move to cash when SPY closes below its 200-day simple moving average; the creator fills at the next open (our close_vs_ma_exit block fills at the signal close).",
        "stop_rule": "No stop-loss stated; the rule moves to cash on a close below the 200-day simple moving average.",
        "target_rule": "No price target stated; the exit is a close below the 200-day simple moving average.",
        "filters": ["moving_average", "200_day"],
        "rule_summary": "Hold SPY while the close is above the 200-day SMA; hold cash while it closes below (creator fills at the next open).",
        "entry_timing": "next_open",
        "rule_source": "quoted",
        "blocks": {
            "entry": [{"block": "price_vs_ma", "ma_type": "sma", "period": 200, "relation": "above", "basis": "hold SPY while SPY closes above its 200-day simple moving average."}],
            "exit": [{"block": "close_vs_ma_exit", "ma_type": "sma", "period": 200, "relation": "below", "basis": "move to cash when SPY closes below its 200-day simple moving average."}],
            "stop": {"block": "none", "basis": "no stop-loss stated; the exit is a close below the 200-day simple moving average."},
            "target": {"block": "none", "basis": "no price target stated; the exit is a close below the 200-day simple moving average."},
        },
    },
    "statoasis_sma200_qqq": {
        "asset": "QQQ",
        "market": "Nasdaq 100",
        "their": "+108% compounded",
        "channel": "Ali Casey | StatOasis",
        "channel_id": "youtube-statoasis",
        "folder": "statoasis",
        "title": "Dollar Cost Averaging vs Lump Sum vs a 200-Day Moving Average: 273 S&P 500 Start Dates — QQQ variant",
        "source_url": "https://statoasis.com/overfit/research/dollar-cost-averaging-vs-moving-averages-why-risk-management-wins-every-time",
        "source_type": "blog",
        "published_at": "2025-08-17T00:00:00Z",
        "quote": "200-day switch: hold 100% SPY while SPY closes above its 200-day simple moving average, otherwise 100% cash; every change is decided at the close and filled at the next open.",
        "entry_rule": "Litmustrade's Nasdaq 100 row applies the creator's 200-day switch to QQQ: hold QQQ while its close is above its 200-day SMA.",
        "exit_rule": "Move to cash when QQQ closes below its 200-day simple moving average; creator fills at the next open (our close_vs_ma_exit block fills at the signal close).",
        "stop_rule": "No stop-loss stated; the rule moves to cash on a close below the 200-day simple moving average.",
        "target_rule": "No price target stated; the exit is a close below the 200-day simple moving average.",
        "filters": ["moving_average", "200_day"],
        "rule_summary": "Litmustrade QQQ variant of the 200-day switch: hold QQQ above its 200-day SMA, cash below.",
        "entry_timing": "next_open",
        "rule_source": "quoted",
        "blocks": {
            "entry": [{"block": "price_vs_ma", "ma_type": "sma", "period": 200, "relation": "above", "basis": "hold QQQ while its close is above its 200-day simple moving average."}],
            "exit": [{"block": "close_vs_ma_exit", "ma_type": "sma", "period": 200, "relation": "below", "basis": "move to cash when QQQ closes below its 200-day simple moving average."}],
            "stop": {"block": "none", "basis": "no stop-loss stated; the exit is a close below the 200-day simple moving average."},
            "target": {"block": "none", "basis": "no price target stated; the exit is a close below the 200-day simple moving average."},
        },
    },
    "finwisdom_10m_spy": {
        "asset": "SPY",
        "market": "S&P 500",
        "their": "+312% sum of trades",
        "channel": "Financial Wisdom",
        "channel_id": "youtube-financialwisdom",
        "folder": "financial-wisdom",
        "title": "Best Trading Indicator To Build A Strategy Upon",
        "source_url": "https://www.financialwisdomtv.com/post/best-trading-indicator-to-build-a-strategy-upon",
        "source_type": "blog",
        "published_at": "2023-01-06T00:00:00Z",
        "quote": "The rule is simple, buy the S and P 500 index when price crosses above the 200-day moving average, and sell the position when price crosses back down below the 200-day moving average. ... The strategy can however be improved upon further, this time replacing the 200-day moving average rule with the 10-month moving average. We exit the index and remain in cash when price closes below the 10-month moving average, and only re-enter when price closes back over the moving average.",
        "entry_rule": "Buy the S&P 500 index when the monthly close crosses back above its 10-month simple moving average; the article says they re-enter when price closes back over the moving average.",
        "exit_rule": "Exit the index and remain in cash when the monthly close falls below the 10-month simple moving average.",
        "stop_rule": "No stop-loss stated; the exit is a monthly close below the 10-month moving average.",
        "target_rule": "No price target stated; the exit is a monthly close below the 10-month moving average.",
        "filters": ["moving_average", "10_month", "monthly"],
        "rule_summary": "Long SPY while its monthly close is above its 10-month SMA; cash while below (decisions at the monthly close).",
        "entry_timing": "close_of_bar",
        "rule_source": "quoted",
        "timeframe": "monthly",
        "blocks": {
            "entry": [{"block": "price_vs_ma", "ma_type": "sma", "period": 10, "relation": "above", "basis": "re-enter when price closes back over the 10-month moving average."}],
            "exit": [{"block": "close_vs_ma_exit", "ma_type": "sma", "period": 10, "relation": "below", "basis": "exit the index and remain in cash when price closes below the 10-month moving average."}],
            "stop": {"block": "none", "basis": "no stop-loss stated; the exit is a monthly close below the 10-month moving average."},
            "target": {"block": "none", "basis": "no price target stated; the exit is a monthly close below the 10-month moving average."},
        },
    },
    "finwisdom_10m_qqq": {
        "asset": "QQQ",
        "market": "Nasdaq 100",
        "their": "+261% sum of trades",
        "channel": "Financial Wisdom",
        "channel_id": "youtube-financialwisdom",
        "folder": "financial-wisdom",
        "title": "Best Trading Indicator To Build A Strategy Upon — QQQ variant",
        "source_url": "https://www.financialwisdomtv.com/post/best-trading-indicator-to-build-a-strategy-upon",
        "source_type": "blog",
        "published_at": "2023-01-06T00:00:00Z",
        "quote": "We exit the index and remain in cash when price closes below the 10-month moving average, and only re-enter when price closes back over the moving average.",
        "entry_rule": "Litmustrade's Nasdaq 100 row applies the creator's 10-month moving average timing rule to QQQ: re-enter when the monthly close is back over the 10-month SMA.",
        "exit_rule": "Exit and remain in cash when the monthly close is below the 10-month simple moving average.",
        "stop_rule": "No stop-loss stated; the exit is a monthly close below the 10-month moving average.",
        "target_rule": "No price target stated; the exit is a monthly close below the 10-month moving average.",
        "filters": ["moving_average", "10_month", "monthly"],
        "rule_summary": "Litmustrade QQQ variant: long QQQ while its monthly close is above its 10-month SMA; cash while below.",
        "entry_timing": "close_of_bar",
        "rule_source": "quoted",
        "timeframe": "monthly",
        "blocks": {
            "entry": [{"block": "price_vs_ma", "ma_type": "sma", "period": 10, "relation": "above", "basis": "re-enter when price closes back over the 10-month moving average."}],
            "exit": [{"block": "close_vs_ma_exit", "ma_type": "sma", "period": 10, "relation": "below", "basis": "exit the index and remain in cash when price closes below the 10-month moving average."}],
            "stop": {"block": "none", "basis": "no stop-loss stated; the exit is a monthly close below the 10-month moving average."},
            "target": {"block": "none", "basis": "no price target stated; the exit is a monthly close below the 10-month moving average."},
        },
    },
    "liberated_200d_spy": {
        "asset": "SPY",
        "market": "S&P 500",
        "their": "+243% sum of trades",
        "channel": "LiberatedStockTrader",
        "channel_id": "web-liberatedstocktrader",
        "folder": "liberatedstocktrader",
        "title": "Is the S&P 500 200-Day Moving Average Profitable? I Test It",
        "source_url": "https://www.liberatedstocktrader.com/200-day-moving-average",
        "source_type": "blog",
        "published_at": "2025-09-15T00:00:00Z",
        "quote": "Buy Signal: Select Strategy Tester > Entry Condition > Add Script > Add Parameter > Condition > Price. Close > Greater than > SMA (200, 0, Close). Sell Signal: Exit Condition > Click Add Script > Add Parameter > Condition > Price. Close > Less than > SMA (200, 0, Close).",
        "entry_rule": "Buy SPY when the close is greater than the 200-day simple moving average of the close.",
        "exit_rule": "Sell SPY when the close is less than the 200-day simple moving average of the close.",
        "stop_rule": "No stop-loss in the stated backtest: the only entry and exit conditions are Close > SMA(200, 0, Close) and Close < SMA(200, 0, Close).",
        "target_rule": "No price target stated; the exit is a close below the 200-day simple moving average.",
        "filters": ["moving_average", "200_day"],
        "rule_summary": "Hold SPY while the close is above its 200-day SMA; sell when the close is below it.",
        "entry_timing": "next_open",
        "rule_source": "quoted",
        "blocks": {
            "entry": [{"block": "price_vs_ma", "ma_type": "sma", "period": 200, "relation": "above", "basis": "buy when Close > greater than > SMA(200, 0, Close)."}],
            "exit": [{"block": "close_vs_ma_exit", "ma_type": "sma", "period": 200, "relation": "below", "basis": "sell when Close < less than > SMA(200, 0, Close)."}],
            "stop": {"block": "none", "basis": "no stop-loss in the stated backtest; only the close versus the 200-day SMA is used."},
            "target": {"block": "none", "basis": "no price target stated; the exit is a close below the 200-day simple moving average."},
        },
    },
    "liberated_200d_qqq": {
        "asset": "QQQ",
        "market": "Nasdaq 100",
        "their": "+260% sum of trades",
        "channel": "LiberatedStockTrader",
        "channel_id": "web-liberatedstocktrader",
        "folder": "liberatedstocktrader",
        "title": "Is the S&P 500 200-Day Moving Average Profitable? I Test It — QQQ variant",
        "source_url": "https://www.liberatedstocktrader.com/200-day-moving-average",
        "source_type": "blog",
        "published_at": "2025-09-15T00:00:00Z",
        "quote": "Buy Signal: Select Strategy Tester > Entry Condition > Add Script > Add Parameter > Condition > Price. Close > Greater than > SMA (200, 0, Close). Sell Signal: Exit Condition > Click Add Script > Add Parameter > Condition > Price. Close > Less than > SMA (200, 0, Close).",
        "entry_rule": "Litmustrade's Nasdaq 100 row applies the creator's 200-day SMA rule to QQQ: buy when the close is greater than the 200-day SMA of the close.",
        "exit_rule": "Sell QQQ when the close is less than the 200-day simple moving average of the close.",
        "stop_rule": "No stop-loss in the stated backtest: the only entry and exit conditions are Close > SMA(200, 0, Close) and Close < SMA(200, 0, Close).",
        "target_rule": "No price target stated; the exit is a close below the 200-day simple moving average.",
        "filters": ["moving_average", "200_day"],
        "rule_summary": "Litmustrade QQQ variant: hold QQQ while the close is above its 200-day SMA; sell when below.",
        "entry_timing": "next_open",
        "rule_source": "quoted",
        "blocks": {
            "entry": [{"block": "price_vs_ma", "ma_type": "sma", "period": 200, "relation": "above", "basis": "buy when Close > greater than > SMA(200, 0, Close)."}],
            "exit": [{"block": "close_vs_ma_exit", "ma_type": "sma", "period": 200, "relation": "below", "basis": "sell when Close < less than > SMA(200, 0, Close)."}],
            "stop": {"block": "none", "basis": "no stop-loss in the stated backtest; only the close versus the 200-day SMA is used."},
            "target": {"block": "none", "basis": "no price target stated; the exit is a close below the 200-day simple moving average."},
        },
    },
}


STRATEGY = {
    "pursuit_tqqq": "Buy the open 2% under the close 2 days ago",
    "ttf_btc": "Price above the 200 EMA + Parabolic SAR below…",
    "jeff_spy": "Connors RSI",
    "jonee_spy": "Close under EMA10",
    "critical_spy": "Williams %R",
    "project_spy": "RSI",
    "rayner_spy": "RSI pullback",
    "statoasis_double7_spy": "Double 7s",
    "pursuit_qqq": "Buy the open 2% under the close 2 days ago",
    "jeff_qqq": "Connors RSI",
    "jonee_qqq": "Close under EMA10",
    "critical_qqq": "Williams %R",
    "project_qqq": "RSI",
    "rayner_qqq": "RSI pullback",
    "statoasis_double7_qqq": "Double 7s",
    "statoasis_sma200_spy": "Above SMA200",
    "statoasis_sma200_qqq": "Above SMA200",
    "finwisdom_10m_spy": "10-month moving average timing",
    "finwisdom_10m_qqq": "10-month moving average timing",
    "liberated_200d_spy": "Hold above the 200-day average, cash below",
    "liberated_200d_qqq": "Hold above the 200-day average, cash below",
}
KEY_SLUG = {
    **{k: v[1] for k, v in EXISTING.items()},
    "pursuit_qqq": "pursuitofedge", "jeff_qqq": "algotradingwithjeff",
    "jonee_qqq": "1minutemarketmastery", "critical_qqq": "criticaltrading",
    "project_qqq": "projecttrade365", "rayner_qqq": "tradingwithrayner",
    "statoasis_double7_qqq": "statoasis", "statoasis_sma200_spy": "statoasis",
    "statoasis_sma200_qqq": "statoasis", "finwisdom_10m_spy": "financialwisdom",
    "finwisdom_10m_qqq": "financialwisdom", "liberated_200d_spy": "liberatedstocktrader",
    "liberated_200d_qqq": "liberatedstocktrader",
}
MARKET_HINT = {
    **{k: ("BTC" if k == "ttf_btc" else "TQQQ" if k.endswith("tqqq") else "SPY") for k in EXISTING},
    **{k: "QQQ" for k in NEW_RULES if k.endswith("_qqq")},
    **{k: "SPY" for k in NEW_RULES if k.endswith("_spy")},
}
SINGLE_MISSING = {
    "tradingwithfyers": "the exact option-spread parameters (strikes, spread width, breakout buffer, profit target and stop level)",
    "marvin3209": "a fixed parameter set and stop rule (20/80 vs 27/86; the stop is optional)",
    "quantifiedstrategies": "the stop-loss in the members-only trading-rules block",
    "backtestedstrategieslab": "the exit rule and stop-loss (the free page gives only the RSI(2) entry threshold)",
    "tradingwithrayna": "the tested SPY daily variant and its stop-loss (the free video is a 5-minute Nifty 50 rule with no stop)",
    "masteringtqqqtrading": "a fixed entry threshold and the stop-loss (the free video says 'near 10 or below')",
    "relaxedtrader": "the stop-loss (neither the free blog nor the free video states one)",
    "nhugaofficial": "a free creator statement of the tested Turtle/Donchian rule (the free site publishes only performance figures)",
    "curtis_daniel_jr": "the ATR lookback period and a free SPY daily version matching the test (the free video is 4-hour forex)",
    "tradingmarkets7835": "an engine entry block for three consecutive lower highs/lows (the free video states no stop)",
    "adamkhoo": "a free creator statement of the complete 50MA swing-pullback rules (the course is paid)",
    "dillontrades": "a free creator source for the Donchian pullback rule (the linked video kWNB2ofaHGY is private)",
    "tradeakr": "a free creator statement of the litmustrade-tested 20-bar Donchian rule (the free video shows a different rule)",
    "marketclub": "a stop-loss and one consistent trigger (the free video uses a band touch, the INO blog a close beyond)",
    "thejourneymaninvestor6087": "the stop-loss (the free video and code state only the lower-band entry and upper-band exit)",
    "learntotradeofficial": "a numeric stop distance (the free lessons only say 'some way below the cloud', on FX)",
    "tradingpsychologystick": "a free creator statement of the tested 20/10 BTC daily rule with its ATR period (the free videos show a different 10/5 crypto variant)",
}


LT = "https://litmustrade.live/c/{}/".format
SC_BLOG = "https://swingtradingandcoffee.com/blog/21-50-ema-system"
OTHER_NOT_RUNNABLE = [
    dict(creator="The Rumers", strategy="Box Theory", market="S&P 500, Nasdaq 100, Gold", timeframe="intraday/daily", period="27 months; 11-12 months (Gold)",
         source_url=LT("the.rumers"), source_title="Litmustrade: The Rumers, Box Theory",
         source_quote="Box Theory strategy that works every day (Stupid Simple And Proven)",
         missing="The exact Box Theory entry, exit and stop rules: no complete free creator rule located; litmustrade's exact rules are in its paid report.",
         missing_single="the exact Box Theory entry, exit and stop rules (paid report only)"),
    dict(creator="ICT", strategy="OTE in London killzone", market="Gold, BTC", timeframe="intraday", period="12 months (Gold); 6 months (BTC)",
         source_url=LT("innercircletrader"), source_title="Litmustrade: ICT, OTE in London killzone",
         source_quote="Smart money models (OTE, Silver Bullet)",
         missing="The exact OTE entry definition, London killzone time window/timezone, stop and exit.",
         missing_single="the exact OTE definition and London killzone window/timezone"),
    dict(creator="ICT", strategy="Silver Bullet 10-11am", market="Gold, BTC", timeframe="intraday", period="12 months (Gold); 6 months (BTC)",
         source_url=LT("innercircletrader"), source_title="Litmustrade: ICT, Silver Bullet 10-11am",
         source_quote="Smart money models (OTE, Silver Bullet)",
         missing="The exact Silver Bullet entry, killzone timezone, stop and exit.",
         missing_single="the exact Silver Bullet entry, timezone, stop and exit"),
    dict(creator="ICT", strategy="Silver Bullet 3-4am", market="Gold, BTC", timeframe="intraday", period="12 months (Gold); 6 months (BTC)",
         source_url=LT("innercircletrader"), source_title="Litmustrade: ICT, Silver Bullet 3-4am",
         source_quote="Smart money models (OTE, Silver Bullet)",
         missing="The exact Silver Bullet entry, killzone timezone, stop and exit.",
         missing_single="the exact Silver Bullet entry, timezone, stop and exit"),
    dict(creator="Swing Trading and Coffee", strategy="21 EMA", market="S&P 500, Nasdaq 100, Gold, Bitcoin", timeframe="daily", period="1993-2026; 1999-2026; 2015-2026; 2017-2026",
         source_url=SC_BLOG, source_title="How to trade with the 21/50 EMA system",
         source_quote="Entries and exits. The EMAs say which side to be on. Where you enter, where the stop goes and how much you buy still decide whether a trade works.",
         missing="The exact entry trigger, exit and stop: the public article explicitly leaves entry, stop size and position size to the trader.",
         missing_single="the exact entry trigger, exit and stop (the public article leaves them to the trader)"),
    dict(creator="Simple Swing Trading", strategy="Buy ETF at 50-day low", market="Nasdaq 100, S&P 500", timeframe="daily", period="1999-2026; 1993-2026",
         source_url="https://simpleswingtrading.substack.com/p/two-years-of-swing-trading-my-results", source_title="Two years of swing trading: my results",
         source_quote="I simply buy 50-day lows and swing trade them for a 7.5% profit. ... I now let them run for 90 days which is my usual time-based stop loss.",
         missing="A fixed entry definition and horizon: creator says '50-day lows' without intraday-low vs closing-low/fill timing, and says 90 to 100 days elsewhere; creator trades US stocks, not ETFs.",
         missing_single="the exact 50-day-low entry definition/fill and a fixed 90 vs 90-100 day horizon"),
    dict(creator="Trade with Pat", strategy="Displacement opening-range breakout", market="S&P 500, Nasdaq 100, Gold, Bitcoin", timeframe="intraday", period="15 months; 12 months (Gold); 6 months (BTC)",
         source_url=LT("tradewithpat"), source_title="Litmustrade: Trade with Pat, Displacement opening-range breakout",
         source_quote="Backtested 1,000 times: 79.45% win rate",
         missing="The exact opening-range window/timezone, displacement definition, stop and target; no complete free creator rule located.",
         missing_single="the exact opening-range window/timezone, displacement definition, stop and target"),
    dict(creator="Data Trader", strategy="MACD cross", market="BTC, Gold", timeframe="4h", period="2021-2026",
         source_url=LT("datatraders"), source_title="Litmustrade: Data Trader, MACD cross",
         source_quote="Most Effective MACD Strategy (2.9M views)",
         missing="The exact MACD settings, cross trigger, exit and stop; no complete free creator rule located.",
         missing_single="the exact MACD settings, cross trigger, exit and stop"),
    dict(creator="TrendSpider", strategy="Turtle System 2", market="S&P 500, Nasdaq 100, Bitcoin, Gold", timeframe="daily", period="1993-2026; 1999-2026; 2021-26",
         source_url="https://trendspider.com/learning-center/richard-dennis-turtle-trading-strategy", source_title="Richard Dennis Turtle Trading Strategy",
         source_quote="System 2: Buy when the price hits a 55-day high and exit when the price drops to a 20-day low. ... 2N stop ... doubling the 20-day Average True Range (ATR).",
         missing="An existing engine exit block for a close/price below a 20-day low (and Gold data; BTC period window); the public rule is fully stated.",
         missing_single="an existing engine 20-day-low exit block (plus stored Gold data for the Gold row)"),
    dict(creator="Wealthspace", strategy="Turtle System 1", market="S&P 500, Nasdaq 100, Bitcoin, Gold", timeframe="daily", period="1993-2026; 1999-2026; 2021-26",
         source_url="https://docs.google.com/document/d/14qT5vZCGvyisljhAbh7gBYKQAtr3o1V7LOQUJ7AqX-U/mobilebasic", source_title="Wealthspace Turtle System 1 public Pine code",
         source_quote="upperChannel = ta.highest(high[1], 20); exitLong = ta.lowest(low[1], 10); if (ta.crossunder(close, exitLong)) strategy.close('Long')",
         missing="An existing engine exit block for a close crossing below the lowest low of the previous 10 bars (and Gold data); the public code is fully stated.",
         missing_single="an existing engine 10-day-low exit block (plus stored Gold data for the Gold row)"),
    dict(creator="TanQuant Labs", strategy="Williams Vix Fix", market="S&P 500, Nasdaq 100, Bitcoin", timeframe="daily", period="1993-2026; 1999-2026; 2017-2026",
         source_url="https://www.youtube.com/watch?v=jNGhWlu7NHk", source_title="How to Use the Williams Vix Fix Indicator to Turn $10K Into $156K",
         source_quote="After the green signal ended, we bought on the next candle. And when a new green signal started, we sold on the next candle.",
         missing="An existing engine Williams Vix Fix entry block; the creator states Bitcoin only, not the S&P 500 or Nasdaq 100 rows.",
         missing_single="an existing engine Williams Vix Fix entry block (and a creator statement for SPY/QQQ)"),
    dict(creator="GeneZ Finance", strategy="1-year ROC two days", market="S&P 500, Nasdaq 100, Bitcoin", timeframe="daily", period="1993-2026; 1999-2026; 2017-2026",
         source_url="https://www.tradingview.com/script/l2nAUB2f", source_title="Rate of Change Strategy by geneZ_fi",
         source_quote="We are in a LONG position if ROC (365) > 0 for at least two days. ... By default, this percentage is set at 6%. ... we change the direction of the trade when a SL is triggered.",
         missing="Existing engine blocks for ROC(365) two-day state, the bubble threshold and the fixed 6% stop-and-reverse; the creator does not state the Nasdaq 100.",
         missing_single="existing engine ROC(365) two-day, bubble and 6% stop-and-reverse blocks (plus a QQQ statement)"),
    dict(creator="Moocharoo", strategy="Moving-average cross", market="S&P 500, Nasdaq 100, Bitcoin 4h/daily", timeframe="daily/4h", period="1993-2026; 2017-2026",
         source_url="https://www.youtube.com/watch?v=4GpvotHwBNc", source_title="Moving Average strategy - WINNING STRATEGY",
         source_quote="the nine day and the free [three] day ... most traders will use a 200-day moving average",
         missing="The moving-average type (SMA or EMA), a stop/no-stop statement, and a creator 4-hour or S&P 500 test (the video tests daily 9/3 on other markets).",
         missing_single="the MA type (SMA/EMA), a stop rule, and a matching market/timeframe statement"),
    dict(creator="Treyding Stocks", strategy="Long when the MACD histogram turns green", market="S&P 500, Nasdaq 100, Bitcoin", timeframe="daily", period="1993-2026; 1999-2026; 2021-26",
         source_url="https://www.youtube.com/watch?v=z_7RSYy1_PM", source_title="I Traded a MACD Strategy 100 Times, Here's What Happened",
         source_quote="We will buy when the fast length crosses above the slow length, aka our histogram goes from red to green, and we will then sell when we go from green to red.",
         missing="A fixed variant (base 12/26 cross or the improved 200-SMA-stopped version) and a creator Bitcoin statement; the video tests SPY and US stocks only.",
         missing_single="a fixed base-vs-improved variant and a creator Bitcoin statement"),
    dict(creator="Pips University", strategy="Daily inside bar", market="S&P 500, Nasdaq 100, Bitcoin", timeframe="daily", period="1993-2026; 1999-2026; 2021-26",
         source_url="https://www.youtube.com/watch?v=6XKD633ekBI", source_title="5 Inside Bar Trading Strategies That Are Actually Profitable",
         source_quote="enter a long position when the price breaks above the high of the mother bar ... place the stop loss order just below the inside bar ... your take profit must be three times your risk",
         missing="A numeric stop buffer and which of the five inside-bar setups was tested; the creator teaches FX/intraday, not daily index bars.",
         missing_single="a numeric stop buffer and the selected inside-bar setup"),
    dict(creator="The Transparent Trader", strategy="3-day trade", market="S&P 500, Nasdaq 100", timeframe="daily", period="1993-2026; 1999-2026",
         source_url="https://www.youtube.com/live/SxH9i4PQB5k", source_title="No Indicator Trading Strategy Still Working After 50 Years!",
         source_quote="a quick and easy '3 day trade' trading strategy which I picked up from trader Perry Kaufman ... I test the original exit and then 4 other exits",
         missing="The exact 3-day-trade entry/exit variant and stop for the S&P 500/Nasdaq daily test; the creator teaches it on 14 Forex pairs.",
         missing_single="the exact entry/exit variant and stop for the daily index test"),
    dict(creator="The Transparent Trader", strategy="Red candle closing", market="S&P 500, Nasdaq 100", timeframe="daily", period="1993-2026; 1999-2026",
         source_url="https://www.youtube.com/watch?v=UGH3imryAf0", source_title="Buying Red Candlesticks and Selling Green ones Makes $7980 a Year on this Market!",
         source_quote="buying 4 Red Daily Candlesticks and Selling 4 Green Daily Candlesticks ... exit the trade after five bars ... the best value is at 450... let's call it 500",
         missing="A single fixed exit and stop variant (5-bar, 35-bar or 10-SMA exits; 450/500-pip stop) and a creator S&P 500/Nasdaq test (the video is GBP/USD).",
         missing_single="one fixed exit/stop variant and a creator index statement"),
    dict(creator="The Transparent Trader", strategy="Outside bar closing", market="S&P 500, Nasdaq 100", timeframe="daily", period="1993-2026; 1999-2026",
         source_url="https://www.thetransparenttrader.com/wp-content/uploads/Beat-the-Markets-Strategy-Guidebook.pdf", source_title="Beat the Markets Strategy Guidebook",
         source_quote="we want to see an Outside Bar ... the close of the Outside bar less than the low of the previous day ... enter a Long trade at the open of the next bar ... Place a Stop Loss 200 pips away from your entry price.",
         missing="A creator statement of the S&P 500/Nasdaq version and the 100% win-rate claim attribution; the guidebook rule is on EUR/USD with a 200-pip stop.",
         missing_single="a creator S&P 500/Nasdaq statement and the 100% claim attribution"),
]


def _norm(text: Any) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _claim_id(key: str, source_url: str) -> str:
    return hashlib.sha256(f"litmus-cross-check-v2|{key}|{source_url}".encode("utf-8")).hexdigest()[:16]


def _load_claims_index() -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    for line in CLAIMS_INDEX.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        records[str(row["claim_id"])] = row
    return records


def _load_base_claim(claim_id: str) -> dict[str, Any]:
    for path in (ROOT / "data" / "claims").glob(f"*/{claim_id}.json"):
        return json.loads(path.read_text(encoding="utf-8"))
    raise FileNotFoundError(f"claim json for {claim_id} not found")


def _q(_value: Any) -> str:
    if isinstance(_value, bool):
        return "true" if _value else "false"
    if isinstance(_value, (int, float)):
        return str(_value)
    return str(_value)


def _block_line(block: dict[str, Any]) -> str:
    name = str(block["block"])
    params = {k: v for k, v in block.items() if k not in ("block", "basis")}
    basis = _norm(block.get("basis") or "")
    if params:
        inside = ", ".join(f"{k}={_q(v)}" for k, v in params.items())
        return f"`{name}` ({inside}) — basis: {basis}"
    return f"`{name}` — basis: {basis}"


def _card_text(claim: dict[str, Any], new: dict[str, Any], base_spec: dict[str, Any] | None) -> str:
    cid = claim["claim_id"]
    title = claim["title"]
    channel = claim["channel"]
    source_label = f"[{title}]({claim['source_url']}) ({claim.get('source_type') or 'source'})"
    if claim.get("published_at"):
        source_label += f", published {claim['published_at']}"
    else:
        source_label += ", published date not recorded in stored metadata"
    if base_spec is not None:
        blocks = {
            "entry": base_spec["entry"],
            "exit": base_spec["exit"],
            "stop": base_spec["stop"],
            "target": base_spec["target"],
        }
        asset = new["asset"]
        timeframe = base_spec["timeframe"]
        side = base_spec["side"]
        venue = base_spec["venue"]
        entry_timing = base_spec["entry_timing"]
        rule_source = base_spec.get("rule_source") or "mixed"
        defaults = base_spec.get("defaults")
        interpretation = base_spec.get("interpretation")
    else:
        blocks = new["blocks"]
        asset = new["asset"]
        timeframe = new.get("timeframe", "1d")
        side = "long"
        venue = "yahoo"
        entry_timing = new.get("entry_timing", "next_open")
        rule_source = new.get("rule_source", "quoted")
        defaults = None
        interpretation = None
    entry_txt = "; ".join(_norm(b.get("basis")) for b in blocks["entry"])
    exit_txt = "; ".join(_norm(b.get("basis")) for b in blocks["exit"]) or "the stop/target is the exit."
    one_line = (
        f"{side} {asset} {timeframe}: Entry: {entry_txt}. "
        f"Stop: {_norm(blocks['stop'].get('basis'))}; "
        f"Target: {_norm(blocks['target'].get('basis'))}; Exit: {exit_txt}"
    )
    lines = [
        f"# Rule card: {cid} — {title}",
        "",
        f"- **Rule (one line):** {one_line}",
        f"- **Channel:** {channel}",
        f"- **Source:** {source_label}",
        f"- **Claim quote (stored):** \"{_norm(claim.get('quoted_text'))}\"",
        "",
        "## Rule detail",
        "",
        f"- **Asset:** {asset}",
        f"- **Timeframe:** {timeframe}",
        f"- **Side:** {side}",
        f"- **Venue:** {venue}",
        f"- **Entry timing:** {entry_timing}",
        f"- **Rule source:** {rule_source}",
        "",
        "- **Entry:**",
    ]
    for block in blocks["entry"]:
        lines.append(f"  - {_block_line(block)}")
    for key in ("stop", "target"):
        lines.append(f"- **{key.capitalize()}:** {_block_line(blocks[key])}")
    lines.append("- **Exit:**")
    if blocks["exit"]:
        for block in blocks["exit"]:
            lines.append(f"  - {_block_line(block)}")
    else:
        lines.append("  - `none` — basis: the stop/target is the exit.")
    if interpretation == "default" and defaults:
        lines.extend(["", "## Ambiguity", "", "Unclear parts were settled with these documented defaults (`interpretation: default`):", ""])
        for key, value in defaults.items():
            lines.append(f"- `{key} = {value}`")
    else:
        lines.extend(["", "## Ambiguity", "", "Nothing was unclear in the stored quote; the rule was taken as stated, with no default substitution."])
    note = _norm(new.get("note"))
    if note:
        lines.extend(["", f"Cross-check note: {note}"])
    lines.append("")
    return "\n".join(lines)


def _claim_payload(key: str, new: dict[str, Any], base_claim: dict[str, Any] | None, claim_id: str) -> dict[str, Any]:
    if base_claim is not None:
        claim = json.loads(json.dumps(base_claim))
        claim["claim_id"] = claim_id
        claim["title"] = str(base_claim.get("title") or "") + new["title_suffix"]
        claim["assets"] = [new["asset"]]
        claim["timeframe"] = "daily"
        claim["asset_class"] = "etf"
        claim["direction"] = "long" if base_claim.get("direction") in (None, "long") else base_claim.get("direction")
        claim["testability"] = "testable"
        claim["testability_reason"] = "Public creator rule applied to the litmustrade comparison market; the same rule blocks are used."
        return claim
    is_monthly = new.get("timeframe") == "monthly"
    return {
        "claim_id": claim_id,
        "channel": new["channel"],
        "channel_id": new["channel_id"],
        "source_type": new.get("source_type", "blog"),
        "source_id": "",
        "source_url": new["source_url"],
        "published_at": new.get("published_at"),
        "title": new["title"],
        "language": "en",
        "quoted_text": new["quote"],
        "context": "",
        "asset_class": "etf",
        "assets": [new["asset"]],
        "timeframe": "monthly" if is_monthly else "daily",
        "direction": "long",
        "regime": None,
        "entry_rule": new["entry_rule"],
        "exit_rule": new["exit_rule"],
        "stop_rule": new["stop_rule"],
        "target_rule": new["target_rule"],
        "risk_rule": None,
        "filters": list(new.get("filters") or []),
        "costs_mentioned": False,
        "claimed_result": None,
        "claimed_numbers": {
            "win_rate_pct": None,
            "return_pct": None,
            "multiple": None,
            "trade_count": None,
            "period": None,
            "raw": [],
        },
        "filled_from_context": False,
        "context_fill_range": None,
        "context_fill_parts": [],
        "field_source": "quote",
        "field_source_sentence": new["quote"],
        "context_fill_quotes": {},
        "context_fill_details": {},
        "field_sources": {},
        "rules_normalised": {
            "asset": new["asset"],
            "timeframe": "monthly" if is_monthly else "daily",
            "direction": "long",
            "entry_blocks": None,
            "stop_rule": None,
            "target_rule": None,
        },
        "testability": "testable",
        "testability_reason": "Public creator statement gives the complete rule used for this litmustrade cross-check.",
        "missing_field": None,
        "short_reason": None,
        "policy_reason": None,
        "merged_count": 1,
        "confidence": 0.9,
        "extractor": "manual_litmustrade_cross_check_v2",
        "extractor_version": "cross-check-v2",
        "review": "accepted",
        "field_window": "strict",
    }


def prepare() -> dict[str, str]:
    index = _load_claims_index()
    index_lines = CLAIMS_INDEX.read_text(encoding="utf-8").splitlines()
    out_ids: dict[str, str] = {}
    for key in EXISTING:
        cid, *_ = EXISTING[key]
        if cid not in index:
            raise ValueError(f"existing claim {cid} missing from data/claims/index.jsonl")
        out_ids[key] = cid
    for key, new in NEW_RULES.items():
        base_id = EXISTING[new["base"]][0] if "base" in new else None
        base_claim = _load_base_claim(base_id) if base_id else None
        base_spec = None
        if base_id:
            base_spec_path = ROOT / "specs" / f"{base_id}.yaml"
            base_spec = yaml.safe_load(base_spec_path.read_text(encoding="utf-8"))
        source_url = str((base_claim or {}).get("source_url") or new["source_url"])
        cid = _claim_id(key, source_url)
        out_ids[key] = cid
        claim = _claim_payload(key, new, base_claim, cid)
        folder = new.get("folder") or (base_id and next((ROOT / "data" / "claims").glob(f"*/{base_id}.json")).parent.name)
        if not folder:
            raise ValueError(f"no claim folder for {key}")
        claim_path = ROOT / "data" / "claims" / str(folder) / f"{cid}.json"
        claim_path.parent.mkdir(parents=True, exist_ok=True)
        if cid not in index:
            claim_path.write_text(json.dumps(claim, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            index_lines.append(json.dumps(claim, ensure_ascii=False, separators=(",", ":")))
        else:
            # Keep the stored claim record in sync if re-running prepare.
            claim_path.write_text(json.dumps(claim, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        card_path = ROOT / "docs" / "strategies" / f"{cid}.md"
        card_path.write_text(_card_text(claim, new, base_spec), encoding="utf-8")
    CLAIMS_INDEX.write_text("\n".join(index_lines) + "\n", encoding="utf-8")
    return out_ids


def _all_ids() -> dict[str, str]:
    ids = {k: v[0] for k, v in EXISTING.items()}
    for key, new in NEW_RULES.items():
        if "base" in new:
            base = _load_base_claim(EXISTING[new["base"]][0])
            source_url = str(base.get("source_url") or "")
        else:
            source_url = str(new["source_url"])
        ids[key] = _claim_id(key, source_url)
    return ids


def _metrics(claim_id: str) -> dict[str, Any]:
    result = json.loads((ROOT / "data" / "backtest" / f"{claim_id}.json").read_text(encoding="utf-8"))
    def pick(bps: int) -> dict[str, Any]:
        for key, value in (result.get("cost_scenarios") or {}).items():
            try:
                if float(key) == bps and isinstance(value, dict):
                    return value.get("metrics") or {}
            except (TypeError, ValueError):
                pass
        return result.get("metrics") or {} if bps == 5 else {}
    m5, m2 = pick(5), pick(2)
    return {
        "trades": int(m5.get("trades") or 0),
        "win_rate": None if m5.get("win_rate") is None else float(m5["win_rate"]) * 100.0,
        "pf5": m5.get("profit_factor"),
        "r5": None if m5.get("total_return") is None else float(m5["total_return"]) * 100.0,
        "pf2": m2.get("profit_factor"),
        "r2": None if m2.get("total_return") is None else float(m2["total_return"]) * 100.0,
    }


def _source_claim(key: str) -> dict[str, Any]:
    cid = _all_ids()[key]
    for path in (ROOT / "data" / "claims").glob(f"*/{cid}.json"):
        return json.loads(path.read_text(encoding="utf-8"))
    raise FileNotFoundError(f"claim record missing for {key} ({cid})")


def _rule_line(key: str) -> str:
    cid = _all_ids()[key]
    card = ROOT / "docs" / "strategies" / f"{cid}.md"
    for line in card.read_text(encoding="utf-8").splitlines():
        if line.startswith("- **Rule (one line):**"):
            return line.split("**", 2)[-1].strip(" *")
    return STRATEGY[key]


def _find_row(te: pd.DataFrame, slug: str, strategy: str, hint: str) -> pd.Series:
    rows = te[(te["channel_slug"] == slug) & (te["strategy"] == strategy)]
    if rows.empty:
        rows = te[te["channel_slug"] == slug]
    needle = {"SPY": "S&P", "QQQ": "Nasdaq", "BTC": "Bitcoin", "TQQQ": "TQQQ"}[hint]
    match = rows[rows["market"].astype(str).str.contains(needle, case=False, na=False)]
    if match.empty:
        return rows.iloc[0]
    return match.iloc[0]


def _fmt_num(value: Any, digits: int = 2) -> str:
    if value is None:
        return ""
    return f"{float(value):.{digits}f}"


def _html_cell(text: Any) -> str:
    return _norm(text).replace("|", "\\|")


def _md_table(headers: list[str], rows: list[list[Any]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        out.append("| " + " | ".join(_html_cell(v) for v in row) + " |")
    return "\n".join(out)


def _runnable_entries(te: pd.DataFrame, channels: pd.DataFrame) -> list[dict[str, Any]]:
    ids = _all_ids()
    by_slug = channels.set_index("slug")
    entries: list[dict[str, Any]] = []
    for key, cid in ids.items():
        slug = KEY_SLUG[key]
        row = _find_row(te, slug, STRATEGY[key], MARKET_HINT[key])
        claim = _source_claim(key)
        new = NEW_RULES.get(key) or {}
        timeframe = str(row["timeframe"]) if str(row["timeframe"]) not in ("nan", "None", "") else ("monthly" if key.startswith("finwisdom") else "daily")
        entry = {
            "key": key,
            "group": "runnable",
            "creator": str(by_slug.loc[slug, "channel_name"]),
            "channel_slug": slug,
            "strategy": STRATEGY[key],
            "variant": "QQQ variant" if key.endswith("_qqq") else "",
            "market": str(row["market"]),
            "timeframe": timeframe,
            "period": str(row["years"]),
            "their_reported_result": str(row["after_costs"]) if str(row["after_costs"]) not in ("nan", "None", "") else "not stated",
            "source_url": str(claim.get("source_url") or new.get("source_url") or ""),
            "source_title": str(claim.get("title") or new.get("title") or ""),
            "source_quote": _norm(claim.get("quoted_text") or new.get("quote") or ""),
            "rule_summary": _rule_line(key) if key not in NEW_RULES else new.get("rule_summary", _rule_line(key)),
            "claim_id": cid,
            "status": "runnable (run)",
            "missing": "none",
            "missing_single": "",
            "note": new.get("note", ""),
        }
        entries.append(entry)
    return entries


def _data_unavailable_entries(te: pd.DataFrame, channels: pd.DataFrame) -> list[dict[str, Any]]:
    proof = yaml.safe_load((SNAPSHOT / "proof_rule_statements.yaml").read_text(encoding="utf-8"))["tests"]
    by_lead = {t["lead_slug"]: t for t in proof}
    by_slug = channels.set_index("slug")
    specs = [
        ("ttf_gold", "tradingtofreedom7717", "Price above the 200 EMA + Parabolic SAR below…", "Gold", "4h", "Gold 4h data are not stored; no GC=F/XAUUSD series exists in data/, and data re-fetch is not allowed in this piece.", "stored Gold 4h data"),
        ("jonee_gold", "1minutemarketmastery", "Close under EMA10", "Gold", "daily", "Gold daily data are not stored; no GC=F/XAUUSD series exists in data/, and data re-fetch is not allowed in this piece.", "stored Gold daily data"),
        ("project_gold", "projecttrade365", "RSI", "Gold", "daily", "Gold daily data are not stored; no GC=F/XAUUSD series exists in data/, and data re-fetch is not allowed in this piece.", "stored Gold daily data"),
        ("project_btc", "projecttrade365", "RSI", "Bitcoin", "daily", "Stored BTC daily history from resampled 5m bars starts 2017-08-17; the batch runner's card path cannot set litmustrade's 2021-26 start window, so running the full stored history would change the market period.", "stored BTC daily window starting 2021-01 (stored history starts 2017-08-17)"),
    ]
    out: list[dict[str, Any]] = []
    for key, slug, strategy, market, timeframe, missing, single in specs:
        item = by_lead[slug]
        cf = item["creator_free"]
        rows = te[(te["channel_slug"] == slug) & (te["strategy"] == strategy) & (te["market"].astype(str).str.contains(market, case=False, na=False))]
        row = rows.iloc[0] if len(rows) else te[te["channel_slug"] == slug].iloc[0]
        out.append({
            "key": key, "group": "data_unavailable", "creator": str(by_slug.loc[slug, "channel_name"]),
            "channel_slug": slug, "strategy": strategy, "variant": "", "market": str(row["market"]),
            "timeframe": str(row["timeframe"]) if str(row["timeframe"]) not in ("nan", "None") else timeframe,
            "period": str(row["years"]), "their_reported_result": str(row["after_costs"]) if str(row["after_costs"]) not in ("nan", "None") else "not stated",
            "source_url": cf["source_url"], "source_title": cf["source_title"], "source_quote": _norm(cf["quote"]),
            "rule_summary": _norm(cf.get("entry")) + " / " + _norm(cf.get("exit")),
            "claim_id": None, "status": "not runnable (data)", "missing": missing, "missing_single": single, "note": "Rule is fully stated publicly; the stored data or window is the blocker.",
        })
    return out


def _proof_not_runnable_entries(te: pd.DataFrame, channels: pd.DataFrame) -> list[dict[str, Any]]:
    proof = yaml.safe_load((SNAPSHOT / "proof_rule_statements.yaml").read_text(encoding="utf-8"))["tests"]
    by_slug = channels.set_index("slug")
    out: list[dict[str, Any]] = []
    for item in proof:
        cf = item["creator_free"]
        if cf.get("status") != "not runnable":
            continue
        slug = str(item["lead_slug"])
        row = _find_row(te, slug, str(item["strategy"]), "SPY" if "S&P" in str(item["market"]) else "QQQ" if "Nasdaq" in str(item["market"]) else "BTC" if "Bitcoin" in str(item["market"]) else "TQQQ")
        out.append({
            "key": f"proof_{slug}", "group": "proof_v1_not_runnable", "creator": str(by_slug.loc[slug, "channel_name"]),
            "channel_slug": slug, "strategy": str(item["strategy"]), "variant": "", "market": str(item["market"]),
            "timeframe": str(item["timeframe"]), "period": str(item["period"]),
            "their_reported_result": str(row["after_costs"]) if str(row["after_costs"]) not in ("nan", "None") else "not stated",
            "source_url": cf["source_url"], "source_title": cf["source_title"], "source_quote": _norm(cf["quote"]),
            "rule_summary": _norm(cf.get("entry")) + " / " + _norm(cf.get("exit")),
            "claim_id": None, "status": "not runnable (incomplete statement)", "missing": str(cf["missing"]),
            "missing_single": SINGLE_MISSING.get(slug, str(cf["missing"])), "note": "Still not runnable in v2; exact missing piece recorded in v1 and kept here.",
        })
    return out


def _other_not_runnable_entries() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for idx, item in enumerate(OTHER_NOT_RUNNABLE, 1):
        out.append({
            "key": f"other_{idx:02d}", "group": "other_not_runnable", "creator": item["creator"], "channel_slug": "",
            "strategy": item["strategy"], "variant": "", "market": item["market"], "timeframe": item["timeframe"],
            "period": item["period"], "their_reported_result": "see snapshot rows", "source_url": item["source_url"],
            "source_title": item["source_title"], "source_quote": _norm(item["source_quote"]), "rule_summary": _norm(item.get("rule_summary")),
            "claim_id": None, "status": "not runnable", "missing": item["missing"], "missing_single": item["missing_single"], "note": "",
        })
    return out


def _render_doc(rows: list[dict[str, Any]], sample: list[dict[str, Any]], data_missing: list[dict[str, Any]], proof_missing: list[dict[str, Any]], other_missing: list[dict[str, Any]]) -> str:
    n = len(rows)
    agree5 = sum(r["agree_5bp"] == "agree" for r in rows)
    agree2 = sum(r["agree_2bp"] == "agree" for r in rows)
    pct5 = 100.0 * agree5 / n if n else 0.0
    pct2 = 100.0 * agree2 / n if n else 0.0
    lines: list[str] = [
        "# Litmustrade cross-check v2: 21 tests across two engines",
        "",
        f"Snapshot {SNAPSHOT_DATE}. **This is a comparison of two independent engines, not proof that either engine is right.** "
        "litmustrade keeps the exact entry, exit, stop and filter settings behind its numbers in a paid Members report; "
        "we did not buy or access that report, and no number is guessed. Each rule below is taken from a creator's free "
        "public statement (article, video transcript or public code), and the sample list records the source and quote.",
        "",
        "## Sample size and method",
        "",
        f"- **Evaluated: {len(sample)} candidate tests/rules.** Of these, **{n} were runnable and run** through the normal "
        f"batch runner (`scripts/incremental/run_batch.py`) at 5 bp and 2 bp per side. The other {len(sample) - n} are "
        "recorded as not runnable with the exact missing piece in `data/litmustrade/cross_check_v2_sample.yaml`.",
        f"- **The {n} tests run cover 11 creator rules across market variants:** the 8 free-stated Proof rules from v1 "
        "(the 8 v1 tests plus 7 added QQQ market variants; TTF has no QQQ row) and 3 additional public rules each run on "
        "SPY and QQQ (StatOasis `Above SMA200`, Financial Wisdom 10-month moving average, LiberatedStockTrader 200-day SMA).",
        "- **Universe, timeframe and costs are unchanged from the repo:** stored SPY/QQQ/BTC data, normal engine sizing "
        "(fixed risk 1% equity, no leverage), 5 bp and 2 bp cost scenarios, and no change to any label, verdict threshold, fee, "
        "cost, cap or multiple-testing N. No price data were re-fetched.",
        "- **Agreement rule (same as v1):** all 21 litmustrade rows report a positive after-cost result, so a test agrees "
        "when our profit factor is above 1 with at least 20 trades at that cost level; it disagrees when our profit factor "
        "is at or below 1. All 21 runs have at least 20 trades. Results file: `data/litmustrade/cross_check_v2.csv`.",
        "",
        "## Agree rate",
        "",
        f"- **At 5 bp per side: {agree5} of {n} agree ({pct5:.1f}%), {n - agree5} disagree.**",
        f"- **At 2 bp per side: {agree2} of {n} agree ({pct2:.1f}%), {n - agree2} disagree.** "
        "One test (Jonee de Leon on the S&P 500) moves from PF 0.90 at 5 bp to PF 1.05 at 2 bp.",
        "",
        "## Results for every runnable test",
        "",
    ]
    table_rows = []
    for r in rows:
        table_rows.append([
            r["creator"], r["rule"], r["market"], r["their_reported_result"], r["our_claim_id"], r["our_trades"],
            _fmt_num(r["our_pf_5bp"], 4) if float(r["our_pf_5bp"] or 0) < 0.01 else _fmt_num(r["our_pf_5bp"]),
            f"{float(r['our_total_return_5bp']):+.2f}%",
            _fmt_num(r["our_pf_2bp"], 4) if float(r["our_pf_2bp"] or 0) < 0.01 else _fmt_num(r["our_pf_2bp"]),
            f"{float(r['our_total_return_2bp']):+.2f}%", r["agree_5bp"], r["agree_2bp"],
        ])
    lines.append(_md_table(["Creator", "Rule", "Market", "Their result", "Our claim", "Trades", "PF 5 bp", "Return 5 bp", "PF 2 bp", "Return 2 bp", "5 bp", "2 bp"], table_rows))
    lines.extend(["", "## Every disagreeing rule and the reason", ""])
    disagreeing = [r for r in rows if not (r["agree_5bp"] == "agree" and r["agree_2bp"] == "agree")]
    drows = []
    for r in disagreeing:
        drows.append([
            r["creator"], r["rule"], r["market"], r["our_claim_id"], r["their_reported_result"], r["our_trades"],
            _fmt_num(r["our_pf_5bp"], 4) if float(r["our_pf_5bp"] or 0) < 0.01 else _fmt_num(r["our_pf_5bp"]),
            f"{float(r['our_total_return_5bp']):+.2f}%",
            _fmt_num(r["our_pf_2bp"], 4) if float(r["our_pf_2bp"] or 0) < 0.01 else _fmt_num(r["our_pf_2bp"]),
            f"{float(r['our_total_return_2bp']):+.2f}%", r["comparison"], r["reason"],
        ])
    lines.append(_md_table(["Creator", "Rule", "Market", "Our claim", "Their result", "Trades", "PF 5 bp", "Return 5 bp", "PF 2 bp", "Return 2 bp", "Comparison", "One-line reason"], drows))
    lines.extend([
        "",
        "## Findings: causes of disagreement",
        "",
        "Counts below use each test's primary cause at 5 bp; a test can show more than one cause.",
        "",
        "- **Costs / tick size — 2 disagreements (Pursuit of Edge TQQQ; Jonee de Leon S&P 500).** "
        "Pursuit's split-adjusted TQQQ price with the repo's 0.01 tick and 1 tick of slippage makes the PF 0.0037 at 5 bp "
        "and 0.0047 at 2 bp; this is a cost-model interaction, not a changed setting. We leave the TQQQ cost question for Just, "
        "as instructed. Jonee's S&P 500 test is cost-sensitive: PF 0.90 at 5 bp but 1.05 at 2 bp, so it agrees at 2 bp.",
        "- **Entry/exit timing and stop handling — 1 disagreement (Jonee de Leon Nasdaq 100).** "
        "The QQQ variant of the same rule is PF 0.82 at 5 bp and 0.93 at 2 bp with negative total return, while litmustrade "
        "reports +281% compounded. The creator's swing-trail stop and close-below-10-EMA exit are approximated by existing "
        "blocks, and our QQQ run is weaker than our SPY run; this is the most likely engine-side gap.",
        "- **Data source — 0 disagreements as sole cause (1 overlap: Pursuit TQQQ).** "
        "SPY and QQQ use the same stored Yahoo daily bars as v1; the only data-source artifact is the split-adjusted TQQQ "
        "series feeding the tick-size cost above. No price data were re-fetched.",
        "- **Universe — 0 disagreements as sole cause.** All 7 added QQQ variants use the same rule as their SPY/TQQQ base; "
        "6 of 7 agree at 5 bp, and the Jonee QQQ miss is counted under exit/stop handling.",
        "- **Position sizing — 0 disagreements.** All runs keep the existing fixed-risk 1% equity, no-leverage sizing; "
        "litmustrade reports sum of trades, compounded or R multiples, so returns are not directly comparable, only the PF sign.",
        "- **Incomplete statement — 0 disagreements; 39 candidates not run.** Incomplete rules cannot disagree because they "
        "are not run; they are recorded with their exact missing piece below and in `cross_check_v2_sample.yaml`.",
        "",
        "Two same-rule pairs are useful controls: StatOasis `Above SMA200` and LiberatedStockTrader's 200-day rule produce "
        "identical results in our engine on SPY (114 trades, PF 2.78) and QQQ (88 trades, PF 4.74), while litmustrade's two "
        "versions report different trade counts (127/111 vs 111/87). That points to entry/exit timing, universe and provider "
        "data differences between the two engines, not to one magic indicator.",
        "",
        "## Still not runnable from the v1 Proof set: 17 of 17",
        "",
        "Every one of the 17 Proof rules that was not runnable in v1 is still not runnable. Single missing piece for each:",
        "",
    ])
    proof_rows = [[p["creator"], p["strategy"], p["missing_single"]] for p in proof_missing]
    lines.append(_md_table(["Creator", "Test", "Single missing piece"], proof_rows))
    lines.extend([
        "",
        "## Other evaluated candidates that are not runnable",
        "",
        f"- **{len(data_missing)} data-blocked rows** of otherwise public rules: " + "; ".join(f"{d['creator']} {d['strategy']} ({d['market']}): {d['missing_single']}" for d in data_missing) + ".",
        f"- **{len(other_missing)} further public candidates checked** (8 tracked-channel rules with no complete free statement and 10 public creator rules blocked by missing engine blocks or an incomplete/mismatched statement). The full list with source URLs, quotes and exact missing pieces is in `data/litmustrade/cross_check_v2_sample.yaml`.",
        "",
        "## Method notes and limits",
        "",
        "- The rules were applied to the exact litmustrade test market and timeframe where stored data allowed. QQQ variants "
        "apply the same creator rule blocks to QQQ because litmustrade's Nasdaq 100 row applies that ruleset to QQQ; this is "
        "not a new parameter choice.",
        "- Two new public rules use a close-versus-SMA exit: the creator text specifies next-open fills, but the existing "
        "`close_vs_ma_exit` block fills at the signal close. This timing difference is documented in the rule cards and is "
        "a real limitation of the comparison, not a hidden parameter change.",
        "- Financial Wisdom's 10-month rule runs on monthly bars resampled from stored daily SPY/QQQ; the creator states "
        "decisions at the monthly close. The other rules use daily/4h bars from stored data.",
        "- No cost, cap, threshold, verdict label, fee, or multiple-testing N was changed. No price data were re-fetched. "
        "Pursuit TQQQ costs remain untouched for Just.",
        "- **This is a comparison of two engines, not proof that either engine is right.** Agreement on a rule's sign is "
        "evidence that the two implementations broadly agree; disagreement locates a rule, a cost assumption or an "
        "execution detail to inspect.",
        "",
    ])
    return "\n".join(lines)


REASONS = {
    "pursuit_tqqq": "Cost/tick-size artifact: split-adjusted TQQQ with 1 tick of 0.01 slippage costs more than the edge (PF 0.0037 at 5 bp, 0.0047 at 2 bp); left for Just, costs unchanged.",
    "jonee_spy": "Cost-sensitive at 5 bp: PF 0.90 (return -5.24%), flipping to PF 1.05 (return +2.51%) at 2 bp against litmustrade's +284% compounded.",
    "jonee_qqq": "Exit/stop handling plus costs: PF 0.82 at 5 bp and 0.93 at 2 bp (negative total return) against litmustrade's +281% compounded; the trailing-stop/exit timing is the likely gap.",
}
CAUSE = {"pursuit_tqqq": "costs", "jonee_spy": "costs", "jonee_qqq": "entry/exit timing and stop handling"}


def report() -> dict[str, Any]:
    te = pd.read_parquet(TESTS_PATH)
    channels = pd.read_parquet(CHANNELS_PATH)
    runnable = _runnable_entries(te, channels)
    data_missing = _data_unavailable_entries(te, channels)
    proof_missing = _proof_not_runnable_entries(te, channels)
    other_missing = _other_not_runnable_entries()
    sample = runnable + data_missing + proof_missing + other_missing
    payload = {
        "snapshot_date": SNAPSHOT_DATE,
        "description": "Litmustrade cross-check v2 sample. Runnable rows are the tests run through the normal batch runner at 5 bp and 2 bp; other rows are candidates evaluated and recorded with the exact missing piece. No number is guessed.",
        "sample_size_run": len(runnable),
        "sample_size_evaluated": len(sample),
        "tests": sample,
    }
    SAMPLE_PATH.write_text(yaml.safe_dump(payload, sort_keys=False, allow_unicode=True, width=140), encoding="utf-8")

    rows: list[dict[str, Any]] = []
    for entry in runnable:
        key = entry["key"]
        cid = str(entry["claim_id"])
        m = _metrics(cid)
        their = str(entry["their_reported_result"])
        their_pos = not any(x in their.lower() for x in ("not profitable", "unprofitable")) and not their.strip().startswith("-")
        agree5 = m["trades"] >= MIN_TRADES and m["pf5"] is not None and (float(m["pf5"]) > 1) == their_pos
        agree2 = m["trades"] >= MIN_TRADES and m["pf2"] is not None and (float(m["pf2"]) > 1) == their_pos
        if agree5 and agree2:
            comp = "agree"
        elif not agree5 and not agree2:
            comp = "disagree"
        else:
            comp = "disagree at 5 bp; agree at 2 bp" if not agree5 else "agree at 5 bp; disagree at 2 bp"
        reason = REASONS.get(key, "") if not (agree5 and agree2) else ""
        rows.append({
            "key": key,
            "creator": entry["creator"],
            "rule": entry["strategy"] + (" (QQQ variant)" if entry["variant"] else ""),
            "market": entry["market"],
            "timeframe": entry["timeframe"],
            "their_reported_result": their,
            "our_claim_id": cid,
            "our_trades": m["trades"],
            "our_pf_5bp": round(float(m["pf5"]), 6) if m["pf5"] is not None else "",
            "our_total_return_5bp": round(float(m["r5"]), 4) if m["r5"] is not None else "",
            "our_pf_2bp": round(float(m["pf2"]), 6) if m["pf2"] is not None else "",
            "our_total_return_2bp": round(float(m["r2"]), 4) if m["r2"] is not None else "",
            "agree_5bp": "agree" if agree5 else "disagree",
            "agree_2bp": "agree" if agree2 else "disagree",
            "comparison": comp,
            "reason": reason,
            "source_url": entry["source_url"],
            "source_title": entry["source_title"],
            "source_quote": entry["source_quote"],
            "rule_summary": entry["rule_summary"],
            "period": entry["period"],
            "m": m,
        })
    fields = ["creator", "rule", "market", "timeframe", "their_reported_result", "our_claim_id", "our_trades", "our_pf_5bp", "our_total_return_5bp", "our_pf_2bp", "our_total_return_2bp", "agree_5bp", "agree_2bp", "comparison", "reason"]
    with CSV_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    doc = _render_doc(rows, sample, data_missing, proof_missing, other_missing)
    DOC_PATH.write_text(doc, encoding="utf-8")
    return {"runnable": len(rows), "sample": len(sample), "agree5": sum(r["agree_5bp"] == "agree" for r in rows), "agree2": sum(r["agree_2bp"] == "agree" for r in rows), "disagree": [r["key"] for r in rows if not (r["agree_5bp"] == "agree" and r["agree_2bp"] == "agree")]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "report"))
    args = parser.parse_args()
    if args.stage == "prepare":
        ids = prepare()
        print(json.dumps(ids, indent=2, ensure_ascii=False))
        return 0
    print(json.dumps(report(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
