# Rule card: aba34be69bcbdd51 — Market Structure Trading Guide: HH, HL, LH & LL | ChartMini Blog

- **Rule (one line):** Missing exit, stop — Asset: LH; Timeframe: daily; Side: both; Entry: It should not be treated as a guaranteed flip from long to short or short to long.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Market Structure Trading Guide: HH, HL, LH & LL | ChartMini Blog](https://chartmini.com/blog/market-structure-trading-guide) (blog), published 2026-08-20T00:00:00Z
- **Source URL:** https://chartmini.com/blog/market-structure-trading-guide
- **Claim quote (stored):** "a false break followed by trend continuation. It should not be treated as a guaranteed flip from long to short or short to long. Different timeframes can be correct at the same time. A daily uptrend can contain a 4-hour downtrend, because the 4-hour decline may simply be one pullback inside the larger daily leg. This is why “What is the market's direction?” is incomplete. A better question is:"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (exit, stop).
- **Claim testability:** partly_testable — Missing: exit or stop..

## Rule detail

- **Asset:** LH
- **Timeframe:** daily
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** It should not be treated as a guaranteed flip from long to short or short to long.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** pullback / trend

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
- **Context-filled fields in the claim record:** entry_condition. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (post_header), entry_rule (context).
- **Claim testability reason:** Missing: exit or stop.

## Data and links

- **Claim record:** [data/claims/yitalks/aba34be69bcbdd51.json](../../data/claims/yitalks/aba34be69bcbdd51.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
