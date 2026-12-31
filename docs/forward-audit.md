# Forward-call audit

This audit checks every stored forward call against the stored daily price
path, call by call. It is a separate view beside the existing forward hit-rate
bands. It does not change any red / gray / black label, verdict threshold,
existing band value or definition, fee, cost, cap or multiple-testing N.

Outputs:

- `data/forward/call_audit.csv`: one row per stored forward call.
- `site/creators/forward-audit.html`, titled **"Forward calls: did they come
  true"**, linked from `site/creators.html` and `site/creators/ranking.html`.
- This definition page.

```sh
.venv/bin/python scripts/forward/audit_calls.py
.venv/bin/python scripts/site/build_site.py
```

## Definition (same as the existing forward bands)

The audit uses the definition already written in `docs/forward-returns.md` and
implemented in `src/forward/scorer.py`; it does not introduce a second one.
For each stored forward call, recomputed from the read-only daily price files:

- **Entry**: the **open** of the first stored daily bar with a date strictly
  after the call date.
- **Horizons**: 5 trading days (1 week, `1w`), 21 (1 month, `1m`), 63
  (1 quarter, `1q`) and 252 (1 year, `1y`).
- **Exit**: the **close** of the `h`-th trading bar after the call date (the
  entry bar is the first bar after the call date).
- **Realised return**: `exit_close / entry_open - 1`. This is the raw price
  move of the named ticker. It is not sign-flipped for a short call.
- **Directional return**: the realised return for a long call, or minus the
  realised return for a short call.
- **Hit / miss**: a call is a **hit** when `directional_return > 0` (raw return
  above 0 for a long, below 0 for a short); otherwise it is a **miss**. This is
  the same `right` value used for the existing forward hit rates and bands.
- **Data available**: a horizon is scored only when the asset and benchmark
  bars exist for the entry and exit dates and have valid prices. Statuses
  `open` (exit after the newest stored data), `no_next_bar` (no stored bar
  after the call date), `missing_price` and `missing_benchmark` are shown as
  no stored data for that horizon.
- **Benchmark**: SPY for stocks, ETFs and FX; BTC-USD for crypto, as in the
  existing forward-return definition. The audit also stores excess return
  (realised return minus benchmark return) in the CSV.
- **Costs**: no fees or slippage are applied, exactly as in the existing
  forward-return definition. The 5 bp and 2 bp cost levels apply only to the
  backtests; they do not enter this raw-price forward audit, and existing
  5 bp and 2 bp backtest numbers are unchanged.

A stored call with no scored horizon at all counts as a call with no stored
data. Per channel, the page shows both the per-horizon no-data share and the
share of calls with no stored data at any horizon.

## `data/forward/call_audit.csv`

One row per stored call in `data/forward/calls.json` (deduplicated calls).
Required fields and extra audit fields:

- Call identity and source: `call_id`, `claim_id`, `channel`, `channel_id`,
  `source_type`, `video`, `video_title`, `source_url`, `call_date`,
  `date_source`, `ticker`, `direction`, `repeat_count`. `video` is the stored
  source id (`source_id`: YouTube video id for video calls, post id for
  blog/Telegram calls).
- Claim text: `target_or_claim_text`. It uses the stored `target_rule` first;
  if there is no target it uses the claim's stored `quoted_text`, then
  `entry_rule`, then the source title. Whitespace is collapsed to one line.
- Entry and benchmark: `entry_date`, `entry_price`, `benchmark`.
- For each horizon (`1w`, `1m`, `1q`, `1y`):
  - `status_<h>`: `scored`, `open`, `no_next_bar`, `missing_price` or
    `missing_benchmark` (or `no_call_date` if a stored call has no date).
  - `data_available_<h>`: `yes` when the horizon is scored, else `no`.
  - `realised_return_<h>`: raw realised return when the horizon is scored,
    blank when no stored data (or no complete scored result).
  - `directional_return_<h>`, `excess_return_<h>`: direction-signed and
    benchmark-differenced returns when scored.
  - `hit_<h>`: `hit` or `miss` when scored, blank otherwise.
  - `exit_date_<h>`, `exit_price_<h>`: exit bar values when available.

The audit recomputes every horizon with `forward.scorer.score_call` from the
stored daily Parquet files. It does not copy the stored horizon results. The
stored calls, forward summary and forward bands are read-only.

## Page contents

The page is built by the normal site build:

1. **Per-channel table**: calls, hit rate with `n` per horizon, median
   realised return with `n` per horizon, no-data share per horizon, and the
   share of calls with no stored data at any horizon. A pooled "All channels"
   row is shown too.
2. **20 example calls checked**: 10 calls with the largest positive and 10
   with the largest negative directional return at 1 week (5 trading days).
   Ties break by `call_id`. Each row shows the channel link to its channel
   page, source/video, call date, ticker, direction, target or claim text,
   realised return and hit/miss for every horizon, and which horizons had
   stored data. There are no charts.
3. **Findings**: one short section using only observed numbers with sample
   sizes.
   - A channel **beats a coin flip at 1 week** when its 1-week hit rate is
     strictly above 50%; a rate of exactly 50% does not beat it. Channels with
     no scored 1-week call are listed separately.
   - A **1-year contradiction of 1 week** means both horizons have at least
     one scored call and their hit rates fall on opposite sides of 50% (above
     versus 50% or below). Channels without a 1-year scored call are not
     compared.
   - Samples below the existing 30-call confidence minimum are marked thin.
     The findings state what the numbers show, not a significance claim.

## Snapshot (stored data through 2026-12-29)

- Calls audited: **1,428**. Calls with no stored data at any horizon: **63**.
- Scored calls and no-data calls by horizon: 1w 1,365 / 63; 1m 1,276 / 152;
  1q 969 / 459; 1y 199 / 1,229.
- Pooled hit rates: 1w 54.1% (738/1,365), 1m 49.5% (631/1,276), 1q 47.7%
  (462/969), 1y 46.7% (93/199).
- At 1 week, hit rate above 50%: Laofeng Trading 100.0% (n=3, thin), Algomatic
  Trading Database 73.0% (n=37), PyQuant News 61.2% (n=85), 罗尼交易指南
  58.2% (n=177), The Inner Circle Trader 55.3% (n=338), The Algorithmic
  Advantage 53.2% (n=47), Quantified Strategies 53.2% (n=299), 投机实验室
  50.8% (n=240). At or below 50%: The Rumers 45.8% (n=131), HangukQuant
  Research 0.0% (n=4, thin), Financial Wisdom 0.0% (n=2, thin), Swing Trading
  and Coffee 0.0% (n=2, thin). No scored 1-week call: Data Trader, Day Trading
  Geek, 美股大数据, 老冯交易 | Laofeng Trading.
- 1-year vs 1-week disagreement: The Algorithmic Advantage 1y 36.4% (n=22)
  vs 1w 53.2% (n=47); The Inner Circle Trader 1y 40.0% (n=5) vs 1w 55.3%
  (n=338); 投机实验室 1y 12.5% (n=8) vs 1w 50.8% (n=240). All three 1-year
  samples are below 30 and are thin.

Rebuild the CSV before rebuilding the site when the stored calls or daily
prices change. Tests cover the audit module, CSV, page content, links and the
committed snapshot.
