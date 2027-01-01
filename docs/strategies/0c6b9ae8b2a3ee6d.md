# Rule card: 0c6b9ae8b2a3ee6d — Swing trading: what it is, how it works and how to start

- **Rule (one line):** Missing timeframe, direction, entry, exit — Asset: XYZ; Stop: The position uses a fifth of the account, but a stop-out costs only 1%.
- **Channel:** Swing Trading and Coffee
- **Creator:** Swing Trading and Coffee
- **Source:** [Swing trading: what it is, how it works and how to start](https://swingtradingandcoffee.com/blog/swing-trading) (blog), published 2026-12-13T00:00:00Z
- **Source URL:** https://swingtradingandcoffee.com/blog/swing-trading
- **Claim quote (stored):** "Shares = (account × risk %) ÷ (entry − stop) Example trade · XYZ Hypothetical, before fees and slippage. The position uses a fifth of the account, but a stop-out costs only 1%. The target is twice as far away as the stop, a 2 to 1 trade, and many swing traders pass on anything less. The math behind that is below. Try your own numbers in the position size calculator in the free guide."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, direction, entry, exit).
- **Claim testability:** partly_testable — Policy trade_case_study: historical trade example or anecdote; not a repeatable rule..

## Rule detail

- **Asset:** XYZ
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** The position uses a fifth of the account, but a stop-out costs only 1%.
- **Target:** The target is twice as far away as the stop, a 2 to 1 trade, and many swing traders pass on anything less.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** The position uses a fifth of the account, but a stop-out costs only 1%.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)

- **Blocked:** Card incomplete: missing timeframe, direction, entry, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, direction, entry, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, direction, entry, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Context-filled fields in the claim record:** target, asset. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (context), target_rule (context).
- **Claim testability reason:** Policy trade_case_study: historical trade example or anecdote; not a repeatable rule.

## Data and links

- **Claim record:** [data/claims/swing-trading-and-coffee/0c6b9ae8b2a3ee6d.json](../../data/claims/swing-trading-and-coffee/0c6b9ae8b2a3ee6d.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
