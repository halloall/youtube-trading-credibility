# MEMORY.md

Living log of project state. Newest entries at the top.

## 2026-12-28 (market data pipeline v1)

Built the market data pipeline and full local datasets.

- Code: `src/marketdb/` (storage, retry, validation, universe, manifest, summarize, `sources/yahoo.py`, `sources/binance.py`, `sources/fork.py`), `scripts/` (`build_daily.py`, `build_intraday.py`, `refresh.py`, `make_samples.py`, `validate.py`, `build_all.py`), `tests/test_pipeline.py` (16 tests, no network), `requirements.txt`, `pyproject.toml`, `Makefile`.
- Data locations:
  - Daily: `data/daily/ticker=XXX/part.parquet`, zstd level 17, gitignored, 105 MB.
  - Intraday: `data/intraday/interval={1m,5m}/symbol={SPY,QQQ,BTC-USD}/part.parquet`, zstd level 17, gitignored, 31 MB.
  - Tracked samples: `data/sample/daily/ticker={AAPL,MSFT}/part-000.parquet` + `part-001.parquet` (251 rows each, 2025-12-29..2026-12-28, split into 2 small parts for git), `data/sample/intraday/interval=5m/symbol=SPY/part.parquet` (118 rows, 2026-12-24 and 2026-12-28), zstd level 3, 24 KB total.
  - Tracked metadata: `data/manifest.json` (16 KB, compact JSON), `data/universe.json` (521 tickers: 503 S&P 500 + 101 Nasdaq 100 unique union + SPY, QQQ, BTC-USD; Wikipedia, retrieved 2026-12-28).
- Datasets (pulled 2026-12-28 UTC):
  - Daily US stocks + ETFs + BTC-USD: 521 tickers, 4,457,696 rows, 1962-01-02..2026-12-28, 0 failed. 14 rows (2026-12-28 only) had Yahoo open/close outside high/low; high/low widened to contain them (recorded in manifest notes).
  - 5m SPY (yfinance, 60d): 4,604 rows, 2026-10-02T13:30Z..2026-12-28T20:55Z. No fork SPY file; history before Oct 2026 unavailable.
  - 5m QQQ (fork 5m + yfinance 60d): 9,213 rows, 2025-10-28T13:30Z..2026-12-28T20:55Z. Gap 2026-01-24..2026-10-01 (fork ends 2026-01-23, Yahoo covers ~60d).
  - 5m BTC-USD (Binance BTCUSDT klines, full history): 983,477 rows, 2017-08-17T04:00Z..2026-12-28T23:15Z. 1,715 missing bars on 24/7 grid (exchange downtime); current open bar dropped.
  - 1m SPY (yfinance only): 2,536 rows, 2026-12-17T14:30Z..2026-12-28T20:59Z.
  - 1m QQQ (fork 1m from 2026-01-12 + yfinance 1m): 93,219 rows, 2026-01-12T14:30Z..2026-12-28T20:59Z.
  - 1m BTC-USD (fork 1m from 2026-01-15 + yfinance 1m): 476,683 rows, 2026-01-15T00:00Z..2026-12-28T23:21Z.
- Notes: fork data actually starts Jan 2026 for 1m (not Oct 2026) and Oct 2025 for 5m QQQ. `api.binance.com` is geo-blocked in this VM; `data-api.binance.vision` works and is the first URL tried. Yahoo 5m/1m align with earlier test. Refresh was run twice: daily/SPY/QQQ row counts and ranges unchanged; BTC datasets gained only new live bars.
- How to run: `make all` (one command: venv, install, full pull, samples, manifest, validate), `make refresh`, `make validate`, `make test`.
- Validation: `scripts/validate.py --samples` passes (daily 521 files / 4,457,696 rows, intraday 6 files / 1,569,732 rows, samples 2 daily ticker dirs (4 parts) + 5m SPY / 620 rows, 0 problems). `pytest` 16 passed.
- Next: HuggingFace mirror for full data (needs write token from user), then creator/video collection (TubeAlfred).

## 2026-12-28

- Repository created (public): halloall/youtube-trading-credibility.
- Added PLAN.md, README.md, AGENTS.md, MEMORY.md, docs/data.md, docs/youtube-extraction.md.
- Decisions: data in GitHub if small, GitHub Releases if >100MB, HuggingFace for large public sets; GitHub Actions for heavy jobs (<=8 parallel); backtesting.py or faster custom; uv, ta-lib, numba, numpy, multicore; GitHub Pages for red/black list at the end; independent Freebuff sessions at ultra effort for heavy coding.
- yt-dlp 2026.12.12 tested working from Buffy cloud (one subtitle language at a time; HTTP 429 on multiple).
- Seed channel registry created: data/youtube/channels.yaml, 11 channels resolved via yt-dlp search + RSS, all active in Nov-Dec 2026. Speculation Lab = @speculation (zh-Hans); @speculationlab inactive since 2022.
- Gold data for 罗尼交易指南: syncster HF set has futures/1m/GC.parquet (gold futures) and SI, ES, NQ; crypto/1m/BTCUSD.parquet.
- Next: YouTube extractor scripts + backfill; market data pipeline running; classification in ultra sessions.
