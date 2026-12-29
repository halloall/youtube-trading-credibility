# Forward-return scoring

Generated: 2026-12-29T10:08:43+00:00
Price data through: 2026-12-29

**Fees:** No fees or slippage are applied to forward returns.

Benchmarks: **SPY** for stocks, ETFs and FX, **BTC-USD** for crypto.

Entry is the next daily open after the call date. The horizon exits at the close of the 5th, 21st, 63rd or 252nd trading bar after the call date. A horizon past the newest stored data is `open` and is not scored.

Call date source: `claim` = date stated in the claim, `video` = upload date of the source video in the channel catalog, `post` = date of the blog or Telegram post, `none` = no date source (the claim stays excluded).

A call on an old video is scored from the video's date, so a 2023 claim is measured in 2023, not today.

Excess return is raw asset return minus benchmark return. A short call is right when its directional return is above zero (the sign flips).

A horizon with fewer than **30** scored calls is too small to mean anything. The t-like number is only a rough signal, not proof.

Assets are mapped through `config/asset_aliases.yaml` to stored daily tickers. Ambiguous claim text stays out and records why. Repeated ideas in the same video or post are merged into one call with `repeat_count`. Forward hit rate is a separate track record and does not move a channel's red/black/gray band on its own.

## Input counts

- `claims_total`: 8140
- `directional_claims`: 2997
- `directional_with_stored_asset`: 1181
- `directional_without_stored_asset`: 1816
- `directional_missing_source_date`: 0
- `eligible_claims`: 1181
- `eligible_calls`: 1257
- `calls_before_dedup`: 1379
- `multi_asset_claims`: 179
- `scored_calls_by_horizon`: 1w=1216, 1m=1125, 1q=851, 1y=162
- `date_source_split`: claim=590, video=667, post=0, none=0 (none = excluded claims with a stored asset but no date source)
- `excluded_by_reason` (directional claims): no_asset=1816, no_date=0, unknown_ticker=0, no_price_on_date=0
- `ambiguous_claims`: 182 (asset left empty with reason)

## Per horizon: scored calls and calls still out

| Horizon | Scored | Out total | No asset | No date | Unknown ticker | No price on that date |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 week (5 trading days) | 1216 | 1857 | 1816 | 0 | 0 | 41 |
| 1 month (21 trading days) | 1125 | 1948 | 1816 | 0 | 0 | 132 |
| 1 quarter (63 trading days) | 851 | 2222 | 1816 | 0 | 0 | 406 |
| 1 year (252 trading days) | 162 | 2911 | 1816 | 0 | 0 | 1095 |

## Deduplication

- Rule: One call per channel, source video or post, asset, direction and normalised rule text (entry, exit, stop, target, risk). repeat_count keeps how many repeats were merged.
- Calls before dedup: 1379; removed: 122; remaining: 1257
- By channel (removed / remaining):
  - Algomatic Trading Database: 3 removed, 31 remaining
  - HangukQuant Research: 0 removed, 3 remaining
  - PyQuant News: 1 removed, 85 remaining
  - Quantified Strategies: 37 removed, 274 remaining
  - The Algorithmic Advantage: 2 removed, 37 remaining
  - The Inner Circle Trader: 6 removed, 291 remaining
  - The Rumers: 10 removed, 99 remaining
  - 投机实验室: 19 removed, 231 remaining
  - 罗尼交易指南: 44 removed, 206 remaining

## Per channel

### Algomatic Trading Database (31 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 31 | 71.0% | +0.00% | +0.00% | 0 open | Approximate t-like statistic = 0.00 from 31 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 30 | 66.7% | -0.45% | +0.45% | 1 open | Approximate t-like statistic = -0.43 from 30 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 24 | 70.8% | -1.98% | -0.07% | 7 open | **TOO SMALL** — Too small to mean anything: only 24 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 13 | 84.6% | +10.70% | +12.72% | 18 open | **TOO SMALL** — Too small to mean anything: only 13 scored calls at this horizon (minimum 30). |

### HangukQuant Research (3 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 3 | 0.0% | -3.34% | -0.42% | 0 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 3 | 66.7% | -7.41% | -6.55% | 0 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 3 | 33.3% | -6.18% | +1.44% | 0 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 2 | 0.0% | -16.77% | -16.77% | 1 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |

### PyQuant News (85 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 85 | 58.8% | +0.27% | -0.18% | 0 open | Approximate t-like statistic = 0.81 from 85 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 85 | 60.0% | +2.25% | +0.00% | 0 open | Approximate t-like statistic = 2.73 from 85 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 85 | 52.9% | +3.60% | +0.00% | 0 open | Approximate t-like statistic = 3.26 from 85 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 20 | 55.0% | +5.00% | +0.00% | 65 open | **TOO SMALL** — Too small to mean anything: only 20 scored calls at this horizon (minimum 30). |

### Quantified Strategies (274 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 270 | 54.4% | +0.14% | +0.00% | 4 open | Approximate t-like statistic = 1.08 from 270 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 244 | 54.9% | -0.56% | +0.00% | 30 open | Approximate t-like statistic = -2.90 from 244 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 203 | 54.2% | -0.36% | +0.00% | 71 open | Approximate t-like statistic = -0.38 from 203 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 47 | 57.4% | -5.00% | +0.00% | 227 open | Approximate t-like statistic = -4.12 from 47 scored calls; this is a rough signal, not proof. |

### The Algorithmic Advantage (37 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 37 | 56.8% | +0.48% | +0.00% | 0 open | Approximate t-like statistic = 0.98 from 37 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 37 | 35.1% | -0.85% | +0.00% | 0 open | Approximate t-like statistic = -0.69 from 37 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 20 | 55.0% | +4.52% | +0.00% | 17 open | **TOO SMALL** — Too small to mean anything: only 20 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 18 | 33.3% | +3.05% | +0.00% | 19 open | **TOO SMALL** — Too small to mean anything: only 18 scored calls at this horizon (minimum 30). |

### The Inner Circle Trader (291 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 291 | 55.3% | -0.36% | +0.00% | 0 open | Approximate t-like statistic = -3.53 from 291 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 287 | 54.0% | +0.40% | +0.00% | 4 open | Approximate t-like statistic = 1.58 from 287 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 255 | 47.5% | -1.17% | -2.49% | 36 open | Approximate t-like statistic = -3.17 from 255 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 5 | 40.0% | -2.08% | +0.00% | 286 open | **TOO SMALL** — Too small to mean anything: only 5 scored calls at this horizon (minimum 30). |

### The Rumers (99 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 99 | 47.5% | -0.07% | +0.00% | 0 open | Approximate t-like statistic = -0.23 from 99 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 99 | 47.5% | +2.77% | +0.00% | 0 open | Approximate t-like statistic = 2.04 from 99 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 94 | 55.3% | +3.95% | +1.50% | 5 open | Approximate t-like statistic = 2.51 from 94 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 49 | 53.1% | +43.83% | +6.11% | 50 open | Approximate t-like statistic = 3.21 from 49 scored calls; this is a rough signal, not proof. |

### 投机实验室 (231 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 229 | 51.1% | -0.31% | +0.00% | 2 open | Approximate t-like statistic = -2.81 from 229 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 191 | 45.5% | -0.96% | +0.00% | 40 open | Approximate t-like statistic = -2.91 from 191 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 97 | 44.3% | +1.63% | +0.00% | 134 open | Approximate t-like statistic = 3.33 from 97 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 8 | 12.5% | +0.00% | +0.00% | 223 open | **TOO SMALL** — Too small to mean anything: only 8 scored calls at this horizon (minimum 30). |

### 罗尼交易指南 (206 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 171 | 58.5% | -0.21% | +0.00% | 25 open, 10 no next bar | Approximate t-like statistic = -0.81 from 171 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 149 | 28.2% | -1.67% | -2.64% | 47 open, 10 no next bar | Approximate t-like statistic = -3.98 from 149 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 70 | 14.3% | -2.67% | +0.00% | 126 open, 10 no next bar | Approximate t-like statistic = -4.86 from 70 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 0 | — | — | — | 196 open, 10 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
