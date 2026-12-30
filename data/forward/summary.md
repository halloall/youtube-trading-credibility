# Forward-return scoring

Generated: 2026-12-30T04:35:11+00:00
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

- `claims_total`: 9154
- `directional_claims`: 3451
- `directional_with_stored_asset`: 1454
- `directional_without_stored_asset`: 1997
- `directional_missing_source_date`: 134
- `eligible_claims`: 1320
- `eligible_calls`: 1398
- `calls_before_dedup`: 1534
- `multi_asset_claims`: 193
- `scored_calls_by_horizon`: 1w=1349, 1m=1245, 1q=956, 1y=196
- `date_source_split`: claim=659, video=739, post=0, none=134 (none = excluded claims with a stored asset but no date source)
- `excluded_by_reason` (directional claims): no_asset=1994, no_date=134, unknown_ticker=3, no_price_on_date=0
- `ambiguous_claims`: 220 (asset left empty with reason)
- Directional claims with a stored asset but no source date, by channel:
  - The Inner Circle Trader: 22
  - The Rumers: 19
  - 投机实验室: 26
  - 罗尼交易指南: 67

## Per horizon: scored calls and calls still out

| Horizon | Scored | Out total | No asset | No date | Unknown ticker | No price on that date |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 week (5 trading days) | 1349 | 2180 | 1994 | 134 | 3 | 49 |
| 1 month (21 trading days) | 1245 | 2284 | 1994 | 134 | 3 | 153 |
| 1 quarter (63 trading days) | 956 | 2573 | 1994 | 134 | 3 | 442 |
| 1 year (252 trading days) | 196 | 3333 | 1994 | 134 | 3 | 1202 |

## Deduplication

- Rule: One call per channel, source video or post, asset, direction and normalised rule text (entry, exit, stop, target, risk). repeat_count keeps how many repeats were merged.
- Calls before dedup: 1534; removed: 136; remaining: 1398
- By channel (removed / remaining):
  - Algomatic Trading Database: 2 removed, 37 remaining
  - HangukQuant Research: 0 removed, 4 remaining
  - PyQuant News: 1 removed, 82 remaining
  - Quantified Strategies: 39 removed, 302 remaining
  - Swing Trading and Coffee: 1 removed, 3 remaining
  - The Algorithmic Advantage: 2 removed, 47 remaining
  - The Inner Circle Trader: 10 removed, 338 remaining
  - The Rumers: 13 removed, 128 remaining
  - 投机实验室: 23 removed, 242 remaining
  - 罗尼交易指南: 45 removed, 214 remaining
  - 老冯交易 | Laofeng Trading: 0 removed, 1 remaining

## Per channel

### Algomatic Trading Database (37 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 37 | 70.3% | -0.20% | -0.02% | 0 open | Approximate t-like statistic = -0.44 from 37 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 36 | 66.7% | -1.20% | +0.45% | 1 open | Approximate t-like statistic = -1.24 from 36 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 30 | 70.0% | -4.00% | -0.97% | 7 open | Approximate t-like statistic = -2.10 from 30 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 16 | 75.0% | +10.98% | +12.72% | 21 open | **TOO SMALL** — Too small to mean anything: only 16 scored calls at this horizon (minimum 30). |

### HangukQuant Research (4 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 4 | 0.0% | -1.82% | +0.94% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 4 | 50.0% | -2.20% | -2.60% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 4 | 25.0% | -0.96% | +1.94% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 3 | 0.0% | -5.50% | +0.08% | 1 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |

### PyQuant News (82 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 82 | 59.8% | +0.32% | -0.18% | 0 open | Approximate t-like statistic = 0.96 from 82 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 82 | 61.0% | +2.20% | +0.00% | 0 open | Approximate t-like statistic = 2.59 from 82 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 82 | 53.7% | +3.39% | +0.00% | 0 open | Approximate t-like statistic = 2.98 from 82 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 20 | 55.0% | +5.00% | +0.00% | 62 open | **TOO SMALL** — Too small to mean anything: only 20 scored calls at this horizon (minimum 30). |

### Quantified Strategies (302 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 298 | 53.0% | +0.03% | +0.00% | 4 open | Approximate t-like statistic = 0.21 from 298 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 272 | 54.8% | -0.56% | +0.00% | 30 open | Approximate t-like statistic = -3.05 from 272 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 232 | 49.1% | -0.57% | +0.00% | 70 open | Approximate t-like statistic = -0.67 from 232 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 59 | 52.5% | -4.01% | +0.00% | 243 open | Approximate t-like statistic = -3.97 from 59 scored calls; this is a rough signal, not proof. |

### Swing Trading and Coffee (3 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 2 | 0.0% | +0.00% | +0.00% | 1 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 0 | — | — | — | 3 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 3 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 3 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### The Algorithmic Advantage (47 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 47 | 53.2% | -0.59% | +0.00% | 0 open | Approximate t-like statistic = -1.18 from 47 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 47 | 36.2% | -4.30% | +0.00% | 0 open | Approximate t-like statistic = -2.86 from 47 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 24 | 54.2% | +8.83% | +0.00% | 23 open | **TOO SMALL** — Too small to mean anything: only 24 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 22 | 36.4% | +15.17% | +0.00% | 25 open | **TOO SMALL** — Too small to mean anything: only 22 scored calls at this horizon (minimum 30). |

### The Inner Circle Trader (338 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 338 | 55.3% | -0.40% | +0.00% | 0 open | Approximate t-like statistic = -3.74 from 338 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 333 | 51.7% | +0.47% | +0.00% | 5 open | Approximate t-like statistic = 1.83 from 333 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 298 | 47.7% | -0.95% | -2.00% | 40 open | Approximate t-like statistic = -2.60 from 298 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 5 | 40.0% | -2.08% | +0.00% | 333 open | **TOO SMALL** — Too small to mean anything: only 5 scored calls at this horizon (minimum 30). |

### The Rumers (128 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 128 | 46.1% | -0.15% | +0.00% | 0 open | Approximate t-like statistic = -0.54 from 128 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 128 | 46.1% | +2.69% | +0.00% | 0 open | Approximate t-like statistic = 2.36 from 128 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 120 | 54.2% | +3.95% | +1.50% | 8 open | Approximate t-like statistic = 2.57 from 120 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 63 | 42.9% | +43.01% | +6.11% | 65 open | Approximate t-like statistic = 3.67 from 63 scored calls; this is a rough signal, not proof. |

### 投机实验室 (242 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 236 | 51.3% | -0.31% | +0.00% | 6 open | Approximate t-like statistic = -2.81 from 236 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 192 | 46.4% | -0.90% | +0.00% | 50 open | Approximate t-like statistic = -2.76 from 192 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 97 | 44.3% | +1.72% | +0.00% | 145 open | Approximate t-like statistic = 3.48 from 97 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 8 | 12.5% | +0.00% | +0.00% | 234 open | **TOO SMALL** — Too small to mean anything: only 8 scored calls at this horizon (minimum 30). |

### 罗尼交易指南 (214 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 177 | 58.2% | -0.22% | +0.00% | 27 open, 10 no next bar | Approximate t-like statistic = -0.85 from 177 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 151 | 27.8% | -1.58% | -2.72% | 53 open, 10 no next bar | Approximate t-like statistic = -3.62 from 151 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 69 | 14.5% | -2.71% | +0.00% | 135 open, 10 no next bar | Approximate t-like statistic = -4.87 from 69 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 0 | — | — | — | 204 open, 10 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 老冯交易 | Laofeng Trading (1 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 0 | — | — | — | 1 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 0 | — | — | — | 1 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 1 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 1 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
