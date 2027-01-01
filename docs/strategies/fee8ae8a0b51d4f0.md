# Rule card: fee8ae8a0b51d4f0 — Order Block Trading Strategy: 27,286 Trades Tested

- **Rule (one line):** Missing direction, stop — Asset: MSFT; Timeframe: daily; Entry: The rule bought on 8 September.; Exit: Three trading days later the stock closed above the target, and the rule sold on 14 September, up 5.5%.
- **Channel:** Whitman Trading
- **Creator:** Whitman Trading
- **Source:** [Order Block Trading Strategy: 27,286 Trades Tested](https://whitmantrading.com/research/strategy-tests/order-block-retest/) (blog), published 2026-12-26T00:00:00Z
- **Source URL:** https://whitmantrading.com/research/strategy-tests/order-block-retest/
- **Claim quote (stored):** "The last down candle before that was 31 August, so that is the block. On 4 September the price came back into it and closed inside. The rule bought on 8 September. Three trading days later the stock closed above the target, and the rule sold on 14 September, up 5.5%. The loss. Microsoft broke out on 5 October 2026, and its block was the candle of 2 October."
- **Status:** blocked — existing spec does not run a backtest.
- **Card fields:** missing a field (direction, stop).
- **Claim testability:** testable — Names an explicit entry condition, exit or stop, asset and timeframe..

## Rule detail

- **Asset:** MSFT
- **Timeframe:** daily
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** The rule bought on 8 September.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** Three trading days later the stock closed above the target, and the rule sold on 14 September, up 5.5%.
- **Exit:** Three trading days later the stock closed above the target, and the rule sold on 14 September, up 5.5%.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** 2027-01-01: The stored post numbers are now covered by explicit blocks (order_block_retest with swing_bars 5, lookback 20, invalidation_bars 30; order_block_low_stop close-through next open; order_block_r_target r_multiple 3.0 close-at-target next open; time_exit bars 20 next open), but the spec still cannot run: (1) there is no number for sizing.risk_pct — the post states $10,000 fixed notional per trade, not a percentage of equity, and validate_spec requires sizing.risk_pct > 0; (2) the exact 508-stock symbol list is not stated in this post, and 5 implied symbols (NET, SAP, SNOW, TEAM, ZS) lack stored daily bars, so the stated universe cannot be resolved.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — the existing spec is blocked.
- **Costs at 2 bp per side (optimistic):** not yet run — the existing spec is blocked.
- **Status:** blocked — 2027-01-01: The stored post numbers are now covered by explicit blocks (order_block_retest with swing_bars 5, lookback 20, invalidation_bars 30; order_block_low_stop close-through next open; order_block_r_target r_multiple 3.0 close-at-target next open; time_exit bars 20 next open), but the spec still cannot run: (1) there is no number for sizing.risk_pct — the post states $10,000 fixed notional per trade, not a percentage of equity, and validate_spec requires sizing.risk_pct > 0; (2) the exact 508-stock symbol list is not stated in this post, and 5 implied symbols (NET, SAP, SNOW, TEAM, ZS) lack stored daily bars, so the stated universe cannot be resolved.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (stored_text), entry_rule (context).
- **Existing spec blocked reason:** 2027-01-01: The stored post numbers are now covered by explicit blocks (order_block_retest with swing_bars 5, lookback 20, invalidation_bars 30; order_block_low_stop close-through next open; order_block_r_target r_multiple 3.0 close-at-target next open; time_exit bars 20 next open), but the spec still cannot run: (1) there is no number for sizing.risk_pct — the post states $10,000 fixed notional per trade, not a percentage of equity, and validate_spec requires sizing.risk_pct > 0; (2) the exact 508-stock symbol list is not stated in this post, and 5 implied symbols (NET, SAP, SNOW, TEAM, ZS) lack stored daily bars, so the stated universe cannot be resolved.
- **Claim testability reason:** Names an explicit entry condition, exit or stop, asset and timeframe.

## Data and links

- **Claim record:** [data/claims/whitmantrading/fee8ae8a0b51d4f0.json](../../data/claims/whitmantrading/fee8ae8a0b51d4f0.json)
- **Spec:** [specs/fee8ae8a0b51d4f0.yaml](../../specs/fee8ae8a0b51d4f0.yaml) (status: blocked)
- **Result:** not yet run — no stored backtest result.

<!-- hand-written notes preserved by write_claim_cards.py -->

## Triage notes

- Claim triage (2027-01-01): blocked rule. The stored quote is Apple/Microsoft example trades, not the rule; the full stored post gives the rule (5-before/5-after swing high, close above it, last down candle within 20 days, first return within 30 days, whole-candle block low/high, next-open stop after a close under the block, 3R target next open, 20-day next-open time limit, 508 stocks, long only, $10,000 fixed notional, 0.02% cost each side). The entry, stop, target and time-exit blocks now exist, and stock_universe validates/loads an explicit roster; the spec stays blocked because sizing.risk_pct is not stated (only fixed $10,000 notional), the exact 508-symbol roster is not stated in this post, and 5 implied symbols (NET, SAP, SNOW, TEAM, ZS) lack stored daily bars.
- Spec slot: `specs/fee8ae8a0b51d4f0.yaml`, status blocked (blocker: rule); running only the entry block would test a different rule, so no backtest.
