# Rule card: 247c4db8eadff8eb — PyQuant News: Technical Analysis Tools for Options Trading

- **Rule (one line):** Missing asset, exit, stop — Timeframe: daily; Side: both; Entry: When the MACD line crosses above the signal line, it generates a bullish signal, suggesting it may be a good time to buy call options. Conversely, when the MACD line crosses below the signal line, it generates a bearish signal, suggesting it may be a good time to buy put options.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Technical Analysis Tools for Options Trading](https://www.pyquantnews.com/free-python-resources/technical-analysis-tools-for-options-trading) (blog), published 2026-03-30T03:37:34Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/technical-analysis-tools-for-options-trading
- **Claim quote (stored):** "Histogram: Represents the difference between the MACD line and the signal line. When the MACD line crosses above the signal line, it generates a bullish signal, suggesting it may be a good time to buy call options. Conversely, when the MACD line crosses below the signal line, it generates a bearish signal, suggesting it may be a good time to buy put options."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, exit, stop).
- **Claim testability:** partly_testable — Missing: asset, exit or stop..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** When the MACD line crosses above the signal line, it generates a bullish signal, suggesting it may be a good time to buy call options. Conversely, when the MACD line crosses below the signal line, it generates a bearish signal, suggesting it may be a good time to buy put options.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** macd

- **Blocked:** Card incomplete: missing asset, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** timeframe. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Missing: asset, exit or stop.

## Data and links

- **Claim record:** [data/claims/pyquant-news/247c4db8eadff8eb.json](../../data/claims/pyquant-news/247c4db8eadff8eb.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
