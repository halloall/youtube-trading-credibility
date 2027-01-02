# Rule card: dbdeb4e3faa4fc85 — 《ICT交易完整系列#5》 完整的入場模型 ｜ ICT Entry Model

- **Rule (one line):** Missing asset, entry, exit, stop — Timeframe: 5m; Side: short
- **Channel:** 交易倫 - AT
- **Creator:** 交易倫 - AT
- **Source:** [《ICT交易完整系列#5》 完整的入場模型 ｜ ICT Entry Model](https://www.youtube.com/watch?v=7dDW8tF1cZo) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=7dDW8tF1cZo
- **Claim quote (stored):** "上周五 然後這邊你就會發現到價格做了什麼反轉 對吧 然後結構破壞 對吧 就是價格在這個亞洲環做了假突破之後 結構破壞也來了 然後呢 我們要做空的話 我們直接抓這個PD-Ray上面 大約是這個位置"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, entry, exit, stop).
- **Claim testability:** partly_testable — Missing: entry condition, stop/invalidation, target/exit..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** 5m
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout

- **Blocked:** Card incomplete: missing asset, entry, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, entry, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, entry, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** timeframe (context).
- **Claim testability reason:** Missing: entry condition, stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/luntrading/dbdeb4e3faa4fc85.json](../../data/claims/luntrading/dbdeb4e3faa4fc85.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
