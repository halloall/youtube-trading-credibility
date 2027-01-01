# Rule card: bd8b90dded221c9b — Position Sizing Explained: Risk Per Trade Formula and Simulator Practice | ChartMini Blog

- **Rule (one line):** Missing timeframe, direction, entry, exit — Asset: ES; Stop: Setup: Breakout pullback entry at $5,040.00$, Stop-loss at $5,035.00$ ($5.00$ points distance)
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Position Sizing Explained: Risk Per Trade Formula and Simulator Practice | ChartMini Blog](https://chartmini.com/blog/position-sizing-dont-let-one-trade-ruin-your-portfolio-2026) (blog), published 2026-10-23T00:00:00Z
- **Source URL:** https://chartmini.com/blog/position-sizing-dont-let-one-trade-ruin-your-portfolio-2026
- **Claim quote (stored):** "$$\text{Position Size (Contracts)} = \frac{\text{Dollar Risk}}{\text{Stop Distance (Points)} \times \text{Point Value}}$$ Worked Numerical Example (CME E-mini S&P 500 / ES vs Micro E-mini / MES): Account Size: $$15,000$ Risk Per Trade: $1.5% \implies $225$ dollar risk Setup: Breakout pullback entry at $5,040.00$, Stop-loss at $5,035.00$ ($5.00$ points distance) ES Contract ($1 \text{ pt} = $50$):"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, direction, entry, exit).
- **Claim testability:** partly_testable — Missing: timeframe, entry condition..

## Rule detail

- **Asset:** ES
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** Setup: Breakout pullback entry at $5,040.00$, Stop-loss at $5,035.00$ ($5.00$ points distance)
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** Risk Per Trade: $1.5% \implies $225$ dollar risk
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout / pullback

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
- **Missing — target:** creator did not state a target.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop, asset. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (context), stop_rule (context).
- **Claim testability reason:** Missing: timeframe, entry condition.

## Data and links

- **Claim record:** [data/claims/yitalks/bd8b90dded221c9b.json](../../data/claims/yitalks/bd8b90dded221c9b.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
