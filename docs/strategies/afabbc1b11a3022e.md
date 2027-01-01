# Rule card: afabbc1b11a3022e — PyQuant News: Generate Income with Covered Calls & Puts

- **Rule (one line):** Missing exit, stop — Asset: XYZ; Timeframe: weekly; Side: long; Entry: Lower Purchase Price: If exercised, you buy the stock at a lower price.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Generate Income with Covered Calls & Puts](https://www.pyquantnews.com/free-python-resources/generate-income-with-covered-calls-puts) (blog), published 2026-03-30T03:37:34Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/generate-income-with-covered-calls-puts
- **Claim quote (stored):** "Your effective purchase price is $43 per share (strike price minus the premium). Benefits of Cash-Secured Puts Income Generation: The premium received provides regular income. Lower Purchase Price: If exercised, you buy the stock at a lower price. Flexibility: Investors can choose strike prices and expiration dates that align with their goals. Risks of Cash-Secured Puts"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (exit, stop).
- **Claim testability:** partly_testable — Missing: exit or stop..

## Rule detail

- **Asset:** XYZ
- **Timeframe:** weekly
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Lower Purchase Price: If exercised, you buy the stock at a lower price.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** timeframe, asset. The generator used the stored record as-is and added no other values.
- **Claim record missing field:** exit or stop
- **Claim testability reason:** Missing: exit or stop.

## Data and links

- **Claim record:** [data/claims/pyquant-news/afabbc1b11a3022e.json](../../data/claims/pyquant-news/afabbc1b11a3022e.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
