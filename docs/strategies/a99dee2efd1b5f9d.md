# Rule card: a99dee2efd1b5f9d — Futures Demo Trading Account: Free Options & Limits | ChartMini Blog

- **Rule (one line):** Missing direction, stop — Asset: CME; Timeframe: daily; Entry: Move to live capital only after consistently choosing dated quarterly months, pricing tick risk pre-entry, deducting fees and slippage, and honoring stops.; Exit: It replays historical daily stocks, forex, and crypto (plus 5-minute forex and crypto) without login, whereas broker demos cover CME quotes, DOM queues, contract expiry, rollover, and futures margin.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Futures Demo Trading Account: Free Options & Limits | ChartMini Blog](https://chartmini.com/blog/futures-demo-account-guide) (blog), published 2026-11-13T00:00:00Z
- **Source URL:** https://chartmini.com/blog/futures-demo-account-guide
- **Claim quote (stored):** "Historical chart replay differs by advancing stored candles rather than streaming current or delayed quotes. No fixed calendar streak guarantees readiness. Move to live capital only after consistently choosing dated quarterly months, pricing tick risk pre-entry, deducting fees and slippage, and honoring stops. ChartMini cannot replace a futures broker demo account."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (direction, stop).
- **Claim testability:** partly_testable — Missing: entry condition..

## Rule detail

- **Asset:** CME
- **Timeframe:** daily
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Move to live capital only after consistently choosing dated quarterly months, pricing tick risk pre-entry, deducting fees and slippage, and honoring stops.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** It replays historical daily stocks, forex, and crypto (plus 5-minute forex and crypto) without login, whereas broker demos cover CME quotes, DOM queues, contract expiry, rollover, and futures margin.
- **Exit:** It replays historical daily stocks, forex, and crypto (plus 5-minute forex and crypto) without login, whereas broker demos cover CME quotes, DOM queues, contract expiry, rollover, and futures margin.
- **Size:** Move to live capital only after consistently choosing dated quarterly months, pricing tick risk pre-entry, deducting fees and slippage, and honoring stops.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)

- **Blocked:** Card incomplete: missing direction, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing direction, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing direction, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Context-filled fields in the claim record:** exit, asset, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (context), exit_rule (context), timeframe (context).
- **Claim testability reason:** Missing: entry condition.

## Data and links

- **Claim record:** [data/claims/yitalks/a99dee2efd1b5f9d.json](../../data/claims/yitalks/a99dee2efd1b5f9d.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
