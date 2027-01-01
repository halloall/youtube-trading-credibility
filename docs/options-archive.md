# Daily options and GEX archive

Start of a daily compact archive for the options and order-flow data gap.
Fifteen blocked specs name options Gamma-GEX, option chains or order-flow
data. Free sources only give a current snapshot, so history must start now.
This archive does not rerun rules, change specs or rebuild backtest,
scorecard, rule-card or site outputs.

Each day has two layers under `data/options/YYYY-MM-DD/`: gzip raw responses
for the four main symbols, plus compact Parquet tables for all ten symbols.
The script is `scripts/data/options_archive.py` (libraries
`src/options_archive/archive.py` and `src/options_archive/derive_gex.py`).
The workflow is `.github/workflows/options-archive.yml`.

## Sources

### 1. CBOE delayed option chains

- Request URL: `https://cdn.cboe.com/api/global/delayed_quotes/options/{SYMBOL}.json`
- Index symbol: NDX uses `https://cdn.cboe.com/api/global/delayed_quotes/options/_NDX.json`
  and is stored with logical symbol `NDX`. Other symbols use the uppercase
  ticker.
- Request headers: browser-like `User-Agent` and `Referer: https://www.cboe.com/`
  plus `Accept: application/json, text/plain, */*`. The endpoint redirects
  from `cdn.cboe.com` to `cdn-api.cboe.com`; redirects must be followed.
- Data: one full delayed chain current snapshot, no date or expiry parameter.
  Root keys include `timestamp` and `data`; `data.options[]` has the OCC
  `option` id, `bid`, `ask`, `last_trade_price`, `volume`, `open_interest`,
  `gamma`, `delta`, `vega`, `theta`, `rho` and `iv`.
- The root `timestamp` is a string without a stated timezone. It is kept as
  the raw string in `chains.parquet.source_timestamp` and in the index row;
  no timezone is guessed.
- Limits: delayed data (15 minutes), no history, no documented rate limit, SLA
  or schema contract. Treat the CDN JSON as an unstable internal surface.
- Terms caution: CBOE delayed-quotes notices and site terms restrict automated
  extraction and copying without consent. This archive is a small personal /
  internal research record and is not redistribution. A runner IP can be
  blocked; a block is recorded as a failed status row, never worked around
  with proxies, logins or keys. Get CBOE permission for any broader use.

### 2. Bullflow free closing GEX and options-flow summaries

- Closing GEX summary:
  `https://api.bullflow.io/v1/gexClosingSnapshotSummary?ticker={TICKER}`
- Closing options-flow summary:
  `https://api.bullflow.io/v1/optionsFlowClosingSnapshotSummary?ticker={TICKER}`
- No API key, account, cookie or special header is needed. Requests use a
  simple `User-Agent` and `Accept: application/json`.
- GEX fields include `response_type` (`eod_snapshot_summary`), `ticker`,
  `snapshot_date`, `snapshot_timestamp`, `updated_at`, `timezone`,
  `spot_price`, `total_net_gex` (USD per 1% move), `max_positive`,
  `max_negative`, `top_strikes` (at most 12) and `options_flow_available`.
  The free response is a closing summary, not the full strike-by-expiry GEX
  surface; the full history / strike data is paid and is not used.
- The free GEX summary reports only `total_net_gex`; it does **not** report
  call GEX, put GEX, a gamma flip strike or total open interest. The archive
  keeps Bullflow's number in `gex.parquet.total_gex` with
  `total_gex_source=bullflow` and fills the other GEX columns from stored
  CBOE chains with source `cboe_derived`. Optional Bullflow keys
  (`call_gex`/`call_net_gex`, `put_gex`/`put_net_gex`,
  `gamma_flip_strike`/`gamma_flip`, `total_open_interest`/`open_interest`)
  are still parsed for validation, but they do not overwrite the derived
  columns.
- Options-flow fields include `response_type`
  (`options_flow_closing_summary`), `ticker`, `snapshot_date`, `timezone`,
  `trade_count`, `total_premium`, call/put counts and premiums, sweep/block
  and bid/ask/mid counts, `latest_trade_at`, `top_trades` (at most 12 largest
  premium trades) and an embedded `gex_summary`.
- Limits: 60 requests per fixed minute per client IP; over the limit returns
  HTTP 429 with `Retry-After` (the run records the failure and moves on; it
  makes 30 requests at most for 10 symbols: 10 CBOE + 10 GEX + 10 flow).
  The closing endpoints return the previous trading session, have no date
  parameter and no history on the free tier. `snapshot_date` can differ by
  ticker/feed around rollover; rows record the dates the source returns.
- Terms caution: Bullflow terms allow documented API access within rate and
  license limits and restrict redistribution or commercial data products;
  standard use is personal/internal unless authorized in writing.

## Symbol list

Default: `SPY QQQ IWM NDX AAPL GLD TSLA AMD META NVDA` (10 symbols). It covers
the main index/ETF chain names and the names tested most in `specs/`
(`AAPL`, `GLD`, `TSLA`, `AMD`, `META`, `NVDA`). Override with `--symbols`.
Tickers are uppercase letters/digits; an unsupported ticker is stored as a
failed row and never stops the other symbols.

Raw retention is limited to `SPY QQQ IWM NDX` (`RAW_SYMBOLS`). The Parquet
tables cover all requested symbols, including the other six.

## Store layout

```text
data/options/YYYY-MM-DD/
  raw/
    cboe_SPY.json.gz
    bullflow_gex_SPY.json.gz
    bullflow_flow_SPY.json.gz
    cboe_QQQ.json.gz
    bullflow_gex_QQQ.json.gz
    bullflow_flow_QQQ.json.gz
    cboe_IWM.json.gz
    bullflow_gex_IWM.json.gz
    bullflow_flow_IWM.json.gz
    cboe_NDX.json.gz
    bullflow_gex_NDX.json.gz
    bullflow_flow_NDX.json.gz
    # only these 4 symbols have raw files (12 files when all 4 succeed)
  chains.parquet            # tidy option chain rows, all 10 symbols + option_root, zstd 17
  gex.parquet               # per-root + both_roots Bullflow total + CBOE-derived GEX, zstd 17
  index.json                # rows, totals and size guard result
```

### Retention note

- **Raw gzip only for 4 symbols:** raw source responses are kept as `.json.gz`
  only for `SPY`, `QQQ`, `IWM` and `NDX` (all three responses per symbol:
  CBOE chain, Bullflow GEX, Bullflow options flow). Gzip uses level 9 with
  `mtime=0`; decompression returns the exact original response bytes.
- **Parquet for all 10 symbols:** `chains.parquet` holds CBOE chain rows for
  every symbol that succeeded, including the six without raw files, with the
  raw CBOE `option_root` on each row. `gex.parquet` holds one `scope=root`
  row per symbol root plus one `scope=both_roots` row for each symbol with
  more than one root (the union of Bullflow GEX symbols and chain symbols).
  A Bullflow total is kept once on the root row matching the logical symbol.
- **Non-raw symbols:** CBOE and Bullflow GEX raw responses are not written as
  files; their data goes into the Parquet tables (index `storage` is
  `chains_parquet` or `gex_parquet`, `raw_stored` is `false`, `file`/`path`
  are `null`, `stored_bytes` is 0). Their Bullflow options-flow responses are
  requested and validated but not retained (`storage: not_retained`).
- **No duplicate storage:** a symbol is either in the raw gzip layer or only
  in the Parquet layer; an old flat day is converted and its old uncompressed
  files are removed by the migration command.
- Stored bytes are the compressed/Parquet bytes on disk. The index still
  records the original uncompressed byte count and the SHA-256 of the
  uncompressed bytes for every successful source response.
- The folder date is the UTC run date by default, or the value of `--date`
  (`YYYY-MM-DD`). It is the archive capture day. Source session dates are
  recorded in the rows: Bullflow `snapshot_date` and CBOE `snapshot_timestamp`.

## Parquet schemas

Both tables are written with PyArrow
`write_table(..., compression="zstd", compression_level=17)`. Parquet metadata
reports `ZSTD` compression.

### `chains.parquet`

One row per option contract in each successful CBOE chain. Exact 17 columns:

| Column | Type | Source |
|---|---|---|
| `symbol` | string | logical ticker (`NDX`, not `_NDX`) |
| `option_root` | string | raw CBOE option root from the OCC id (`NDX` vs `NDXP`, `SPY` vs `B1SPY`) |
| `source_timestamp` | string | CBOE payload `timestamp`, raw string; timezone not stated |
| `expiry` | date32 | OCC id `YYMMDD` -> `20YY-MM-DD` |
| `strike` | float64 | OCC id 8-digit strike / 1000 |
| `option_type` | string | `call` or `put` from OCC `C`/`P` |
| `bid` | float64 | contract `bid` |
| `ask` | float64 | contract `ask` |
| `last` | float64 | contract `last_trade_price` |
| `volume` | int64 | contract `volume` |
| `open_interest` | int64 | contract `open_interest` |
| `implied_volatility` | float64 | contract `iv` |
| `delta` | float64 | contract `delta` |
| `gamma` | float64 | contract `gamma` |
| `theta` | float64 | contract `theta` |
| `vega` | float64 | contract `vega` |
| `underlying_price` | float64 | chain `data.current_price` |

Missing or null numeric source values stay null; no value is filled or
computed. Contract rows with an unparseable OCC id fail that CBOE row and are
not written as invented data.

### `gex.parquet`

One `option_root` / `scope=root` row per symbol root from the union of
Bullflow closing GEX rows and roots present in `chains.parquet`, plus one
`option_root=both_roots` / `scope=both_roots` row for each symbol with more
than one root. Symbols with one root get one root row and no combined row.
Exact 21 columns, zstd 17:

| Column | Type | Source |
|---|---|---|
| `symbol` | string | logical ticker (`NDX` covers rows for roots `NDX`, `NDXP` and `both_roots`) |
| `option_root` | string | raw CBOE option root for a root row, or `both_roots` for a combined row |
| `scope` | string | `root` or `both_roots` |
| `snapshot_date` | string | Bullflow `snapshot_date` on the root row matching the symbol (`null` on other root, both_roots and chain-only rows) |
| `snapshot_timestamp` | string | Bullflow `snapshot_timestamp` where provided (same row placement as `snapshot_date`) |
| `total_gex` | float64 | Bullflow reported `total_net_gex`, preserved unchanged |
| `total_gex_source` | string | `bullflow` |
| `net_gex` | float64 | CBOE-derived net GEX (`call_gex + put_gex`) |
| `net_gex_source` | string | `cboe_derived` |
| `call_gex` | float64 | CBOE-derived call GEX |
| `call_gex_source` | string | `cboe_derived` |
| `put_gex` | float64 | CBOE-derived put GEX (zero or negative) |
| `put_gex_source` | string | `cboe_derived` |
| `gamma_flip_strike` | float64 | CBOE-derived base flip strike; `null` if no crossing |
| `gamma_flip_strike_source` | string | `cboe_derived` |
| `gamma_flip_strike_low` | float64 | CBOE-derived lower flip bound (1% OI shift); `null` if not found |
| `gamma_flip_strike_low_source` | string | `cboe_derived` |
| `gamma_flip_strike_high` | float64 | CBOE-derived upper flip bound (1% OI shift); `null` if not found |
| `gamma_flip_strike_high_source` | string | `cboe_derived` |
| `total_open_interest` | int64 | CBOE-derived sum of reported open interest |
| `total_open_interest_source` | string | `cboe_derived` |

`total_gex` is Bullflow's reported `total_net_gex` and is never overwritten by
the derived `net_gex`. It stays on the root row whose `option_root` equals the
logical symbol; other root rows and `both_roots` rows have `null` Bullflow
metadata/total. Source labels are always the constant strings `bullflow` or
`cboe_derived`, even when the value is `null`. The free Bullflow summary
reports only `total_net_gex`; optional parser keys are not written into the
derived columns. A symbol present in Bullflow rows but absent from the chain
keeps one Bullflow row (`scope=root`, `option_root=symbol`) with `null`
derived values; a chain-only symbol gets its root and `both_roots` rows with
`null` Bullflow metadata/total and derived values. Because a symbol can now
have several rows, read by `option_root` or `scope`; do not key a dict only on
`symbol`.

#### Derived GEX convention and units

For each symbol, expiry and total, CBOE-derived GEX uses the dealer
convention: calls are positive, puts are negative, and each contract is
weighted by `gamma x open_interest x underlying_price squared`. Values are in
USD per 1% move (the 100 contract multiplier and 0.01 move factor cancel), so
they compare directly with Bullflow's `total_net_gex`. The gamma flip strike
is the linearly interpolated zero crossing of cumulative net GEX by ascending
strike (the crossing nearest the underlying spot if there are several; `null`
if none), and the low/high range reclassifies up to 1% of each strike's
combined call+put open interest between calls and puts (capped by the side
moved from; puts-to-calls gives the lower bound, calls-to-puts the upper
bound). **This value is an estimate from one delayed CBOE snapshot, not
observed dealer positioning or a history.**

`src/options_archive/derive_gex.py` (re-exported by `archive.py`) provides
`derive_gex_for_day(path_or_day_dir)`, which reads `chains.parquet` for a day,
plus `derive_gex_from_rows(rows)` and
`compute_gex_metrics(rows, *, oi_shift_fraction=0.01)`. The day result has
`per_symbol` (one `scope=root` row per symbol root plus one `scope=both_roots`
row when a symbol has more than one root), `per_expiry` (one root-scoped row
per symbol+root+expiry) and `total` (grand total across symbols using root
rows once so combined rows are not double-counted; symbol `ALL`, with
flips `null` and `gamma_flip_note: multi_symbol` when more than one symbol
because strikes are not comparable across underlyings; a single-symbol total
copies the combined flip). Rows without `option_root` fall back to the
symbol as a single root, so old chain rows still derive.

Edge rules:

- All expiries are included with equal weight, including same-day/zero-day
  expiries; there is no DTE filter or expiry weighting.
- Zero or missing `gamma` adds zero GEX and does not create a flip crossing,
  but its reported open interest still counts in `total_open_interest`.
  Missing or nonpositive open interest adds no GEX and no OI; missing gamma
  with reported OI still counts that OI.
- Missing `underlying_price` makes GEX and flip fields `null` while OI still
  sums; unknown `option_type` is ignored for GEX.
- Multiple zero crossings use the crossing nearest spot; with no crossing the
  base flip and range are `null`. If a 1% shift scenario has no crossing, that
  bound is `null`.
- A chain short a symbol keeps the Bullflow row with derived fields `null`;
  chain-only symbols are appended with Bullflow metadata/total `null`. No
  value is invented.

Offline rewrite of a stored day uses
`update_gex_with_derived(data_dir, date_str, *, max_day_bytes=SIZE_LIMIT_BYTES)`
or the CLI:

```bash
PYTHONPATH=src .venv/bin/python scripts/data/options_archive.py \
  --derive-gex --date 2027-01-01
```

It reads `chains.parquet`, preserves Bullflow totals, snapshot fields and
index rows, appends chain-only symbols, rewrites `gex.parquet` and updates the
index `stored_bytes`, `file_count`, `size_limit_bytes` and `size_limit_ok`
fields (top-level and `summary`); it writes the index before raising
`ArchiveSizeError` if over the limit. New days compute these columns in the
live writer automatically.

## `index.json`

`index.json` keeps one row per attempt for all 30 default attempts (CBOE,
Bullflow GEX and Bullflow options flow for each of the 10 symbols). It has
`schema`, `date`, `generated_at`, `sources` (URL templates), `symbols`,
`http_calls`, `rows`, top-level totals, and `summary`.

Each `rows[]` entry has:

| Field | Meaning |
|---|---|
| `source` | `cboe` or `bullflow` |
| `feed` | `option_chain`, `gex` or `options_flow` |
| `symbol` | logical ticker (`NDX`, not `_NDX`) |
| `url` | exact source URL requested |
| `http_status` | HTTP status code, or `null` on a network error |
| `status` | `stored` for a parsed successful response, or `failed` |
| `original_bytes` | uncompressed response bytes (0 for a failure) |
| `bytes` | same value as `original_bytes` (kept for compatibility) |
| `stored_bytes` | gzip file bytes for a raw-stored row; 0 for non-raw or failed rows |
| `sha256` | SHA-256 hex digest of the **uncompressed** response bytes, or `null` on failure |
| `raw_stored` | `true` only when a `.json.gz` file was written under `raw/` |
| `storage` | `raw_gzip`, `chains_parquet`, `gex_parquet` or `not_retained` |
| `file` | raw relative path (`raw/cboe_SPY.json.gz`), or `null` for non-raw/failed |
| `path` | repo/cwd-relative raw path, or `null` for non-raw/failed |
| `snapshot_date` | source session date where provided (Bullflow) |
| `snapshot_timestamp` | source snapshot timestamp string where provided |
| `error` | failure text (HTTP status or parse error), or `null` |

`storage` values:

- `raw_gzip`: raw `.json.gz` file written for `SPY`, `QQQ`, `IWM` or `NDX`.
- `chains_parquet`: non-raw CBOE chain rows written to `chains.parquet`.
- `gex_parquet`: non-raw Bullflow GEX row written to `gex.parquet`.
- `not_retained`: non-raw Bullflow options-flow response was validated but
  has no raw or Parquet file.

`status: stored` means the response was validated and parsed, and its index
row plus any layer data were recorded. For `storage: not_retained` rows only
the index metadata is kept (no raw bytes); `summary.stored` counts them.

### Day totals and size guard

Top-level and `summary` both contain these fields:

| Field | Meaning |
|---|---|
| `uncompressed_bytes` | sum of `original_bytes` over successful rows |
| `stored_bytes` | sum of day content files: `raw/*.json.gz` + `chains.parquet` + `gex.parquet` (excludes `index.json`) |
| `size_limit_bytes` | daily limit, default `15,000,000` (15 MB after compression) |
| `size_limit_ok` | `true` when `stored_bytes <= size_limit_bytes` |
| `file_count` | count of raw gzip + Parquet content files |

`summary` also has `total`, `stored`, `failed` and `status` (`ok` when every
attempt stored, `partial` when some stored and some failed, `failed` when
none stored).

Guard behavior:

- After all day files and `index.json` are written, if
  `stored_bytes > size_limit_bytes`, `run_archive` / `migrate_legacy_day` /
  `update_gex_with_derived` raises `ArchiveSizeError`. The index is still on
  disk with `size_limit_ok: false` and the measured totals; the CLI prints a
  failure line and exits 2. In the workflow this fails the job before the
  commit step, so an oversized day is not pushed.
- `--max-day-bytes` overrides the limit (used by tests). The default is
  `15,000,000` bytes.
- A normal complete day below the limit returns status `ok` with
  `size_limit_ok: true`.

### Failed rows and the skip guard

- If a source returns a non-200 status (block, 403, 429, 500), times out or
  returns malformed JSON, the run writes a `failed` row with the status/error,
  writes no raw file or Parquet row for that attempt, and continues to the
  next symbol/source. One failed symbol never fails the whole run. If all
  attempts fail, the index with failure rows is still written.
- Guard: before any HTTP request, if `data/options/<date>/index.json` has any
  `stored` row and a stored artifact exists (`chains.parquet` or `gex.parquet`
  exists, or a raw row's file exists), the run prints a skipped status, exits
  0 and makes zero HTTP calls. Files are not changed. A day with only failed
  rows is not treated as stored, so a later manual run can retry it.
- Nothing is invented: no fallback symbol, no cached value, no zero-filled
  chain; missing source data stays a failed status row. Derived GEX columns
  are explicit `cboe_derived` estimates from stored chain rows; missing chain
  data gives `null` derived values.

### Read the store

```python
import gzip
import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq

day = Path("data/options/2027-01-01")
index = json.loads((day / "index.json").read_text(encoding="utf-8"))
print(index["uncompressed_bytes"], index["stored_bytes"], index["size_limit_ok"])

for row in index["rows"]:
    if row["status"] != "stored":
        print("failed", row["source"], row["feed"], row["symbol"], row["error"])
        continue
    if row["raw_stored"]:
        raw = gzip.decompress((day / row["file"]).read_bytes())
        assert len(raw) == row["original_bytes"]
        assert hashlib.sha256(raw).hexdigest() == row["sha256"]

chains = pq.read_table(day / "chains.parquet").to_pylist()
gex = pq.read_table(day / "gex.parquet").to_pylist()
spy_root = next(
    row for row in gex
    if row["symbol"] == "SPY" and row["option_root"] == "SPY" and row["scope"] == "root"
)
spy_all = next(
    row for row in gex
    if row["symbol"] == "SPY" and row["scope"] == "both_roots"
)
print(spy_root["total_gex"], spy_root["net_gex"], spy_all["net_gex"])
```

Verify a raw file from the shell with:

```bash
gzip -dc data/options/2027-01-01/raw/cboe_SPY.json.gz | sha256sum
```

Compare that digest with the row's `sha256` in `index.json` (it is the hash of
the uncompressed bytes, not the `.gz` file).

## Migrating an old flat day

Old days stored uncompressed `cboe_*.json`, `bullflow_gex_*.json` and
`bullflow_flow_*.json` at the day root. Convert one offline from those files
(no HTTP calls):

```bash
PYTHONPATH=src .venv/bin/python scripts/data/options_archive.py \
  --migrate-legacy --date 2027-01-01
```

The command reads the old raw files and `index.json`, writes `raw/*.json.gz`
for `SPY`, `QQQ`, `IWM`, `NDX`, writes `chains.parquet` (with `option_root`)
and `gex.parquet` (root and `both_roots` rows, including the derived GEX
columns) for all ten symbols, rewrites the index with
new fields and totals, and then deletes the old uncompressed flat source
files. It preserves old row URLs, HTTP statuses, `generated_at`, snapshot
fields and SHA-256 values. If the new day exceeds the size limit, it raises
before deleting the old files. Do not run it twice on a day already in the
new layout.

## Deriving GEX offline for a stored day

Recompute derived columns in `gex.parquet` from the stored `chains.parquet`
with no HTTP calls (the command preserves the Bullflow `total_gex` numbers):

```bash
PYTHONPATH=src .venv/bin/python scripts/data/options_archive.py \
  --derive-gex --date 2027-01-01
```

## Workflow

`.github/workflows/options-archive.yml` runs on `main` (unchanged by this
GEX change and still scheduled):

- Schedule: `15 22 * * 1-5` UTC (22:15 UTC weekdays, after the US close in
  both winter and summer) plus `workflow_dispatch`.
- One job (`archive`), Ubuntu runner, timeout 30 minutes. Concurrency group
  `options-archive` with `cancel-in-progress: false`, so runs queue and never
  overlap.
- No secrets, no API keys, no paid spend, no logins, no proxy refresh.
- Python 3.12 via `uv` (`UV_VERSION 0.14.0`, `setup-uv@v6`, cache, `uv sync
  --frozen`); runs `uv run --frozen python scripts/data/options_archive.py`.
- Commits only `data/options` when changed, message
  `data(options): daily options and GEX archive <UTC date> [skip ci]`, then
  fetches and rebases on `origin/main` and pushes with up to 4 attempts. It
  aborts on a rebase conflict; it does not force push. If the guard skipped
  and nothing changed, it exits cleanly without a commit. If the size guard
  fails, the script exits nonzero and the commit step does not run.

## How to run and test

```bash
# live fetch for today (UTC date), writes data/options/YYYY-MM-DD/
PYTHONPATH=src .venv/bin/python scripts/data/options_archive.py

# explicit date and symbol override
PYTHONPATH=src .venv/bin/python scripts/data/options_archive.py \
  --date 2027-01-01 --symbols "SPY QQQ NDX"

# offline conversion of an old flat day
PYTHONPATH=src .venv/bin/python scripts/data/options_archive.py \
  --migrate-legacy --date 2027-01-01

# offline derived GEX fill from stored chains
PYTHONPATH=src .venv/bin/python scripts/data/options_archive.py \
  --derive-gex --date 2027-01-01

# focused tests (fake HTTP / offline only)
PYTHONPATH=src .venv/bin/python -m pytest -q \
  tests/test_options_archive.py tests/test_derive_gex.py
```

CLI flags: `--date YYYY-MM-DD`, `--symbols ...`, `--data-dir data/options`,
`--timeout` (seconds), `--max-day-bytes` (default `15000000`),
`--migrate-legacy`, `--derive-gex` (use with `--date`) and `--json`.
Defaults match the workflow.

Tests: `tests/test_options_archive.py` plus new `tests/test_derive_gex.py`
(46 tests total, offline/hand-built chains). Coverage includes the gzip round
trip, Parquet schema/values/zstd metadata, daily totals, size guard failure
and success, skip guard and failed-only retry, mixed HTTP failures, malformed
payloads, legacy migration, parser validation, CLI exit codes, known flip
strike 100.0 with signs and range 99.8..100.2041, per-expiry zero-day expiry
and totals, zero/missing gamma, missing OI, missing spot, chain short a
symbol with Bullflow preserved, chain-only symbol, `--derive-gex` offline
rewrite and index updates.

## Limits

- Before compression, 10 symbols of full CBOE chains are 36.6 MB on the
  2027-01-01 capture, or about 9 GB a year at 250 sessions. After the compact
  layout and derived GEX fill, the same day is 3.95 MB of stored content
  (3.97 MB including `index.json`), about 1 GB a year at 250 sessions. These
  are extrapolations from one day, not a guarantee; chain size grows with
  listed contracts.
- The raw layer keeps full CBOE/Bullflow responses only for `SPY`, `QQQ`,
  `IWM`, `NDX`. Other symbols are in Parquet only and cannot be re-parsed from
  raw responses; raw options-flow for those six is not kept.
- `gex.parquet` carries Bullflow's reported closing `total_gex` and
  CBOE-derived call/put/net GEX, gamma flip strike with 1% OI-shift range and
  total open interest. The derived values are estimates from one delayed CBOE
  snapshot, not observed dealer positioning; there is no full paid GEX
  strike-by-expiry history.
- One snapshot per source per day. There is no full historical GEX surface,
  no full order-flow trade feed, no option trade execution data and no
  backtest rule re-run from this archive.
- A runner IP can be blocked by a source; the failure is recorded in that
  day's index and the archive continues. The same source may work from
  another IP, but no proxy or bypass is used here.
- The size guard is 15,000,000 bytes of stored content per day after
  compression. A larger day fails the run and is not committed. Watch the day
  total before adding symbols.

## Live archive

First live run: workflow run `53100864857` on 2027-01-01 06:30 UTC
(`workflow_dispatch` on `main`, data commit `2a29947d59`). Both sources worked
from the GitHub runner IP: all **30 of 30** requests returned HTTP 200 and the
original index said `total=30, stored=30, failed=0, status=ok, http_calls=30`.
No source was blocked from the runner IP.

### Re-stored in compact layout and derived GEX filled (2027-01-01)

The same day was converted offline with
`--migrate-legacy --date 2027-01-01` from its stored raw files. No new HTTP
calls were made. All 30 index rows are preserved and `status=stored`. Derived
GEX columns were then filled offline from the stored `chains.parquet` with
`--derive-gex --date 2027-01-01` (also no HTTP calls). The current totals
below include that fill; migration-only stored content was 3,947,509 B with
`gex.parquet` 2,454 B.

| Measure | Before (flat raw JSON) | After (current compact + derived GEX) |
|---|---:|---:|
| Stored content bytes | 36,620,479 (source JSON) | 3,953,371 (raw gz + Parquet) |
| `index.json` bytes | 18,363 | 22,385 |
| Whole day folder bytes | 36,638,842 | 3,975,756 |
| Files in day | 31 (30 JSON + index) | 15 (12 raw gz + 2 Parquet + index) |
| Raw layer | 30 uncompressed JSON | 12 gzip files, 4 symbols |
| Parquet | none | 2 tables, all 10 symbols |

- **Before:** 30 uncompressed source files = **36,620,479 B** (CBOE
  36,365,386 B; Bullflow 255,093 B); with old `index.json` (18,363 B), the
  folder was **36,638,842 B** and had 31 files.
- **After:** stored content = **3,953,371 B** (`raw/` **2,480,455 B** +
  `chains.parquet` **1,465,201 B** + `gex.parquet` **7,715 B**). With
  `index.json` (22,385 B), the folder is **3,975,756 B** and has 15 files.
  Content is **9.27x smaller** (89.2% reduction) than the 36,620,479 source
  bytes; the whole folder is **9.22x smaller** (89.2% reduction) than
  36,638,842 B.
- **Raw gzip files (12):** 4 symbols x 3 responses. CBOE gzip: SPY 788,686 B,
  QQQ 646,041 B, IWM 302,822 B, NDX 729,673 B (2,467,222 B); Bullflow GEX +
  flow gzip for the same 4 symbols: 13,233 B; raw total 2,480,455 B. Every
  `.json.gz` decompresses to the exact old response bytes; every index
  `sha256` matches the uncompressed bytes and `original_bytes` matches length.
- **`chains.parquet`:** 82,428 rows, 10 symbols (`SPY, QQQ, IWM, NDX, AAPL,
  GLD, TSLA, AMD, META, NVDA`), 17 columns including raw `option_root`, zstd
  17, 1,465,201 B, 0 nulls in this day; 294 symbol-expiry groups including
  zero-day expiry 2026-12-31. Raw gzip and chains bytes did not change in
  the derived GEX fill; the later option-root split added only `option_root`.
- **`gex.parquet`:** 26 rows (8 multi-root symbols x 3 + AAPL/META x 1), 21
  columns including `option_root` and `scope`, zstd 17, 7,715 B (was 2,454 B
  with 8 columns before derived GEX). `total_gex` is Bullflow's reported
  `total_net_gex`, kept once on the root row matching the symbol; all derived
  columns have source `cboe_derived`. Flips are present for AAPL, META and
  TSLA and `null` for the other seven symbols (no zero crossing); all source
  labels are `bullflow`/`cboe_derived`.
- **`index.json`:** 30 rows all stored (`http_calls=30`, `failed=0`),
  `uncompressed_bytes=36,620,479`, `stored_bytes=3,953,371`,
  `size_limit_bytes=15,000,000`, `size_limit_ok=true`, `file_count=14`.
  Raw rows (12) have `raw_stored=true`, `file` `raw/...json.gz`, `storage`
  `raw_gzip`, shipped gzip bytes in `stored_bytes`; non-raw CBOE/GEX rows have
  `storage` `chains_parquet`/`gex_parquet` and `stored_bytes=0`; non-raw flow
  rows have `storage=not_retained`.
- **Old files removed:** all 30 old flat uncompressed files
  (`cboe_*.json`, `bullflow_gex_*.json`, `bullflow_flow_*.json`) are deleted.
  The day folder contains only `raw/`, `chains.parquet`, `gex.parquet` and
  `index.json`; no day is stored twice.
- **Skip guard:** `already_stored` returns true for this day; a second run
  exits cleanly with `status=skipped stored=0 failed=0 total=0 http_calls=0`
  and makes no HTTP calls.
- **Tests/gates:** focused tests `tests/test_options_archive.py` +
  `tests/test_derive_gex.py`: 46 passed; full pytest and
  `scripts/validate.py --samples` green. No protected paths changed.

### Derived GEX comparison (Bullflow vs CBOE-derived, 2027-01-01)

Diff % = signed `(derived - Bullflow) / |Bullflow| * 100` to two decimals.
For agreeing symbols the absolute gap equals `|diff|`; NDX has an absolute
gap of 229.20% with the opposite sign in the pre-split wide view. After the
option-root split, the table values remain the `both_roots` wide view and the
NDX root row is reported in the option-root split paragraph below.

| Symbol | Bullflow `total_gex` | CBOE-derived `net_gex` | Diff % | Sign agrees |
|---|---:|---:|---:|---|
| SPY | -13,391,557,368.07 | -13,965,701,229.56 | -4.29% | yes |
| QQQ | -5,074,818,302.43 | -5,024,125,957.65 | +1.00% | yes |
| IWM | -5,517,229,546.68 | -5,309,871,021.46 | +3.76% | yes |
| NDX | +588,865,122.03 | -760,814,013.93 | -229.20% | **NO** (Bullflow +, derived -) |
| AAPL | +352,530,619.66 | +354,003,508.38 | +0.42% | yes |
| GLD | -375,328,104.10 | -252,946,311.51 | +32.61% | yes |
| TSLA | +480,094,823.93 | +572,372,879.23 | +19.22% | yes |
| AMD | -54,877,909.85 | -34,294,589.30 | +37.51% | yes |
| META | +756,891,285.86 | +787,150,702.06 | +4.00% | yes |
| NVDA | -139,035,945.54 | -106,157,977.82 | +23.65% | yes |

9 of 10 symbols have the same sign; NDX disagrees (Bullflow positive, derived
negative). Both numbers are stored in `gex.parquet` and no winner is picked.
Per-symbol derived call/put GEX, total open interest and flip range are also
stored: AAPL flip 363.3772 (359.6110..367.7987), META 699.3831
(699.0959..701.9583), TSLA 394.1549 (393.4423..395.9520); SPY
call 14,701,262,785.22 / put -28,666,964,014.79 / OI 16,453,886; NDX
call 5,954,642,637.98 / put -6,715,456,651.91 / OI 189,602.

**NDX sign check (2027-01-01).** Units and the sign convention are not the
cause: CBOE spot 27,264.3613 versus Bullflow spot 27,240.23 changes the net
by 0.2%; NDX and NDXP both use the $100 multiplier; and all 12 Bullflow
top-strike signs match our NDX-root signs (calls positive, puts negative).
Our chain matches `_NDX.json` exactly (14,766 contracts, 45 expiries,
189,602 OI; call OI 77,893, put OI 111,709) with no dropped series, but the
raw file holds two roots stored under symbol NDX: standard NDX (3,348
contracts, 15 expiries from 2027-01-15, 397 strikes, 125,307 OI) and
PM-settled NDXP weeklys (11,418 contracts, 32 expiries, 64,295 OI).
Bullflow's 15-expiry, 396-strike, 1,673-pair metadata matches NDX only.
NDX gives call GEX +4.0665B, put GEX -3.2333B, net +0.8333B; NDXP adds
call +1.8881B, put -3.4822B, net -1.5941B (0DTE 2026-12-31 alone -0.7874B),
giving our stored -0.7608B versus Bullflow +0.5889B. Positive is plausible
for NDX-only because call gamma outweighs put gamma; negative is plausible
for both roots because NDXP puts dominate. At that check stored values were
unchanged; the option-root split below then stored the roots separately.

**Option-root split (2027-01-01).** The chain now stores raw
`option_root`: 8 of 10 symbols have two roots (SPY/B1SPY, QQQ/B1QQQ,
IWM/B1IWM, NDX/NDXP, GLD/B1GLD, TSLA/B1SLA, AMD/B1AMD, NVDA/B1VDA)
and AAPL/META have one (AAPL, META). `chains.parquet` has 82,428 rows and
17 columns (1,465,201 B); `gex.parquet` has 21 columns and 26 rows
(8 multi-root symbols x 3 rows + 2 single-root symbols x 1 row; 7,715 B).
The NDX root row has derived `net_gex` +833,290,190.15 versus Bullflow
`total_gex` +588,865,122.03, a +41.51% difference, so the sign now agrees;
NDXP is -1,594,104,204.07 and `both_roots` keeps -760,814,013.93.
`index.json` `stored_bytes` is 3,953,371 and the day folder is 3,975,756 B
with 15 files.
