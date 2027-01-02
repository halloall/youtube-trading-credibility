#!/usr/bin/env python3
"""Build the non-clear claim list, site page and zstd-17 Parquet index.

Also records the dated frame-review readings in the matching blocked spec
notes (one row per claim). Frame images themselves stay outside git.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from claims.non_clear import build_non_clear_outputs  # noqa: E402

GENERATED_ON = "2027-01-02"

VIDEO_KH = "https://www.youtube.com/watch?v=KHlttie44A0"
VIDEO_MD = "https://www.youtube.com/watch?v=MD1Ts09dkYs"
VIDEO_2L = "https://www.youtube.com/watch?v=2L88yH3LKcs"
VIDEO_L0 = "https://www.youtube.com/watch?v=l0j1irTKIUw"
VIDEO_TK = "https://www.youtube.com/watch?v=TksyFwpNQ1g"
VIDEO_YQ = "https://www.youtube.com/watch?v=yQplEJEKBJk"
VIDEO_S9 = "https://www.youtube.com/watch?v=S9TOMd5h7uY"
VIDEO_8X = "https://www.youtube.com/watch?v=8xEw0IlH5O8"
VIDEO_LD = "https://www.youtube.com/watch?v=LdxTmGDplm4"
VIDEO_71 = "https://www.youtube.com/watch?v=71ZqpbXvN9E"
VIDEO_PI = "https://www.youtube.com/watch?v=pIc7mHp7kUk"
BLOG_FOREX = "https://chartmini.com/blog/forex-trading-strategies-beginners"
BLOG_ETF = "https://chartmini.com/blog/etf-trading-exchange-traded-funds-guide"
BLOG_PRACTICE = "https://chartmini.com/blog/how-to-practice-trading-with-historical-charts"
TG_PAT = "https://t.me/tradewithpatfree/2035"

NO_VIDEO = "No video frame: public blog page has no embedded video."
NO_DOWNLOAD = "No frame: low-res download did not finish through the free proxy."
NO_FRAMES_TIMESTAMP = "transcript untimed; no frames cut"

ROWS = [
    # The 11 Too-little blocked specs first.
    {
        "claim_id": "aaa1f0e18e509eea",
        "channel": "Financial Wisdom",
        "video_link": VIDEO_KH,
        "timestamp": "18:12–18:46",
        "what_is_missing": "Chart timeframe and numeric five-minute breakout level / entry trigger",
        "what_frame_showed": "MRVL example chart with Entry arrow, +67% callout and green/red annotations; title, axis and breakout level unreadable at 144p; no exact reading.",
        "status": "frame_unreadable",
    },
    {
        "claim_id": "fb8c15a17904ee0f",
        "channel": "Financial Wisdom",
        "video_link": VIDEO_KH,
        "timestamp": "18:12–18:46",
        "what_is_missing": "Numeric five-minute breakout level and stabilized-near-9-EMA entry trigger",
        "what_frame_showed": "MRVL example chart with Entry arrow, +67% callout and green/red annotations; title, axis and breakout level unreadable at 144p; no exact reading.",
        "status": "frame_unreadable",
    },
    {
        "claim_id": "580589a7dfcb1b44",
        "channel": "The Inner Circle Trader",
        "video_link": VIDEO_MD,
        "timestamp": "42:49–44:01",
        "what_is_missing": "Chart timeframe and numeric entry, stop and target levels (green-shaded imbalance high)",
        "what_frame_showed": "Intraday chart with green-shaded imbalance/gap and orange order-block and position boxes; axis and title unreadable at 144p; no exact reading.",
        "status": "frame_unreadable",
    },
    {
        "claim_id": "73e9d41f62ddd389",
        "channel": "The Inner Circle Trader",
        "video_link": VIDEO_MD,
        "timestamp": "42:49–44:01",
        "what_is_missing": "Chart timeframe and repeatable entry, stop and target levels",
        "what_frame_showed": "Intraday chart with green-shaded imbalance/gap and orange order-block and position boxes; axis and title unreadable at 144p; no exact reading.",
        "status": "frame_unreadable",
    },
    {
        "claim_id": "775eef2485eeb021",
        "channel": "The Inner Circle Trader",
        "video_link": VIDEO_2L,
        "timestamp": "28:23–28:33",
        "what_is_missing": "Chart timeframe and numeric level; repeatable entry, stop and exit",
        "what_frame_showed": "Intraday/daily chart with red shaded rectangle and horizontal levels; title and axis unreadable at 144p; no exact reading.",
        "status": "frame_unreadable",
    },
    {
        "claim_id": "c1b5c8050ffccf71",
        "channel": "Trade with Pat",
        "video_link": TG_PAT,
        "timestamp": "image (no video timestamp)",
        "what_is_missing": "Stored EURAUD 15-minute bars: chart header resolves timeframe to 15m",
        "what_frame_showed": "Telegram chart photo header clearly reads EURAUD, 15 · FOREXCOM; entry 1.65160, stop 1.64611 and target 1.65707 are in the claim.",
        "status": "frame_clear_data_missing",
    },
    {
        "claim_id": "0a40d9d2b2e36534",
        "channel": "已泰",
        "video_link": BLOG_FOREX,
        "timestamp": "—",
        "what_is_missing": "Repeatable entry, stop, target and unresolved timeframe/options",
        "what_frame_showed": NO_VIDEO,
        "status": "no_video_source",
    },
    {
        "claim_id": "1685cf36fe43c450",
        "channel": "已泰",
        "video_link": BLOG_ETF,
        "timestamp": "—",
        "what_is_missing": "QQQ entry, hedge ratio, stop and target; complete sector universe and SQQQ bars",
        "what_frame_showed": NO_VIDEO,
        "status": "no_video_source",
    },
    {
        "claim_id": "656a5c6645cfa930",
        "channel": "已泰",
        "video_link": BLOG_FOREX,
        "timestamp": "—",
        "what_is_missing": "Resolved 20-EMA pullback options (swings/pips/trigger/exit) and missing blocks",
        "what_frame_showed": NO_VIDEO,
        "status": "no_video_source",
    },
    {
        "claim_id": "9d3c02db643496d5",
        "channel": "已泰",
        "video_link": BLOG_ETF,
        "timestamp": "—",
        "what_is_missing": "Objective trend-day definition and fixed 9-EMA or 21-EMA pullback entry",
        "what_frame_showed": NO_VIDEO,
        "status": "no_video_source",
    },
    {
        "claim_id": "efd22f7a0fe6a899",
        "channel": "已泰",
        "video_link": BLOG_PRACTICE,
        "timestamp": "—",
        "what_is_missing": "Repeatable rule and asset for replay example; quantified uptrend and pin bar",
        "what_frame_showed": NO_VIDEO,
        "status": "no_video_source",
    },
    # Other blocked specs whose gap is a number/timeframe a chart could show.
    {
        "claim_id": "019f11cf75bc2bfb",
        "channel": "The Rumers",
        "video_link": VIDEO_L0,
        "timestamp": "11:29–13:32",
        "what_is_missing": "Chart timeframe and executable entry trigger / numeric stop rule",
        "what_frame_showed": "Dark TradingView chart with red/blue candles, blue 9-EMA line and a position tool; title, timeframe and axis unreadable at 144p; no exact reading.",
        "status": "frame_unreadable",
    },
    {
        "claim_id": "31bdaa43a8acdbaf",
        "channel": "The Rumers",
        "video_link": VIDEO_L0,
        "timestamp": "11:29–13:32",
        "what_is_missing": "Chart timeframe and executable entry trigger / numeric stop rule",
        "what_frame_showed": "Dark TradingView chart with red/blue candles, blue 9-EMA line and a position tool; title, timeframe and axis unreadable at 144p; no exact reading.",
        "status": "frame_unreadable",
    },
    {
        "claim_id": "48ea91169b62dd9a",
        "channel": "The Rumers",
        "video_link": VIDEO_L0,
        "timestamp": "13:05–13:32",
        "what_is_missing": "Chart timeframe and numeric entry/stop rule (transcript says 5 minutes; frame title unreadable)",
        "what_frame_showed": "Dark TradingView chart with blue/red candles, blue moving-average line and position tool; title, timeframe and axis unreadable at 144p; no exact reading.",
        "status": "frame_unreadable",
    },
    {
        "claim_id": "538ead36075ff718",
        "channel": "The Rumers",
        "video_link": VIDEO_L0,
        "timestamp": "11:29–13:32",
        "what_is_missing": "Chart timeframe and executable entry trigger / numeric stop rule",
        "what_frame_showed": "Dark TradingView chart with red/blue candles, blue 9-EMA line and a position tool; title, timeframe and axis unreadable at 144p; no exact reading.",
        "status": "frame_unreadable",
    },
    {
        "claim_id": "5d9cc4dbed92f7bf",
        "channel": "The Rumers",
        "video_link": VIDEO_L0,
        "timestamp": "11:29–13:32",
        "what_is_missing": "Chart timeframe and executable entry trigger / numeric stop rule",
        "what_frame_showed": "Dark TradingView chart with red/blue candles, blue 9-EMA line and a position tool; title, timeframe and axis unreadable at 144p; no exact reading.",
        "status": "frame_unreadable",
    },
    {
        "claim_id": "12347f0f41fb8cd8",
        "channel": "The Rumers",
        "video_link": VIDEO_TK,
        "timestamp": "02:35–02:55, 14:20–15:31",
        "what_is_missing": "Numeric RSI period (standard settings) and numeric stop/target levels",
        "what_frame_showed": "Light TradingView ES chart with RSI pane; indicator search dialog at 02:35–02:55; red trade/stop lines and arrow at 14:20–15:31; chart title/axis unreadable at 144p; no exact reading.",
        "status": "frame_partly_readable",
    },
    {
        "claim_id": "b0edc5923d4820c4",
        "channel": "投机实验室",
        "video_link": VIDEO_YQ,
        "timestamp": "04:13–05:26",
        "what_is_missing": "Pivot Points P/S1/R1 numeric values or engine block; fixed stop rule",
        "what_frame_showed": "Slides read Tradingview指标说明 / Instructions for use; BTC/USD chart with PivotPoints Standard settings dialog and horizontal pivot lines; red/cyan short box at 05:26; settings/axis unreadable at 144p; no numeric levels.",
        "status": "frame_partly_readable",
    },
    {
        "claim_id": "e7ae0bab3518585e",
        "channel": "投机实验室",
        "video_link": VIDEO_YQ,
        "timestamp": "04:13–05:26",
        "what_is_missing": "Exact order-block definition, entry confirmation, stop buffer and numeric target",
        "what_frame_showed": "BTC/USD chart titled BTC/USD 图表 with PivotPoints Standard settings dialog, horizontal pivot lines and a red/cyan position box; axis and order-block labels unreadable at 144p; no numeric levels.",
        "status": "frame_partly_readable",
    },
    {
        "claim_id": "1b1af4bfa1be32fb",
        "channel": "The Rumers",
        "video_link": VIDEO_S9,
        "timestamp": "00:24–02:40",
        "what_is_missing": "Asset, chart timeframe and repeatable entry trigger",
        "what_frame_showed": "Diagram at 02:08 clearly reads 5 minutes and 1 hour; presenter/menu and dark charts with lines/arrows have unreadable titles and axis; no exact price levels.",
        "status": "frame_partly_readable",
    },
    {
        "claim_id": "3dac300833062768",
        "channel": "The Rumers",
        "video_link": VIDEO_S9,
        "timestamp": "09:25–09:50, 10:05–12:02",
        "what_is_missing": "Target rule, defined red-candle identifiers and numeric stop/target",
        "what_frame_showed": "Light diagrams read ENTRY, STOP LOSS and SHORT ENTRY; dark charts with horizontal lines, circles and arrows have unreadable titles and axis at 144p; no exact price levels.",
        "status": "frame_partly_readable",
    },
    {
        "claim_id": "faeed49f5ecc3643",
        "channel": "The Rumers",
        "video_link": VIDEO_S9,
        "timestamp": "02:08, 10:05–12:02",
        "what_is_missing": "Asset and numeric stop/target for the re-entry rule",
        "what_frame_showed": "Diagram reads 5 minutes and 1 hour; dark charts with candles, horizontal lines, circles and arrows; chart title and axis unreadable at 144p; no exact price levels.",
        "status": "frame_partly_readable",
    },
    {
        "claim_id": "6bcc23ad2e3b959c",
        "channel": "投机实验室",
        "video_link": VIDEO_8X,
        "timestamp": "02:08–02:35, 06:28–06:36",
        "what_is_missing": "Entry base/breakout trigger and price stop level for TSLA weekly (frame gives 20-session ADR and 1x ADR cap)",
        "what_frame_showed": "Readable slides: average daily range in % over past 20 sessions; setup step 1-3 months, 30-100%+; chart labels 5分钟的高点, 开盘区间高点（1分钟）, 1 倍 ADR; chart axis/title unreadable at 144p.",
        "status": "frame_partly_readable",
    },
    {
        "claim_id": "12db3a92b4b0e410",
        "channel": "投机实验室",
        "video_link": VIDEO_LD,
        "timestamp": "01:26–07:01",
        "what_is_missing": "Asset or timeframe (chart title/axis unreadable); one-example prices only",
        "what_frame_showed": "Dark charts with shaded zones and dashed lines; trade panel at 05:44 reads P&L: $145 and 28,589.31 / 28,587.50; chart title, axis and other level tags unreadable at 144p.",
        "status": "frame_partly_readable",
    },
    {
        "claim_id": "7e9213ab4b02c5cd",
        "channel": "投机实验室",
        "video_link": VIDEO_LD,
        "timestamp": "03:20–07:01",
        "what_is_missing": "Asset/venue, numeric sweep trigger or lookback, fixed liquidity-pool target and partial exit",
        "what_frame_showed": "Dark charts with shaded zones and horizontal levels; trade panel at 05:44 reads P&L: $145 and 28,589.31 / 28,587.50; chart title, axis and level tags unreadable at 144p.",
        "status": "frame_partly_readable",
    },
    {
        "claim_id": "d9f1c8a98381c4ac",
        "channel": "投机实验室",
        "video_link": VIDEO_LD,
        "timestamp": "05:44–07:01",
        "what_is_missing": "Repeatable asset, side, entry, stop and target (retrospective example only)",
        "what_frame_showed": "Dark charts with shaded zones; trade panel at 05:44 reads P&L: $145 and 28,589.31 / 28,587.50; chart title and axis unreadable at 144p; example only.",
        "status": "frame_partly_readable",
    },
    {
        "claim_id": "075f5b1c6a06b2ba",
        "channel": "罗尼交易指南",
        "video_link": VIDEO_71,
        "timestamp": NO_FRAMES_TIMESTAMP,
        "what_is_missing": "Numeric Fibonacci 50%/61.8% levels and stop/target prices; Fibonacci entry block",
        "what_frame_showed": NO_DOWNLOAD,
        "status": "video_not_downloaded",
    },
    {
        "claim_id": "7fbcd28d7060e30e",
        "channel": "罗尼交易指南",
        "video_link": VIDEO_71,
        "timestamp": NO_FRAMES_TIMESTAMP,
        "what_is_missing": "Numeric support/resistance flip levels, entry trigger, stop and target",
        "what_frame_showed": NO_DOWNLOAD,
        "status": "video_not_downloaded",
    },
    {
        "claim_id": "8cc20ee4a5e2223e",
        "channel": "罗尼交易指南",
        "video_link": VIDEO_71,
        "timestamp": NO_FRAMES_TIMESTAMP,
        "what_is_missing": "Numeric Fibonacci 50%/61.8% levels and stop/target prices; Fibonacci entry block",
        "what_frame_showed": NO_DOWNLOAD,
        "status": "video_not_downloaded",
    },
    {
        "claim_id": "0665fe0baeeda459",
        "channel": "罗尼交易指南",
        "video_link": VIDEO_PI,
        "timestamp": NO_FRAMES_TIMESTAMP,
        "what_is_missing": "Numeric gold resistance/trendline short entry, stop and target",
        "what_frame_showed": NO_DOWNLOAD,
        "status": "video_not_downloaded",
    },
    {
        "claim_id": "15a0e1be6d4ee4e7",
        "channel": "罗尼交易指南",
        "video_link": VIDEO_PI,
        "timestamp": NO_FRAMES_TIMESTAMP,
        "what_is_missing": "ETH 4h direction, entry trigger, stop and exit",
        "what_frame_showed": NO_DOWNLOAD,
        "status": "video_not_downloaded",
    },
    {
        "claim_id": "71a036839ceda9d3",
        "channel": "罗尼交易指南",
        "video_link": VIDEO_PI,
        "timestamp": NO_FRAMES_TIMESTAMP,
        "what_is_missing": "BTC 4h numeric entry trigger, stop and target",
        "what_frame_showed": NO_DOWNLOAD,
        "status": "video_not_downloaded",
    },
    {
        "claim_id": "828481f65ad47b1b",
        "channel": "罗尼交易指南",
        "video_link": VIDEO_PI,
        "timestamp": NO_FRAMES_TIMESTAMP,
        "what_is_missing": "ETH weekly direction, entry, stop and exit",
        "what_frame_showed": NO_DOWNLOAD,
        "status": "video_not_downloaded",
    },
    {
        "claim_id": "8e845fcbc489dd7e",
        "channel": "罗尼交易指南",
        "video_link": VIDEO_PI,
        "timestamp": NO_FRAMES_TIMESTAMP,
        "what_is_missing": "Single BTC direction and numeric entry trigger, stop and target",
        "what_frame_showed": NO_DOWNLOAD,
        "status": "video_not_downloaded",
    },
    {
        "claim_id": "b6c033757dba3b7f",
        "channel": "罗尼交易指南",
        "video_link": VIDEO_PI,
        "timestamp": NO_FRAMES_TIMESTAMP,
        "what_is_missing": "Weekly chart basis and numeric entry trigger, stop and target",
        "what_frame_showed": NO_DOWNLOAD,
        "status": "video_not_downloaded",
    },
]

FRAME_NOTES = {
    "aaa1f0e18e509eea": "Frame review 2027-01-02: video KHlttie44A0; frames at 1092, 1104, 1110, 1114, 1118, 1126s (18:12-18:46); frame showed the MRVL example chart with Entry arrow, +67% callout and green/red annotations; title, axis and breakout level unreadable at 144p; exact reading: none readable.",
    "fb8c15a17904ee0f": "Frame review 2027-01-02: video KHlttie44A0; frames at 1092, 1104, 1110, 1114, 1118, 1126s (18:12-18:46); frame showed the MRVL example chart with Entry arrow, +67% callout and green/red annotations; title, axis and breakout level unreadable at 144p; exact reading: none readable.",
    "580589a7dfcb1b44": "Frame review 2027-01-02: video MD1Ts09dkYs; frames at 2569, 2576, 2582, 2589, 2607, 2615, 2623, 2641s (42:49-44:01); frame showed intraday chart with green-shaded imbalance/gap and orange order-block and position boxes; axis and title unreadable at 144p; exact reading: none readable.",
    "73e9d41f62ddd389": "Frame review 2027-01-02: video MD1Ts09dkYs; frames at 2569, 2576, 2582, 2589, 2607, 2615, 2623, 2641s (42:49-44:01); frame showed intraday chart with green-shaded imbalance/gap and orange order-block and position boxes; axis and title unreadable at 144p; exact reading: none readable.",
    "775eef2485eeb021": "Frame review 2027-01-02: video 2L88yH3LKcs; frames at 1703, 1707, 1710, 1713s (28:23-28:33); frame showed intraday/daily chart with red shaded rectangle and horizontal levels; title and axis unreadable at 144p; exact reading: none readable.",
    "c1b5c8050ffccf71": "Frame review 2027-01-02: Telegram chart photo in post https://t.me/tradewithpatfree/2035 (no video timestamp); frame showed EURAUD chart; header clearly reads \"EURAUD, 15 · FOREXCOM\"; exact reading: 15-minute timeframe (stored EURAUD bars are daily only, no 15-minute bars).",
    "0a40d9d2b2e36534": "Frame review 2027-01-02: no video source; public blog page https://chartmini.com/blog/forex-trading-strategies-beginners has no embedded video; no frame to read.",
    "1685cf36fe43c450": "Frame review 2027-01-02: no video source; public blog page https://chartmini.com/blog/etf-trading-exchange-traded-funds-guide has no embedded video; no frame to read.",
    "656a5c6645cfa930": "Frame review 2027-01-02: no video source; public blog page https://chartmini.com/blog/forex-trading-strategies-beginners has no embedded video; no frame to read.",
    "9d3c02db643496d5": "Frame review 2027-01-02: no video source; public blog page https://chartmini.com/blog/etf-trading-exchange-traded-funds-guide has no embedded video; no frame to read.",
    "efd22f7a0fe6a899": "Frame review 2027-01-02: no video source; public blog page https://chartmini.com/blog/how-to-practice-trading-with-historical-charts has no embedded video; no frame to read.",
    "019f11cf75bc2bfb": "Frame review 2027-01-02: video l0j1irTKIUw; frames at 689, 785, 787, 812s (11:29-13:32); frame showed dark TradingView chart with red/blue candles, blue 9-EMA line and position tool; title, timeframe and axis unreadable at 144p; exact reading: none readable.",
    "31bdaa43a8acdbaf": "Frame review 2027-01-02: video l0j1irTKIUw; frames at 689, 785, 787, 812s (11:29-13:32); frame showed dark TradingView chart with red/blue candles, blue 9-EMA line and position tool; title, timeframe and axis unreadable at 144p; exact reading: none readable.",
    "48ea91169b62dd9a": "Frame review 2027-01-02: video l0j1irTKIUw; frames at 689, 785, 787, 812s (11:29-13:32); frame showed dark TradingView chart with blue/red candles, blue moving-average line and position tool; title, timeframe and axis unreadable at 144p; exact reading: none readable (transcript says 5 minutes; frame did not confirm it).",
    "538ead36075ff718": "Frame review 2027-01-02: video l0j1irTKIUw; frames at 689, 785, 787, 812s (11:29-13:32); frame showed dark TradingView chart with red/blue candles, blue 9-EMA line and position tool; title, timeframe and axis unreadable at 144p; exact reading: none readable.",
    "5d9cc4dbed92f7bf": "Frame review 2027-01-02: video l0j1irTKIUw; frames at 689, 785, 787, 812s (11:29-13:32); frame showed dark TradingView chart with red/blue candles, blue 9-EMA line and position tool; title, timeframe and axis unreadable at 144p; exact reading: none readable.",
    "12347f0f41fb8cd8": "Frame review 2027-01-02: video TksyFwpNQ1g; frames at 158, 165, 860, 867, 907, 914, 923, 931s (02:38-15:31); frame showed light TradingView ES chart with RSI pane; indicator search dialog at 158-165 with readable text \"Indicators, metrics, and strategies\"; red horizontal trade/stop lines and red arrow at 907-931; chart title, timeframe, RSI period and axis unreadable at 144p; exact reading: dialog text only, no numeric period or price level.",
    "b0edc5923d4820c4": "Frame review 2027-01-02: video yQplEJEKBJk; frames at 253, 260, 283, 292, 303, 310, 320, 326s (04:13-05:26); frame showed readable slides \"Tradingview指标说明\" and \"Instructions for use\"; dark BTC/USD chart titled \"BTC/USD 图表\" with PivotPoints Standard settings dialog and horizontal pivot lines; red/cyan short box at 326; settings and right-axis prices too small at 144p; exact reading: slide/chart titles only, no numeric P/S1/R1 levels.",
    "e7ae0bab3518585e": "Frame review 2027-01-02: video yQplEJEKBJk; frames at 253, 260, 283, 292, 303, 310, 320, 326s (04:13-05:26); frame showed BTC/USD chart titled \"BTC/USD 图表\" with PivotPoints Standard settings dialog, horizontal pivot lines and a red/cyan position box at 326; right-axis prices and order-block details unreadable at 144p; exact reading: chart title \"BTC/USD 图表\", no numeric target or stop buffer.",
    "1b1af4bfa1be32fb": "Frame review 2027-01-02: video S9TOMd5h7uY; frames at 24, 30, 100, 128, 160s (00:24-02:40); menu frames unreadable; diagram at 128 clearly reads \"5 minutes\" and \"1 hour\"; dark charts at 160 have horizontal lines and arrows but unreadable titles/axis at 144p; exact reading: \"5 minutes\", \"1 hour\" only, no asset or numeric entry trigger.",
    "3dac300833062768": "Frame review 2027-01-02: video S9TOMd5h7uY; frames at 565, 575, 605, 665, 722s (09:25-12:02); light diagrams at 575 read \"ENTRY\", \"STOP LOSS\", \"SHORT ENTRY\"; dark charts have horizontal lines, circles and arrows; titles, axis and target labels unreadable at 144p; exact reading: diagram labels only, no numeric stop or target.",
    "faeed49f5ecc3643": "Frame review 2027-01-02: video S9TOMd5h7uY; frames at 128, 512, 575, 605, 665, 722s (02:08-12:02); diagram at 128 reads \"5 minutes\" and \"1 hour\"; light diagrams read \"ENTRY\", \"STOP LOSS\", \"SHORT ENTRY\"; dark charts have unreadable titles/axis at 144p; exact reading: those labels only, no asset or numeric stop/target.",
    "6bcc23ad2e3b959c": "Frame review 2027-01-02: video 8xEw0IlH5O8; frames at 128, 142, 155, 388, 396s (02:08-06:36); readable slides state \"average daily range in % over the past 20 sessions\", setup step \"1-3 months\", \"30-100%+\"; chart labels read \"5分钟的高点\", \"开盘区间高点（1分钟）\", \"1 倍 ADR\"; chart title and price axis unreadable at 144p; exact reading: those texts only, still no entry base/breakout trigger or price stop level.",
    "12db3a92b4b0e410": "Frame review 2027-01-02: video LdxTmGDplm4; frames at 86, 98, 112, 123, 200, 209, 312, 331, 344, 380, 397, 412, 421s (01:26-07:01); dark charts with shaded zones/dashed lines; subtitle at 123 reads \"在百分之二十五 五十 七十五各画一条线\"; trade panel at 344 reads \"P&L: $145\", \"28,589.31\" and \"28,587.50\"; chart title, axis and level tags unreadable at 144p; exact reading: subtitle and trade-panel numbers only, example not repeatable rule.",
    "7e9213ab4b02c5cd": "Frame review 2027-01-02: video LdxTmGDplm4; frames at 200, 209, 312, 331, 344, 380, 397, 412, 421s (03:20-07:01); dark charts with shaded zones and levels; trade panel at 344 reads \"P&L: $145\", \"28,589.31\" and \"28,587.50\"; chart title, axis and level tags unreadable at 144p; exact reading: trade-panel numbers only, no sweep trigger/lookback or fixed target.",
    "d9f1c8a98381c4ac": "Frame review 2027-01-02: video LdxTmGDplm4; frames at 344, 380, 397, 412, 421s (05:44-07:01); dark charts with shaded zones; trade panel at 344 reads \"P&L: $145\", \"28,589.31\" and \"28,587.50\"; chart title and axis unreadable at 144p; exact reading: trade-panel numbers only, retrospective example with no repeatable rule.",
    "075f5b1c6a06b2ba": "Frame review 2027-01-02: video 71ZqpbXvN9E; low-res download did not finish through the free proxy and the transcript has no timed segments; no frames cut or read.",
    "7fbcd28d7060e30e": "Frame review 2027-01-02: video 71ZqpbXvN9E; low-res download did not finish through the free proxy and the transcript has no timed segments; no frames cut or read.",
    "8cc20ee4a5e2223e": "Frame review 2027-01-02: video 71ZqpbXvN9E; low-res download did not finish through the free proxy and the transcript has no timed segments; no frames cut or read.",
    "0665fe0baeeda459": "Frame review 2027-01-02: video pIc7mHp7kUk; low-res download did not finish through the free proxy and the transcript has no timed segments; no frames cut or read.",
    "15a0e1be6d4ee4e7": "Frame review 2027-01-02: video pIc7mHp7kUk; low-res download did not finish through the free proxy and the transcript has no timed segments; no frames cut or read.",
    "71a036839ceda9d3": "Frame review 2027-01-02: video pIc7mHp7kUk; low-res download did not finish through the free proxy and the transcript has no timed segments; no frames cut or read.",
    "828481f65ad47b1b": "Frame review 2027-01-02: video pIc7mHp7kUk; low-res download did not finish through the free proxy and the transcript has no timed segments; no frames cut or read.",
    "8e845fcbc489dd7e": "Frame review 2027-01-02: video pIc7mHp7kUk; low-res download did not finish through the free proxy and the transcript has no timed segments; no frames cut or read.",
    "b6c033757dba3b7f": "Frame review 2027-01-02: video pIc7mHp7kUk; low-res download did not finish through the free proxy and the transcript has no timed segments; no frames cut or read.",
}


ROUND1_PREFIX = "Frame review 2027-01-02:"
ROUND2_PREFIX = "Frame review round 2 2027-01-02:"


def _mmss(seconds: int) -> str:
    return f"{int(seconds) // 60:02d}:{int(seconds) % 60:02d}"


def load_round2(root: Path) -> tuple[list[dict], dict[str, str]]:
    """Load round-2 frame readings and build non-clear rows plus spec notes."""
    path = root / "data" / "claims" / "frame_review_round2.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    rows: list[dict] = []
    notes: dict[str, str] = {}
    for claim in data.get("claims") or []:
        claim_id = str(claim["claim_id"])
        source_id = str(claim["source_id"])
        times = sorted({int(t) for t in claim.get("timestamps") or []})
        if not times:
            raise SystemExit(f"round-2 claim {claim_id} has no frame timestamps")
        lo, hi = times[0], times[-1]
        show = str(claim.get("what_frame_showed") or "").strip()
        reason = str(claim.get("still_unclear_reason") or "").strip()
        showed = show + (f" Still not clear: {reason}" if reason else "")
        rows.append(
            {
                "claim_id": claim_id,
                "channel": claim["channel"],
                "video_link": f"https://www.youtube.com/watch?v={source_id}",
                "timestamp": f"{_mmss(lo)}–{_mmss(hi)} (frames at {lo}–{hi}s)",
                "what_is_missing": claim["what_is_missing"],
                "what_frame_showed": showed,
                "status": claim["status"],
            }
        )
        exact = "; ".join(str(item) for item in (claim.get("exact_readings") or [])) or "none readable"
        times_text = ", ".join(str(t) for t in times)
        note = (
            f"{ROUND2_PREFIX} video {source_id}; frames at {times_text}s "
            f"({_mmss(lo)}-{_mmss(hi)}); frame showed: {show} "
            f"Exact reading: {exact}. Still not clear: {reason}"
        )
        notes[claim_id] = note.strip()
    return rows, notes


def update_spec_note(path: Path, note: str, marker: str = ROUND1_PREFIX) -> bool:
    """Append one YAML note to a spec without reformatting existing content."""
    text = path.read_text(encoding="utf-8")
    if note in text or marker in text:
        return False
    lines = text.splitlines()
    notes_start = next((i for i, line in enumerate(lines) if line.startswith("notes:")), None)
    if notes_start is None:
        lines.extend(["notes:", "- " + json.dumps(note, ensure_ascii=False)])
    elif notes_start == len(lines) - 1 or all(
        lines[i].startswith((" ", "\t")) or lines[i].startswith("- ") or not lines[i].strip()
        for i in range(notes_start + 1, len(lines))
    ):
        while lines and not lines[-1].strip():
            lines.pop()
        list_indent = ""
        for line in lines[notes_start + 1 :]:
            if line.startswith(("- ", " ")):
                list_indent = line[: len(line) - len(line.lstrip())]
                break
        lines.append(list_indent + "- " + json.dumps(note, ensure_ascii=False))
    else:
        insert_at = len(lines)
        for i in range(notes_start + 1, len(lines)):
            line = lines[i]
            if line and not line.startswith((" ", "\t")) and not line.startswith("- ") and ":" in line:
                insert_at = i
                break
        indent = ""
        for i in range(notes_start + 1, insert_at):
            if lines[i].startswith(("- ", " ")):
                indent = lines[i][: len(lines[i]) - len(lines[i].lstrip())]
                break
        lines.insert(insert_at, indent + "- " + json.dumps(note, ensure_ascii=False))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return True


def update_c1b5_spec(path: Path) -> None:
    """Record the clear 15-minute header reading; spec stays blocked on data."""
    text = path.read_text(encoding="utf-8")
    if "frame_clear_data_missing" in text or "15-minute bars" in text:
        return
    text = text.replace("timeframe: null", "timeframe: 15m", 1)
    text = text.replace("blocker: rule", "blocker: data\nneeded_data: EURAUD 15-minute OHLCV bars", 1)
    reason = (
        "2027-01-02: Telegram chart photo header clearly reads \"EURAUD, 15 · FOREXCOM\" "
        "(fifteen-minute timeframe), so the missing timeframe is resolved; stated entry 1.65160, "
        "stop 1.64611 and target 1.65707 map to existing absolute_price_* blocks, but stored "
        "EURAUD data is daily only and has no fifteen-minute bars, so the spec stays blocked on data."
    )
    text = re.sub(
        r"blocked_reason: '[^']*'",
        "blocked_reason: " + json.dumps(reason, ensure_ascii=False),
        text,
        count=1,
        flags=re.DOTALL,
    )
    path.write_text(text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build non-clear list outputs and record spec frame notes.")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--skip-spec-notes", action="store_true")
    args = parser.parse_args(argv)
    root = Path(args.root)
    round2_rows, round2_notes = load_round2(root)
    if not args.skip_spec_notes:
        update_c1b5_spec(root / "specs" / "c1b5c8050ffccf71.yaml")
        for claim_id, note in FRAME_NOTES.items():
            spec_path = root / "specs" / f"{claim_id}.yaml"
            if not spec_path.is_file():
                raise SystemExit(f"missing spec for {claim_id}: {spec_path}")
            update_spec_note(spec_path, note, marker=ROUND1_PREFIX)
        for claim_id, note in round2_notes.items():
            spec_path = root / "specs" / f"{claim_id}.yaml"
            if not spec_path.is_file():
                raise SystemExit(f"missing spec for {claim_id}: {spec_path}")
            update_spec_note(spec_path, note, marker=ROUND2_PREFIX)
    result = build_non_clear_outputs(root, ROWS + round2_rows, generated_on=GENERATED_ON)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
