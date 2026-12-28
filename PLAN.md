# Plan: YouTube trading creator credibility tracker

## Goal

Separate credible YouTube stock and trading creators from unreliable ones, using data instead of opinion.

## What we build

1. **Market database**
   - Daily OHLCV for US stocks (S&P 500 + Nasdaq 100 members and any ticker mentioned by tracked creators).
   - 5-minute bars for SPY (S&P 500 proxy), QQQ (Nasdaq 100 proxy) and BTC-USD, with longer history where possible. 1-minute where available.
   - Parquet with zstd level 17. DuckDB for queries. A refresh script pulls new bars daily.
   - Free sources first (yfinance, Binance for BTC, halloall/download 1m data). Paid data plan only if needed; that is the user's money decision.
   - Full dataset may be mirrored on HuggingFace for direct access.

2. **Creator and video collection** (TubeAlfred on Buffy's side)
   - Channel list -> check for new videos -> save title, date, description and transcript.
   - Classify each video with an LLM: (a) short-term strategy, (b) stock pick / "I bought X", (c) fundamentals or macro commentary, (d) other.

3. **Strategy backtests**
   - From (a): extract a rule card (entry, exit, stop, timeframe, universe). Implement each rule as a backtest with costs and slippage.
   - Instruments: what the creator names; SPY / QQQ / BTC when they say S&P, NDX 100, Bitcoin.
   - Report: return, annualised return, max drawdown, win rate, trade count, vs buy-and-hold. Flag small samples.

4. **Recommendation scorecard**
   - From (b): forward returns from video date (or claimed entry) at 1 week (5 trading days), 1 month (21), 1 quarter (63), 1 year (252), plus excess vs S&P 500 and sector peers.
   - Track all picks, not only winners. Aggregate per creator: hit rate, mean/median excess return, consistency, best/worst call.

5. **Credibility score -> red list / black list**
   - Red: strong backtests, good pick record, and/or objective data-backed commentary.
   - Black: poor record, repeated wrong predictions, contradictions, misleading claims, hype without evidence.
   - Every label shows the evidence. Wording stays factual. Not financial advice.

6. **Daily brief**
   - Every morning (default 8:00 AM ET): new red-list creator videos not in English, Simplified or Traditional Chinese get translated to English and summarised, with links and timestamps.

## Build order

- Phase 1: seed creator list (10-20 channels), collect 6-12 months of videos + transcripts, classify.
- Phase 2: market database v1 (daily stocks, 5m SPY/QQQ/BTC).
- Phase 3: pick extraction + forward-return scorecard for seed creators.
- Phase 4: strategy backtests for short-term creators.
- Phase 5: credibility scoring and red/black list.
- Phase 6: daily brief schedule.

## Decisions

- Free data first; paid upgrade only if needed.
- Start small with a seed list, then expand.
- Open: seed creator names from the user (or find by search).
