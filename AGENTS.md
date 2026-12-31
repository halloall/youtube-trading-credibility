# AGENTS.md

Instructions for every agent that works in this repository. Update this file when conventions change.

## Project

YouTube trading creator credibility tracker. See PLAN.md for the goal and MEMORY.md for current state.

## Data conventions

- Files are Apache Parquet with zstd compression at level 17 (EXCEPTION: GitHub-stored small samples may use zstd level 3 to keep repo size small; full datasets use 17).
- Storage rule: files up to 100 MiB (104,857,600 bytes) after compression are committed as-is; files over that limit go to GitHub Releases, not plain git, and `data/releases/index.json` records the release tag, asset name, row count and date range for each one. One file per symbol and timeframe at the normal path. Large public datasets can also be read from HuggingFace (public access, no key needed).
- Price-history fetchers have no total symbol cap and no per-symbol row cap. Keep only guards against runaway API use in one run: bounded retries with capped backoff, request timeouts, one request at a time per source where possible, limited workers and page sizes. An optional per-run batch size (for example `--max-new`) may split one large pull across several runs.
- Timestamps are UTC (timezone-aware). For daily equity bars, date is the trading date (YYYY-MM-DD, stored as date32).
- OHLCV schema: `date` or `timestamp` (UTC), `open`, `high`, `low`, `close`, `volume`, plus `ticker` when not partitioned by ticker.
  - Daily columns: `date, open, high, low, close, adj_close, volume, ticker`.
  - Intraday columns: `timestamp, open, high, low, close, volume, symbol` (timestamps `datetime64[ms, UTC]`).
  - Prices are float64. Volume is int64 for equities; float64 for crypto (BTC volume is fractional).
- Partition daily data by ticker: `data/daily/ticker=XXX/part.parquet`.
- Partition intraday data by symbol and interval: `data/intraday/interval=5m/symbol=SPY/part.parquet` (intervals: `1m`, `5m`).
- Never mix intervals. Never guess or fill missing bars silently; record gaps in a manifest.
- Daily rows where Yahoo reports open/close slightly outside high/low are repaired by widening high/low to contain open/close (open/close unchanged) and the count is recorded in the manifest notes.
- Keep secrets out of the repo. API keys live in environment variables or private files outside git.
- Full datasets live in `data/daily/` and `data/intraday/` and are tracked in git as Parquet with zstd level 17 (except files over 100 MiB, which go to GitHub Releases with an entry in `data/releases/index.json`; current counts are in `docs/data.md` and `data/manifest.json`). `data/sample/`, `data/manifest.json`, `data/universe.json`, `data/releases/index.json` and `data/README.md` are tracked too. `data/_state/`, `data/_cache/` and `data/full/` are ignored scratch.

## Data sources

- yfinance / Yahoo Finance: daily history (long), 1m intraday (last ~8 days), 5m intraday (last ~60 days).
- halloall/download fork: weekly Yahoo snapshots merged into `history/`. Actual contents used: `1m/QQQ` and `1m/BTC-USD` from Jan 2026, `5m/QQQ` from Oct 2025. There is no SPY file (IVV is the S&P proxy there).
- Binance public API: BTCUSDT 5m full history since 2017-08-17. Use `https://data-api.binance.vision` (api.binance.com blocks some cloud regions). No key needed.
- Constituents: Wikipedia `List_of_S%26P_500_companies` and `List_of_NASDAQ-100_companies`, cached in `data/universe.json` with source URLs and retrieved date.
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
- Data files up to 100 MB live in git; a single file over 100 MB goes to GitHub Releases, never plain git. Run `scripts/pull_data.sh` for a data-only sparse checkout.
- Every data pull must be reproducible with a script and record row counts and date ranges in a manifest (`data/manifest.json`).
- Network calls use `marketdb.retry.with_retries` and record partial failures in the manifest, never hide them.
- Update the manifest (`scan_daily` / `scan_intraday`) after any data write, and run `scripts/validate.py --samples` and `make deep-validate`.
- `scripts/refresh.py` must stay idempotent: merge dedupes on date/timestamp with the newest pull winning.
- Be factual about people: label creators only with numbers and cited claims.

## Commands

```sh
make all        # setup venv, full build, samples, manifest, validate (one command)
make refresh    # incremental refresh + samples + validate
make validate   # validation only
make deep-validate # deep quality checks per dataset/symbol (offline; report docs/data-quality.md)
make test       # pytest, no network
scripts/pull_data.sh ytc-data   # sparse clone with only data/
```
