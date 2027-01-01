# Rule card: d9e9ee5a6cdd249a — Nasdaq Futures Trade Review & Commentary - July 22, 2026

- **Rule (one line):** Missing exit, stop — Asset: NQ; Timeframe: 1h; Side: long; Entry: There's buy side up here.
- **Channel:** The Inner Circle Trader
- **Creator:** The Inner Circle Trader
- **Source:** [Nasdaq Futures Trade Review & Commentary - July 22, 2026](https://www.youtube.com/watch?v=2H_qpeIp2rY) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=2H_qpeIp2rY
- **Claim quote (stored):** "Um just so you guys know I'll be have a little bit of unfinished business up here for today's regular trading hours opening range gap. We have relatively equal highs up here. There's buy side up here. I think they're going to want to take it up there. Um if it doesn't happen today, we'll be looking for that going into you tonight you know, going into the rest of the week."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (exit, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** NQ
- **Timeframe:** 1h
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** There's buy side up here.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** gap
- **Regime (claim record):** range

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
- **Context-filled fields in the claim record:** timeframe. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Missing: stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/inner-circle-trader/d9e9ee5a6cdd249a.json](../../data/claims/inner-circle-trader/d9e9ee5a6cdd249a.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
