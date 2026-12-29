# Backtest methods and honest limits

This file explains how the shortlist backtests are produced and what they do
**not** prove. Read it before you use any number from `data/backtest/summary.json`
or `docs/strategies/<claim_id>.md`.

## How many claims were tested (multiple testing)

- `docs/claims-shortlist.md` lists **15 claims**.
- We wrote a spec file for all 15. **7 claims** have stored OHLCV inputs and a
  rule with a stated basis, so we tested **7 claims in total**.
- **8 claims** are marked `status: blocked` and were not tested: 5 are blocked
  by missing rule detail (`blocker: rule`) and 3 by missing data
  (`blocker: data`). Their reasons and needed data are in their spec files and
  in `summary.json`; blocked rows are not results.
- The 7 tested claims are not 7 clean, independent tries. Six use the same BTC
  data and come from a shortlist already chosen by looking at the claims and
  the available data. The two MACD claims also had a separate rule card with
  many earlier robustness variants; the search over rules, timeframes, windows
  and parameters makes a lucky-looking result more likely. The two Qullamaggie
  specs (`242f92a1d357b3f2` and `447493867ff60685`) are duplicate excerpts from
  the same video with the same full rule set on TSLA daily, so they are one
  test, not two independent ones.
- No multiple-testing correction is applied. A **96th percentile** from one
  random-entry control means that entry timing beat 96% of 200 random entries
  with the same trade count, hold times and stop fractions. Across 7 tested
  claims (and the extra variants tried along the way), seeing at least one
  high percentile is not strong evidence of a real edge. Treat a high
  percentile as a screening clue that needs out-of-sample and forward checks,
  not as proof. A 36th or 41st percentile is not evidence of an edge.

The random-entry control is a timing test, not a p-value. Each random run has
the same number of trades, the same long/short mix, the same hold-time multiset
and the same stop-distance fractions as the actual trades, but chooses entry
bars uniformly in the same data window. It exits after the matched hold time
and does not use stops or targets. It therefore asks: did the actual entry
timing beat random dates with similar exposure? It does not test the exit rule
or the stop rule.

## `rule_source` and mixed/inferred rules

Every spec has `rule_source: quoted | inferred | mixed`, and every rule block
(entry, exit, stop, target) has a one-line `basis:` naming the transcript
sentence or the plain reading chosen. The summary table has a `rule_source`
column.

**Mixed and inferred rules are our reading of the creator's words.** Where the
transcript leaves a number, lookback, confirmation bar or exit timing open, the
spec fills that gap with an explicit plain reading. The result therefore
judges **our reading as much as the creator's claim**: a profitable result does
not prove the creator's own version is profitable, and a poor result does not
prove the creator's own version loses. The Qullamaggie pair is `mixed`: the
transcript states the breakout/base idea, stop at day low, ADR cap, 3-5 day
partial with breakeven and the 10/20-day MA trailing exit, while exact
lookbacks (60-day leg, 20-day base, 5th-bar partial, 10-day trail) are our
plain readings. The previous five tested specs are also `mixed` for the same
reason. Blocked specs carry `rule_source: quoted` because no executable rules
were added beyond the quoted text.

Newly ready claims get `rule_source: mixed` unless the transcript is explicit.
A claim is `status: ready` only when every needed rule has a basis.

## Same-bar stop-first rule

OHLC bars do not show the order of prices inside a bar. When both the stop and a
target are touched in the same bar, the engine assumes the **stop is hit first**
for all size still open. This is the conservative choice. It can make a trade
that would have hit a target first in live trading look like a loss. The entry
bar itself is checked for stop and target touches too, except for close-of-bar
entries where checks start on the next bar. A stop moved to breakeven after a
partial target only becomes active on the next bar. Gaps through a stop fill at
the bar open, which can be worse than the stop price. A gap through a target
fills at the open, which can be better than the target price.

## Fees, slippage and execution

- Every tested spec uses a **0.05% fee per side** (taker fee) and **1 tick of
  adverse slippage per fill**. One tick is **$0.01** for both BTC and TSLA.
- Fees are charged on entry notional and each exit notional. Slippage moves
  entry fills against the trade and exit fills against the trade.
- Sizing is fixed risk: **1% of current equity** is risked to the initial stop
  per trade, and notional is **capped at 1x equity**. When the stop distance is
  less than 1% of price, the 1x cap binds and the realised risk is below 1%.
  There is no leverage above 1x and no margin.
- BTC long and short trades are both modeled at 1x notional. Shorts do **not**
  include borrow costs, funding, futures basis or liquidation rules. That makes
  short results optimistic relative to a real leveraged short.
- No market impact beyond one tick per fill, no partial fills, no taxes, and no
  price adjustment (splits/dividends) are modeled. All BTC ready specs use
  Binance BTC data resampled from the stored 5m file; partial buckets and the
  unfinished final day are kept and counted, not fabricated. The TSLA specs
  use stored Yahoo daily bars (unadjusted OHLC).
- BTC data starts at the stored Binance start (2017-08-17) and ends at the
  latest stored bar (2026-12-28). TSLA daily starts at 2010-06-29. Results use
  all stored history; walk-forward is a single 70/30 time split, and each
  calendar-year row restarts with fresh equity and closes any open position at
  the year-end close.

## 1x cap and compounding

- Equity compounds trade by trade. The 1x cap limits every entry to at most
  100% of current equity notional, so a single trade cannot wipe out the account
  through leverage alone, but a stop-out can still lose more than the planned 1%
  once fees and slippage are counted.
- A very small stop distance can make one trade's R multiple huge (R is net PnL
  divided by planned stop risk). Read mean expectancy together with median R and
  the account-percentage win/loss numbers in each result card.

## Data limits and blocked claims

- We only use stored repo OHLCV. No futures, order flow, order-book, options,
  M2/economic data or proxy data are used. Claims that need those, or need a
  rule definition we cannot pin down without guessing, are `status: blocked`
  and are not backtested.
- **Data-blocked (`blocker: data`)**:
  - `1476abb0f1665be8` (QQQ 1m): QQQ 1m bars for 2026-01-02..2026-12-28
    including the missing sessions 2026-02-02 and 2026-02-03 (and any earlier
    QQQ 1m history needed); NQ futures 1m for the same window if the rule uses
    futures open/initial balance; order-flow or options data if the IVB filters
    need them. No proxy data.
  - `7c516c7303459e38` (NQ 1m): CME NQ futures 1m bars for
    2026-01-01..2026-12-28 and 30s bars for the same window if the rule card
    uses 30s confirmation. QQQ is not an allowed proxy.
  - `c81acb0abd8f34c9` (QQQ 5m): QQQ 5m bars with reliable volume for all
    sessions 2025-10-28..2026-12-28 (currently 120 of 293 sessions; gap
    2026-01-26..2026-10-01) and Micro E-mini Nasdaq-100 (MNQ) futures 5m volume
    for the same window for the 20k-contract filter. No proxy data.
- **Rule-blocked (`blocker: rule`)**: `095734a56b55dcf5`,
  `46fa43b22ad6b20d`, `609b561528766b13`, `6d2989961b8af214`,
  `38c841fa9b3a680e`. Their exact remaining gaps are in `blocked_reason` in
  each spec and in `summary.md`.
- No result is investment advice. Backtests are historical simulations on a
  small number of claims; they do not predict future returns and they do not
  tell you whether to trade.
