# AGENTS.md

Instructions for every agent that works in this repository. Update this file when conventions change.

## Project

YouTube trading creator credibility tracker. See PLAN.md for the goal and MEMORY.md for current state.

## Data conventions

- Files are Apache Parquet with zstd compression at level 17 (EXCEPTION: GitHub-stored small samples may use zstd level 3 to keep repo size small; full datasets use 17).
- Files over 100 MB go to GitHub Releases, not plain git. Small datasets live in the repo; large public datasets are read from HuggingFace (public access, no key needed).
- Timestamps are UTC (timezone-aware). For daily equity bars, date is the trading date (YYYY-MM-DD).
- OHLCV schema: `date` or `timestamp` (UTC), `open`, `high`, `low`, `close`, `volume`, plus `ticker` when not partitioned by ticker. Use float64 for prices, int64 for volume.
- Partition daily data by ticker: `data/daily/ticker=XXX/part.parquet`.
- Partition intraday data by symbol and interval: `data/intraday/interval=5m/symbol=SPY/part.parquet`.
- Never mix intervals. Never guess or fill missing bars silently; record gaps in a manifest.
- Keep secrets out of the repo. API keys live in environment variables or private files outside git.

## Data sources

- yfinance / Yahoo Finance: daily history (long), 1m intraday (last ~8 days), 5m intraday (last ~60 days).
- halloall/download fork: weekly 1m Yahoo snapshots merged into history (starts Oct 2026).
- Binance public API: BTCUSDT 5m full history (no key needed).
- HuggingFace public datasets (no key): syncster-data/historical-market-data, fabhaus/equities_5m_stockprices, fabhaus/equities_5m_options, finsaber-team/FINSABER-V2-Data, voigtstefan/sp500, mdelcristo/NQ-F_1min_OHLCV_Parquet.
- Official: SEC financial statements, EDGAR, MIDAS, Kenneth French library, FRED/ALFRED.
- License caution: HF datasets tagged license "other" must not be copied raw into this public repo; read them from HF or keep only derived bars.

## Compute and stack

- Python managed with uv. Use ta-lib, numba, numpy and multicore where useful; speed matters.
- Backtests: backtesting.py by default, or a faster custom vectorised structure when needed.
- Heavy jobs run on GitHub Actions, never more than 8 jobs in parallel.
- Red/black list site is published with GitHub Pages at the end.

## Working rules

- Keep MEMORY.md updated at the end of every task with what changed.
- Small samples in git only; large files in GitHub Releases or HuggingFace, never plain git.
- Every data pull must be reproducible with a script and record row counts and date ranges in a manifest.
- Be factual about people: label creators only with numbers and cited claims.
