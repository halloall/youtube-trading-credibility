# Litmustrade cross-check v2: 21 tests across two engines

Snapshot 2026-12-31. **This is a comparison of two independent engines, not proof that either engine is right.** litmustrade keeps the exact entry, exit, stop and filter settings behind its numbers in a paid Members report; we did not buy or access that report, and no number is guessed. Each rule below is taken from a creator's free public statement (article, video transcript or public code), and the sample list records the source and quote.

## Sample size and method

- **Evaluated: 60 candidate tests/rules.** Of these, **21 were runnable and run** through the normal batch runner (`scripts/incremental/run_batch.py`) at 5 bp and 2 bp per side. The other 39 are recorded as not runnable with the exact missing piece in `data/litmustrade/cross_check_v2_sample.yaml`.
- **The 21 tests run cover 11 creator rules across market variants:** the 8 free-stated Proof rules from v1 (the 8 v1 tests plus 7 added QQQ market variants; TTF has no QQQ row) and 3 additional public rules each run on SPY and QQQ (StatOasis `Above SMA200`, Financial Wisdom 10-month moving average, LiberatedStockTrader 200-day SMA).
- **Universe, timeframe and costs are unchanged from the repo:** stored SPY/QQQ/BTC data, normal engine sizing (fixed risk 1% equity, no leverage), 5 bp and 2 bp cost scenarios, and no change to any label, verdict threshold, fee, cost, cap or multiple-testing N. No price data were re-fetched.
- **Agreement rule (same as v1):** all 21 litmustrade rows report a positive after-cost result, so a test agrees when our profit factor is above 1 with at least 20 trades at that cost level; it disagrees when our profit factor is at or below 1. All 21 runs have at least 20 trades. Results file: `data/litmustrade/cross_check_v2.csv`.

## Agree rate

- **At 5 bp per side: 18 of 21 agree (85.7%), 3 disagree.**
- **At 2 bp per side: 19 of 21 agree (90.5%), 2 disagree.** One test (Jonee de Leon on the S&P 500) moves from PF 0.90 at 5 bp to PF 1.05 at 2 bp.

## Results for every runnable test

| Creator | Rule | Market | Their result | Our claim | Trades | PF 5 bp | Return 5 bp | PF 2 bp | Return 2 bp | 5 bp | 2 bp |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pursuit of Edge | Buy the open 2% under the close 2 days ago | TQQQ | +200% sum of trades | f2f52b2c779f8afa | 572 | 0.0037 | -99.92% | 0.0047 | -99.89% | disagree | disagree |
| Trading to Freedom | Price above the 200 EMA + Parabolic SAR below… | Bitcoin | +36.5R | 721e05b319af70e5 | 369 | 1.28 | +57.19% | 1.33 | +66.90% | agree | agree |
| Algorithmic Trading With Jeff Swanson | Connors RSI | S&P 500 | profitable | d54d6563f0a2d75c | 424 | 1.71 | +254.02% | 1.89 | +356.43% | agree | agree |
| Jonee de Leon | Close under EMA10 | S&P 500 | +284% compounded | be9d4d7f6dda0615 | 656 | 0.90 | -5.24% | 1.05 | +2.51% | disagree | agree |
| Critical Trading | Williams %R | S&P 500 | +178% sum of trades | 8679c582a5e702c0 | 283 | 1.46 | +54.77% | 1.56 | +67.90% | agree | agree |
| Project Trade | RSI | S&P 500 | +117% sum of trades | 5775dbac22d9b230 | 168 | 2.70 | +177.76% | 2.95 | +207.09% | agree | agree |
| Rayner Teo | RSI pullback | S&P 500 | profitable | 72aa7f42e88b0d5f | 47 | 4.17 | +61.45% | 4.50 | +66.05% | agree | agree |
| Ali Casey \| StatOasis | Double 7s | S&P 500 | +199% sum of trades | c4faf257803f5181 | 329 | 1.78 | +442.58% | 1.90 | +560.69% | agree | agree |
| Pursuit of Edge | Buy the open 2% under the close 2 days ago (QQQ variant) | Nasdaq 100 | profitable | 2f6c44fc5d85c6f8 | 446 | 1.11 | +38.77% | 1.22 | +81.35% | agree | agree |
| Algorithmic Trading With Jeff Swanson | Connors RSI (QQQ variant) | Nasdaq | profitable | 128491786134f905 | 351 | 1.87 | +371.51% | 2.02 | +481.81% | agree | agree |
| Jonee de Leon | Close under EMA10 (QQQ variant) | Nasdaq 100 | +281% compounded | f63879c3060fa6dc | 555 | 0.82 | -9.78% | 0.93 | -3.58% | disagree | disagree |
| Critical Trading | Williams %R (QQQ variant) | Nasdaq 100 | +204% sum of trades | 34b1ea3fa606385d | 229 | 1.51 | +39.27% | 1.59 | +46.09% | agree | agree |
| Project Trade | RSI (QQQ variant) | Nasdaq 100 | +131% sum of trades | ecace388b036140c | 155 | 2.44 | +208.34% | 2.62 | +238.19% | agree | agree |
| Rayner Teo | RSI pullback (QQQ variant) | Nasdaq | profitable | fb76e13f78f9c2d1 | 45 | 3.65 | +58.39% | 3.91 | +62.71% | agree | agree |
| Ali Casey \| StatOasis | Double 7s (QQQ variant) | Nasdaq 100 | +168% sum of trades | 38c80ce026a62fdb | 262 | 1.71 | +323.77% | 1.80 | +395.72% | agree | agree |
| Ali Casey \| StatOasis | Above SMA200 | S&P 500 | +150% compounded | df2e8e96840537ea | 114 | 2.78 | +626.97% | 2.92 | +678.07% | agree | agree |
| Ali Casey \| StatOasis | Above SMA200 (QQQ variant) | Nasdaq 100 | +108% compounded | 69ac61a8e11be71d | 88 | 4.74 | +564.31% | 5.01 | +600.05% | agree | agree |
| Financial Wisdom | 10-month moving average timing | S&P 500 | +312% sum of trades | 8ad83e7c782e7928 | 25 | 4.95 | +1083.82% | 5.01 | +1101.00% | agree | agree |
| Financial Wisdom | 10-month moving average timing (QQQ variant) | Nasdaq 100 | +261% sum of trades | 981c07f15210dfa6 | 27 | 7.57 | +615.58% | 7.75 | +626.94% | agree | agree |
| LiberatedStockTrader | Hold above the 200-day average, cash below | S&P 500 | +243% sum of trades | c6a81367529614d3 | 114 | 2.78 | +626.97% | 2.92 | +678.07% | agree | agree |
| LiberatedStockTrader | Hold above the 200-day average, cash below (QQQ variant) | Nasdaq 100 | +260% sum of trades | 21707058d8bcabd0 | 88 | 4.74 | +564.31% | 5.01 | +600.05% | agree | agree |

## Every disagreeing rule and the reason

| Creator | Rule | Market | Our claim | Their result | Trades | PF 5 bp | Return 5 bp | PF 2 bp | Return 2 bp | Comparison | One-line reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pursuit of Edge | Buy the open 2% under the close 2 days ago | TQQQ | f2f52b2c779f8afa | +200% sum of trades | 572 | 0.0037 | -99.92% | 0.0047 | -99.89% | disagree | Cost/tick-size artifact: split-adjusted TQQQ with 1 tick of 0.01 slippage costs more than the edge (PF 0.0037 at 5 bp, 0.0047 at 2 bp); left for Just, costs unchanged. |
| Jonee de Leon | Close under EMA10 | S&P 500 | be9d4d7f6dda0615 | +284% compounded | 656 | 0.90 | -5.24% | 1.05 | +2.51% | disagree at 5 bp; agree at 2 bp | Cost-sensitive at 5 bp: PF 0.90 (return -5.24%), flipping to PF 1.05 (return +2.51%) at 2 bp against litmustrade's +284% compounded. |
| Jonee de Leon | Close under EMA10 (QQQ variant) | Nasdaq 100 | f63879c3060fa6dc | +281% compounded | 555 | 0.82 | -9.78% | 0.93 | -3.58% | disagree | Exit/stop handling plus costs: PF 0.82 at 5 bp and 0.93 at 2 bp (negative total return) against litmustrade's +281% compounded; the trailing-stop/exit timing is the likely gap. |

## Findings: causes of disagreement

Counts below use each test's primary cause at 5 bp; a test can show more than one cause.

- **Costs / tick size — 2 disagreements (Pursuit of Edge TQQQ; Jonee de Leon S&P 500).** Pursuit's split-adjusted TQQQ price with the repo's 0.01 tick and 1 tick of slippage makes the PF 0.0037 at 5 bp and 0.0047 at 2 bp; this is a cost-model interaction, not a changed setting. We leave the TQQQ cost question for Just, as instructed. Jonee's S&P 500 test is cost-sensitive: PF 0.90 at 5 bp but 1.05 at 2 bp, so it agrees at 2 bp.
- **Entry/exit timing and stop handling — 1 disagreement (Jonee de Leon Nasdaq 100).** The QQQ variant of the same rule is PF 0.82 at 5 bp and 0.93 at 2 bp with negative total return, while litmustrade reports +281% compounded. The creator's swing-trail stop and close-below-10-EMA exit are approximated by existing blocks, and our QQQ run is weaker than our SPY run; this is the most likely engine-side gap.
- **Data source — 0 disagreements as sole cause (1 overlap: Pursuit TQQQ).** SPY and QQQ use the same stored Yahoo daily bars as v1; the only data-source artifact is the split-adjusted TQQQ series feeding the tick-size cost above. No price data were re-fetched.
- **Universe — 0 disagreements as sole cause.** All 7 added QQQ variants use the same rule as their SPY/TQQQ base; 6 of 7 agree at 5 bp, and the Jonee QQQ miss is counted under exit/stop handling.
- **Position sizing — 0 disagreements.** All runs keep the existing fixed-risk 1% equity, no-leverage sizing; litmustrade reports sum of trades, compounded or R multiples, so returns are not directly comparable, only the PF sign.
- **Incomplete statement — 0 disagreements; 39 candidates not run.** Incomplete rules cannot disagree because they are not run; they are recorded with their exact missing piece below and in `cross_check_v2_sample.yaml`.

Two same-rule pairs are useful controls: StatOasis `Above SMA200` and LiberatedStockTrader's 200-day rule produce identical results in our engine on SPY (114 trades, PF 2.78) and QQQ (88 trades, PF 4.74), while litmustrade's two versions report different trade counts (127/111 vs 111/87). That points to entry/exit timing, universe and provider data differences between the two engines, not to one magic indicator.

## Still not runnable from the v1 Proof set: 17 of 17

Every one of the 17 Proof rules that was not runnable in v1 is still not runnable. Single missing piece for each:

| Creator | Test | Single missing piece |
| --- | --- | --- |
| Trading with FYERS | range breakout | the exact option-spread parameters (strikes, spread width, breakout buffer, profit target and stop level) |
| Marvin | RSI crosses | a fixed parameter set and stop rule (20/80 vs 27/86; the stop is optional) |
| Quantified Strategies | Turn of the month | the stop-loss in the members-only trading-rules block |
| Backtested Strategies | RSI | the exit rule and stop-loss (the free page gives only the RSI(2) entry threshold) |
| Rayna Insights | Connors RSI | the tested SPY daily variant and its stop-loss (the free video is a 5-minute Nifty 50 rule with no stop) |
| Mastering TQQQ Trading | Buy RSI | a fixed entry threshold and the stop-loss (the free video says 'near 10 or below') |
| Relaxed Trader | Williams VixFix spike | the stop-loss (neither the free blog nor the free video states one) |
| Nhuga | Turtle breakout | a free creator statement of the tested Turtle/Donchian rule (the free site publishes only performance figures) |
| Curtis Daniel Jr | RSI | the ATR lookback period and a free SPY daily version matching the test (the free video is 4-hour forex) |
| TradingMarkets | 3 lower highs | an engine entry block for three consecutive lower highs/lows (the free video states no stop) |
| Adam Khoo | Swing pullback to 50 MA | a free creator statement of the complete 50MA swing-pullback rules (the course is paid) |
| Dillon Trades | Close under the 20-day Donchian low | a free creator source for the Donchian pullback rule (the linked video kWNB2ofaHGY is private) |
| TRADE AKR | Close beyond the 20-bar Donchian channel | a free creator statement of the litmustrade-tested 20-bar Donchian rule (the free video shows a different rule) |
| MarketClub | Donchian channel | a stop-loss and one consistent trigger (the free video uses a band touch, the INO blog a close beyond) |
| TheJourneymanInvestor | Close back | the stop-loss (the free video and code state only the lower-band entry and upper-band exit) |
| Learn To Trade Group | Ichimoku | a numeric stop distance (the free lessons only say 'some way below the cloud', on FX) |
| Trading Psychology Stick | Turtle / Donchian | a free creator statement of the tested 20/10 BTC daily rule with its ATR period (the free videos show a different 10/5 crypto variant) |

## Other evaluated candidates that are not runnable

- **4 data-blocked rows** of otherwise public rules: Trading to Freedom Price above the 200 EMA + Parabolic SAR below… (Gold): stored Gold 4h data; Jonee de Leon Close under EMA10 (Gold): stored Gold daily data; Project Trade RSI (Gold): stored Gold daily data; Project Trade RSI (Bitcoin): stored BTC daily window starting 2021-01 (stored history starts 2017-08-17).
- **18 further public candidates checked** (8 tracked-channel rules with no complete free statement and 10 public creator rules blocked by missing engine blocks or an incomplete/mismatched statement). The full list with source URLs, quotes and exact missing pieces is in `data/litmustrade/cross_check_v2_sample.yaml`.

## Method notes and limits

- The rules were applied to the exact litmustrade test market and timeframe where stored data allowed. QQQ variants apply the same creator rule blocks to QQQ because litmustrade's Nasdaq 100 row applies that ruleset to QQQ; this is not a new parameter choice.
- Two new public rules use a close-versus-SMA exit: the creator text specifies next-open fills, but the existing `close_vs_ma_exit` block fills at the signal close. This timing difference is documented in the rule cards and is a real limitation of the comparison, not a hidden parameter change.
- Financial Wisdom's 10-month rule runs on monthly bars resampled from stored daily SPY/QQQ; the creator states decisions at the monthly close. The other rules use daily/4h bars from stored data.
- No cost, cap, threshold, verdict label, fee, or multiple-testing N was changed. No price data were re-fetched. Pursuit TQQQ costs remain untouched for Just.
- **This is a comparison of two engines, not proof that either engine is right.** Agreement on a rule's sign is evidence that the two implementations broadly agree; disagreement locates a rule, a cost assumption or an execution detail to inspect.
