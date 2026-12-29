# Forward-return scoring

Generated: 2026-12-29T07:36:27+00:00
Price data through: 2026-12-28

**Fees:** No fees or slippage are applied to forward returns.

Benchmarks: **SPY** for stocks and ETFs, **BTC-USD** for crypto.

Entry is the next daily open after the call date. The horizon exits at the close of the 5th, 21st, 63rd or 252nd trading bar after the call date. A horizon past the newest stored data is `open` and is not scored.

Call date source: `claim` = date stated in the claim, `video` = upload date of the source video in the channel catalog, `post` = date of the blog or Telegram post, `none` = no date source (the claim stays excluded).

A call on an old video is scored from the video's date, so a 2023 claim is measured in 2023, not today.

Excess return is raw asset return minus benchmark return. A short call is right when its directional return is above zero (the sign flips).

A horizon with fewer than **30** scored calls is too small to mean anything. The t-like number is only a rough signal, not proof.

## Input counts

- `claims_total`: 5025
- `directional_claims`: 1952
- `directional_with_stored_asset`: 305
- `directional_without_stored_asset`: 1647
- `directional_missing_source_date`: 0
- `eligible_claims`: 305
- `eligible_calls`: 348
- `multi_asset_claims`: 39
- `scored_calls_by_horizon`: 1w=333, 1m=280, 1q=169, 1y=46
- `date_source_split`: claim=101, video=247, post=0, none=0 (none = excluded claims with a stored asset but no date source)

## Per channel

### Algomatic Trading Database (7 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 7 | 42.9% | +0.84% | -0.53% | 0 open | **TOO SMALL** — Too small to mean anything: only 7 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 7 | 14.3% | +2.88% | +2.36% | 0 open | **TOO SMALL** — Too small to mean anything: only 7 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 7 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 7 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### PyQuant News (2 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 2 | 50.0% | +0.86% | +0.86% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 2 | 0.0% | -1.84% | -1.84% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 2 | 100.0% | -0.59% | -0.59% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 2 | 100.0% | +6.35% | +6.35% | 0 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |

### Quantified Strategies (18 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 15 | 86.7% | +0.62% | +0.00% | 3 open | **TOO SMALL** — Too small to mean anything: only 15 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 0 | — | — | — | 18 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 18 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 18 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### The Algorithmic Advantage (15 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 15 | 80.0% | +0.65% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 15 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 15 | 33.3% | -3.37% | -4.18% | 0 open | **TOO SMALL** — Too small to mean anything: only 15 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 1 | 0.0% | -4.36% | -4.36% | 14 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 15 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### The Inner Circle Trader (32 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 32 | 71.9% | -0.91% | -0.47% | 0 open | Approximate t-like statistic = -1.96 from 32 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 29 | 51.7% | +0.50% | +0.00% | 3 open | **TOO SMALL** — Too small to mean anything: only 29 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 27 | 25.9% | +0.99% | +0.00% | 5 open | **TOO SMALL** — Too small to mean anything: only 27 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 32 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### The Rumers (80 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 80 | 43.8% | -0.27% | +0.00% | 0 open | Approximate t-like statistic = -0.78 from 80 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 80 | 46.2% | +3.68% | +0.00% | 0 open | Approximate t-like statistic = 2.18 from 80 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 75 | 58.7% | +5.94% | +2.19% | 5 open | Approximate t-like statistic = 3.15 from 75 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 41 | 41.5% | +53.54% | +6.11% | 39 open | Approximate t-like statistic = 3.23 from 41 scored calls; this is a rough signal, not proof. |

### 投机实验室 (181 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 181 | 53.0% | -0.34% | +0.00% | 0 open | Approximate t-like statistic = -2.68 from 181 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 146 | 46.6% | -0.96% | +0.00% | 35 open | Approximate t-like statistic = -2.39 from 146 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 64 | 46.9% | +1.72% | +0.00% | 117 open | Approximate t-like statistic = 2.82 from 64 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 3 | 0.0% | +0.00% | +0.00% | 178 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |

### 罗尼交易指南 (13 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 1 | 100.0% | +0.00% | +0.00% | 6 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 month (21 trading days) | 1 | 100.0% | +0.00% | +0.00% | 6 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 7 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 7 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
