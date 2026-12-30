# Equity backtest: stocks on daily and 1-hour bars

This document describes the stock/ETF equity backtest path in
`src/backtest/equity.py`. It tests long and short positions on stored daily
bars and stored 1-hour bars. It uses only price data that is already in the
repository. It does not download data, use paid data, publish results, or
change any existing spec, threshold, cap or cost setting.

The general engine (`src/backtest/engine.py`) does the rule work. The equity
path adds two things: strict stock/ETF bar loading with no fallback, and a
short borrow cost. Existing engine results do not change: the engine's short
borrow rate is 0 by default, so all old specs and results keep the same
numbers.

A separate offline builder in `src/marketdb/resample_intraday.py` creates
stored 1-hour equity files for QQQ and SPY from the stored 5m and 1m files
already in `data/intraday/`. That raises stored 1-hour equity coverage from
one symbol (IWM) to three symbols (IWM, QQQ, SPY). The equity loader still
reads only stored 1-hour files at run time and never resamples on demand.

## Reused engine rules

The equity path calls the existing engine with the same rules:

- **Sizing:** fixed risk of 1% of current equity per trade (from the spec),
  notional capped at 1x equity, no leverage above 1x.
- **Stops and targets:** the conservative intrabar rule. When a bar touches
  both the stop and a target, the stop is assumed to hit first. A gap through
  a stop fills at the bar open. A stop moved to breakeven after a partial
  target is active from the next bar.
- **Costs:** 5 bp per side of commission/fee in the headline view and 2 bp per
  side in the optimistic view, plus the spec's adverse slippage (1 tick of
  the spec tick size per fill) in both views. Sizing and all other inputs stay
  the same in both views.
- **Benchmark:** buy-and-hold of the same symbol over the same window with the
  same fee and slippage model.
- **Random-entry control:** 200 runs by default (same trade count, side mix,
  hold-time multiset and stop-distance fractions as the actual trades, random
  entry bars in the same window, no stops or targets). Short random trades pay
  the same borrow rate as actual short trades. If there are no actual trades,
  the control returns a note and no synthetic result.
- **Walk-forward and yearly slices:** the existing 70/30 time split and
  calendar-year runs are included in the result.
- **Close-only daily rows:** for daily OHLC rules, the existing rule skips
  close-only rows (`open == high == low == close`) and starts OHLC work at
  `2000-01-01` when a daily file has pre-2000 close-only rows.

## Stored data and 1-hour coverage

The equity loader reads only stored Parquet bars. It does not call the network
and does not resample bars when a backtest runs.

- **Daily:** 527 stored stock and ETF tickers under
  `data/daily/ticker=<SYMBOL>/part.parquet`. The loader leaves out 6 crypto
  series (`BNB-USD`, `BTC-USD`, `DOGE-USD`, `ETH-USD`, `SOL-USD`, `XRP`) and
  the index/FX series `DXY`, `EURUSD`, `VIX` and `VIX3M`.
- **1-hour:** three stored equity symbols:
  - **IWM** (existing file):
    `data/intraday/interval=1h/symbol=IWM/part.parquet`, 5,084 bars from
    2024-02-01T14:30:00Z to 2026-12-29T20:30:00Z. This file did not change.
  - **QQQ** (new resampled file):
    `data/intraday/interval=1h/symbol=QQQ/part.parquet`, 1,746 bars from
    2025-10-28T14:00:00Z to 2026-12-28T20:00:00Z.
  - **SPY** (new resampled file):
    `data/intraday/interval=1h/symbol=SPY/part.parquet`, 16,498 bars from
    2016-01-04T15:00:00Z to 2026-12-28T20:00:00Z.
- **Symbols with no 1-hour bars:** the other 524 daily stock/ETF symbols have
  no stored 1-hour bars. The equity path leaves them out of 1-hour tests and
  raises `MissingEquityBarsError` if a spec asks for one of them. It never
  falls back to 5-minute bars and never resamples daily bars to 1 hour.
- **Ticker collision:** the stored 1-hour `CL` file is WTI crude oil futures
  (`CL=F`), not a stock. The equity 1-hour path excludes it, even though the
  stored daily `CL` file is Colgate-Palmolive equity data.

### Coverage before and after the resampler

| Coverage measure | Before | After |
| --- | ---: | ---: |
| Daily stock/ETF tickers | 527 | 527 |
| Daily stock/ETF tickers with stored 1h bars | 1 | 3 |
| Daily stock/ETF tickers without 1h bars | 526 | 524 |
| Stored 1h equity symbols | IWM | IWM, QQQ, SPY |
| Stored 1h equity bars | 5,084 | 23,328 |
| Stored 1h files (includes CL futures) | 2 | 4 |
| All intraday Parquet files | 12 | 14 |
| All intraday rows | 5,606,977 | 5,625,221 |

`equity_1h_coverage(root)` returns the available 1-hour symbols, the excluded
non-equity symbols and the list of daily stock/ETF symbols without 1-hour
bars. After the build it returns `available = ["IWM", "QQQ", "SPY"]`,
`daily_equity_count = 527`, `missing_count = 524` and `CL` in
`excluded_non_equity`.

### New resampled 1-hour files

`src/marketdb/resample_intraday.py` reads stored files only:

- QQQ: `data/intraday/interval=5m/symbol=QQQ/part.parquet` (22,710 rows) and
  `data/intraday/interval=1m/symbol=QQQ/part.parquet` (93,219 rows).
- SPY: `data/intraday/interval=5m/symbol=SPY/part.parquet` (214,590 rows) and
  `data/intraday/interval=1m/symbol=SPY/part.parquet` (2,536 rows).

Resample rules:

- **Whole clock hours only:** timestamps are floored to the hour in the source
  timezone (UTC for stored files). A 5m source needs 12 rows for a complete
  hour; a 1m source needs 60 rows. Only complete hours are kept.
- **Partial bars dropped:** a partial first or last hour in a session is
  dropped, and any other incomplete hour is also dropped instead of padded.
  For SPY, 2,775 incomplete hours were dropped across both source intervals
  (2,769 first hour, 4 last hour); for QQQ, 545 were dropped (533 first hour,
  2 last hour).
- **Session date and timezone:** the builder does not convert timezones or
  relabel dates. Output timestamps keep the source timezone and calendar
  session date.
- **Loud guards:** duplicate timestamps or out-of-order source rows raise
  `ResampleError`; no silent sort or duplicate drop is done.
- **Source priority:** 5m bars are primary because they have the longer
  history. The 1m file fills only whole-hour timestamps missing from 5m; in
  this build the 1m file added 0 new timestamps (5m already covered those
  whole hours).
- **Equity selection:** by default the builder selects symbols that have a
  stored 5m or 1m file and a stored daily equity file, and excludes crypto
  pairs ending in `-USD` and known non-equity series. That selects QQQ and
  SPY. It does not change the IWM or CL 1-hour files. BTC-USD, NQ and YM are
  not equity symbols and are not built.
- **Schema and compression:** output columns are
  `timestamp, open, high, low, close, volume, symbol`. Dtypes are
  `datetime64[ms, UTC]`, float64 OHLC, int64 volume and string symbol, the
  same as the existing 1-hour files. Parquet uses zstd level 17.
- **Manifest:** each built file is listed as `intraday_1h_QQQ` and
  `intraday_1h_SPY` in `data/manifest.json`, with rows, date range, columns,
  compression, source files, dropped partial counts, timezone and the
  resampling method.

Because the new files keep whole UTC clock hours, the first bar of a US
session is 15:00Z in winter and 14:00Z in summer (10:00 New York time). The
opening half hour (09:30-10:00 New York) is a partial hour and is dropped.
The closing hour (15:00-16:00 New York) is a complete hour and is kept. Each
full session therefore has 6 one-hour bars. Existing IWM bars start at 09:30
New York and have 7 bars per full day; that file was not changed.

The 1-hour sample is still narrow: three ETFs (IWM, QQQ, SPY), not the full
stock universe. IWM is about 2.9 years (2024-02-01 start), SPY is about 10.9
years (2016-01-04 start) and QQQ is about 1.2 years (2025-10-28 start). Treat
1-hour results as tests of these ETF samples, not as a broad stock-market
result. Daily tests can use the full stored history of each symbol.

Stored daily and intraday bars are used as stored OHLC (unadjusted). The engine
does not adjust for dividends or splits beyond what is already in the stored
bars.

## Borrow and funding assumptions

The result records these assumptions in its `assumptions` field.

- **Long (cash funding):** the position is paid in full from cash at 1x. There
  is no margin loan and no margin interest. Idle cash earns **0% per year**.
- **Short (funding and borrow):** the position is 1x notional, capped at
  current equity. The short-sale proceeds are held as cash collateral and earn
  **0% per year** (no rebate). There is no margin interest.
- **Borrow fee:** the short side pays an annual borrow rate on the short entry
  notional. The default is **3.0% per year**
  (`DEFAULT_SHORT_BORROW_RATE_ANNUAL = 0.03`). The fee is:

  ```text
  borrow_cost = short_borrow_rate_annual
                * short entry notional
                * bars_held
                * bar_hours / (24 * 365.25)
  ```

  `bars_held` is the same bar count shown in the trade record. For daily bars
  one bar counts as 24 hours; for 1-hour bars one bar counts as 1 hour. On a
  partial exit, each exited fraction pays for its own bars held. The fee is
  the same in the 5 bp and 2 bp views. The rate is charged on entry notional,
  not on daily mark-to-market value.

The 3.0% default is a generic large-cap general-collateral placeholder, not a
per-name locate quote. Some stocks cost much more to borrow or cannot be
borrowed. Set a higher rate for a hard-to-borrow name.

How to change the rate:

- Python: `run_equity_backtest(..., short_borrow_rate_annual=0.08)` or
  `run_equity_analysis(..., short_borrow_rate_annual=0.08)`.
- Spec: add `costs: {short_borrow_rate_annual: 0.08}` to a spec copy. A
  function argument overrides the spec value. The default is used when neither
  is set. A negative or non-finite rate is rejected.
- CLI: `--borrow-rate 0.08`.

A rate of 0 is allowed and removes the borrow fee, matching the general
engine's existing short model.

Funding limits that are not modeled: dividends on longs, dividend payments
owed on shorts, taxes, stock-locate fees separate from the annual rate,
intraday borrow-rate changes, recalls, market impact beyond one tick per fill,
and partial fills. Short positions are size-capped at 1x equity.

## How to run

Build the resampled 1-hour files from stored 5m/1m files (offline; default
selects QQQ and SPY; writes the files and updates `data/manifest.json`):

```sh
PYTHONPATH=src uv run --frozen python -m marketdb.resample_intraday --repo-root .
```

Run the equity path:

```python
from backtest.equity import run_equity_backtest, summarize_equity_result

result = run_equity_backtest(
    "specs/d214beb0af74c2c3.yaml",
    root=".",
    short_borrow_rate_annual=0.03,  # default
    random_runs=200,
    seed=20261229,
)
print(summarize_equity_result(result))
```

Command line (offline, stored data only):

```sh
PYTHONPATH=src uv run --frozen python -m backtest.equity \
  --spec specs/d214beb0af74c2c3.yaml --borrow-rate 0.03
```

Key functions in `src/backtest/equity.py`:

- `equity_symbols(root, timeframe)` and `equity_1h_coverage(root)`: stored
  equity coverage for `1d` and `1h`.
- `load_equity_bars(symbol, timeframe, root)`: exact stored bar load with no
  fallback.
- `run_equity_analysis(df, spec, ...)`: run both cost views on a prepared bar
  frame (used for the synthetic tests).
- `run_equity_backtest(spec_or_path, root, ...)`: load stored bars for a spec
  and run both cost views.
- `summarize_equity_result(result)`: one row per cost view with trades, profit
  factor, average return per trade, total return, drawdown, benchmark, random
  percentile, fees and borrow cost.

Key functions in `src/marketdb/resample_intraday.py`:

- `resample_to_1h(df, source_interval, symbol=None)`: guard and resample one
  small source frame; returns bars and metadata.
- `default_equity_symbols(root)`: stored equity symbols with 5m/1m files.
- `build_resampled_1h(root, symbols=None)`: build files and manifest entries.

The equity path is for single-symbol stock/ETF specs. It rejects a spec with
`scan_universe`, `pair_flip`, `sequential_legs`, `month_flow_*` or
`vix_term_*` blocks, because those use other data or portfolio logic.

## End-to-end proof: done rule on IWM 1-hour (unchanged)

Rule tested: spec `d214beb0af74c2c3` (The Rumers, "This One Indicator Spots
Every Big Reversal (Simple & Proven)", status `ready`). It is one of the
already-tested rules in the repository. The rule is a short on IWM 1-hour
bars: after a red candle, enter short at the next bar open when price closes
below that candle's low; stop at the signal-bar high; target 2R; 1% risk per
trade; notional capped at 1x. The run uses the stored IWM 1-hour file above:
5,084 bars, 2024-02-01 to 2026-12-29. Default short borrow rate is 3.0% per
year. The random-entry control uses 200 runs with seed 20261229.

This run was repeated after adding the QQQ and SPY files. The IWM file did not
change, and every number below is the same as before.

| Cost view | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Buy-and-hold benchmark return | Random-control percentile | Fees | Borrow cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp per side (headline) | 470 | 0.82 | -0.08% | -33.63% | 40.69% | +36.92% | 88.5% | $3,835.66 | $80.76 |
| 2 bp per side (optimistic) | 470 | 0.93 | -0.02% | -13.00% | 31.66% | +36.99% | 88.5% | $1,742.20 | $91.74 |

Notes on the result:

- **Trade count:** 470 trades in both cost views. Profit factor is 0.8160 at
  5 bp and 0.9320 at 2 bp. Average return per trade is -0.0825% at 5 bp and
  -0.0249% at 2 bp. The strategy loses money at both cost levels.
- **Benchmark:** buy-and-hold IWM over the same window returns +36.92% at 5 bp
  (max drawdown 29.14%, annualized 11.41%) and +36.99% at 2 bp. The strategy
  underperforms the benchmark at both cost levels.
- **Random-entry control:** 200 runs, actual result at the 88.5th percentile in
  both views. The control checks entry timing against random entries with the
  same trade count, side mix and hold times; it does not test the stop, target
  or exit rule and does not show that the rule is profitable.
- **Borrow cost effect:** with the rate set to 0, the same rule gives 470
  trades, profit factor 0.8198 and total return -33.00% at 5 bp, and profit
  factor 0.9365 and total return -12.17% at 2 bp. The default 3.0% borrow fee
  lowers total return by about 0.63 percentage points at 5 bp and 0.83
  percentage points at 2 bp ($80.76 and $91.74 in borrow fees). At a 0 borrow
  rate, the equity path reproduces the existing general-engine result for this
  spec exactly.
- **Cost view:** the 2 bp view uses the same trades, sizing, benchmark, borrow
  rate and slippage; only the commission changes from 5 bp to 2 bp per side.
- **Average return per trade:** mean net PnL of a trade as a percent of account
  equity before that trade (the engine's `expectancy_account_pct`). It is net
  of fees, slippage and borrow cost.

## End-to-end proof: long daily SPY rule

Rule tested: spec `070a4f933a35ffed` (Quantified Strategies, "What Is the Best
RSI Oversold Level? We Tested 1 Through 50", status `ready`). It is a long
daily SPY rule: buy at the next open when RSI(2) is below 9 and SPY is above
its 200-day SMA; exit at the close when RSI(2) is above 70; stop at the
signal-bar low; no price target; 1% risk per trade; notional capped at 1x. The
run uses stored SPY daily bars: 8,536 bars, 1993-01-29 to 2026-12-28. The
random-entry control uses 200 runs with seed 20261229. Long trades pay no
borrow fee.

| Cost view | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Buy-and-hold benchmark return | Random-control percentile | Fees | Borrow cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp per side (headline) | 306 | 0.92 | -0.03% | -9.45% | 20.92% | +1,578.49% | 80.0% | $2,671.81 | $0.00 |
| 2 bp per side (optimistic) | 306 | 1.06 | +0.03% | +7.66% | 12.17% | +1,579.02% | 80.0% | $1,164.40 | $0.00 |

Notes on the result:

- **Trade count:** 306 trades in both cost views. Profit factor is 0.9209 at
  5 bp and 1.0648 at 2 bp. Average return per trade is -0.0279% at 5 bp and
  +0.0287% at 2 bp.
- **Benchmark:** buy-and-hold SPY returns +1,578.49% at 5 bp and +1,579.02%
  at 2 bp (max drawdown 56.48% in both views). The strategy strongly
  underperforms buy-and-hold at both cost levels.
- **Random-entry control:** 200 runs, actual result at the 80.0th percentile in
  both views.
- **Engine agreement:** these numbers match the existing
  `data/backtest/070a4f933a35ffed.json` result exactly, because this is a long
  daily rule with no borrow fee and the daily loader uses the same stored bars.
- **Average return per trade:** mean net PnL of a trade as a percent of account
  equity before that trade (the engine's `expectancy_account_pct`).

## New-symbol 1-hour check: QQQ long rule

To check that a resampled symbol runs end to end on the equity path, this run
uses spec `f5f88f2fee09ca7b` (The Rumers, "The ONLY INDICATOR That Predicts
Every Mega Move (Most Traders Use It Wrong)", status `ready`). It is a long
QQQ 1-hour rule: after a green candle, enter long at the next open when price
closes above that candle's high; stop at the signal-bar low; target a prior
20-bar swing high (3-bar pivots); 1% risk per trade; notional capped at 1x.
The run uses the new stored whole-hour QQQ 1-hour file: 1,746 bars from
2025-10-28 to 2026-12-28. Random-entry control: 200 runs, seed 20261229. Long
trades pay no borrow fee.

| Cost view | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Buy-and-hold benchmark return | Random-control percentile | Fees | Borrow cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp per side (headline) | 104 | 0.68 | -0.14% | -13.57% | 21.31% | +7.51% | 28.0% | $957.73 | $0.00 |
| 2 bp per side (optimistic) | 104 | 0.80 | -0.08% | -8.10% | 17.98% | +7.57% | 28.0% | $394.49 | $0.00 |

Notes:

- Profit factor is 0.6832 at 5 bp and 0.7985 at 2 bp. Average return per trade
  is -0.1352% at 5 bp and -0.0763% at 2 bp. The rule loses money at both cost
  levels and underperforms buy-and-hold QQQ.
- Random-entry control: 200 runs, actual result at the 28.0th percentile in
  both views.
- The earlier stored engine result for this spec resampled QQQ 5m bars on the
  fly with partial buckets kept (2,039 bars, 131 trades). The new stored file
  is whole UTC clock hours only (1,746 bars, 104 trades), so the numbers
  differ. No spec rule, threshold, cap or cost changed.
- The stored 1h file was built only from repo 5m/1m files; no data was
  downloaded and no paid source was used.

All numbers in this document come only from stored repo data. No existing
spec or result file was changed.

## Tests

`tests/test_marketdb_resample.py` covers the builder guards with small
synthetic frames:

- partial first and last hours dropped, partial interior hours dropped, full
  hours kept, and OHLCV aggregation checked;
- a 1m source requiring 60 rows per whole hour;
- session date and timezone kept exactly as source (a Tokyo-time frame whose
  UTC date is the previous day stays on the Tokyo date and timezone);
- duplicate rows fail loudly with `ResampleError`;
- out-of-order rows fail loudly with `ResampleError`;
- output columns, dtypes and zstd Parquet format match the existing intraday
  layout;
- the builder merges 5m as primary and 1m as gap fill, preserves existing
  manifest entries and adds the new manifest entry with sources, compression
  and resampling metadata;
- default equity symbol selection skips crypto and symbols without daily
  files.

`tests/test_backtest_equity.py` covers:

- a long daily known-answer trade at both 5 bp and 2 bp per side, with the
  benchmark and random-control output;
- short trades with the borrow formula checked against the trade record at
  several rates, the default 3.0%, partial/long zero borrow and configurable
  rate validation;
- the real 1-hour case on stored IWM bars, 1-hour hold formula, missing 1-hour
  symbols left out with a clear error, and the excluded 1-hour `CL` futures
  file;
- updated coverage: stored 1-hour equity symbols are IWM, QQQ and SPY; QQQ and
  SPY load through the equity path with their new bar counts;
- the end-to-end done-spec run on IWM 1-hour bars (470 trades, both cost views,
  benchmark and random control).

## Limits

- 1-hour bars exist for only 3 of 527 daily stock/ETF symbols: IWM, QQQ and
  SPY. The other 524 symbols have no stored 1-hour bars and are left out of
  1-hour tests. No paid data or new download was added.
- QQQ 1-hour history starts 2025-10-28 (about 1.2 years). SPY starts
  2016-01-04 (about 10.9 years). IWM starts 2024-02-01 (about 2.9 years). These
  are three ETFs, not a broad stock universe.
- The resampled QQQ and SPY files keep complete whole UTC clock hours only.
  The opening half hour of the US session (09:30-10:00 New York) is dropped as
  partial, and the closing hour is kept, giving 6 bars per full session. IWM
  keeps its existing 7 bars per full day from 09:30 New York.
- Daily OHLC results depend on stored unadjusted OHLC and skip pre-2000
  close-only rows under the existing engine rule.
- Borrow cost uses entry notional and bars held. It does not use daily
  mark-to-market borrow balances, borrow-rate spikes, recalls or per-name
  locate quotes. The 3.0% default is a generic placeholder.
- No dividends, short dividend payments, taxes, leverage above 1x, margin
  interest, or market impact beyond one tick per fill.
- The equity path is single-symbol only. Results are historical simulations of
  rules on stored data, not investment advice.
