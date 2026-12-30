# Forward-return scoring

Generated: 2026-12-30T11:12:31+00:00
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

- `claims_total`: 9476
- `directional_claims`: 3548
- `directional_with_stored_asset`: 1489
- `directional_without_stored_asset`: 2059
- `directional_missing_source_date`: 135
- `eligible_claims`: 1354
- `eligible_calls`: 1435
- `calls_before_dedup`: 1571
- `multi_asset_claims`: 196
- `scored_calls_by_horizon`: 1w=1369, 1m=1280, 1q=973, 1y=199
- `date_source_split`: claim=690, video=745, post=0, none=135 (none = excluded claims with a stored asset but no date source)
- `excluded_by_reason` (directional claims): no_asset=2055, no_date=135, unknown_ticker=4, no_price_on_date=0
- `ambiguous_claims`: 220 (asset left empty with reason)
- Directional claims with a stored asset but no source date, by channel:
  - The Inner Circle Trader: 22
  - The Rumers: 19
  - 投机实验室: 27
  - 罗尼交易指南: 67

## Per horizon: scored calls and calls still out

| Horizon | Scored | Out total | No asset | No date | Unknown ticker | No price on that date |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 week (5 trading days) | 1369 | 2260 | 2055 | 135 | 4 | 66 |
| 1 month (21 trading days) | 1280 | 2349 | 2055 | 135 | 4 | 155 |
| 1 quarter (63 trading days) | 973 | 2656 | 2055 | 135 | 4 | 462 |
| 1 year (252 trading days) | 199 | 3430 | 2055 | 135 | 4 | 1236 |

## Deduplication

- Rule: One call per channel, source video or post, asset, direction and normalised rule text (entry, exit, stop, target, risk). repeat_count keeps how many repeats were merged.
- Calls before dedup: 1571; removed: 136; remaining: 1435
- By channel (removed / remaining):
  - Algomatic Trading Database: 2 removed, 37 remaining
  - Data Trader: 0 removed, 1 remaining
  - Day Trading Geek: 0 removed, 3 remaining
  - Financial Wisdom: 0 removed, 3 remaining
  - HangukQuant Research: 0 removed, 4 remaining
  - Laofeng Trading: 0 removed, 6 remaining
  - PyQuant News: 0 removed, 85 remaining
  - Quantified Strategies: 40 removed, 303 remaining
  - Swing Trading and Coffee: 1 removed, 3 remaining
  - The Algorithmic Advantage: 2 removed, 47 remaining
  - The Inner Circle Trader: 10 removed, 338 remaining
  - The Rumers: 13 removed, 131 remaining
  - 投机实验室: 23 removed, 246 remaining
  - 罗尼交易指南: 45 removed, 214 remaining
  - 美股大数据: 0 removed, 13 remaining
  - 老冯交易 | Laofeng Trading: 0 removed, 1 remaining

## Per channel

### Algomatic Trading Database (37 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 37 | 73.0% | -0.20% | -0.02% | 0 open | Approximate t-like statistic = -0.44 from 37 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 36 | 69.4% | -1.20% | +0.45% | 1 open | Approximate t-like statistic = -1.24 from 36 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 30 | 73.3% | -4.00% | -0.97% | 7 open | Approximate t-like statistic = -2.10 from 30 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 16 | 81.2% | +10.98% | +12.72% | 21 open | **TOO SMALL** — Too small to mean anything: only 16 scored calls at this horizon (minimum 30). |

### Data Trader (1 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 0 | — | — | — | 0 open, 1 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 0 | — | — | — | 0 open, 1 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 0 open, 1 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 0 open, 1 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### Day Trading Geek (3 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 0 | — | — | — | 3 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 0 | — | — | — | 3 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 3 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 3 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### Financial Wisdom (3 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 3 | 33.3% | -1.81% | -2.72% | 0 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 3 | 100.0% | +1.59% | +2.38% | 0 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 1 | 100.0% | +0.00% | +0.00% | 2 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 3 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### HangukQuant Research (4 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 4 | 0.0% | -1.82% | +0.94% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 4 | 50.0% | -2.20% | -2.60% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 4 | 25.0% | -0.96% | +1.94% | 0 open | **TOO SMALL** — Too small to mean anything: only 4 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 3 | 0.0% | -5.50% | +0.08% | 1 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |

### Laofeng Trading (6 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 6 | 66.7% | -0.43% | -0.31% | 0 open | **TOO SMALL** — Too small to mean anything: only 6 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 6 | 83.3% | -0.54% | -0.76% | 0 open | **TOO SMALL** — Too small to mean anything: only 6 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 6 | 50.0% | -2.46% | -2.16% | 0 open | **TOO SMALL** — Too small to mean anything: only 6 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 6 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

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

### 投机实验室 (246 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 240 | 50.8% | -0.31% | +0.00% | 6 open | Approximate t-like statistic = -2.90 from 240 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 211 | 49.8% | -0.84% | +0.00% | 35 open | Approximate t-like statistic = -2.81 from 211 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 100 | 43.0% | +1.68% | +0.00% | 146 open | Approximate t-like statistic = 3.51 from 100 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 8 | 12.5% | +0.00% | +0.00% | 238 open | **TOO SMALL** — Too small to mean anything: only 8 scored calls at this horizon (minimum 30). |

### 罗尼交易指南 (214 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 177 | 58.2% | -0.22% | +0.00% | 29 open, 8 no next bar | Approximate t-like statistic = -0.85 from 177 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 151 | 27.8% | -1.58% | -2.72% | 55 open, 8 no next bar | Approximate t-like statistic = -3.62 from 151 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 69 | 14.5% | -2.71% | +0.00% | 137 open, 8 no next bar | Approximate t-like statistic = -4.88 from 69 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 0 | — | — | — | 206 open, 8 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 美股大数据 (13 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 0 | — | — | — | 0 open, 13 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 0 | — | — | — | 0 open, 13 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 0 open, 13 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 0 open, 13 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 老冯交易 | Laofeng Trading (1 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 0 | — | — | — | 1 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 0 | — | — | — | 1 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 1 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 1 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
