# Forward-return scoring

Generated: 2026-12-29T09:04:31+00:00
Price data through: 2026-12-29

**Fees:** No fees or slippage are applied to forward returns.

Benchmarks: **SPY** for stocks and ETFs, **BTC-USD** for crypto.

Entry is the next daily open after the call date. The horizon exits at the close of the 5th, 21st, 63rd or 252nd trading bar after the call date. A horizon past the newest stored data is `open` and is not scored.

Call date source: `claim` = date stated in the claim, `video` = upload date of the source video in the channel catalog, `post` = date of the blog or Telegram post, `none` = no date source (the claim stays excluded).

A call on an old video is scored from the video's date, so a 2023 claim is measured in 2023, not today.

Excess return is raw asset return minus benchmark return. A short call is right when its directional return is above zero (the sign flips).

A horizon with fewer than **30** scored calls is too small to mean anything. The t-like number is only a rough signal, not proof.

Assets are mapped through `config/asset_aliases.yaml` to stored daily tickers. Ambiguous claim text stays out and records why. Repeated ideas in the same video or post are merged into one call with `repeat_count`. Forward hit rate is a separate track record and does not move a channel's red/black/gray band on its own.

## Input counts

- `claims_total`: 5759
- `directional_claims`: 2306
- `directional_with_stored_asset`: 823
- `directional_without_stored_asset`: 1483
- `directional_missing_source_date`: 371
- `eligible_claims`: 452
- `eligible_calls`: 483
- `calls_before_dedup`: 531
- `multi_asset_claims`: 73
- `scored_calls_by_horizon`: 1w=444, 1m=358, 1q=213, 1y=53
- `date_source_split`: claim=212, video=271, post=0, none=371 (none = excluded claims with a stored asset but no date source)
- `excluded_by_reason` (directional claims): no_asset=1468, no_date=371, unknown_ticker=15, no_price_on_date=0
- `ambiguous_claims`: 155 (asset left empty with reason)
- Directional claims with a stored asset but no source date, by channel:
  - The Inner Circle Trader: 201
  - The Rumers: 11
  - 投机实验室: 30
  - 罗尼交易指南: 129

## Per horizon: scored calls and calls still out

| Horizon | Scored | Out total | No asset | No date | Unknown ticker | No price on that date |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 week (5 trading days) | 444 | 1893 | 1468 | 371 | 15 | 39 |
| 1 month (21 trading days) | 358 | 1979 | 1468 | 371 | 15 | 125 |
| 1 quarter (63 trading days) | 213 | 2124 | 1468 | 371 | 15 | 270 |
| 1 year (252 trading days) | 53 | 2284 | 1468 | 371 | 15 | 430 |

## Deduplication

- Rule: One call per channel, source video or post, asset, direction and normalised rule text (entry, exit, stop, target, risk). repeat_count keeps how many repeats were merged.
- Calls before dedup: 531; removed: 48; remaining: 483
- By channel (removed / remaining):
  - Algomatic Trading Database: 0 removed, 7 remaining
  - PyQuant News: 0 removed, 3 remaining
  - Quantified Strategies: 3 removed, 26 remaining
  - The Algorithmic Advantage: 2 removed, 19 remaining
  - The Inner Circle Trader: 1 removed, 90 remaining
  - The Rumers: 10 removed, 88 remaining
  - 投机实验室: 17 removed, 186 remaining
  - 罗尼交易指南: 15 removed, 64 remaining

## Per channel

### Algomatic Trading Database (7 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 7 | 57.1% | -0.37% | -0.90% | 0 open | **TOO SMALL** — Too small to mean anything: only 7 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 6 | 0.0% | +0.15% | -3.02% | 1 open | **TOO SMALL** — Too small to mean anything: only 6 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 7 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 7 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### PyQuant News (3 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 3 | 33.3% | +2.68% | +1.72% | 0 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 3 | 33.3% | -12.88% | -3.69% | 0 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 3 | 66.7% | +4.61% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 3 | 66.7% | +11.93% | +12.70% | 0 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |

### Quantified Strategies (26 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 22 | 68.2% | +1.11% | +0.00% | 4 open | **TOO SMALL** — Too small to mean anything: only 22 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 0 | — | — | — | 26 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 26 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 26 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### The Algorithmic Advantage (19 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 19 | 73.7% | +0.83% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 19 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 19 | 42.1% | -2.13% | -4.18% | 0 open | **TOO SMALL** — Too small to mean anything: only 19 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 2 | 50.0% | -4.36% | -4.36% | 17 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 19 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### The Inner Circle Trader (90 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 90 | 63.3% | -0.79% | -0.36% | 0 open | Approximate t-like statistic = -3.60 from 90 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 86 | 52.3% | -1.24% | -2.92% | 4 open | Approximate t-like statistic = -2.02 from 86 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 54 | 50.0% | +1.86% | +0.00% | 36 open | Approximate t-like statistic = 1.34 from 54 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 0 | — | — | — | 90 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### The Rumers (88 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 88 | 48.9% | +0.19% | +0.00% | 0 open | Approximate t-like statistic = 0.57 from 88 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 88 | 47.7% | +3.45% | +0.00% | 0 open | Approximate t-like statistic = 2.32 from 88 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 83 | 56.6% | +5.27% | +2.19% | 5 open | Approximate t-like statistic = 3.12 from 83 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 47 | 53.2% | +45.47% | +6.11% | 41 open | Approximate t-like statistic = 3.21 from 47 scored calls; this is a rough signal, not proof. |

### 投机实验室 (186 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 186 | 51.1% | -0.44% | +0.00% | 0 open | Approximate t-like statistic = -3.52 from 186 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 149 | 46.3% | -1.25% | +0.00% | 37 open | Approximate t-like statistic = -3.13 from 149 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 71 | 45.1% | +2.22% | +0.00% | 115 open | Approximate t-like statistic = 3.81 from 71 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 3 | 0.0% | +0.00% | +0.00% | 183 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |

### 罗尼交易指南 (64 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 29 | 69.0% | -1.37% | -1.69% | 25 open, 10 no next bar | **TOO SMALL** — Too small to mean anything: only 29 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 7 | 14.3% | -2.55% | -3.01% | 47 open, 10 no next bar | **TOO SMALL** — Too small to mean anything: only 7 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 54 open, 10 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 54 open, 10 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
