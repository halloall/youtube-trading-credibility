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
and does not resample.

- **Daily:** 527 stored stock and ETF tickers under
  `data/daily/ticker=<SYMBOL>/part.parquet`. The loader leaves out 6 crypto
  series (`BNB-USD`, `BTC-USD`, `DOGE-USD`, `ETH-USD`, `SOL-USD`, `XRP`) and
  the index/FX series `DXY`, `EURUSD`, `VIX` and `VIX3M`.
- **1-hour:** only **IWM** has stored stock 1-hour bars:
  `data/intraday/interval=1h/symbol=IWM/part.parquet`, 5,084 bars from
  2024-02-01T14:30:00Z to 2026-12-29T20:30:00Z.
- **Symbols with no 1-hour bars:** the other 526 daily stock/ETF symbols have
  no stored 1-hour bars. The equity path leaves them out of 1-hour tests and
  raises `MissingEquityBarsError` if a spec asks for one of them. It never
  falls back to 5-minute bars and never resamples daily bars to 1 hour.
- **Ticker collision:** the stored 1-hour `CL` file is WTI crude oil futures
  (`CL=F`), not a stock. The equity 1-hour path excludes it, even though the
  stored daily `CL` file is Colgate-Palmolive equity data.

`equity_1h_coverage(root)` returns the available 1-hour symbols, the excluded
non-equity symbols and the list of daily stock/ETF symbols without 1-hour
bars.

The 1-hour sample is short: one ETF (IWM), about 2.9 years. Treat 1-hour
results as a test of the path and that sample, not as a broad stock-market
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

The path is for single-symbol stock/ETF specs. It rejects a spec with
`scan_universe`, `pair_flip`, `sequential_legs`, `month_flow_*` or
`vix_term_*` blocks, because those use other data or portfolio logic.

## End-to-end proof: one done rule on the equity path

Rule tested: spec `d214beb0af74c2c3` (The Rumers, "This One Indicator Spots
Every Big Reversal (Simple & Proven)", status `ready`). It is one of the
already-tested rules in the repository. The rule is a short on IWM 1-hour
bars: after a red candle, enter short at the next bar open when price closes
below that candle's low; stop at the signal-bar high; target 2R; 1% risk per
trade; notional capped at 1x. The run uses the stored IWM 1-hour file above:
5,084 bars, 2024-02-01 to 2026-12-29. Default short borrow rate is 3.0% per
year. The random-entry control uses 200 runs.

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

These numbers come only from stored repo data. No data was downloaded, no
paid service was used, and no existing spec or result file was changed.

## Tests

`tests/test_backtest_equity.py` covers:

- a long daily known-answer trade at both 5 bp and 2 bp per side, with the
  benchmark and random-control output;
- short trades with the borrow formula checked against the trade record at
  several rates, the default 3.0%, partial/long zero borrow and configurable
  rate validation;
- the real 1-hour case on stored IWM bars, 1-hour hold formula, missing 1-hour
  symbols left out with a clear error, and the excluded 1-hour `CL` futures
  file;
- the end-to-end done-spec run on IWM 1-hour bars (470 trades, both cost views,
  benchmark and random control).

## Limits

- 1-hour bars exist only for IWM in this repository. No other stock or ETF has
  stored 1-hour bars, and no paid data or new download was added.
- The 1-hour sample starts 2024-02-01. It is one ETF over about 2.9 years, not a
  broad stock universe.
- Daily OHLC results depend on stored unadjusted OHLC and skip pre-2000
  close-only rows under the existing engine rule.
- Borrow cost uses entry notional and bars held. It does not use daily
  mark-to-market borrow balances, borrow-rate spikes, recalls or per-name
  locate quotes. The 3.0% default is a generic placeholder.
- No dividends, short dividend payments, taxes, leverage above 1x, margin
  interest, or market impact beyond one tick per fill.
- The equity path is single-symbol only. Results are historical simulations of
  rules on stored data, not investment advice.
