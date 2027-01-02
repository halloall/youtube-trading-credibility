# Rule card: dbbc3fa3b87bc986 — 2 GOLD Trading Strategies are BETTER Than 1

- **Rule (one line):** Missing timeframe, direction, entry — Asset: GOLD; Exit: And that'll give us a quick exit at 0.5 right here.; Stop: Move that stop loss to the entry price right about the time where I hit my takerit one.
- **Channel:** Trade with Pat
- **Creator:** Trade with Pat
- **Source:** [2 GOLD Trading Strategies are BETTER Than 1](https://www.youtube.com/watch?v=85TQBLttAgg) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=85TQBLttAgg
- **Claim quote (stored):** "And you can see here in the gold VIP room, this is exactly what I did. Move that stop loss to the entry price right about the time where I hit my takerit one. If you want to learn more about the Fibonacci extension, make sure to watch the last video. I went through that and every other indicator that I use in my trading."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, direction, entry).
- **Claim testability:** partly_testable — Missing: entry condition..

## Rule detail

- **Asset:** GOLD
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** Move that stop loss to the entry price right about the time where I hit my takerit one.
- **Target:** we come and we hit that 0.5 right about there with that big candle smashing my take-profit one.
- **Exit:** And that'll give us a quick exit at 0.5 right here.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)
- **Filters (claim record):** fibonacci

- **Blocked:** Card incomplete: missing timeframe, direction, entry; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, direction, entry; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, direction, entry; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — size:** creator did not state position size or risk per trade.
- **Context-filled fields in the claim record:** stop, target, exit. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (post_header), exit_rule (context), stop_rule (context), target_rule (context).
- **Claim record missing field:** entry condition
- **Claim testability reason:** Missing: entry condition.

## Data and links

- **Claim record:** [data/claims/trade-with-pat/dbbc3fa3b87bc986.json](../../data/claims/trade-with-pat/dbbc3fa3b87bc986.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
