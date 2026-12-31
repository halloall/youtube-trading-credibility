# Forward-return scoring

Generated: 2026-12-31T11:11:46+00:00
Price data through: 2026-12-30

**Fees:** No fees or slippage are applied to forward returns.

Benchmarks: **SPY** for stocks, ETFs and FX, **BTC-USD** for crypto.

Entry is the next daily open after the call date. The horizon exits at the close of the 5th, 21st, 63rd or 252nd trading bar after the call date. A horizon past the newest stored data is `open` and is not scored.

Call date source: `claim` = date stated in the claim, `video` = upload date of the source video in the channel catalog, `post` = date of the blog or Telegram post, `none` = no date source (the claim stays excluded).

A call on an old video is scored from the video's date, so a 2023 claim is measured in 2023, not today.

Excess return is raw asset return minus benchmark return. A short call is right when its directional return is above zero (the sign flips).

A horizon with fewer than **30** scored calls is too small to mean anything. The t-like number is only a rough signal, not proof.

Assets are mapped through `config/asset_aliases.yaml` to stored daily tickers. Ambiguous claim text stays out and records why. Repeated ideas in the same video or post are merged into one call with `repeat_count`. Forward hit rate is a separate track record and does not move a channel's red/black/gray band on its own.

## Input counts

- `claims_total`: 13633
- `directional_claims`: 4911
- `directional_with_stored_asset`: 1894
- `directional_without_stored_asset`: 3017
- `directional_missing_source_date`: 137
- `eligible_claims`: 1757
- `eligible_calls`: 1917
- `calls_before_dedup`: 2056
- `multi_asset_claims`: 274
- `scored_calls_by_horizon`: 1w=1738, 1m=1504, 1q=1086, 1y=218
- `date_source_split`: claim=1172, video=745, post=0, none=137 (none = excluded claims with a stored asset but no date source)
- `excluded_by_reason` (directional claims): no_asset=3011, no_date=137, unknown_ticker=6, no_price_on_date=0
- `ambiguous_claims`: 316 (asset left empty with reason)
- Directional claims with a stored asset but no source date, by channel:
  - Algorithmic Trading With Jeff Swanson: 1
  - Pursuit of Edge: 1
  - The Inner Circle Trader: 22
  - The Rumers: 19
  - 投机实验室: 27
  - 罗尼交易指南: 67

## Per horizon: scored calls and calls still out

| Horizon | Scored | Out total | No asset | No date | Unknown ticker | No price on that date |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 week (5 trading days) | 1738 | 3333 | 3011 | 137 | 6 | 179 |
| 1 month (21 trading days) | 1504 | 3567 | 3011 | 137 | 6 | 413 |
| 1 quarter (63 trading days) | 1086 | 3985 | 3011 | 137 | 6 | 831 |
| 1 year (252 trading days) | 218 | 4853 | 3011 | 137 | 6 | 1699 |

## Deduplication

- Rule: One call per channel, source video or post, asset, direction and normalised rule text (entry, exit, stop, target, risk). repeat_count keeps how many repeats were merged.
- Calls before dedup: 2056; removed: 139; remaining: 1917
- By channel (removed / remaining):
  - Algomatic Trading Database: 2 removed, 37 remaining
  - Ali Casey | StatOasis: 0 removed, 1 remaining
  - Critical Trading: 0 removed, 1 remaining
  - Data Trader: 0 removed, 5 remaining
  - Day Trading Geek: 0 removed, 86 remaining
  - Financial Wisdom: 0 removed, 4 remaining
  - HangukQuant Research: 0 removed, 4 remaining
  - Jonee de Leon: 0 removed, 1 remaining
  - Laofeng Trading: 0 removed, 5 remaining
  - PyQuant News: 0 removed, 85 remaining
  - Quantified Strategies: 40 removed, 303 remaining
  - Rayner Teo: 0 removed, 1 remaining
  - Simple Swing Trading: 0 removed, 7 remaining
  - Swing Trading and Coffee: 2 removed, 30 remaining
  - The Algorithmic Advantage: 2 removed, 47 remaining
  - The Inner Circle Trader: 10 removed, 338 remaining
  - The Rumers: 13 removed, 131 remaining
  - Trade with Pat: 0 removed, 121 remaining
  - 已泰: 1 removed, 133 remaining
  - 布欧的量化日记: 0 removed, 2 remaining
  - 投机实验室: 23 removed, 246 remaining
  - 投机实验室 (Speculation Lab): 0 removed, 21 remaining
  - 罗尼交易指南: 45 removed, 214 remaining
  - 罗尼的图表: 0 removed, 6 remaining
  - 美股大数据: 0 removed, 15 remaining
  - 老冯交易 | Laofeng Trading: 1 removed, 73 remaining

## Per channel

### Algomatic Trading Database (37 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 37 | 73.0% | -0.20% | -0.02% | 0 open | Approximate t-like statistic = -0.44 from 37 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 36 | 69.4% | -1.20% | +0.45% | 1 open | Approximate t-like statistic = -1.24 from 36 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 30 | 73.3% | -4.00% | -0.97% | 7 open | Approximate t-like statistic = -2.10 from 30 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 16 | 81.2% | +10.98% | +12.72% | 21 open | **TOO SMALL** — Too small to mean anything: only 16 scored calls at this horizon (minimum 30). |

### Ali Casey | StatOasis (1 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 1 | 0.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 month (21 trading days) | 1 | 0.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 1 | 0.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 year (252 trading days) | 1 | 100.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |

### Critical Trading (1 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 1 | 100.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 month (21 trading days) | 1 | 100.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 1 | 100.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 year (252 trading days) | 1 | 100.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |

### Data Trader (5 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 3 | 33.3% | +5.99% | +0.41% | 0 open, 2 no next bar | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 3 | 0.0% | +1.38% | +0.00% | 0 open, 2 no next bar | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 3 | 33.3% | +1.26% | +0.00% | 0 open, 2 no next bar | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 1 | 0.0% | +0.00% | +0.00% | 2 open, 2 no next bar | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |

### Day Trading Geek (86 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 83 | 66.3% | -1.46% | +0.00% | 3 open | Approximate t-like statistic = -5.27 from 83 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 58 | 70.7% | -0.65% | +0.00% | 28 open | Approximate t-like statistic = -4.36 from 58 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 0 | — | — | — | 86 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 86 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### Financial Wisdom (4 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 3 | 33.3% | -2.10% | -2.72% | 1 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 2 | 100.0% | +2.38% | +2.38% | 2 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 4 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 4 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### HangukQuant Research (4 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 4 | 0.0% | -1.82% | +0.94% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 4 | 50.0% | -2.20% | -2.60% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 4 | 25.0% | -0.96% | +1.94% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 3 | 0.0% | -5.50% | +0.08% | 1 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |

### Jonee de Leon (1 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 1 | 100.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 month (21 trading days) | 1 | 100.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 1 | 100.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 year (252 trading days) | 1 | 100.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |

### Laofeng Trading (5 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 5 | 80.0% | -0.84% | -0.62% | 0 open | **TOO SMALL** — Too small to mean anything: only 5 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 5 | 80.0% | -0.38% | -0.76% | 0 open | **TOO SMALL** — Too small to mean anything: only 5 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 5 | 40.0% | -2.52% | -2.16% | 0 open | **TOO SMALL** — Too small to mean anything: only 5 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 5 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### PyQuant News (85 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 85 | 61.2% | +0.28% | -0.18% | 0 open | Approximate t-like statistic = 0.85 from 85 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 85 | 62.4% | +2.14% | +0.00% | 0 open | Approximate t-like statistic = 2.60 from 85 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 85 | 54.1% | +3.48% | +0.00% | 0 open | Approximate t-like statistic = 3.16 from 85 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 21 | 52.4% | +4.77% | +0.00% | 64 open | **TOO SMALL** — Too small to mean anything: only 21 scored calls at this horizon (minimum 30). |

### Quantified Strategies (303 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 299 | 53.2% | +0.03% | +0.00% | 4 open | Approximate t-like statistic = 0.22 from 299 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 273 | 54.6% | -0.55% | +0.00% | 30 open | Approximate t-like statistic = -3.04 from 273 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 233 | 49.4% | -0.56% | +0.00% | 70 open | Approximate t-like statistic = -0.67 from 233 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 59 | 52.5% | -4.01% | +0.00% | 244 open | Approximate t-like statistic = -3.97 from 59 scored calls; this is a rough signal, not proof. |

### Rayner Teo (1 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 1 | 0.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 month (21 trading days) | 1 | 0.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 1 | 0.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 year (252 trading days) | 1 | 0.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |

### Simple Swing Trading (7 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 7 | 57.1% | -0.71% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 7 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 5 | 20.0% | +0.91% | +0.00% | 2 open | **TOO SMALL** — Too small to mean anything: only 5 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 7 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 7 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### Swing Trading and Coffee (30 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 21 | 38.1% | -0.44% | +0.00% | 6 open, 3 no next bar | **TOO SMALL** — Too small to mean anything: only 21 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 3 | 100.0% | -0.41% | +0.00% | 24 open, 3 no next bar | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 27 open, 3 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 27 open, 3 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### The Algorithmic Advantage (47 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 47 | 53.2% | -0.59% | +0.00% | 0 open | Approximate t-like statistic = -1.19 from 47 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 47 | 36.2% | -4.30% | +0.00% | 0 open | Approximate t-like statistic = -2.86 from 47 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 24 | 54.2% | +8.82% | +0.00% | 23 open | **TOO SMALL** — Too small to mean anything: only 24 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 22 | 36.4% | +15.16% | +0.00% | 25 open | **TOO SMALL** — Too small to mean anything: only 22 scored calls at this horizon (minimum 30). |

### The Inner Circle Trader (338 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 338 | 55.3% | -0.40% | +0.00% | 0 open | Approximate t-like statistic = -3.75 from 338 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 333 | 51.7% | +0.47% | +0.00% | 5 open | Approximate t-like statistic = 1.83 from 333 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 298 | 47.7% | -0.95% | -2.00% | 40 open | Approximate t-like statistic = -2.60 from 298 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 5 | 40.0% | -2.11% | +0.00% | 333 open | **TOO SMALL** — Too small to mean anything: only 5 scored calls at this horizon (minimum 30). |

### The Rumers (131 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 131 | 45.8% | -0.17% | +0.00% | 0 open | Approximate t-like statistic = -0.62 from 131 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 131 | 46.6% | +2.58% | +0.00% | 0 open | Approximate t-like statistic = 2.31 from 131 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 123 | 55.3% | +3.73% | +0.91% | 8 open | Approximate t-like statistic = 2.48 from 123 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 65 | 41.5% | +41.94% | +6.11% | 66 open | Approximate t-like statistic = 3.68 from 65 scored calls; this is a rough signal, not proof. |

### Trade with Pat (121 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 37 | 51.4% | -1.76% | -1.17% | 55 open, 29 no next bar | Approximate t-like statistic = -9.01 from 37 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 0 | — | — | — | 92 open, 29 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 92 open, 29 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 92 open, 29 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 已泰 (133 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 130 | 51.5% | -0.42% | +0.00% | 2 open, 1 no next bar | Approximate t-like statistic = -1.73 from 130 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 125 | 50.4% | -1.18% | -0.13% | 6 open, 1 no next bar, 1 missing benchmark | Approximate t-like statistic = -2.17 from 125 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 100 | 49.0% | -1.26% | +0.00% | 32 open, 1 no next bar | Approximate t-like statistic = -0.97 from 100 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 8 | 37.5% | -0.90% | +0.00% | 124 open, 1 no next bar | **TOO SMALL** — Too small to mean anything: only 8 scored calls at this horizon (minimum 30). |

### 布欧的量化日记 (2 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 2 | 50.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 2 | 50.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 2 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 2 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 投机实验室 (246 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 240 | 50.8% | -0.31% | +0.00% | 6 open | Approximate t-like statistic = -2.90 from 240 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 211 | 49.8% | -0.84% | +0.00% | 35 open | Approximate t-like statistic = -2.81 from 211 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 100 | 43.0% | +1.68% | +0.00% | 146 open | Approximate t-like statistic = 3.51 from 100 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 8 | 12.5% | +0.00% | +0.00% | 238 open | **TOO SMALL** — Too small to mean anything: only 8 scored calls at this horizon (minimum 30). |

### 投机实验室 (Speculation Lab) (21 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 21 | 38.1% | -1.48% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 21 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 18 | 50.0% | -3.91% | +0.00% | 3 open | **TOO SMALL** — Too small to mean anything: only 18 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 2 | 50.0% | +2.99% | +2.99% | 19 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 21 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 罗尼交易指南 (214 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 177 | 58.2% | -0.22% | +0.00% | 29 open, 8 no next bar | Approximate t-like statistic = -0.85 from 177 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 151 | 27.8% | -1.58% | -2.72% | 55 open, 8 no next bar | Approximate t-like statistic = -3.62 from 151 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 69 | 14.5% | -2.71% | +0.00% | 137 open, 8 no next bar | Approximate t-like statistic = -4.88 from 69 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 0 | — | — | — | 206 open, 8 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 罗尼的图表 (6 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 6 | 50.0% | -0.47% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 6 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 6 | 33.3% | -4.45% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 6 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 6 | 16.7% | -8.56% | -1.51% | 0 open | **TOO SMALL** — Too small to mean anything: only 6 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 6 | 16.7% | +19.47% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 6 scored calls at this horizon (minimum 30). |

### 美股大数据 (15 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 2 | 100.0% | -0.43% | -0.43% | 0 open, 13 no next bar | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 2 | 100.0% | +0.71% | +0.71% | 0 open, 13 no next bar | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 2 open, 13 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 2 open, 13 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 老冯交易 | Laofeng Trading (73 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 56 | 46.4% | +1.46% | +1.54% | 17 open | Approximate t-like statistic = 9.38 from 56 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 0 | — | — | — | 73 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 73 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 73 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
