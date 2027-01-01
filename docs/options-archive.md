# Daily options and GEX archive

Start of a daily raw archive for the options and order-flow data gap. Fifteen
blocked specs name options Gamma-GEX, option chains or order-flow data. Free
sources only give a current snapshot, so history must start now. This archive
does not rerun rules, change specs or rebuild backtest, scorecard, rule-card or
site outputs.

The archive stores raw source JSON unchanged under `data/options/YYYY-MM-DD/`.
The script is `scripts/data/options_archive.py` (library
`src/options_archive/archive.py`). The workflow is
`.github/workflows/options-archive.yml`.

## Sources

### 1. CBOE delayed option chains

- Request URL: `https://cdn.cboe.com/api/global/delayed_quotes/options/{SYMBOL}.json`
- Index symbol: NDX uses `https://cdn.cboe.com/api/global/delayed_quotes/options/_NDX.json`
  and is stored as `cboe_NDX.json`. Other symbols use the uppercase ticker.
- Request headers: browser-like `User-Agent` and `Referer: https://www.cboe.com/`
  plus `Accept: application/json, text/plain, */*`. The endpoint redirects
  from `cdn.cboe.com` to `cdn-api.cboe.com`; redirects must be followed.
- Data: one full delayed chain current snapshot, no date or expiry parameter.
  Root keys include `timestamp` and `data`; `data.options[]` has the OCC
  `option` id, `bid`, `ask`, `last_trade_price`, `volume`, `open_interest`,
  `gamma`, `delta`, `vega`, `theta`, `rho` and `iv`. Root `timestamp` is a
  string without a stated timezone; the archive keeps it as
  `snapshot_timestamp` and does not guess a timezone.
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

## Store layout

```text
data/options/YYYY-MM-DD/
  cboe_SPY.json            # raw CBOE chain bytes, unchanged
  bullflow_gex_SPY.json    # raw Bullflow GEX summary bytes, unchanged
  bullflow_flow_SPY.json   # raw Bullflow options-flow summary bytes, unchanged
  ...
  index.json               # one status row per attempt
```

- The folder date is the UTC run date by default, or the value of `--date`
  (`YYYY-MM-DD`). It is the archive capture day. Source session dates are
  recorded in the rows: Bullflow `snapshot_date` and CBOE `snapshot_timestamp`.
  On a holiday or before a new session, a capture can hold the prior session.
- Stored files are exact response bytes. No trimming, re-encoding, filling or
  derived data is written.
- `index.json` has `schema`, `date`, `generated_at`, `sources` (URL templates),
  `rows`, and `summary`.

Each `rows[]` entry has:

| Field | Meaning |
|---|---|
| `source` | `cboe` or `bullflow` |
| `feed` | `option_chain`, `gex` or `options_flow` |
| `symbol` | logical ticker (`NDX`, not `_NDX`) |
| `url` | exact source URL requested |
| `http_status` | HTTP status code, or `null` on a network error |
| `status` | `stored` or `failed` |
| `file` | filename under the day folder, or `null` for a failure |
| `path` | repo-relative path for a stored file, or `null` |
| `bytes` | stored byte size (0 for a failure) |
| `sha256` | SHA-256 hex digest of the stored bytes, or `null` |
| `snapshot_date` | source session date where provided (Bullflow) |
| `snapshot_timestamp` | source snapshot timestamp string where provided |
| `error` | failure text (HTTP status or parse error), or `null` |

`summary` has `total`, `stored`, `failed` and `status` (`ok` when every
attempt stored, `partial` when some stored and some failed, `failed` when
none stored).

### Failed rows and the skip guard

- If a source returns a non-200 status (block, 403, 429, 500), times out or
  returns malformed JSON, the run writes a `failed` row with the status/error,
  writes no file for that attempt, and continues to the next symbol/source.
  One failed symbol never fails the whole run. If all attempts fail, the
  index with failure rows is still written.
- Guard: before any HTTP request, if `data/options/<date>/index.json` has any
  `stored` row whose file exists, the run prints a skipped status, exits 0 and
  makes zero HTTP calls. A day with only failed rows is not treated as stored,
  so a later manual run can retry it.
- Nothing is invented: no fallback symbol, no cached value, no zero-filled
  chain, no synthetic GEX. Missing data stays a failed status row.

### Read the store

```python
import hashlib
import json
from pathlib import Path

day = Path("data/options/2027-01-01")
index = json.loads((day / "index.json").read_text(encoding="utf-8"))
for row in index["rows"]:
    if row["status"] != "stored":
        print("failed", row["source"], row["feed"], row["symbol"], row["error"])
        continue
    raw = (day / row["file"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == row["sha256"]
    print(row["source"], row["feed"], row["symbol"], row["bytes"], row["snapshot_date"])

chain = json.loads((day / "cboe_SPY.json").read_text(encoding="utf-8"))
contracts = chain["data"]["options"]  # each has gamma and open_interest
```

Verify a file from the shell with `sha256sum data/options/<date>/cboe_SPY.json`
and compare with the row's `sha256` in `index.json`.

## Workflow

`.github/workflows/options-archive.yml` runs on `main`:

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
  and nothing changed, it exits cleanly without a commit.

## How to run and test

```bash
# live fetch for today (UTC date), writes data/options/YYYY-MM-DD/
PYTHONPATH=src .venv/bin/python scripts/data/options_archive.py

# explicit date and symbol override
PYTHONPATH=src .venv/bin/python scripts/data/options_archive.py \
  --date 2027-01-01 --symbols "SPY QQQ NDX"

# tests (fake HTTP responses, parsers, skip guard)
PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_options_archive.py
```

CLI flags: `--date YYYY-MM-DD`, `--symbols ...`, `--data-dir data/options`
and `--timeout` (seconds). Defaults match the workflow.

## Limits

- Raw full CBOE chains are several MB for SPY/QQQ and smaller for single
  names; 10 symbols per day can add tens of MB to the repository per session.
  The archive is intentionally raw JSON (not Parquet) and starts on
  2027-01-01. Watch repository size before adding symbols or years.
- One snapshot per source per day. There is no full historical GEX surface,
  no full order-flow trade feed, no option trade execution data and no
  backtest rule re-run from this archive.
- A runner IP can be blocked by a source; the failure is recorded in that
  day's index and the archive continues. The same source may work from
  another IP, but no proxy or bypass is used here.

## Live archive

The first live runner result (stored files, HTTP status of each source and
any source blocked from a runner IP) will be added here after the first live
run. No result is written in advance.
