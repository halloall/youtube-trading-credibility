# Rule card: cfeee1fc205dfd3c — RSI Divergence Strategy: 36 Settings Tested on 508 Stocks

- **Rule (one line):** Missing asset, stop — Timeframe: daily; Side: long; Entry: and a version that only buys above the 200-day average.; Exit: The stop reads the close and sells the next morning, so it can slip.
- **Channel:** Whitman Trading
- **Creator:** Whitman Trading
- **Source:** [RSI Divergence Strategy: 36 Settings Tested on 508 Stocks](https://whitmantrading.com/research/strategy-tests/rsi-divergence/) (blog), published 2026-12-26T00:00:00Z
- **Source URL:** https://whitmantrading.com/research/strategy-tests/rsi-divergence/
- **Claim quote (stored):** "Stocks above their 200-day average rarely fall to an RSI under 30, so that version has very few trades. With looser limits it was about level with ordinary days. RSI divergence results by year 2015 and 2022 lost money. All 524 later trades together made $39,378. Both were years of long, slow falls, when one lower low followed another."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, stop).
- **Claim testability:** partly_testable — Missing: asset..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** and a version that only buys above the 200-day average.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** The stop reads the close and sells the next morning, so it can slip.
- **Exit:** The stop reads the close and sells the next morning, so it can slip.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** rsi / divergence

- **Blocked:** Card incomplete: missing asset, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, exit, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), exit_rule (context), timeframe (context).
- **Claim testability reason:** Missing: asset.

## Data and links

- **Claim record:** [data/claims/whitmantrading/cfeee1fc205dfd3c.json](../../data/claims/whitmantrading/cfeee1fc205dfd3c.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
