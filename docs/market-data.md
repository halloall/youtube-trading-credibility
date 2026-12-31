# Market data: three new free series (2026-12-31)

## Data-block series pass (2026-12-31)

The data-block pass added **17 more free series** for the asset/timeframe pairs named by the 40
data-blocked claims: NQ daily, BTC-USD 15m/1h, ETH-USD 5m/15m, NQ 5m/1h, GLD 15m/1m, IWM 5m/1m,
TSLA 1m, NVDA 1m, CL 1m and EURUSD 15m/1h/4h. Paths, bar counts, date ranges, bytes, sources,
cap note and validation totals are in
[docs/data.md](data.md#data-block-series-pass-2026-12-31); the machine-readable record is
`data/backtest/data_block_pass.json` and manifest `data_block_2026_12_31`. None of these series
uses or changes the 40-symbol 1-hour equity cap; none of the 40 claims is a complete executable
rule, so 0 are runnable and no backtest ran.

This page covers the free market-series pass that added three series the repo did not store:
**TQQQ daily**, **BTC-USD 4-hour** and **NIFTY 50 index 1-minute**. They are separate
datasets; they do not use or change the 40-symbol 1-hour equity cap.

Rules kept: free sources only, no login, no key, no paid data, no terms-breaking scraping;
public Hugging Face first, then free public APIs; Parquet zstd level 17; at most 8 parallel
download jobs. All three files are below 100 MB and live in the git tree under `data/`, so
no GitHub Release is used.

## New series

| Series | Path in git | Rows | Date range (UTC) | File size | Compression | Volume type |
| --- | --- | ---: | --- | ---: | --- | --- |
| TQQQ daily | `data/daily/ticker=TQQQ/part.parquet` | 4,247 | 2010-02-11 .. 2026-12-30 | 132,739 bytes (129.6 KiB) | zstd 17 | `int64` |
| BTC-USD 4h | `data/intraday/interval=4h/symbol=BTC-USD/part.parquet` | 20,522 | 2017-08-17 04:00Z .. 2026-12-31 00:00Z | 683,673 bytes (667.6 KiB) | zstd 17 | `float64` |
| NIFTY 50 1m | `data/intraday/interval=1m/symbol=NIFTY 50/part.parquet` | 1,048,734 | 2015-01-09 03:45Z .. 2026-05-15 07:50Z | 13,226,386 bytes (12.6 MiB) | zstd 17 | `int64` (always 0) |

All files use the standard schemas: daily `date, open, high, low, close, adj_close, volume,
ticker`; intraday `timestamp, open, high, low, close, volume, symbol`. Timestamps are
timezone-aware UTC.

Manifest entries: `datasets.daily_us_stocks` (TQQQ note), `datasets.intraday_4h_BTC-USD`,
`datasets.intraday_1m_NIFTY 50`, venues `daily.TQQQ`, `intraday.4h.BTC-USD`,
`intraday.1m.NIFTY 50`, and the pass record `market_data_additions_2026_12_31`
(`free_only: true`, `paid_spend_usd: 0`, `login_required: false`).

## Sources, adjustment and cost

### 1. TQQQ daily

- Source used: **Yahoo Finance via yfinance** (`period="max"`, same client as the other
  daily files). Yahoo split-adjusted OHLC; `adj_close` is Yahoo Adj Close with splits and
  dividends applied, the same method as the other daily series. TQQQ inception is
  2010-02-11, so full history starts there.
- Hugging Face checked first, no usable public file:
  - Hugging Face API search `search=TQQQ` returned no datasets.
  - `AmirTrader/YahooFinance` (MIT license) has no `data/daily/TQQQ.parquet` (HTTP 404).
  - `paperswithbacktest/ETFs-Daily-Price` is gated by a paid subscription and its license
    is tagged `other`.
- Cost: **$0**. No login, no key.

### 2. BTC-USD 4h

- Source used: **Binance public klines** `BTCUSDT`, interval `4h`, via
  `https://data-api.binance.vision/api/v3/klines` (no key). Full history from the first
  kline (2017-08-17 04:00Z).
- Snapshot cutoff was fixed at `2026-12-31T04:00:00Z` so the pull is repeatable; the last
  bar is the 2026-12-31 00:00Z bar. Incomplete bars are dropped.
- Layout and metadata follow the 1h pattern and the existing 4h ETH-USD file:
  `intraday_4h_BTC-USD` entry with `sources`, `validation`, `fetch`, `gaps_noted`,
  `venues["intraday.4h.BTC-USD"]`, zstd 17, `float64` volume (crypto volume is fractional).
- 24/7 grid check: 20,538 expected 4h bars, **16 missing** (all from exchange/upstream gaps:
  2018-02-08, 2018-02-09, 2018-06-26, 2018-07-04, 2018-11-14, 2019-03-12, 2019-05-15,
  2019-08-15, 2020-02-19), 0 off-grid, 0 duplicate timestamps, 1 zero-volume bar
  (2017-09-06 16:00Z). No bars are filled or invented.
- Cost: **$0**. No login, no key.

### 3. NIFTY 50 index 1m

- Source used: **Hugging Face `Juhimishra/msx-india-nifty50`**
  (`https://huggingface.co/datasets/Juhimishra/msx-india-nifty50`), license **CC0 1.0
  (public domain)**, public, no key. Upstream source noted by the dataset: Kaggle
  `debashis74017` 1-minute NSE data (CC0), adjusted for splits and bonuses.
- Dataset layout: **2,809 day files** `days/YYYY/YYYY-MM-DD.csv.gz` (561 MB total for all
  symbols), fetched with at most **8** parallel jobs and cached outside git in
  `data/_cache/market_data_additions/nifty50/`.
- Conversion: keep only `symbol == "NIFTY 50"` index rows; prices are paise (integer), so
  `open/high/low/close` are divided by 100 to index points (for example 828545 -> 8285.45);
  source `time` is the minute start in IST (`Asia/Kolkata`) and is converted to UTC; the
  index volume is 0 (`int64`). Four source duplicate timestamps were dropped (keep last
  row) by the shared normaliser; 0 duplicates remain.
- Coverage: **2,809 sessions**, 2015-01-09 03:45Z (09:15 IST) through 2026-05-15 07:50Z
  (13:20 IST; last source day is partial with 246 bars). The source dataset ends
  2026-05-15.
- Sessions: regular NSE session is 09:15-15:30 IST (375 one-minute bars, 09:15..15:29).
  **11 Muhurat/special sessions** are kept as stored with their local source windows:
  2015-11-11 17:30-18:44 (72 bars), 2016-10-30 18:30-19:15 (46), 2017-10-19 18:30-19:29
  (60), 2018-11-07 17:30-18:29 (60), 2019-10-27 18:15-19:14 (60), 2020-11-14 18:15-19:14
  (60), 2021-11-04 18:15-19:14 (60), 2022-10-24 18:15-19:14 (60), 2023-11-12
  18:15-19:14 (60), 2024-11-01 18:00-18:59 (60), 2025-10-21 13:45-14:44 (60).
- Gaps kept as stored, no fill: **33 short days** (22 regular days plus 11 special days; of
  the special days only 2015-11-11 is short by 3 bars), **1,177 missing bars** against the
  session windows (1,174 on regular days + 3 on 2015-11-11), 0 bars outside the regular or
  known special windows, 317 bars with high == low, 0 duplicate timestamps. Known short
  days include 2017-02-21 (336), 2021-02-24 (54), 2024-03-02 (105), 2024-05-18 (105),
  2026-05-15 (246).
- Cost: **$0**. No login, no key.

## Code, validation and tests

- Fetcher/builder: `src/marketdb/fetch_market_data.py` (`fetch_tqqq_daily`,
  `build_tqqq_daily`, `fetch_btc_4h`, `build_btc_4h`, `parse_nifty_day_content`,
  `fetch_nifty_50_1m`, `build_nifty_50_1m`, `build_additions`).
- CLI: `scripts/data/build_market_data_additions.py` (`--only tqqq,btc_4h,nifty_1m`,
  `--btc-end-utc`, `--cache-dir`).
- Rebuild command used:

```sh
python3 scripts/data/build_market_data_additions.py --btc-end-utc 2026-12-31T04:00:00Z
```

- Validation helpers: `src/marketdb/validate.py` plus per-series checks in
  `fetch_market_data.py` (columns/dtypes, OHLC, duplicates, UTC 4h grid, 1m alignment,
  NSE regular session and known Muhurat windows, zero-volume policy). `summarize.py` now
  records NSE-session gaps and special sessions; `deepcheck.py` / `scripts/deep_validate.py`
  classify `NIFTY 50` as market `index` (NSE hours; NYSE calendar and session-grid checks
  skipped, grid alignment checked, index zero volume is WARN only).
- Tests: `tests/test_marketdb_fetch_market_data.py` (offline parser/build/validation tests
  plus a stored-file test), `tests/test_deep_validate.py` index grid test,
  `tests/test_litmustrade_parser.py` (stored series count 25/25), `tests/test_backtest_equity.py`
  (missing count 484 -> 485 with TQQQ daily). Full `.venv/bin/python -m pytest -q` exit 0.
- `scripts/validate.py --samples` result:

```
[validate] samples: files=3 rows=620 problems=0
[validate] daily: files=538 rows=4554694 problems=0
[validate] intraday: files=56 rows=6831534 problems=0
[validate] OK
```

- Litmus effect: the 5 Proof tests that named these series (TQQQ daily 1, BTC-USD 4-hour 3,
  Nifty 50 1-min 1) now find a stored series; `proof_audit.py` reports
  `our_data_missing: 0` (was 5). No rule card, spec, claim, threshold, cost or score
  changed; the Proof rules are still not stated on the free pages and stay not runnable.
  The regenerated Proof comparison table in `docs/litmustrade-cross-check.md` is updated.

## Totals after the pass

| Group | Files | Rows | Bytes |
| --- | ---: | ---: | ---: |
| Daily (`data/daily`) | 538 | 4,554,694 | 109,021,137 |
| Intraday (`data/intraday`) | 56 | 6,831,534 | 99,101,876 |
| **Total (data)** | **594** | **11,386,228** | **208,123,013** (208.1 MB) |

Largest file is still `data/intraday/interval=1m/symbol=NQ/part.parquet` (39,129,411
bytes). No file is above 100 MB, so no GitHub Release is needed. The full inventory is in
[data/README.md](../data/README.md); dataset notes and history are in
[docs/data.md](data.md).
