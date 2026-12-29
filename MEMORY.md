# MEMORY.md

Living log of project state. Newest entries at the top.

## 2026-12-29 (strategy backtest #1: MACD triple divergence, video 946sFU0XHCc)

- Added `src/backtest/` (detector/simulator `macd_triple_divergence.py`, `suite.py`, `report.py`), CLI `scripts/backtest_macd.py`, offline tests `tests/test_backtest_macd.py` (25), rule card `docs/strategies/macd-triple-divergence.md`, results `docs/strategies/macd-triple-divergence-results.md` + `.json`, manual workflow `.github/workflows/backtest-macd.yml` (1 job, uv + Python 3.12, repo data only, uploads results JSON + trade CSV, run-page summary). Added missing `exchange-calendars>=4.11,<5` to `pyproject.toml`/`uv.lock` (fixed existing deep_validate tests); `.gitignore` adds `out/`.
- Data: repo 5m BTC-USD resampled offline to UTC-aligned 4h (20,509 bars) and 15m (327,833 bars); no network data. Rule: MACD(12,26,9) histogram, below/above-zero trough/peak, clearly lower low >=0.1% and shallower histogram >=10%, ignore shallower troughs at higher lows, reset on zero cross, second shortening bar confirms, next-open entry, stop = confirmation bar low/high, target 1.1R, one position, 0.05%/side taker + $0.01 tick slippage, fixed-notional and 1%-risk (1x cap).
- Results (costs on): 4h 2022-07+: 106 signals (94 double / 12 triple), 104 trades, 11 triple trades, 6 triple winners; +0.6% (1% risk) / +5.7% fixed; no costs +10.6% / +16.1%. 15m 2022-07+: 1469 signals (1350 / 119), 1453 trades, 118 triple trades, 46 winners; -79.4% (risk) / -157.4% fixed; 15m 2017-08 fixed -318.2%; no costs -12.0%. Creator claims (4 triples all winners; 15m profitable before fees) do not hold; 15m loses after fees. Exactly 4 triple signals only at >=20% depth threshold (3 traded, 1 winner; excludes the video's Feb 2025 example, reproduced as a winning triple under primary). Details in results md/JSON.

## 2026-12-29 (1m BTC rebuilt from Binance; full data in git)

- Rebuilt 1m BTC-USD from Binance BTCUSDT 1m klines (data-api.binance.vision) for the same range 2026-01-15T00:00Z..2026-12-28T23:21Z, same schema, path and UTC timestamps. New: 501,082 rows = all 501,082 expected bars of the 24/7 grid, 0 zero-volume bars, 0 flat bars, 0 gaps, 0 OHLC violations, daily-vs-intraday close >1% on 0/348 days (max 0.36%). Old Yahoo/fork: 476,683 rows, 312,936 zero-volume (65.6%), 107,602 flat (22.6%, longest run 106,368), 24,399 missing bars, 14,399 gap runs, longest gap 8,204 bars (136.7 h), 1/343 overlap days >1% (max 1.4%).
- `scripts/build_intraday.py` and `scripts/refresh.py` now pull 1m BTC-USD from Binance (incremental in refresh); `data/manifest.json` entry `intraday_1m_BTC-USD` records the Binance source and the reason. `make deep-validate`: 0 hard failures, 605 warnings (was 609). `docs/data-quality.md` and `docs/data.md` updated.
- Full market data is tracked in git (zstd 17 Parquet, unchanged files): 527 files, 141,207,224 bytes (141.2 MB), largest `data/intraday/interval=5m/symbol=BTC-USD/part.parquet` 21,257,457 bytes (21.3 MB). `.gitignore` no longer ignores `data/daily/` or `data/intraday/`; `data/_state/`, `data/_cache/` and `data/full/` stay ignored; `data/sample/` unchanged. Rule: a single file over 100 MB goes to Releases; nothing is that large today.
- `data/README.md` (inventory: total size, file count, per-dataset rows and date ranges, sparse-checkout recipe) replaces `data/releases.json`. `scripts/pull_data.sh` runs the sparse clone (`git clone --filter=blob:none --sparse ... && git sparse-checkout set data`). README, docs/data.md and AGENTS.md updated.
- The empty `data-v1` GitHub Release (id 501670334) and tag were deleted; no tar files were pushed. The data push used a temporary repo deploy key over SSH (the CLI has no HTTPS credentials); the key was removed after the push.
- Checks: pytest OK; `scripts/validate.py --samples` OK; `make deep-validate`: 0 hard failures, 605 warnings. Fresh sparse clone read daily AAPL (11,603 rows) and 1m BTC-USD (501,082 rows).

## 2026-12-29 (deep data-quality validation)

- Added deep validation: `src/marketdb/deepcheck.py`, `scripts/deep_validate.py`, `scripts/crosscheck_yahoo.py`, `tests/test_deep_validate.py` (14 tests, offline), `make deep-validate`, `exchange_calendars>=4.11,<5` in requirements. Report: `docs/data-quality.md`.
- Result: 0 hard failures; 609 warnings (historical Yahoo limits + short intraday windows). No stored data changed; no bars filled.
- Yahoo cross-check: 30 random tickers x 1 year (7,530 dates) close and volume median and max relative error 0.0 (adj_close max 3e-7), no bias; 5m SPY 4,604/4,604 and 5m QQQ 4,608/4,608 closes exact, volumes exact on all non-zero bars.
- Key issues for owner: 1m BTC-USD low quality (65.6% zero volume, 22.6% flat bars, 24,399 missing bars; rebuild from Binance or drop); intraday equity history gaps (5m QQQ 173 sessions missing 2026-01-26..2026-10-01, 5m SPY 60 sessions, 1m SPY 7 sessions, 1m QQQ missing 2026-02-02/03); daily pre-2000 close-only history and 2 unadjusted reverse splits (HUBB 1994-10-31, NVR 1993-10-01); BTC daily (Yahoo) vs 5m (Binance) differs >1% on 221/3,421 days.
- BTC-USD daily is 24/7; all other daily tickers have 0 non-session dates and 0 missing NYSE sessions inside 2007+ calendar range.
- Full pytest after this change: 55 passed (16 marketdb pipeline + 25 youtube + 14 deep validation).

## 2026-12-28 (YouTube extractor + first backfill)

Built the YouTube video/transcript extractor and ran the first 12-month backfill for the 11 tracked channels in `data/youtube/channels.yaml`.

- Code: `src/youtube/` (`channels`, `rss`, `vtt`, `catalog`, `storage`, `ytdlp`, `transcript`, `whisper`, `manifest`, `exporter`, `runner`, `cli`); CLI wrappers in `scripts/youtube/` (`channels.py`, `rss.py`, `monitor.py`, `list_uploads.py`, `fetch_transcripts.py`, `backfill.py`, `export_parquet.py`, `status.py`); tests in `tests/youtube/` (25 tests, fixture VTT + RSS XML, no network). Merged `pyproject.toml`/`uv.lock` with the marketdb deps (hatchling wheel = `src/youtube` + `src/marketdb`, console script `youtube-extract`); `requirements.txt` adds PyYAML, faster-whisper, yt-dlp==2026.12.12. Full pytest: 41 passed (16 marketdb + 25 youtube).
- Workflows: `.github/workflows/youtube-daily.yml` (cron 06:00 UTC + manual: RSS monitor, transcripts for new/pending videos, commit `data/youtube/`; 1 job) and `.github/workflows/youtube-backfill.yml` (manual: inputs `channel`, `months`, `max_transcripts`, `whisper`, `whisper_max`; 1 job). Both use uv Python 3.12, actions/cache for pinned yt-dlp binary + uv cache, shared concurrency group `youtube-pipeline`, exit code 3 (YouTube block) -> warning.
- Extractor rules: RSS feed (free, last 15) -> catalog; flat playlist listing (free) cached in `data/youtube/uploads/<channel_id>.json`; metadata + ONE caption language per video (manual captions first, then auto; language priority = channel language, then `en`, `zh-Hans`, `zh-Hant`); VTT cleaned to plain text + timestamped segments; whisper fallback (`small`, CPU int8) is opt-in (`--whisper`, default max 5/run). Sequential calls, sleep 2-5 s between videos, retries with backoff (429 waits 60-300 s), stop after 3 consecutive blocked errors, cap 150 transcript attempts per backfill run.
- Storage: `data/youtube/transcripts/<channel_id>/<YYYY-MM>.jsonl` (one row per video, has `text` + `segments`), `data/youtube/catalog.jsonl` (one row per known video, no text; statuses pending/ok/unavailable/failed), `data/youtube/manifest.json` (counts, ranges, last run), optional Parquet export `scripts/youtube/export_parquet.py` (zstd level 17). JSONL in git is ~1.2 MB, well under 100 MB.
- First backfill (local Buffy cloud VM, 2026-12-28 23:47 UTC): RSS 165 videos (15 per channel) in catalog; flat playlists listed 4,016 uploads (XTrader 255, ARK 500 capped, Brooks 498, 罗尼 500 capped, Rumers 71, StockTalkwithJay 240, Speculation Lab 174, 美股投资网 483, ICT 500 capped, Money or Life 348, 牛顿师兄 447); transcripts 0. YouTube blocked every watch/player request from this VM IP with `Sign in to confirm you're not a bot` (all yt-dlp player clients, youtube-transcript-api and direct watch page); run stopped after 3 blocked errors (exit 3) and saved catalog + listings. TubeAlfred not available in this VM (no CLI/key), not used.
- GitHub Actions verified (2026-12-29 00:06 UTC): code + data landed on `main` (commit `c4989ae`), workflows added and temporary bootstrap workflow removed (commit `86e51a4`). Manual dispatch of `youtube-backfill.yml` (`channel=all`, `months=12`, `max_transcripts=150`, run `52413949864`) finished in 4 s with exit 3: the GitHub-hosted runner (Azure eastus2) got the same `Sign in to confirm you're not a bot` block on the first metadata probe of the first 3 channels, 0 transcript attempts, 0 transcripts. The workflow turned exit 3 into a warning and committed catalog + manifest (`7aa0927`). GitHub-hosted runners cannot fetch YouTube transcripts from datacenter IPs either.
- No transcripts yet: 165 RSS videos + 4,016 listed uploads (4,013 backlog; upper bound) remain. To unblock, run from a residential IP (`uv run python scripts/youtube/backfill.py --months 12 --max-transcripts 150`, repeat until remaining is 0; `--max-list 0` lifts the 500-upload listing cap per channel), or give yt-dlp authenticated YouTube cookies, or add a transcript API key (Manifold free tier) as fallback.
- Next: user runs backfill from an allowed IP (or provides cookies / API key), then classify videos.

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
- How to run: `make all` (one command: venv, install, full pull, samples, manifest, validate), `make refresh`, `make validate`, `make deep-validate`, `make test`.
- Validation: `scripts/validate.py --samples` passes (daily 521 files / 4,457,696 rows, intraday 6 files / 1,569,732 rows, samples 2 daily ticker dirs (4 parts) + 5m SPY / 620 rows, 0 problems). `pytest` 16 passed.
- Next: HuggingFace mirror for full data (needs write token from user), then creator/video collection (TubeAlfred).

## 2026-12-28

- Repository created (public): halloall/youtube-trading-credibility.
- Added PLAN.md, README.md, AGENTS.md, MEMORY.md, docs/data.md, docs/youtube-extraction.md.
- Decisions: data in GitHub if small, GitHub Releases if >100MB, HuggingFace for large public sets; GitHub Actions for heavy jobs (<=8 parallel); backtesting.py or faster custom; uv, ta-lib, numba, numpy, multicore; GitHub Pages for red/black list at the end; independent Freebuff sessions at ultra effort for heavy coding.
- yt-dlp 2026.12.12 tested working from Buffy cloud (one subtitle language at a time; HTTP 429 on multiple).
- Seed channel registry created: data/youtube/channels.yaml, 11 channels resolved via yt-dlp search + RSS, all active in Nov-Dec 2026. Speculation Lab = @speculation (zh-Hans); @speculationlab inactive since 2022.
- Gold data for 罗尼交易指南: syncster HF set has futures/1m/GC.parquet and SI, ES, NQ; crypto/1m/BTCUSD.parquet.
- Next: YouTube extractor scripts + backfill; market data pipeline running; classification in ultra sessions.
