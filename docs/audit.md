# Independent audit of published backtest and forward numbers

Date: 2026-12-30  
Base: `main` at `2e66323b` (working tree includes the independent auditor only)  
Scope: read-only recomputation from stored Parquet price files, stored YAML specs, stored run outputs, and the stored forward-call list. No engine or production data was changed.

## Verdict

- **Backtests: reproducible.** All 10 completed specs reproduced from the Parquet files and YAML specs. All **80 published metric values** (trades, win rate, profit factor and total return, at 5 bp and 2 bp per side) matched with **maximum absolute difference 0.0**. All **6,418 headline trade rows** matched field by field. The `summary.json` rows and scorecard claim rows also matched our values.
- **Forward calls: not fully reproducible from the current files.** Of the 20 sampled calls, **17 matched exactly** and **3 did not**. Every mismatch is BTC-USD. Dates, assets and directions are correct; the stored BTC prices are stale. They match the previous BTC daily file (before commit `e1afe727` rebuilt `data/daily/ticker=BTC-USD/part.parquet`) and were not regenerated in `data/forward/calls.json` / `summary.json`.
- **Real bug found:** yes, a forward-data freshness bug (not a backtest-engine bug). BTC-USD forward returns were left on pre-rebuild BTC prices. In the sample, 3 of 3 BTC-USD calls differed; a supplementary check of all 1,349 scored 1-week calls found **160/160 BTC-USD calls stale** and **0/1,189 non-BTC calls stale**.
- **Owner/next piece needed:** rerun forward scoring after the daily BTC rebuild, then regenerate forward bands, scorecards and site. Leave the backtest engine, specs, costs, caps and thresholds unchanged.

## Method

### Auditor code

New code lives only in `scripts/audit/` with auditor tests in `tests/test_audit.py`:

- `scripts/audit/replay.py`: independent YAML/Parquet loader, signaller, filler, sizing and cost simulator. It does **not** import `src.backtest` or any engine module.
- `scripts/audit/audit_backtests.py`: selects the 10 specs, runs both cost levels, compares with `data/backtest/<id>.json`, `data/backtest/summary.json` and `data/scorecards/index.json`.
- `scripts/audit/audit_forward.py`: deterministic stratified sample of 20 forward calls, recomputes entry/exit prices, 1-week returns and benchmark values from `data/daily/ticker=<asset>/part.parquet`, and checks claim dates, assets and directions.
- `scripts/audit/run_audit.py`: command-line runner; `pytest -q tests/test_audit.py` covers the auditor.

### Backtest conventions implemented independently

- Stored YAML spec; stored Parquet bars; manifest symbol exclusions; FOMC decision dates from `config/fomc_decision_dates.json`.
- Daily close-only rule: `open == high == low == close` rows are skipped by OHLC blocks; if close-only rows exist before 2000-01-01, the OHLC window starts at 2000-01-01 (this applies to AAPL `3ace55e26575b86a`, whose window starts 2000-01-03). Indicators use the full loaded series for warm-up.
- BTC 5m bars resampled with UTC epoch, left-labelled, left-closed buckets; partial buckets kept.
- Entry timing `next_open` or `close_of_bar` as stated in each spec.
- Fixed-risk sizing: 1% of current equity to the initial stop, notional capped at 1x equity.
- Fees: 5 bp (headline) and 2 bp (low-cost) per side, plus 1 tick ($0.01) adverse slippage per fill at both levels.
- Intrabar order: stop checked before target/exits (stop-first); gaps through stops fill at the open; gaps through targets fill at the open; entry-bar stop/target checks apply, except close-of-bar entries start checks on the next bar.
- `same_bar_close_exit` closes at the entry bar's close when the stop is not hit; `time_of_day_exit` closes at the close of the first bar at/after 13:00 New York time; `fpo_exit` closes at the next open in profit or else the first profitable close; prior-bar ATR stop uses SMA(14) true range.

### Selected 10 specs

All 7 channels with completed specs are represented: 5 daily specs (QQQ ×2, GLD, AAPL, XRP) and 5 intraday specs (SPY 5m, BTC-USD 1h, IWM 1h, BTC-USD 4h ×2). Every spec was recomputed at both 5 bp and 2 bp per side.

| Claim | Channel | Asset / timeframe | Side | Entry / exit / stop / target blocks | Bars loaded (window) |
| --- | --- | --- | --- | --- | ---: |
| `b7a254a0e673c208` | The Algorithmic Advantage | SPY 5m | long | fomc_entry; time_of_day_exit; signal_bar_extreme; none | 214,590 |
| `d0fecb79ec7e47f5` | Quantified Strategies | QQQ 1d | short | calendar_entry (day before 3rd Friday); same_bar_close_exit; signal_bar_extreme; none | 6,994 |
| `930afb32a1e0d7f1` | Quantified Strategies | GLD 1d | long | always; same_bar_close_exit; signal_bar_extreme; none | 5,561 |
| `3ace55e26575b86a` | PyQuant News | AAPL 1d | long | ma_cross 50/200; ma_cross_exit; signal_bar_extreme; none | 6,787 (from 2000-01-03) |
| `7be39b3ee9ba48ff` | PyQuant News | BTC-USD 1h | long | ma_cross 50/200; ma_cross_exit; signal_bar_extreme; none | 81,972 |
| `9d140ae408cb2c8f` | Algomatic Trading Database | QQQ 1d | long | momentum_cross 10; prev_high_exit 5; signal_bar_extreme; none | 6,994 |
| `ce2bc9c136c8978f` | The Rumers | IWM 1h | long | breakout 20 high; stop signal_bar_extreme; r_ladder 2R | 5,084 |
| `16de0bd7621a1d1e` | 投机实验室 | BTC-USD 4h | long | breakout 20 high; stop signal_bar_extreme; r_ladder 2R | 20,509 |
| `90d132fdb617a4eb` | 罗尼交易指南 | BTC-USD 4h | short | breakout 20 low; stop signal_bar_extreme; r_ladder 2R | 20,509 |
| `4848ec3bd05ff6d4` | 投机实验室 | XRP 1d | both | outside_bar + body_multiple 2 + close_beyond_prev_extreme; fpo_exit; prev_bar_extreme_atr (0.2×ATR14); none | 3,338 |

The two channels with no completed specs (`The Inner Circle Trader`, `HangukQuant Research`) have no backtest result to audit.

## Backtest results: 5 bp per side (headline)

Each numeric cell is **auditor / published / difference**, rounded for display; the comparison ran on full JSON values (tolerance 1e-8). Win rate is a fraction.

| Claim | Channel | Asset / tf | Trades (audit / pub / diff) | Win rate (audit / pub / diff) | Profit factor (audit / pub / diff) | Total return (audit / pub / diff) |
| --- | --- | --- | --- | --- | --- | --- |
| `b7a254a0e673c208` | The Algorithmic Advantage | SPY 5m | 11 / 11 / 0 | 0.6364 / 0.6364 / 0 | 5.4144 / 5.4144 / 0 | 0.0395 / 0.0395 / 0 |
| `d0fecb79ec7e47f5` | Quantified Strategies | QQQ 1d | 251 / 251 / 0 | 0.4502 / 0.4502 / 0 | 1.3000 / 1.3000 / 0 | 0.2032 / 0.2032 / 0 |
| `930afb32a1e0d7f1` | Quantified Strategies | GLD 1d | 4,350 / 4,350 / 0 | 0.3575 / 0.3575 / 0 | 0.6634 / 0.6634 / 0 | -0.9823 / -0.9823 / 0 |
| `3ace55e26575b86a` | PyQuant News | AAPL 1d | 13 / 13 / 0 | 0.1538 / 0.1538 / 0 | 16.3852 / 16.3852 / 0 | 4.6604 / 4.6604 / 0 |
| `7be39b3ee9ba48ff` | PyQuant News | BTC-USD 1h | 269 / 269 / 0 | 0.0818 / 0.0818 / 0 | 1.9703 / 1.9703 / 0 | 3.1974 / 3.1974 / 0 |
| `9d140ae408cb2c8f` | Algomatic Trading Database | QQQ 1d | 434 / 434 / 0 | 0.4378 / 0.4378 / 0 | 0.8041 / 0.8041 / 0 | -0.2596 / -0.2596 / 0 |
| `ce2bc9c136c8978f` | The Rumers | IWM 1h | 147 / 147 / 0 | 0.3061 / 0.3061 / 0 | 0.7983 / 0.7983 / 0 | -0.1517 / -0.1517 / 0 |
| `16de0bd7621a1d1e` | 投机实验室 | BTC-USD 4h | 507 / 507 / 0 | 0.3964 / 0.3964 / 0 | 1.1470 / 1.1470 / 0 | 0.8404 / 0.8404 / 0 |
| `90d132fdb617a4eb` | 罗尼交易指南 | BTC-USD 4h | 391 / 391 / 0 | 0.3427 / 0.3427 / 0 | 0.9675 / 0.9675 / 0 | -0.0846 / -0.0846 / 0 |
| `4848ec3bd05ff6d4` | 投机实验室 | XRP 1d | 45 / 45 / 0 | 0.0444 / 0.0444 / 0 | 0.0887 / 0.0887 / 0 | -0.4805 / -0.4805 / 0 |

## Backtest results: 2 bp per side (low-cost view)

Same format: **auditor / published / difference**.

| Claim | Channel | Asset / tf | Trades (audit / pub / diff) | Win rate (audit / pub / diff) | Profit factor (audit / pub / diff) | Total return (audit / pub / diff) |
| --- | --- | --- | --- | --- | --- | --- |
| `b7a254a0e673c208` | The Algorithmic Advantage | SPY 5m | 11 / 11 / 0 | 0.6364 / 0.6364 / 0 | 8.1504 / 8.1504 / 0 | 0.0463 / 0.0463 / 0 |
| `d0fecb79ec7e47f5` | Quantified Strategies | QQQ 1d | 251 / 251 / 0 | 0.4661 / 0.4661 / 0 | 1.5548 / 1.5548 / 0 | 0.3542 / 0.3542 / 0 |
| `930afb32a1e0d7f1` | Quantified Strategies | GLD 1d | 4,350 / 4,350 / 0 | 0.4011 / 0.4011 / 0 | 0.8213 / 0.8213 / 0 | -0.8232 / -0.8232 / 0 |
| `3ace55e26575b86a` | PyQuant News | AAPL 1d | 13 / 13 / 0 | 0.1538 / 0.1538 / 0 | 17.2795 / 17.2795 / 0 | 4.6921 / 4.6921 / 0 |
| `7be39b3ee9ba48ff` | PyQuant News | BTC-USD 1h | 269 / 269 / 0 | 0.0818 / 0.0818 / 0 | 2.2424 / 2.2424 / 0 | 3.9016 / 3.9016 / 0 |
| `9d140ae408cb2c8f` | Algomatic Trading Database | QQQ 1d | 434 / 434 / 0 | 0.4608 / 0.4608 / 0 | 0.9193 / 0.9193 / 0 | -0.1076 / -0.1076 / 0 |
| `ce2bc9c136c8978f` | The Rumers | IWM 1h | 147 / 147 / 0 | 0.3061 / 0.3061 / 0 | 0.8937 / 0.8937 / 0 | -0.0771 / -0.0771 / 0 |
| `16de0bd7621a1d1e` | 投机实验室 | BTC-USD 4h | 507 / 507 / 0 | 0.3964 / 0.3964 / 0 | 1.1890 / 1.1890 / 0 | 1.1370 / 1.1370 / 0 |
| `90d132fdb617a4eb` | 罗尼交易指南 | BTC-USD 4h | 391 / 391 / 0 | 0.3427 / 0.3427 / 0 | 1.0062 / 1.0062 / 0 | 0.0163 / 0.0163 / 0 |
| `4848ec3bd05ff6d4` | 投机实验室 | XRP 1d | 45 / 45 / 0 | 0.0444 / 0.0444 / 0 | 0.0913 / 0.0913 / 0 | -0.4738 / -0.4738 / 0 |

### Trade-level, summary and scorecard checks

- **Trade-level:** all 6,418 published headline trade rows matched on side, signal/entry/exit bars and timestamps, raw/fill prices, stop, exit reason, size, notional, fees, risk and PnL. Maximum absolute field difference: 0.0.
- **`data/backtest/summary.json`:** all 10 rows matched their per-spec result JSON and our recomputation on trades, win rate, profit factor, total return and the 2 bp low-cost fields (0 mismatches).
- **`data/scorecards/index.json`:** claim rows matched on trades, profit factor and total return at both 5 bp and 2 bp, and on `winning` / `winning_2bp` (0 mismatches). The two rows with fewer than 20 trades (`b7a254a0e673c208`, 11 trades; `3ace55e26575b86a`, 13 trades) are marked `counted: false` with `excluded_reason: fewer_than_20_trades`, as the scoring rules require.
- **Scorecard scores:** recomputing each claim score from the scorecard's own stored drawdown, random-control percentile and out-of-sample components reproduces the displayed 2-decimal scores exactly. The unrounded values differ from the displayed scores by at most 0.0048; that is display rounding only. This check does not independently recompute drawdown/random-control/OOS components.

| Claim | Counted | Excluded reason | Scorecard trades / audit | PF5 SC / audit | Ret5 SC / audit | PF2 SC / audit | Ret2 SC / audit | Score SC / recalc | Score2 SC / recalc |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `b7a254a0e673c208` | false | fewer_than_20_trades | 11 / 11 | 5.4144 / 5.4144 | 0.0395 / 0.0395 | 8.1504 / 8.1504 | 0.0463 / 0.0463 | 57.93 / 57.93 | 58.11 / 58.11 |
| `d0fecb79ec7e47f5` | true | — | 251 / 251 | 1.3000 / 1.3000 | 0.2032 / 0.2032 | 1.5548 / 1.5548 | 0.3542 / 0.3542 | 67.73 / 67.73 | 75.17 / 75.17 |
| `930afb32a1e0d7f1` | true | — | 4,350 / 4,350 | 0.6634 / 0.6634 | -0.9823 / -0.9823 | 0.8213 / 0.8213 | -0.8232 / -0.8232 | 8.29 / 8.29 | 12.81 / 12.81 |
| `3ace55e26575b86a` | false | fewer_than_20_trades | 13 / 13 | 16.3852 / 16.3852 | 4.6604 / 4.6604 | 17.2795 / 17.2795 | 4.6921 / 4.6921 | 64.86 / 64.86 | 65.01 / 65.01 |
| `7be39b3ee9ba48ff` | true | — | 269 / 269 | 1.9703 / 1.9703 | 3.1974 / 3.1974 | 2.2424 / 2.2424 | 3.9016 / 3.9016 | 60.97 / 60.97 | 62.89 / 62.89 |
| `9d140ae408cb2c8f` | true | — | 434 / 434 | 0.8041 / 0.8041 | -0.2596 / -0.2596 | 0.9193 / 0.9193 | -0.1076 / -0.1076 | 27.46 / 27.46 | 36.71 / 36.71 |
| `ce2bc9c136c8978f` | true | — | 147 / 147 | 0.7983 / 0.7983 | -0.1517 / -0.1517 | 0.8937 / 0.8937 | -0.0771 / -0.0771 | 32.41 / 32.41 | 36.55 / 36.55 |
| `16de0bd7621a1d1e` | true | — | 507 / 507 | 1.1470 / 1.1470 | 0.8404 / 0.8404 | 1.1890 / 1.1890 | 1.1370 / 1.1370 | 45.29 / 45.29 | 47.12 / 47.12 |
| `90d132fdb617a4eb` | true | — | 391 / 391 | 0.9675 / 0.9675 | -0.0846 / -0.0846 | 1.0062 / 1.0062 | 0.0163 / 0.0163 | 33.57 / 33.57 | 37.63 / 37.63 |
| `4848ec3bd05ff6d4` | true | — | 45 / 45 | 0.0887 / 0.0887 | -0.4805 / -0.4805 | 0.0913 / 0.0913 | -0.4738 / -0.4738 | 8.97 / 8.97 | 9.36 / 9.36 |

## Forward-call audit (20-call sample)

### Method

- Deterministic seeded random sample: **two 1-week scored calls per channel**, using `random.Random(20261230)` over sorted calls per channel. Ten channels × 2 = 20 calls.
- For each call checked:
  - **Claim date:** compared stored `call_date` with the source date (`claim` → claim `published_at`; `video` → catalog video date or watch-page fallback in `video_dates.json`).
  - **Asset and direction:** compared direction with the claim record; checked ticker file exists and matches `call_id` suffix/asset. `mapped` means the claim named an alias or multi-asset text resolved to the stored ETF/ticker (e.g. GOLD → GLD, CL → USO, BTC → BTC-USD); all 20 checks passed.
  - **Price rows used:** loaded `data/daily/ticker=<asset>/part.parquet`; entry row is the first stored daily bar strictly after the call date; exit row is the fifth stored bar after the call date; return = exit close / entry open − 1. No fees/slippage, matching `docs/forward-returns.md`.
  - Rechecked benchmark (SPY for stocks/ETFs/FX, BTC-USD for crypto), excess, directional return and `right` flag.
- **Result:** 20/20 claim dates matched, 20/20 direction checks matched, 20/20 asset checks matched, 20/20 entry and exit dates matched. Numeric values: 160 checked, 139 matched; mismatch is confined to the three BTC-USD calls (21 numeric fields).

In the table below, `raw` is the published 1-week raw return, `diff` is auditor minus published in basis points, and the entry/exit columns are the exact daily rows used (entry row open; exit row close). `MATCH` means every checked field agreed; `MISMATCH` means price/return/benchmark fields differed.

| Call | Channel | Call date (source) | Asset / direction | Entry row (date @ open) | Exit row (5th bar date @ close) | Stored 1w raw | Audit 1w raw | Diff (bp) | Status |
| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | --- |
| `25b7918603d9abec:GLD` | Algomatic Trading Database | 2026-04-19 (claim) | GLD short | 2026-04-20 @ 443.13 | 2026-04-24 @ 433.25 | -0.022296 | -0.022296 | +0.00 | MATCH |
| `cbff2d0a6632319b:QQQ` | Algomatic Trading Database | 2025-05-07 (claim) | QQQ short | 2025-05-08 @ 488.53 | 2025-05-14 @ 518.68 | 0.061716 | 0.061716 | +0.00 | MATCH |
| `cea1e3ff140d7995:COIN` | HangukQuant Research | 2024-04-10 (claim) | COIN long | 2024-04-11 @ 250.99 | 2024-04-17 @ 213.78 | -0.148253 | -0.148253 | +0.00 | MATCH |
| `7af8e795bada6d19:ALL` | HangukQuant Research | 2023-12-21 (claim) | ALL short | 2023-12-22 @ 135.85 | 2023-12-29 @ 139.98 | 0.030401 | 0.030401 | +0.00 | MATCH |
| `33d7b4ef1d0be289:MSFT` | PyQuant News | 2026-03-30 (claim) | MSFT short | 2026-03-31 @ 364.55 | 2026-04-07 @ 372.29 | 0.021232 | 0.021232 | +0.00 | MATCH |
| `2f07e967dca25e4c:MSFT` | PyQuant News | 2026-08-25 (claim) | MSFT long | 2026-08-26 @ 487.85 | 2026-09-01 @ 501.02 | 0.026996 | 0.026996 | +0.00 | MATCH |
| `c7f82bf75c01585e:SPY` | Quantified Strategies | 2026-12-02 (claim) | SPY short | 2026-12-03 @ 733.10 | 2026-12-09 @ 724.75 | -0.011390 | -0.011390 | +0.00 | MATCH |
| `a8dbea7db3691920:BTC-USD` | Quantified Strategies | 2026-02-18 (claim) | BTC-USD long | 2026-02-19 @ 66,461.00 | 2026-02-23 @ 64,656.02 | -0.027232 | -0.027158 | +0.73 | **MISMATCH** |
| `17c5a2eacb1116f8:BTC-USD` | Swing Trading and Coffee | 2026-12-22 (claim) | BTC-USD short | 2026-12-23 @ 48,033.77 | 2026-12-27 @ 49,282.20 | 0.026123 | 0.025991 | -1.32 | **MISMATCH** |
| `083d4bf58ab99a41:BTC-USD` | Swing Trading and Coffee | 2026-12-22 (claim) | BTC-USD short | 2026-12-23 @ 48,033.77 | 2026-12-27 @ 49,282.20 | 0.026123 | 0.025991 | -1.32 | **MISMATCH** |
| `17d8518eb7341846:COIN` | The Algorithmic Advantage | 2026-10-27 (claim) | COIN short | 2026-10-28 @ 157.16 | 2026-11-03 @ 145.45 | -0.074510 | -0.074510 | +0.00 | MATCH |
| `0b051c91e2dfff3c:MAR` | The Algorithmic Advantage | 2026-11-25 (claim) | MAR long | 2026-11-27 @ 416.44 | 2026-12-03 @ 424.05 | 0.018274 | 0.018274 | +0.00 | MATCH |
| `ad421d6083a01119:QQQ` | The Inner Circle Trader | 2026-06-09 (video) | QQQ short | 2026-06-10 @ 701.66 | 2026-06-16 @ 729.86 | 0.040190 | 0.040190 | +0.00 | MATCH |
| `06bc61da0dba8d1f:PM` | The Inner Circle Trader | 2026-07-24 (video) | PM short | 2026-07-27 @ 193.00 | 2026-07-31 @ 190.82 | -0.011295 | -0.011295 | +0.00 | MATCH |
| `31bdaa43a8acdbaf:QQQ` | The Rumers | 2026-02-14 (video) | QQQ long | 2026-02-17 @ 598.38 | 2026-02-23 @ 601.41 | 0.005064 | 0.005064 | +0.00 | MATCH |
| `5d9cc4dbed92f7bf:QQQ` | The Rumers | 2026-02-14 (video) | QQQ long | 2026-02-17 @ 598.38 | 2026-02-23 @ 601.41 | 0.005064 | 0.005064 | +0.00 | MATCH |
| `5f873139d3de072c:QQQ` | 投机实验室 | 2026-03-07 (video) | QQQ long | 2026-03-09 @ 594.23 | 2026-03-13 @ 593.72 | -0.000858 | -0.000858 | +0.00 | MATCH |
| `0c8d4fca181a9cc5:SPY` | 投机实验室 | 2026-11-06 (video) | SPY short | 2026-11-09 @ 741.95 | 2026-11-13 @ 754.37 | 0.016740 | 0.016740 | +0.00 | MATCH |
| `17f8beabd4fc6d4b:USO` | 罗尼交易指南 | 2026-10-05 (video) | USO long | 2026-10-06 @ 142.32 | 2026-10-12 @ 151.03 | 0.061200 | 0.061200 | +0.00 | MATCH |
| `940b1c85197f2d12:USO` | 罗尼交易指南 | 2026-10-04 (video) | USO long | 2026-10-05 @ 144.64 | 2026-10-09 @ 148.20 | 0.024613 | 0.024613 | +0.00 | MATCH |

### Mismatch details and explanation

All three mismatched sample calls are BTC-USD. The five daily rows used (same dates as stored) are from the current `data/daily/ticker=BTC-USD/part.parquet`; entry and exit dates agree, but levels differ:

| Call | Entry date | Stored entry | Audit entry | Entry diff | Exit date | Stored exit | Audit exit | Exit diff | Stored raw | Audit raw | Raw diff |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `a8dbea7db3691920:BTC-USD` | 2026-02-19 | 66,425.625000 | 66,461.00 | +35.375 | 2026-02-23 | 64,616.738281 | 64,656.02 | +39.282 | -0.027232 | -0.027158 | +0.73 bp |
| `17c5a2eacb1116f8:BTC-USD` | 2026-12-23 | 47,983.519531 | 48,033.77 | +50.250 | 2026-12-27 | 49,236.988281 | 49,282.20 | +45.212 | 0.026123 | 0.025991 | -1.32 bp |
| `083d4bf58ab99a41:BTC-USD` | 2026-12-23 | 47,983.519531 | 48,033.77 | +50.250 | 2026-12-27 | 49,236.988281 | 49,282.20 | +45.212 | 0.026123 | 0.025991 | -1.32 bp |

What kind of difference this is:

- **Not rounding, entry/exit convention, missing bars, or an adjustment/split.** Entry and exit dates and trading-day counts agree exactly; non-BTC calls match exactly. The stored BTC forward prices match the **old** BTC daily file at commit `00e0bfe8` exactly for all 160 BTC-USD 1-week calls (160/160). Commit `e1afe727` rebuilt `data/daily/ticker=BTC-USD/part.parquet`, but `data/forward/calls.json` and `summary.json` still carry prices computed from the pre-rebuild series. This is a stale-pipeline/input-refresh bug.
- **Sample size of difference:** in the 20-call sample, 3/20 calls mismatch (all BTC), 21/160 numeric values mismatch; maximum return difference is **1.32 bp** and maximum price difference is **$50.25**. In the supplementary all-call check of scored 1-week calls, all 160 BTC-USD calls mismatch with maximum raw-return difference **0.00511 (51.1 bp)**, maximum entry price difference **$170.55**, maximum exit price difference **$311.92**; no 1-week `right` flag changed, but the published BTC returns/hit margins are still computed on superseded prices.
- **Real bug:** stale BTC-USD forward data after the daily BTC rebuild. Fix is left for the next piece because `data/forward/`, `data/scorecards/` and other git-tracked data are out of scope here. Re-run forward scoring on the rebuilt daily series, then regenerate the forward summary/bands/scorecard site rows; do not change the backtest engine, specs, thresholds, costs or caps.

## Honest verdict

Can the published numbers be reproduced?

- **Backtests: yes, exactly for the 10 audited specs.** This is a strong sample across all 7 channels with completed specs, 5 daily and 5 intraday timeframes, both 5 bp and 2 bp cost views, and several execution families (next-open, close-of-bar, FOMC/time exit, calendar/same-bar close, moving-average/momentum, breakout + 2R ladder, outside-bar + ATR stop + FPO exit). The full 85 completed-spec set was not recomputed by this piece.
- **Forward calls: mostly, but not BTC-USD.** 17/20 sample calls and 1,189/1,189 non-BTC 1-week scored calls reproduce exactly. The 3 BTC-USD sample calls do not reproduce from the current stored BTC daily file because their stored prices predate the `e1afe727` BTC rebuild; all 160 BTC-USD 1-week calls in the file show the same stale-price pattern. The 1-month/1-quarter/1-year forward horizons were not independently recomputed in this audit.
- **Scorecards:** claim-level underlying values for the audited claims agree; displayed scores agree after 2-decimal rounding. Score formula check used stored score components, not an independent drawdown/random-control recomputation.
- **Owner input needed:** approve the next piece to rerun forward scoring (and downstream forward bands/scorecard/site) after the BTC daily rebuild and publish the corrected BTC-USD forward numbers; no backtest engine/spec/cost decision is needed from this audit.

## Reproduce

```sh
.venv/bin/python scripts/audit/run_audit.py --json /tmp/audit_results.json
.venv/bin/python -m pytest -q tests/test_audit.py
```
