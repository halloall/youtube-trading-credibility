# Rule card: a3ebc967ff73f7ff — NQ Trade Review & Deep Dive Into Price Delivery

- **Rule (one line):** Missing exit — Asset: NQ; Timeframe: daily; Side: long; Entry: So this was engineering liquidity to get more people to build buy stops here.; Stop: And you can see eventually even though it was slow drawing out, it was just not allowing it to go lower because they were going to go after those stops above here.
- **Channel:** The Inner Circle Trader
- **Creator:** The Inner Circle Trader
- **Source:** [NQ Trade Review & Deep Dive Into Price Delivery](https://www.youtube.com/watch?v=MD1Ts09dkYs) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=MD1Ts09dkYs
- **Claim quote (stored):** "And you can see eventually even though it was slow drawing out, it was just not allowing it to go lower because they were going to go after those stops above here. And they ran up real close to that high and then dropped it down. So this was engineering liquidity to get more people to build buy stops here. What is that doing?"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (exit).
- **Claim testability:** partly_testable — Missing: entry condition, stop/invalidation, target/exit..

## Rule detail

- **Asset:** NQ
- **Timeframe:** daily
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** So this was engineering liquidity to get more people to build buy stops here.
- **Stop:** And you can see eventually even though it was slow drawing out, it was just not allowing it to go lower because they were going to go after those stops above here.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim field sources:** timeframe (stored_text).
- **Claim testability reason:** Missing: entry condition, stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/inner-circle-trader/a3ebc967ff73f7ff.json](../../data/claims/inner-circle-trader/a3ebc967ff73f7ff.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
