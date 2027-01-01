# Rule card: eb99ad9aeba18d6b — Crypto Funding Arbitrage Execution Walkthrough

- **Rule (one line):** Missing asset, timeframe, entry, stop — Side: short; Exit: We still managed to sell at a higher price than we bought at, and we have a zero-delta position with positive funding.
- **Channel:** HangukQuant Research
- **Creator:** HangukQuant Research
- **Source:** [Crypto Funding Arbitrage Execution Walkthrough](https://www.research.hangukquant.com/p/crypto-arbitrage-1-week-setup) (blog), published 2024-04-10T17:34:22Z
- **Source URL:** https://www.research.hangukquant.com/p/crypto-arbitrage-1-week-setup
- **Claim quote (stored):** "Assuming we get screwed the pooch and do a market order (small enough), we get filled at Ask-Binance (0.7557, 0.75652) Bid-Hyperliquid. We still managed to sell at a higher price than we bought at, and we have a zero-delta position with positive funding. Okay now both the spreads in their respective order books are fairly tight, we let’s take a look at the transaction costs."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, entry, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** We still managed to sell at a higher price than we bought at, and we have a zero-delta position with positive funding.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing asset, timeframe, entry, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, entry, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, entry, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — entry:** creator did not state an entry rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/hangukquant-research/eb99ad9aeba18d6b.json](../../data/claims/hangukquant-research/eb99ad9aeba18d6b.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
