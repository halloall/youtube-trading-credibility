# Rule card: MACD triple divergence

Source claim: video `946sFU0XHCc` by 投机实验室 (published 2026-12-09), "MACD triple divergence".
The creator tests BTC from 2022-07 onward and reports: only daily and 4h stay profitable after fees;
15m and 1h lose; on 4h over 4+ years there were exactly 4 triple divergences and all 4 were winners;
on 15m the idea loses about 3x the capital after fees.

The five general-engine rule-card specs in section 13 (4h, 15m, 1d, 1h, 5m) use the matching 投机实验室 video `XGprSA41GNA` (published 2026-12-08). The 4h, 15m, 1d and 1h specs use stored claim records; the 5m spec (`b0bbaed167d70704`) is a spec-only extension with no separate stored 5m claim record. The standalone detector study below uses `946sFU0XHCc`. The rule text, indicators and thresholds are the same.

This card is the exact rule set implemented in `src/backtest/macd_triple_divergence.py`. The creator
does not publish code or numeric thresholds, so every ambiguity is resolved below and the main
alternatives are tested as robustness variants. Results: [macd-triple-divergence-results.md](macd-triple-divergence-results.md).

## 1. Data and bars

- Input: the repo's Binance BTCUSDT 5m file `data/intraday/interval=5m/symbol=BTC-USD/part.parquet`
  (983,477 rows, 2017-08-17 04:00 UTC .. 2026-12-28 23:15 UTC). No market data is downloaded.
- Resampling is done in code, aligned to midnight UTC with left-labelled, left-closed buckets:
  - 4h: 00:00, 04:00, 08:00, 12:00, 16:00, 20:00 UTC.
  - 15m: 00:00, 00:15, 00:30, 00:45, ... UTC.
  - 5m: stored 5m bars directly (no further resampling).
- Aggregation: open = first 5m open in the bucket, high = max 5m high, low = min 5m low,
  close = last 5m close, volume = sum of 5m volume.
- Only buckets with at least one 5m bar become bars. Missing bars are never fabricated or forward-filled.
  Partial buckets caused by exchange gaps or the data boundary are kept and counted (4h: 52 of 20,509 bars;
  15m: 15 of 327,833 bars; 1d: 36 of 3,421; 1h: 31 of 81,972; 5m: 0 of 983,477). Example: the final 4h
  bucket 2026-12-28 20:00 UTC holds 40 of 48 5m bars because the file ends 23:15 UTC.
- No duplicate timestamps; input sorted ascending by UTC timestamp.

### Test windows

- `2017-08`: starts 2017-08-17 00:00 UTC (the first resampled bar is 2017-08-17 04:00 UTC).
- `2022-07`: starts 2022-07-01 00:00 UTC (the creator's window).
- Both end with the last available bar; the nominal window end is the end of that bar (4h: 2026-12-29 00:00 UTC;
  15m: 2026-12-28 23:30 UTC; 5m: 2026-12-28 23:20 UTC).
- Indicators and divergence state are computed on the full 2017-08..2026-12 history, so a 2022-07 run has a
  warm indicator. Only entries with entry-bar timestamp >= window start are traded in a run. A position open
  at the last bar is closed at that bar's close with costs.

## 2. Indicator

- MACD(12, 26, 9) on bar closes.
- EMA seeding follows the TA-Lib convention: an EMA is seeded with the simple average of its first `period`
  inputs (`adjust=False` recurrence afterwards). The 9-period signal EMA is seeded with the SMA of the first
  9 MACD-line values.
- MACD line = EMA(close, 12) - EMA(close, 26); signal line = EMA(MACD line, 9);
  histogram = MACD line - signal line.
- Bars 0..32 (first 33 bars) have no histogram value: EMA(26) is first valid at index 25 and the seeded
  signal EMA at index 33. They cannot form troughs, signals, or trades.

## 3. Histogram trough and peak

All rules are symmetric: long setups use troughs below zero, short setups use peaks above zero.

- **Long trough at bar k** (all three conditions):
  1. `hist[k] < 0` (strictly below the zero axis);
  2. `hist[k] <= hist[k-1]` (it is the last bar of an equal-value plateau if a plateau exists);
  3. `hist[k+1] > hist[k]` (the next bar turns up; bar k+1 is the first shortening bar).
  A trough is therefore known at the close of bar k+1, never earlier.
- **Short peak at bar k**: `hist[k] > 0`, `hist[k] >= hist[k-1]`, `hist[k+1] < hist[k]`.
- Tie rule: if several consecutive bars share the minimum value of a plateau, the last bar of the plateau
  is the trough (condition 2 allows equality on the left, condition 3 requires a strict turn on the right).
  With the `strict_pivot` sensitivity variant, conditions 2 becomes strict `<` (or `>` for peaks), so a flat
  bottom produces no trough.
- A histogram value equal to the previous bar is a flat bar, not a shortening bar. The bar after the trough
  must strictly move toward zero to count as shortening.

## 4. Price low / high of a trough

For each trough the detector stores one price extreme:

- First trough in a chain: `low[k]` for a long trough, `high[k]` for a short peak.
- Later trough in a chain: the swing low `min(low[anchor_bar+1 .. k])` for a long trough
  (swing high `max(high[anchor_bar+1 .. k])` for a short peak), where `anchor_bar` is the bar of the
  previous trough in the chain. This includes price lows on any ignored trough bars between the two anchors.
  For the first chained comparison the anchor is the first trough, so the window starts at its bar + 1.
- The confirmation bar is not part of this price window: the divergence compares price lows made up to and
  including the trough bar.
- Sensitivity variant `price_low_mode=trough_bar`: use only `low[k]` / `high[k]` of the trough bar itself.

## 5. Divergence chain

A chain is a sequence of troughs with successively clearly lower price lows and clearly shallower histogram
troughs. Both conditions must hold for a new trough to extend the chain:

- **Clearly lower price low** (long): `price_cur <= price_prev * (1 - 0.001)` (at least 0.1% below the
  previous trough's price low). Short mirror: `price_cur >= price_prev * (1 + 0.001)`.
- **Clearly shallower histogram** (long): `abs(hist_cur) <= 0.90 * abs(hist_prev)` (trough depth at least 10%
  smaller than the previous trough; both are below zero). Short mirror: `hist_cur <= 0.90 * hist_prev` (both
  peaks above zero).
- **Zero-axis reset**: for long setups the chain is cleared whenever any bar's histogram is `>= 0`; for short
  setups whenever any bar's histogram is `<= 0`. This is checked between troughs and after processing a trough
  at bar t (a zero close on the trough-identifying bar clears the chain for later troughs but does not cancel
  the pending confirmation of the trough just found). Bars equal to zero count as a crossing.
- **Chain policy (primary = `ignore_higher_low`)** when a new trough arrives:
  1. It is clearly shallower **and** the price low is clearly lower: extend the chain (`chain_len += 1`),
     anchor = this trough. The chain length is the number of linked troughs (1 or more).
  2. It is clearly shallower **but** the price low is not clearly lower: ignore this trough. The anchor
     and `chain_len` stay unchanged; no signal is created. Such a trough is not part of the lower-low
     sequence (for example the small 2025-02-27 16:00 UTC histogram trough in the video's own February 2025
     example, which was higher in price than the previous trough).
  3. Otherwise (histogram not clearly shallower: similar or deeper, regardless of price): the momentum did
     not clearly weaken, so reset the chain to `chain_len = 1` with this trough as the new anchor.
- **Sensitivity variant `chain_policy=reset`**: every non-qualifying trough resets the chain to 1 (case 2 is
  not ignored).
- **Signal kind**: `chain_len == 2` gives a **double** divergence; `chain_len >= 3` gives a **triple**
  divergence. In the primary rule every further qualifying trough in a chain of length 4, 5, ... also emits
  a triple signal (`triple_each = true`); sensitivity variant `triple_each=false` emits only at chain_len == 3.

## 6. Confirmation bar

- The first bar where the histogram shortens (strictly rises toward zero for a long trough, strictly falls
  toward zero for a short peak) is **not** a signal. This is bar k+1, the bar that revealed the trough.
- The **confirmation bar** is the second consecutive bar that shortens: bar k+2, whose histogram strictly
  rises again (`hist[k+2] > hist[k+1]`) for a long setup (strictly falls for a short setup). The signal is
  known at the close of this bar.
- If bar k+1 or k+2 (or any later bar in a longer confirmation run) is flat or moves back toward the trough,
  the pending confirmation is cancelled. No signal is emitted for that trough. The trough still stays in the
  chain as its anchor, so a later trough is compared to it.
- `confirmation_bars` is general: N consecutive strict shortenings after the trough, so the confirmation bar
  is k+N. Primary N = 2. Sensitivity: N = 1 (the first shortening bar confirms) and N = 3.
- Four consecutive bars all extending the same shortening run: after the signal is confirmed at k+N the
  pending state is cleared; no second signal is created from the same trough.

## 7. Entry timing and look-ahead avoidance

- A confirmed signal enters at the **open of the bar after the confirmation bar** (bar k+3 for N = 2):
  buy for a long, sell for a short.
- Signals are evaluated in signal-bar order. A confirmed signal whose confirmation bar is the last bar has no
  next bar; it is counted separately as `signals_no_next_bar` and is not in `signals_total`.
- A run's `signals_total` counts confirmed signals with an entry bar inside the window (entry-bar timestamp
  >= window start and a next bar exists), including signals later skipped (position open, invalid stop, no
  equity). Double and triple counts partition `signals_total`.
- Look-ahead avoidance:
  - Histogram at bar t uses only closes up to bar t.
  - A trough at k is detected only at the close of bar k+1 using bars k-1, k, k+1.
  - Divergence comparison uses the trough price low up to bar k and the anchor trough only.
  - Confirmation uses only bars up to the confirmation bar's close.
  - Entry happens at the next bar's open, never at the confirmation bar's close.
  - Exit decisions on a bar use that bar's open/high/low plus stop/target levels known before the bar. A
    trailing stop updated at a bar's close only becomes active on the next bar.
  - End-of-data exit uses the last bar's close.
  - No future bar appears in any decision.

## 8. Ties and special cases

- **Histogram plateau**: the last bar of an equal-value plateau is the pivot (if the next bar turns); earlier
  plateau bars are not. Under `strict_pivot=true`, plateau pivots do not exist.
- **Flat shortening bar**: equality is not shortening; it breaks a confirmation sequence and cancels the
  pending signal.
- **Equal trough depth or equal peak height**: fails "clearly shallower" whenever the threshold is > 0;
  with `depth_eps = 0` in sensitivity, equality still satisfies `abs(cur) <= abs(prev)` unless deeper.
- **Equal price low/high or a move smaller than 0.1%**: fails "clearly lower/higher".
- **Confirmation bar makes a new price low (long) / new high (short)**: the signal stands. The trough's
  price low was fixed at bar k (or the swing up to k), and the stop is the confirmation bar's low/high, so a
  new extreme on the confirmation bar only makes the stop wider (larger R). It does not cancel or extend
  the chain.
- **A candle that both confirms and makes a new trough**: for the histogram this cannot happen, because the
  second shortening bar strictly rises for a long trough (strictly falls for a short peak) and so cannot be
  a new histogram trough. For price it is the previous case: the signal stands and the stop uses the
  confirmation bar's extreme.
- **Pending confirmation fails**: no signal; the trough remains the chain anchor.
- **Zero-axis crossing on the confirmation bar**: the signal is still confirmed and traded; the chain is
  cleared after that bar for future troughs.
- **Trough-identifying bar closes at/above zero (long)**: the chain is cleared for future troughs, but the
  pending confirmation of the just-found trough remains valid.
- **One position at a time**: a signal is skipped as `skipped_position_open` if the previous trade's exit
  bar index is >= this signal's entry bar index (a position still open at the entry bar's open blocks a new
  entry; a trade that exited on the previous bar frees the next bar's open).
- **Invalid stop**: if the entry bar opens at or through the stop (long: `entry_ref <= stop_ref`; short:
  `entry_ref >= stop_ref`), or ATR is unavailable for an ATR-stop variant, the signal is skipped as
  `skipped_invalid_stop` and no trade is opened.

## 9. Trade simulation

- `entry_ref` = open of the entry bar. `stop_ref` = low of the confirmation bar for longs, high of the
  confirmation bar for shorts (the primary "indicator's own line"). `R = abs(entry_ref - stop_ref)`.
- Target (primary): `target_ref = entry_ref + 1.1 * R` for longs, `entry_ref - 1.1 * R` for shorts. Full exit
  at target or stop; no partial exits; no time stop.
- **Fills and costs** (costs on): taker fee 0.05% of notional per side, charged on entry notional and exit
  notional; slippage 1 tick = $0.01 per fill, always adverse: long entry `entry_ref + 0.01`, long exit
  `exit_raw - 0.01`; short entry `entry_ref - 0.01`, short exit `exit_raw + 0.01`.
  "No costs" (costs off) means fee 0 and slippage 0.
- **Intrabar path** (OHLC only, so path is assumed conservatively):
  - Gap at bar open: if the open is beyond the stop (long `open <= stop_active`), exit at that open (worse
    than the stop) with adverse slippage; if the open is beyond the target (long `open >= target`), exit at
    that open (better than the target) with adverse slippage.
  - If both the stop and the target lie inside the same bar after the open, assume the stop is hit first
    (worst case). Otherwise exit at whichever is hit (stop price or target price, then adverse slippage).
  - The entry bar itself is checked with its high/low after entering at its open; an entry-bar stop or target
    hit is allowed.
  - If neither is hit by the last bar, close at the last bar's close with adverse slippage and fee
    (`end_of_data`).
- **ATR stop variant** (robustness only): ATR(14) = simple average of True Range over the last 14 bars
  (`TR = max(high-low, |high-prev_close|, |low-prev_close|)`; first bar TR = high-low). Stop becomes
  `low[confirmation] - m * ATR[confirmation]` for longs and `high[confirmation] + m * ATR[confirmation]`
  for shorts, with m = 0 (primary), 1.0, or 1.5. `entry_ref` and target formula are unchanged (R is measured
  to the widened stop).
- **Trailing stop variant** (robustness only): no target. Initial active stop = `stop_ref` (m = 0).
  At the close of each held bar j (including the entry bar), for a long the stop for the next bar becomes
  `max(stop_active, high[j] - 1.0 * R_initial)`; for a short `min(stop_active, low[j] + 1.0 * R_initial)`.
  The ratchet is active from bar j+1, so the current bar's high/low never sets and triggers the same bar's
  trail. Exit only by stop or end of data.

## 10. Position sizing and risk

- Initial equity = 1.0 account unit. PnL and equity are reported in those units; percentages are percent
  of account.
- **Fixed notional**: every trade uses notional = 100% of initial equity (size = initial_equity / entry
  fill), 1x, no compounding of size. PnL is summed linearly across trades, so equity can go below zero in
  accounting (no bankruptcy stop) and drawdown can exceed 100%; no leverage is used in any trade.
- **1% risk**: at entry, `risk_amount = 1% * current_equity`; `size = risk_amount / abs(entry_fill - stop_ref)`,
  capped at `1.0 * current_equity / entry_fill` (notional <= 1x equity, no leverage). Equity compounds.
  Planned risk excludes fees and exit slippage, so a stop-out costs slightly more than 1% of equity. When
  the stop distance is below 1% of price, the 1x cap binds and realised risk is below 1%. If equity <= 0,
  later signals are skipped (`skipped_no_equity`).
- One position at a time; no pyramiding; no hedging; long and short both allowed (mirror rules).

## 11. Reported metrics

- Signals: confirmed double/triple counts; long and short counts; skipped signals by reason
  (`position_open`, `invalid_stop`, `no_equity`); `signals_no_next_bar`.
- Trades: executed entries; win rate = trades with net PnL > 0 / trades; breakeven trades are PnL == 0;
  profit factor = sum(winning PnL) / abs(sum(losing PnL)) (`inf` if there are winners and no losers; `n/a`
  if no trades).
- Total return = final equity / initial equity - 1. Annualised = CAGR using a 365.25-day year from the
  first window bar's open timestamp to the window end (last bar timestamp + bar length); `n/a` if final
  equity <= 0.
- Max drawdown = largest peak-to-trough decline of the bar-close mark-to-market equity curve, including the
  initial equity point before the first bar. Mark-to-market uses bar closes without exit fees while a trade
  is open; realized PnL (with fees) is booked at the exit bar.
- Average win / loss: mean net PnL of winning / losing trades as % of account (for fixed notional: percent
  of initial equity) and in R (median R is reported in the JSON because one near-zero-stop trade is an
  extreme mean-R outlier). R = net PnL / planned risk at entry (`size * abs(entry_fill - stop_ref)`), so a
  1.1R gross target is slightly below 1.1R net of costs.
- Exposure = number of bars with an open position (entry bar through exit bar inclusive) / number of bars
  in the window.
- Triple list: every triple signal in the window is listed with entry date, entry price, stop, exit date,
  exit price, net PnL, R, and win/loss; skipped triple signals are listed with their skip reason.

## 12. Robustness variants

- Stop width: confirmation bar low/high only (primary) vs 1.0x and 1.5x ATR(14) beyond it.
- Target: 1.1R (primary) vs 2R vs trailing 1.0R (no fixed target).
- Start shift: primary starts, +6 months (2018-02-17, 2023-01-01) and -6 months (2022-01-01, data exists).
- Rule-detail sensitivity (4h, 2022-07 onward, costs on): chain policy, price margin, depth threshold,
  zero-crossing reset, confirmation length (1/2/3), swing low vs trough-bar low, plateau pivot rule,
  triple-each vs only-third, and a two-way grid of chain policy x depth threshold.
- All robustness runs use costs on; both 1%-risk and fixed-notional metrics are in the JSON.

## 13. Timeframe test: 4h, 15m, daily, 1h, 5m (rule-card specs, general engine)

Same rule text, stops, targets, exits, side (`both`), entry timing (`next_open`), sizing and costs on all five timeframes; only the timeframe and its bars differ. Entry, side and hold logic (no time stop) are identical; no rule field is unstated at a new timeframe, so no new interpretation or default was added. All five use the same stored Binance BTC-USD 5m file from 2017-08-17 to 2026-12-28 (bars: 4h 20,509 with 52 partial buckets; 15m 327,833 with 15; 1d 3,421 with 36; 1h 81,972 with 31; 5m 983,477 with 0; 5m uses the stored 5m bars directly, the other four are resampled), 0.05% fee per side plus 1 tick adverse slippage at 5 bp and 2 bp per side plus the same tick. Shorts pay **3.0%/yr borrow** on short entry notional while held (`costs.short_borrow_rate_annual: 0.03`, the repo constant `DEFAULT_SHORT_BORROW_RATE_ANNUAL`); funding does not apply because this is a spot 1x borrow model, not perpetual futures. Shorts do not assume free borrow.

| Timeframe | Spec | Trades | PF 5 bp | Return 5 bp | Max DD 5 bp | Matched-exit pctl 5 bp | PF 2 bp | Return 2 bp | Max DD 2 bp | Matched-exit pctl 2 bp |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4h | `a5db66a995619ea6` | 271 | 0.85 | -13.73% | 20.93% | 98.5% | 0.99 | -1.11% | 18.04% | 98.5% |
| 15m | `0ea51420353dde27` | 3,272 | 0.60 | -96.57% | 96.64% | 99.0% | 0.78 | -76.04% | 77.48% | 99.0% |
| 1d (daily) | `291adf25ce37f936` | 52 | 0.78 | -5.61% | 12.71% | 79.5% | 0.85 | -3.73% | 11.69% | 80.5% |
| 1h | `cbfc32a8f262d12a` | 1,055 | 0.52 | -79.70% | 80.25% | 14.0% | 0.65 | -63.05% | 64.17% | 13.0% |
| 5m | `b0bbaed167d70704` | 8,116 | 0.51 | -99.96% | 99.96% | 100.0% | 0.74 | -94.94% | 94.96% | 100.0% |

**Plain result:** no timeframe is profitable after costs at 5 bp or 2 bp, and 4h is the least bad (it reaches -1.11%, PF 0.99 at 2 bp, but still loses). 5m loses almost the full account (-99.96% / -94.94%, PF 0.51 / 0.74). Daily also loses (-5.61% / -3.73%), so the creator's claim that only daily and 4h stay profitable does not reproduce here. 1h and 15m lose heavily at both costs.

**Available and missing timeframes with stored data.** The stored full-history 5m BTC-USD file honestly supports **4h, 15m, 1h, 1d and 5m**, and all five now have rule-card specs (the 5m spec is a spec-only extension because the stored claim index has no separate 5m claim record). Missing: **1m full history** (the stored 1m BTC-USD file covers only 2026-01-15..2026-12-28, 501,082 bars, so it cannot cover the 2017-08 or creator 2022-07 windows), and **30s, 2h, 3h, 6h and 12h** bars are not stored.

## 14. Limits / not tested

- The creator's exact MACD settings, data venue and hand-drawn divergence rules are unknown; this is a
  faithful implementation of the rules stated in the transcript with the thresholds above.
- The creator's discretionary ATR stop scale (1/2/3 ATR depending on confirmation-bar range) is not a rule
  here; only fixed 1.0x and 1.5x ATR stops are tested in robustness.
- Binance spot 1x with taker fees; shorts pay 3.0%/yr borrow on short entry notional while held (`costs.short_borrow_rate_annual: 0.03` = `DEFAULT_SHORT_BORROW_RATE_ANNUAL`); perp funding does not apply in this spot borrow model; no futures basis, partial fills, or market impact beyond 1 tick per fill.
- The 5m spec (`b0bbaed167d70704`) is a spec-only extension of the same rule-card family; the stored claim index has no separate 5m claim record, so its card has no stored claim quote. The 5m rows are the stored 5m source bars directly (983,477 bars, 0 partial buckets), not a resampled series.
- OHLC bars do not reveal intrabar order; the stop-first rule is conservative when stop and target share a
  bar.
- Not financial advice.
