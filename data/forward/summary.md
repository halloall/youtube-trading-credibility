# Forward-return scoring

Generated: 2027-01-02T12:06:07+00:00
Price data through: 2027-01-01

**Fees:** No fees or slippage are applied to forward returns.

Benchmarks: **SPY** for stocks, ETFs and FX, **BTC-USD** for crypto.

Entry is the next daily open after the call date. The horizon exits at the close of the 5th, 21st, 63rd or 252nd trading bar after the call date. A horizon past the newest stored data is `open` and is not scored.

Call date source: `claim` = date stated in the claim, `video` = upload date of the source video in the channel catalog, `post` = date of the blog or Telegram post, `none` = no date source (the claim stays excluded).

A call on an old video is scored from the video's date, so a 2023 claim is measured in 2023, not today.

Excess return is raw asset return minus benchmark return. A short call is right when its directional return is above zero (the sign flips).

A horizon with fewer than **30** scored calls is too small to mean anything. The t-like number is only a rough signal, not proof.

Assets are mapped through `config/asset_aliases.yaml` to stored daily tickers. Ambiguous claim text stays out and records why. Repeated ideas in the same video or post are merged into one call with `repeat_count`. Forward hit rate is a separate track record and does not move a channel's red/black/gray band on its own.

## Input counts

- `claims_total`: 24335
- `directional_claims`: 9287
- `directional_with_stored_asset`: 4003
- `directional_without_stored_asset`: 5284
- `directional_missing_source_date`: 1500
- `eligible_claims`: 2503
- `eligible_calls`: 2780
- `calls_before_dedup`: 2924
- `multi_asset_claims`: 367
- `scored_calls_by_horizon`: 1w=2588, 1m=2253, 1q=1718, 1y=411
- `date_source_split`: claim=2003, video=777, post=0, none=1500 (none = excluded claims with a stored asset but no date source)
- `excluded_by_reason` (directional claims): no_asset=5214, no_date=1500, unknown_ticker=70, no_price_on_date=0
- `ambiguous_claims`: 535 (asset left empty with reason)
- Directional claims with a stored asset but no source date, by channel:
  - Algorithmic Trading With Jeff Swanson: 2
  - Day Trading Geek: 169
  - Financial Wisdom: 12
  - Laofeng Trading: 6
  - Pursuit of Edge: 2
  - Simple Swing Trading: 5
  - Swing Trading and Coffee: 788
  - The Inner Circle Trader: 175
  - The Rumers: 19
  - Trade with Pat: 79
  - 交易倫 - AT: 3
  - 投机实验室: 79
  - 投机实验室 (Speculation Lab): 22
  - 罗尼交易指南: 124
  - 美股大数据: 4
  - 赛博泰: 11

## Per horizon: scored calls and calls still out

| Horizon | Scored | Out total | No asset | No date | Unknown ticker | No price on that date |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 week (5 trading days) | 2588 | 6976 | 5214 | 1500 | 70 | 192 |
| 1 month (21 trading days) | 2253 | 7311 | 5214 | 1500 | 70 | 527 |
| 1 quarter (63 trading days) | 1718 | 7846 | 5214 | 1500 | 70 | 1062 |
| 1 year (252 trading days) | 411 | 9153 | 5214 | 1500 | 70 | 2369 |

## Deduplication

- Rule: One call per channel, source video or post, asset, direction and normalised rule text (entry, exit, stop, target, risk). repeat_count keeps how many repeats were merged.
- Calls before dedup: 2924; removed: 144; remaining: 2780
- By channel (removed / remaining):
  - Algomatic Trading Database: 2 removed, 40 remaining
  - Ali Casey | StatOasis: 0 removed, 4 remaining
  - Critical Trading: 0 removed, 2 remaining
  - Data Trader: 0 removed, 16 remaining
  - Day Trading Geek: 0 removed, 86 remaining
  - Financial Wisdom: 0 removed, 22 remaining
  - HangukQuant Research: 0 removed, 4 remaining
  - Jonee de Leon: 0 removed, 2 remaining
  - Laofeng Trading: 0 removed, 86 remaining
  - LiberatedStockTrader: 0 removed, 2 remaining
  - PyQuant News: 0 removed, 85 remaining
  - Quantified Strategies: 40 removed, 303 remaining
  - Rayner Teo: 0 removed, 2 remaining
  - Simple Swing Trading: 0 removed, 8 remaining
  - Swing Trading and Coffee: 2 removed, 51 remaining
  - The Algorithmic Advantage: 2 removed, 47 remaining
  - The Inner Circle Trader: 10 removed, 338 remaining
  - The Rumers: 13 removed, 131 remaining
  - Trade with Pat: 0 removed, 135 remaining
  - Whitman Trading: 2 removed, 35 remaining
  - 交易倫 - AT: 1 removed, 26 remaining
  - 已泰: 1 removed, 144 remaining
  - 布欧的量化日记: 0 removed, 2 remaining
  - 投机实验室: 23 removed, 248 remaining
  - 投机实验室 (Speculation Lab): 0 removed, 21 remaining
  - 罗尼交易指南: 46 removed, 226 remaining
  - 罗尼的图表: 0 removed, 6 remaining
  - 美投讲美股: 1 removed, 583 remaining
  - 美股大数据: 0 removed, 22 remaining
  - 老冯交易 | Laofeng Trading: 1 removed, 103 remaining

## Per channel

### Algomatic Trading Database (40 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 40 | 72.5% | -0.04% | -0.01% | 0 open | Approximate t-like statistic = -0.09 from 40 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 39 | 64.1% | -0.97% | +0.45% | 1 open | Approximate t-like statistic = -1.07 from 39 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 33 | 66.7% | -3.57% | -0.07% | 7 open | Approximate t-like statistic = -2.03 from 33 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 17 | 76.5% | +9.84% | +12.72% | 23 open | **TOO SMALL** — Too small to mean anything: only 17 scored calls at this horizon (minimum 30). |

### Ali Casey | StatOasis (4 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 4 | 50.0% | +0.09% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 4 | 50.0% | +0.23% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 4 | 50.0% | -0.05% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 4 | 100.0% | +2.84% | +2.55% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |

### Critical Trading (2 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 2 | 100.0% | +0.53% | +0.53% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 2 | 100.0% | -0.44% | -0.44% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 2 | 100.0% | +0.85% | +0.85% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 2 | 100.0% | -0.56% | -0.56% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |

### Data Trader (16 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 7 | 42.9% | +0.80% | +0.00% | 3 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: only 7 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 7 | 28.6% | +8.85% | +0.00% | 3 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: only 7 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 7 | 42.9% | +5.31% | +0.00% | 3 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: only 7 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 5 | 60.0% | -12.37% | +0.00% | 5 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: only 5 scored calls at this horizon (minimum 30). |

### Day Trading Geek (86 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 86 | 67.4% | -1.45% | +0.00% | 0 open | Approximate t-like statistic = -5.42 from 86 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 58 | 70.7% | -0.65% | +0.00% | 28 open | Approximate t-like statistic = -4.36 from 58 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 0 | — | — | — | 86 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 86 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### Financial Wisdom (22 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 21 | 52.4% | +0.05% | -0.95% | 1 open | **TOO SMALL** — Too small to mean anything: only 21 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 20 | 80.0% | +0.59% | -0.07% | 2 open | **TOO SMALL** — Too small to mean anything: only 20 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 18 | 55.6% | +8.30% | +3.01% | 4 open | **TOO SMALL** — Too small to mean anything: only 18 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 9 | 66.7% | +1.94% | +4.65% | 13 open | **TOO SMALL** — Too small to mean anything: only 9 scored calls at this horizon (minimum 30). |

### HangukQuant Research (4 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 4 | 0.0% | -1.82% | +0.94% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 4 | 50.0% | -2.20% | -2.60% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 4 | 25.0% | -0.96% | +1.94% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 3 | 0.0% | -5.50% | +0.08% | 1 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |

### Jonee de Leon (2 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 2 | 100.0% | +0.54% | +0.54% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 2 | 100.0% | +0.43% | +0.43% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 2 | 100.0% | -0.73% | -0.73% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 2 | 100.0% | +0.28% | +0.28% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |

### Laofeng Trading (86 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 86 | 43.0% | +0.01% | +0.00% | 0 open | Approximate t-like statistic = 0.05 from 86 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 86 | 51.2% | +1.20% | +0.00% | 0 open | Approximate t-like statistic = 2.18 from 86 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 53 | 54.7% | +3.15% | +3.10% | 33 open | Approximate t-like statistic = 2.96 from 53 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 0 | — | — | — | 86 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### LiberatedStockTrader (2 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 2 | 100.0% | +0.40% | +0.40% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 2 | 100.0% | +0.40% | +0.40% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 2 | 100.0% | +0.24% | +0.24% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 2 | 100.0% | +2.46% | +2.46% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |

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
| 1 week (5 trading days) | 303 | 53.5% | +0.03% | +0.00% | 0 open | Approximate t-like statistic = 0.23 from 303 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 273 | 54.6% | -0.55% | +0.00% | 30 open | Approximate t-like statistic = -3.04 from 273 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 235 | 49.8% | -0.58% | +0.00% | 68 open | Approximate t-like statistic = -0.70 from 235 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 59 | 52.5% | -4.01% | +0.00% | 244 open | Approximate t-like statistic = -3.97 from 59 scored calls; this is a rough signal, not proof. |

### Rayner Teo (2 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 2 | 0.0% | -0.63% | -0.63% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 2 | 0.0% | -1.47% | -1.47% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 2 | 0.0% | +0.07% | +0.07% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 2 | 0.0% | -0.09% | -0.09% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |

### Simple Swing Trading (8 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 7 | 57.1% | -0.71% | +0.00% | 1 open | **TOO SMALL** — Too small to mean anything: only 7 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 5 | 20.0% | +0.91% | +0.00% | 3 open | **TOO SMALL** — Too small to mean anything: only 5 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 8 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 8 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### Swing Trading and Coffee (51 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 40 | 40.0% | +0.53% | +0.00% | 7 open, 4 no next bar | Approximate t-like statistic = 0.59 from 40 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 11 | 54.5% | -0.71% | +0.00% | 36 open, 4 no next bar | **TOO SMALL** — Too small to mean anything: only 11 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 47 open, 4 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 47 open, 4 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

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
| 1 month (21 trading days) | 336 | 51.2% | +0.48% | +0.00% | 2 open | Approximate t-like statistic = 1.88 from 336 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 307 | 47.2% | -1.08% | -2.55% | 31 open | Approximate t-like statistic = -3.02 from 307 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 5 | 40.0% | -2.11% | +0.00% | 333 open | **TOO SMALL** — Too small to mean anything: only 5 scored calls at this horizon (minimum 30). |

### The Rumers (131 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 131 | 45.8% | -0.17% | +0.00% | 0 open | Approximate t-like statistic = -0.62 from 131 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 131 | 46.6% | +2.58% | +0.00% | 0 open | Approximate t-like statistic = 2.31 from 131 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 123 | 55.3% | +3.73% | +0.91% | 8 open | Approximate t-like statistic = 2.48 from 123 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 65 | 41.5% | +41.94% | +6.11% | 66 open | Approximate t-like statistic = 3.68 from 65 scored calls; this is a rough signal, not proof. |

### Trade with Pat (135 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 79 | 51.9% | -1.27% | -0.84% | 43 open, 13 no next bar | Approximate t-like statistic = -9.84 from 79 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 0 | — | — | — | 122 open, 13 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 122 open, 13 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 122 open, 13 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### Whitman Trading (35 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 0 | — | — | — | 35 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 0 | — | — | — | 35 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 35 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 35 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 交易倫 - AT (26 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 24 | 54.2% | +1.94% | +0.00% | 0 open, 2 missing benchmark | **TOO SMALL** — Too small to mean anything: only 24 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 26 | 50.0% | -0.39% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 26 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 26 | 50.0% | -4.06% | -3.71% | 0 open | **TOO SMALL** — Too small to mean anything: only 26 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 9 | 22.2% | +0.00% | +0.00% | 17 open | **TOO SMALL** — Too small to mean anything: only 9 scored calls at this horizon (minimum 30). |

### 已泰 (144 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 142 | 52.1% | -0.44% | +0.00% | 2 open | Approximate t-like statistic = -1.93 from 142 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 136 | 50.0% | -1.24% | -0.32% | 7 open, 1 missing benchmark | Approximate t-like statistic = -2.47 from 136 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 111 | 44.1% | -1.25% | +0.00% | 33 open | Approximate t-like statistic = -1.07 from 111 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 8 | 37.5% | -0.90% | +0.00% | 136 open | **TOO SMALL** — Too small to mean anything: only 8 scored calls at this horizon (minimum 30). |

### 布欧的量化日记 (2 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 2 | 50.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 2 | 50.0% | +0.00% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 2 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 2 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 投机实验室 (248 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 241 | 50.6% | -0.31% | +0.00% | 6 open, 1 missing benchmark | Approximate t-like statistic = -2.91 from 241 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 212 | 50.0% | -0.79% | +0.00% | 35 open, 1 missing benchmark | Approximate t-like statistic = -2.60 from 212 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 106 | 43.4% | +1.55% | +0.00% | 141 open, 1 missing benchmark | Approximate t-like statistic = 3.01 from 106 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 8 | 12.5% | +0.00% | +0.00% | 240 open | **TOO SMALL** — Too small to mean anything: only 8 scored calls at this horizon (minimum 30). |

### 投机实验室 (Speculation Lab) (21 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 21 | 38.1% | -1.48% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 21 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 18 | 50.0% | -3.91% | +0.00% | 3 open | **TOO SMALL** — Too small to mean anything: only 18 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 2 | 50.0% | +2.99% | +2.99% | 19 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 21 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 罗尼交易指南 (226 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 183 | 57.9% | -0.21% | +0.00% | 23 open, 20 no next bar | Approximate t-like statistic = -0.85 from 183 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 151 | 27.8% | -1.58% | -2.72% | 55 open, 20 no next bar | Approximate t-like statistic = -3.62 from 151 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 75 | 13.3% | -3.29% | -0.90% | 131 open, 20 no next bar | Approximate t-like statistic = -5.86 from 75 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 0 | — | — | — | 206 open, 20 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 罗尼的图表 (6 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 6 | 50.0% | -0.47% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 6 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 6 | 33.3% | -4.45% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 6 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 6 | 16.7% | -8.56% | -1.51% | 0 open | **TOO SMALL** — Too small to mean anything: only 6 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 6 | 16.7% | +19.47% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 6 scored calls at this horizon (minimum 30). |

### 美投讲美股 (583 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 578 | 54.2% | +0.09% | +0.00% | 5 open | Approximate t-like statistic = 0.37 from 578 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 556 | 52.5% | +1.05% | +0.00% | 27 open | Approximate t-like statistic = 1.97 from 556 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 491 | 54.0% | +3.39% | +0.00% | 92 open | Approximate t-like statistic = 3.23 from 491 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 162 | 51.2% | +7.30% | +0.00% | 421 open | Approximate t-like statistic = 1.80 from 162 scored calls; this is a rough signal, not proof. |

### 美股大数据 (22 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 2 | 100.0% | -0.43% | -0.43% | 4 open, 16 no next bar | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 2 | 100.0% | +0.71% | +0.71% | 4 open, 16 no next bar | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 6 open, 16 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 6 open, 16 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 老冯交易 | Laofeng Trading (103 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 103 | 44.7% | +0.47% | +0.37% | 0 open | Approximate t-like statistic = 2.61 from 103 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 30 | 60.0% | -1.53% | +2.08% | 73 open | Approximate t-like statistic = -1.30 from 30 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 0 | — | — | — | 103 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 103 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
