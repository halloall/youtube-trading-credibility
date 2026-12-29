# Forward-return scoring

Generated: 2026-12-29T08:38:33+00:00
Price data through: 2026-12-28

**Fees:** No fees or slippage are applied to forward returns.

Benchmarks: **SPY** for stocks and ETFs, **BTC-USD** for crypto.

Entry is the next daily open after the call date. The horizon exits at the close of the 5th, 21st, 63rd or 252nd trading bar after the call date. A horizon past the newest stored data is `open` and is not scored.

Call date source: `claim` = date stated in the claim, `video` = upload date of the source video in the channel catalog, `post` = date of the blog or Telegram post, `none` = no date source (the claim stays excluded).

A call on an old video is scored from the video's date, so a 2023 claim is measured in 2023, not today.

Excess return is raw asset return minus benchmark return. A short call is right when its directional return is above zero (the sign flips).

A horizon with fewer than **30** scored calls is too small to mean anything. The t-like number is only a rough signal, not proof.

## Input counts

- `claims_total`: 5759
- `directional_claims`: 2306
- `directional_with_stored_asset`: 431
- `directional_without_stored_asset`: 1875
- `directional_missing_source_date`: 90
- `eligible_claims`: 341
- `eligible_calls`: 386
- `multi_asset_claims`: 40
- `scored_calls_by_horizon`: 1w=362, 1m=293, 1q=171, 1y=47
- `date_source_split`: claim=139, video=247, post=0, none=90 (none = excluded claims with a stored asset but no date source)
- Directional claims with a stored asset but no source date, by channel:
  - The Inner Circle Trader: 5
  - 投机实验室: 14
  - 罗尼交易指南: 71

## Per channel

### Algomatic Trading Database (8 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 8 | 62.5% | -0.24% | -0.72% | 0 open | **TOO SMALL** — Too small to mean anything: only 8 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 7 | 14.3% | +1.57% | +0.00% | 1 open | **TOO SMALL** — Too small to mean anything: only 7 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 8 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 8 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### PyQuant News (3 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 3 | 33.3% | +2.68% | +1.72% | 0 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 3 | 33.3% | -12.88% | -3.69% | 0 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 3 | 66.7% | +4.61% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 3 | 66.7% | +11.93% | +12.70% | 0 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |

### Quantified Strategies (24 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 20 | 80.0% | +1.00% | +0.00% | 4 open | **TOO SMALL** — Too small to mean anything: only 20 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 0 | — | — | — | 24 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 24 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 24 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### The Algorithmic Advantage (21 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 21 | 71.4% | +0.23% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 21 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 21 | 42.9% | -4.21% | -4.18% | 0 open | **TOO SMALL** — Too small to mean anything: only 21 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 2 | 50.0% | -4.36% | -4.36% | 19 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 21 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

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

### 投机实验室 (185 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 185 | 51.9% | -0.33% | +0.00% | 0 open | Approximate t-like statistic = -2.68 from 185 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 146 | 46.6% | -0.96% | +0.00% | 39 open | Approximate t-like statistic = -2.39 from 146 scored calls; this is a rough signal, not proof. |
| 1 quarter (63 trading days) | 64 | 46.9% | +1.72% | +0.00% | 121 open | Approximate t-like statistic = 2.82 from 64 scored calls; this is a rough signal, not proof. |
| 1 year (252 trading days) | 3 | 0.0% | +0.00% | +0.00% | 182 open | **TOO SMALL** — Too small to mean anything: only 3 scored calls at this horizon (minimum 30). |

### 罗尼交易指南 (33 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 13 | 46.2% | -1.85% | -2.08% | 14 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: only 13 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 7 | 14.3% | -3.41% | -4.77% | 20 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: only 7 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 27 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 27 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
