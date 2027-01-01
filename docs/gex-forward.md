# GEX forward record

`data/options/gex_forward.parquet` records the stored daily CBOE-derived GEX
snapshots so their later returns can be scored. It is a data record only.
Nothing on this page says that gamma or GEX predicts returns, and no
predictive claim is made.

## Definition

- **One row per stored options day and symbol.** The row uses the symbol-wide
  GEX row: `scope=both_roots` when the symbol has more than one option root,
  otherwise its single `scope=root` row. `option_root` and `scope` are kept on
  the forward row to show which GEX row was used.
- **Copied fields:** `net_gex`, `call_gex`, `put_gex`, `total_open_interest`,
  `gamma_flip_strike` from `gex.parquet`; `underlying_price` (spot) from
  `chains.parquet`.
- **Flip distance:** `flip_distance_pct = (gamma_flip_strike -
  underlying_price) / underlying_price * 100`. It is signed: positive means
  the flip is above spot and negative means below spot. It is `null` when
  either the flip or spot is missing.
- **Snapshot time:** `snapshot_date` and `snapshot_timestamp` identify the
  stored snapshot. Combined `both_roots` rows have null Bullflow metadata, so
  the time is taken from the symbol's root row (falling back to the CBOE
  source timestamp when no GEX timestamp exists).
- **Returns:** raw close-to-close returns from the daily close on
  `snapshot_date` to the close of the 1st, 5th, 21st and 63rd stored daily bar
  after that date: `return_next_day`, `return_1w`, `return_1m`, `return_1q`.
  No fees or slippage are applied. A horizon stays `null` while daily bars do
  not reach it. If there is no daily bar on the snapshot date, `base_close`
  and all four returns stay `null`; an older close is not substituted. A
  missing intermediate daily bar does not invent a bar; the next stored bar
  is used.
- **File:** exact 18 columns, Parquet zstd level 17. Row key is
  `(date, symbol)`. A rerun updates existing rows in place and never
  duplicates one.
- **Workflow:** `.github/workflows/options-archive.yml` runs the new step
  `Update GEX forward record` after `Fetch daily options and GEX archive`.
  The existing schedule (`15 22 * * 1-5` UTC) and the existing archive script
  and files are unchanged. The existing commit step stages `data/options`, so
  the forward file is committed with the day. Offline run:

```bash
PYTHONPATH=src .venv/bin/python scripts/data/gex_forward.py
```

## Current sample (stored through 2027-01-01)

- **Stored options days:** 1 (`2027-01-01`; snapshot date `2026-12-31`).
- **Forward rows:** 10 (one per symbol), 18 columns, 5,857 bytes, Parquet zstd 17.
- **Base close:** present for **10 of 10 symbols** on 2026-12-31 (`base_close_missing: 0`).
  NDX uses the stored Yahoo `^NDX` index daily series. The other 9 closes come
  from the 2026-12-31 daily bars filled on 2027-01-01 (27 bars for 2026-12-29..31;
  see `docs/data.md`).
- **Returns filled:** **0 of 40** (next-day 0/10, 1 week 0/10, 1 month 0/10,
  1 quarter 0/10). No stored daily bar is later than 2026-12-31 yet, so every
  horizon is open.

| Symbol | Rows | Days stored | Base close (2026-12-31) | Returns filled |
|---|---:|---:|---:|---:|
| AAPL | 1 | 1 | 337.3300 | 0 |
| AMD | 1 | 1 | 466.3700 | 0 |
| GLD | 1 | 1 | 326.8800 | 0 |
| IWM | 1 | 1 | 259.9400 | 0 |
| META | 1 | 1 | 703.1300 | 0 |
| NDX | 1 | 1 | 27,264.3613 | 0 |
| NVDA | 1 | 1 | 134.8500 | 0 |
| QQQ | 1 | 1 | 662.5200 | 0 |
| SPY | 1 | 1 | 723.4100 | 0 |
| TSLA | 1 | 1 | 389.9900 | 0 |
| **Total** | **10** | **1** | **10 of 10 present** | **0** |

**The sample is too small to say anything yet.** One stored day with zero
filled returns cannot show whether gamma predicts returns or anything else.

**Rule of thumb:** wait at least **63 trading days** (about 3 months, one
quarter) before the first honest look, because the 1-quarter horizon is still
open before then, and wait for at least **30 stored daily rows per symbol**
(the repo's minimum before a forward sample is treated as meaningful).
