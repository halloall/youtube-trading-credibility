# Plan: YouTube trading creator credibility tracker

## Goal

Separate credible YouTube stock and trading creators from unreliable ones, using data instead of opinion.

## What we build

1. **Market database**
   - Daily OHLCV for US stocks (S&P 500 + Nasdaq 100 members and any ticker mentioned by tracked creators).
   - 5-minute bars for SPY (S&P 500 proxy), QQQ (Nasdaq 100 proxy) and BTC-USD, with longer history where possible. 1-minute where available.
   - Reuse public HuggingFace datasets: syncster-data/historical-market-data (1m stocks, options, futures ES, indices, macro, BTCUSD), fabhaus/equities_5m_stockprices (5m US equities 2024-01..2026-03), fabhaus/equities_5m_options, finsaber-team/FINSABER-V2-Data (S&P 500 daily, news, SEC filings). Also voigtstefan/sp500 (SPY 5s, 2007-2026), mdelcristo/NQ-F_1min_OHLCV_Parquet (NQ futures 1m 2015-2025).
   - Also official/free sources: SEC financial statements, EDGAR, MIDAS, Kenneth French library, FRED/ALFRED (vintage data to avoid look-ahead bias), yfinance for fresh gaps.
   - Tools: DuckDB for querying parquet, exchange_calendars for trading sessions, backtesting.py for strategy backtests.
   - Format: Parquet with zstd level 17. Store in GitHub unless too large. Files over 100 MB go to GitHub Releases. Keep raw third-party data with unclear ("other") license on HuggingFace and keep only our own pulls and derived bars in GitHub.
   - Full dataset may also be mirrored on HuggingFace for direct access.

2. **Creator and video collection** (TubeAlfred on Buffy's side)
   - Channel list -> check for new videos -> save title, date, description and transcript.
   - Classify each video with an LLM: (a) short-term strategy, (b) stock pick / "I bought X", (c) fundamentals or macro commentary, (d) other.

3. **Strategy backtests**
   - From (a): extract a rule card (entry, exit, stop, timeframe, universe). Implement each rule as a backtest with costs and slippage. backtesting.py is the default, or a faster custom structure if it is clearly better.
   - Data can come from the repo, GitHub Releases, or HuggingFace.
   - Speed matters: use uv for Python environments, and ta-lib, numba, numpy and multicore processing where useful.
   - Run on GitHub Actions (limited compute); never more than 8 jobs in parallel.
   - Report: return, annualised return, max drawdown, win rate, trade count, vs buy-and-hold. Flag small samples.

4. **Recommendation scorecard**
   - From (b): forward returns from video date (or claimed entry) at 1 week (5 trading days), 1 month (21), 1 quarter (63), 1 year (252), plus excess vs S&P 500 and sector peers.
   - Track all picks, not only winners. Aggregate per creator: hit rate, mean/median excess return, consistency, best/worst call.

5. **Credibility score -> red list / black list**
   - Red: strong backtests, good pick record, and/or objective data-backed commentary.
   - Black: poor record, repeated wrong predictions, contradictions, misleading claims, hype without evidence.
   - Every label shows the evidence. Wording stays factual. Not financial advice.
   - Publish the red/black list with GitHub Pages at the end of the project.

6. **Daily brief**
   - Every morning (default 8:00 AM ET): new red-list creator videos not in English, Simplified or Traditional Chinese get translated to English and summarised, with links and timestamps.

## Build order

- Phase 1: seed creator list (10-20 channels), collect 6-12 months of videos + transcripts, classify.
- Phase 2: market database v1 (daily stocks, 5m SPY/QQQ/BTC).
- Phase 3: pick extraction + forward-return scorecard for seed creators.
- Phase 4: strategy backtests for short-term creators on GitHub Actions.
- Phase 5: credibility scoring and red/black list.
- Phase 6: daily brief schedule and GitHub Pages site.

## Decisions

- Free data first; paid upgrade only if needed.
- Start small with a seed list, then expand.
- Data: GitHub for small sets, GitHub Releases for files over 100 MB, HuggingFace for large public sets and raw third-party data.
- Compute: GitHub Actions, at most 8 parallel jobs. backtesting.py (or faster custom), uv, ta-lib, numba, numpy, multicore.
- Open: seed creator names from the user (or find by search).
