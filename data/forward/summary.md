# Forward-return scoring

Generated: 2026-12-29T07:10:28+00:00
Price data through: 2026-12-28

**Fees:** No fees or slippage are applied to forward returns.

Benchmarks: **SPY** for stocks and ETFs, **BTC-USD** for crypto.

Entry is the next daily open after the call date. The horizon exits at the close of the 5th, 21st, 63rd or 252nd trading bar after the call date. A horizon past the newest stored data is `open` and is not scored.

Excess return is raw asset return minus benchmark return. A short call is right when its directional return is above zero (the sign flips).

A horizon with fewer than **30** scored calls is too small to mean anything. The t-like number is only a rough signal, not proof.

## Input counts

- `claims_total`: 4681
- `directional_claims`: 1845
- `directional_with_stored_asset`: 270
- `directional_without_stored_asset`: 1575
- `directional_missing_source_date`: 222
- `eligible_claims`: 48
- `eligible_calls`: 59
- `multi_asset_claims`: 8
- `scored_calls_by_horizon`: 1w=47, 1m=9, 1q=0, 1y=0
- Directional claims with a stored asset but no source date, by channel:
  - The Inner Circle Trader: 26
  - The Rumers: 67
  - 投机实验室: 129

## Per channel

### The Inner Circle Trader (5 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 5 | 100.0% | -0.01% | +0.00% | 0 open | **TOO SMALL** — Too small to mean anything: only 5 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 2 | 0.0% | -2.86% | -2.86% | 3 open | **TOO SMALL** — Too small to mean anything: only 2 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 5 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 5 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### The Rumers (5 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 5 | 0.0% | +0.61% | +0.28% | 0 open | **TOO SMALL** — Too small to mean anything: only 5 scored calls at this horizon (minimum 30). |
| 1 month (21 trading days) | 5 | 0.0% | -8.23% | -15.23% | 0 open | **TOO SMALL** — Too small to mean anything: only 5 scored calls at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 5 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 5 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 投机实验室 (36 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 36 | 63.9% | -0.77% | +0.00% | 0 open | Approximate t-like statistic = -2.83 from 36 scored calls; this is a rough signal, not proof. |
| 1 month (21 trading days) | 1 | 0.0% | +0.00% | +0.00% | 35 open | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 36 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 36 open | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |

### 罗尼交易指南 (13 calls)

| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 week (5 trading days) | 1 | 100.0% | +0.00% | +0.00% | 6 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 month (21 trading days) | 1 | 100.0% | +0.00% | +0.00% | 6 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: only 1 scored call at this horizon (minimum 30). |
| 1 quarter (63 trading days) | 0 | — | — | — | 7 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
| 1 year (252 trading days) | 0 | — | — | — | 7 open, 6 no next bar | **TOO SMALL** — Too small to mean anything: 0 scored calls at this horizon (minimum 30). |
