# litmustrade.live snapshot and cross-check

Snapshot date: 2026-12-31. Source: public free pages of https://litmustrade.live/c/ and https://litmustrade.live/c/<slug>/ (plain curl/requests, no login, no paid access). Raw HTML is cached outside git in `data/_cache/litmustrade/`. Facts come from the page text only; a missing value stays blank.

## Counts in the snapshot

- Channels: **665** — Proof 30, Weak edge 100, Breakeven 171, Didn't hold up 359, Too few trades 5.
- Test rows (from the 'Every test we ran' table on each channel page): **1712**.
- Channels with a parsed channel page: **665**.

## Cross-check against our lists

Match rule: litmustrade handle (case-insensitive) or channel name against `data/youtube/channels.yaml` (tracked) and `data/youtube/candidates.yaml` (candidate). Litmus Trade names can differ from ours; ICT on litmustrade is `@InnerCircleTrader`, our The Inner Circle Trader.

| Group | Channels on litmustrade |
| --- | --- |
| tracked (`data/youtube/channels.yaml`) | 7 |
| candidate (`data/youtube/candidates.yaml` candidates) | 49 |
| skipped (`data/youtube/candidates.yaml` skipped list) | 1 |
| written source (`data/youtube/sources.yaml`, `written_only: true`) | 1 |
| not in our lists | 607 |
| total | 665 |

The Trading Channel is your candidate, but in `data/youtube/candidates.yaml` it sits in the `skipped:` list (reason: inactive since 2024), not in the `candidates:` list. It is counted under skipped.

### Our channels on litmustrade

| Our channel | Slug | Litmus name | Verdict | Strategy label | Main test | Trades | Measured win | Versions profitable | Shared-test note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Rayner Teo | `tradingwithrayner` | Rayner Teo | Proof | RSI pullback | S&P 500 (SPY, 1993-2026) | 49 | 80% | 72 / 72 |  |
| Adam Khoo | `adamkhoo` | Adam Khoo | Proof | Swing pullback to 50 MA | S&P 500 (SPY, 1993-2026) | 102 | 47% | 36 / 36 |  |
| Trading Psychology Stick | `tradingpsychologystick` | Trading Psychology Stick | Proof | Turtle / Donchian | Bitcoin daily (2017-2026) | 88 | 44% | 5 / 5 | same test shared with 3 other channels |
| Critical Trading | `criticaltrading` | Critical Trading | Proof | Williams %R | S&P 500 (SPY daily, 1993-2026) | 237 | 81% | 8 / 8 |  |
| Ali Casey \| StatOasis | `statoasis` | Ali Casey \| StatOasis | Proof | Double 7s | S&P 500 (SPY daily, 1993-2026) | 418 | 74% | 12 / 12 |  |
| Learn To Trade Group | `learntotradeofficial` | Learn To Trade Group | Proof | Ichimoku | Bitcoin 4-hour (2017-2026) | 282 | 32% | 5 / 5 | same test shared with 1 other channel |
| ThinkMarkets | `thinkmarketsglobal` | ThinkMarkets | Proof | Turtle / Donchian | Bitcoin daily (2017-2026) | 88 | 44% | 5 / 5 | same test shared with 3 other channels |
| Kevin Cortese | `kevincortese7751` | Kevin Cortese | Proof | Ichimoku | Bitcoin 4-hour (2017-2026) | 282 | 32% | 5 / 5 | same test shared with 1 other channel |
| Trading with FYERS | `tradingwithfyers` | Trading with FYERS | Proof | Range breakout | Nifty 50 1-min (11 years, 2015-2026) | 2646 | 53% | 41 / 54 |  |
| Shaun Overton | `shaunoverton` | Shaun Overton | Proof | Double 7s | S&P 500 (SPY daily, 1993-2026) | 418 | 74% | 12 / 12 |  |
| Dillon Trades | `dillontrades` | Dillon Trades | Proof | Close under the 20-day Donchian low | S&P 500 (SPY daily, 1993-2026) | 89 | 48% | 9 / 9 |  |
| Mastering TQQQ Trading | `masteringtqqqtrading` | Mastering TQQQ Trading | Proof | Buy RSI | Nasdaq 100 (QQQ daily, 1999-2026) | 202 | 70% | 18 / 18 |  |
| Rayna Insights | `tradingwithrayna` | Rayna Insights | Proof | Connors RSI | S&P 500 (SPY, 1993-2026) | 263 | 75% | 12 / 12 |  |
| MarketClub | `marketclub` | MarketClub | Proof | Donchian channel | Bitcoin daily (2017-2026) | 86 | 38% | 4 / 4 |  |
| TRADE AKR | `tradeakr` | TRADE AKR | Proof | Close beyond the 20-bar Donchian channel | Bitcoin daily (2017-2026) | 88 | 44% | 5 / 5 |  |
| Tradingade | `tradingadeofficial` | Tradingade | Proof | Turtle / Donchian | Bitcoin daily (2017-2026) | 88 | 44% | 5 / 5 | same test shared with 3 other channels |
| Project Trade | `projecttrade365` | Project Trade | Proof | RSI | S&P 500 (SPY daily, 1993-2026) | 168 | 76% | 16 / 16 |  |
| Algorithmic Trading With Jeff Swanson | `algotradingwithjeff` | Algorithmic Trading With Jeff Swanson | Proof | Connors RSI | S&P 500 (SPY, 1993-2026) | 423 | 75% | 12 / 12 |  |
| TheJourneymanInvestor | `thejourneymaninvestor6087` | TheJourneymanInvestor | Proof | Close back | S&P 500 (SPY daily, 1993-2026) | 85 | 85% | 18 / 18 |  |
| Financial Strategist | `financialstrategist04` | Financial Strategist | Proof | Turtle / Donchian | Bitcoin daily (2017-2026) | 88 | 44% | 5 / 5 | same test shared with 3 other channels |
| TradingMarkets | `tradingmarkets7835` | TradingMarkets | Proof | 3 lower highs | S&P 500 (SPY daily, 1993-2026) | 160 | 75% | 12 / 12 |  |
| Relaxed Trader | `relaxedtrader` | Relaxed Trader | Proof | Williams VixFix spike | S&P 500 (SPY daily, 1993-2026) | 187 | 77% | 12 / 12 |  |
| Jonee de Leon | `1minutemarketmastery` | Jonee de Leon | Proof | Close under EMA10 | S&P 500 (SPY daily, 1993-2026) | 307 | 45% | 24 / 24 |  |
| Curtis Daniel Jr | `curtis_daniel_jr` | Curtis Daniel Jr | Proof | RSI | S&P 500 (SPY daily, 1993-2026) | 161 | 75% | 16 / 16 |  |
| Nhuga | `nhugaofficial` | Nhuga | Proof | Turtle breakout | Bitcoin 4-hour (2017-2026) | 166 | 39% | 6 / 6 |  |
| Pursuit of Edge | `pursuitofedge` | Pursuit of Edge | Proof | Buy the open 2% under the close 2 days ago | TQQQ (3x Nasdaq) daily, 2010-2026 | 521 | 60% | 36 / 36 |  |
| Backtested Strategies | `backtestedstrategieslab` | Backtested Strategies | Proof | RSI | S&P 500 (SPY daily, 1993-2026) | 263 | 76% | 16 / 16 |  |
| Trading to Freedom | `tradingtofreedom7717` | Trading to Freedom | Proof | Price above the 200 EMA + Parabolic SAR… | Bitcoin 4-hour (2017-2026) | 455 | 56% | 5 / 5 |  |
| Marvin | `marvin3209` | Marvin | Proof | RSI… | S&P 500 (SPY daily, 1993-2026) | 530 | 75% | 18 / 18 |  |
| The Trading Channel | `thetradingchannel` | The Trading Channel | Weak edge | Shallow pullback | BTC (2021-26) | 283 | 48% | 8 / 8 |  |
| Craig Percoco | `craig_percoco` | Craig Percoco | Weak edge | NY-open fair value gap | Nasdaq 100 1-min (16 years, 2010-2026) | 3807 | 33% | 10 / 12 |  |
| Data Trader | `datatraders` | Data Trader | Weak edge | MACD cross | Gold 4h (2021-2026) | 169 | 44% | 10 / 12 |  |
| Financial Wisdom | `financialwisdom` | Financial Wisdom | Weak edge | 10-month moving average timing | Nasdaq 100 (QQQ, 1999-2026) | 26 | 46% | 0 / 3 |  |
| FYERS Platforms | `fyers-platforms` | FYERS Platforms | Weak edge | Camarilla | Nasdaq 100 5-min (16 years, 2010-2026) | 2980 | 45% | 6 / 6 |  |
| SMART TRADER | `smarttrader` | SMART TRADER | Weak edge | First 1-hour candle | Nifty 50 1-min (11 years, 2015-2026) | 2787 | 52% | 5 / 5 |  |
| Gomathi Shankar (CPR BY KGS) | `cprbykgs` | Gomathi Shankar (CPR BY KGS) | Weak edge | Narrow CPR day | Nifty 50 5-min (11 years, 2015-2026) | 1630 | 50% | 4 / 4 |  |
| SAHI | `sahi_hq` | SAHI | Weak edge | 15-min opening range | Nifty 50 1-min (11 years, 2015-2026) | 2876 | 45% | 12 / 12 |  |
| Forex Strategies Resources | `forexstrategiesresources7796` | Forex Strategies Resources | Weak edge | Double Supertrend | Bitcoin 15-min (2017-2026) | 5744 | 31% | 0 / 3 |  |
| Swing Trading and Coffee | `swingtradingandcoffee` | Swing Trading and Coffee | Weak edge | 21 EMA | Nasdaq 100 (QQQ daily, 1999-2026) | 97 | 42% | 8 / 8 |  |
| Sanket Thakar, CMT | `sanketthakar` | Sanket Thakar, CMT | Weak edge | Buy Bank Nifty at the close in an uptrend | Bank Nifty daily (2015-2026) | 2921 | 54% | 7 / 7 |  |
| Wealth Z Trader | `wealthztrader` | Wealth Z Trader | Weak edge | SMA14 on 15-min | Nifty 50 15-min (2015-2026) | 2933 | 44% | 8 / 8 |  |
| Trading Nerd | `tradingnerd` | Trading Nerd | Weak edge | 30-min Supertrend in the 4-hour Supertrend | Nasdaq 100 30-min (16 years, 2010-2026) | 2240 | 38% | 5 / 6 |  |
| Jitendra Analysis | `jitendraanalysis` | Jitendra Analysis | Weak edge | 9.45 candle break | Bank Nifty 5-min (11 years, 2015-2026) | 2668 | 39% | 4 / 6 |  |
| Art Collins Trading | `artcollinstrading` | Art Collins Trading | Weak edge | 30-min RSI | S&P 500 30-min (16 years, 2010-2026) | 2145 | 45% | 26 / 27 |  |
| Delta Gains | `deltagains` | Delta Gains | Weak edge | Green day | Bank Nifty 1-min (11 years, 2015-2026) | 1388 | 59% | 2 / 3 |  |
| Traders Life | `traderslife5030` | Traders Life | Weak edge | Candle strategy | Nifty 50 1-min (11 years, 2015-2026) | 2904 | 35% | 5 / 8 |  |
| Trade With Sidh | `tradewithsidh` | Trade With Sidh | Weak edge | Supertrend | Nifty 50 5-min (11 years, 2015-2026) | 2970 | 45% | 4 / 4 |  |
| The Den Of Traders | `thedenoftraders8893` | The Den Of Traders | Weak edge | Supertrend flip | Nifty 50 5-min (11 years, 2015-2026) | 5751 | 44% | 4 / 4 |  |
| Booming Bulls | `boomingbulls` | Booming Bulls | Breakeven | Gold value-area trap | Gold (12 months) | 363 | 34% | 33 / 72 |  |
| Raghee Horner | `ragheehorner` | Raghee Horner | Breakeven | 30-min opening range | Nasdaq 100 (34 months) | 341 | 52% | 8 / 12 |  |
| Simple Swing Trading | `simpleswingtrading` | Simple Swing Trading | Breakeven | Buy ETF at 50-day low | Nasdaq (QQQ, 1999-2026) | 57 | 93% | 9 / 9 |  |
| The Inner Circle Trader | `innercircletrader` | ICT | Didn't hold up | OTE in London killzone | Gold (12 months) | 184 | 33% | 2 / 36 |  |
| TradingLab | `tradinglabofficial` | TradingLab | Didn't hold up | Bollinger | Gold (2021-26) | 402 | 56% | 0 / 12 |  |
| SMB Capital | `smbcapital` | SMB Capital | Didn't hold up | Raschke 'Anti' 3/10/16 oscillator | BTC (2021-26) | 2248 | 49% | 0 / 18 |  |
| The Rumers | `the.rumers` | The Rumers | Didn't hold up | Box Theory | Gold (11 years, 2015-2026) | 1533 | 32% | 0 / 8 |  |
| Trade with Pat | `tradewithpat` | Trade with Pat | Didn't hold up | Displacement opening-range breakout | S&P 500 (15 months) | 176 | 38% | 2 / 27 |  |
| EllyDTrades | `makemoneytradingoptions` | EllyDTrades | Didn't hold up | First close beyond yesterday's high/low | S&P 500 5-min (16 years, 2010-2026) | 3527 | 46% | 0 / 5 |  |

### Hand-check verification

Your quick hand check, checked against the parsed snapshot:

| Our channel | Our list | Hand-check verdict | Litmus name | Slug | Result |
| --- | --- | --- | --- | --- | --- |
| The Rumers | tracked | Didn't hold up | The Rumers | the.rumers | match (Didn't hold up) |
| The Inner Circle Trader | tracked | Didn't hold up | ICT | innercircletrader | match (Didn't hold up) |
| Trade with Pat | tracked | Didn't hold up | Trade with Pat | tradewithpat | match (Didn't hold up) |
| Swing Trading and Coffee | tracked | Weak edge | Swing Trading and Coffee | swingtradingandcoffee | match (Weak edge) |
| Financial Wisdom | tracked | Weak edge | Financial Wisdom | financialwisdom | match (Weak edge) |
| Data Trader | tracked | Weak edge | Data Trader | datatraders | match (Weak edge) |
| Simple Swing Trading | tracked | Breakeven | Simple Swing Trading | simpleswingtrading | match (Breakeven) |
| The Trading Channel | candidate (skipped list) | Weak edge | The Trading Channel | thetradingchannel | match (Weak edge) |

**None of our tracked channels (`channels.yaml`) is Proof on litmustrade.**

Candidates (`candidates.yaml`) that are Proof: 29 channels. All of them were added from litmustrade in the next-to-test pass; none is in `channels.yaml`.

Note: Quantified Strategies is Proof on litmustrade. It is not in `channels.yaml` or `candidates.yaml`; we cover it as a written source in `data/youtube/sources.yaml` and `config/claims_sources.yaml`. It is shown in the next-to-test table as a written source and not added as a candidate.

## Next to test (Proof first, then Weak edge)

Selection: all 30 Proof channels plus the first 15 ranked Weak edge rows that are not tracked. That is **45 channels = 40 unique tests** (Proof: 30 channels, 25 unique tests; Weak edge: 15 channels, 15 unique tests).

Order: unique tests first, then shared-test groups; inside each block, Proof before Weak edge, then more trades on the main test, then higher share of profitable versions, then higher measured win rate. This is a reading order, not a verdict of ours.

Shared tests: one row per test. A group of channels with the same litmustrade test values is one rule, so we test it once. Channels are still listed one by one, and each added candidate row repeats the shared-test note. The groups are: Turtle / Donchian (4 Proof channels, 1 test), Ichimoku (2 Proof channels, 1 test) and Double 7s (2 Proof channels, 1 test; litmustrade prints no shared note for this pair, but the test numbers are identical on both pages).

Our lists: 44 of the 45 channels were added to `data/youtube/candidates.yaml` with `source: litmustrade` (29 Proof + 15 Weak edge). Quantified Strategies (Proof) was not added because we already cover it as a written source. None of the 45 is in `channels.yaml` (tracked list); the 7 channels we already track are listed under Our channels on litmustrade. The Trading Channel stays in the `skipped:` list (inactive since 2024).

| # | Verdict | Strategy | Main test market | Trades | Measured win | Versions profitable | Channel(s) on litmustrade | Tests on page | Test scope | Our status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Proof | Range breakout | Nifty 50 1-min (11 years, 2015-2026) | 2646 | 53% | 41 / 54 | Trading with FYERS (`tradingwithfyers`, @TradingwithFyers) | 4 | unique test | candidate (added from litmustrade) |
| 2 | Proof | RSI… | S&P 500 (SPY daily, 1993-2026) | 530 | 75% | 18 / 18 | Marvin (`marvin3209`, @marvin3209) | 2 | unique test | candidate (added from litmustrade) |
| 3 | Proof | Buy the open 2% under the close 2 days ago | TQQQ (3x Nasdaq) daily, 2010-2026 | 521 | 60% | 36 / 36 | Pursuit of Edge (`pursuitofedge`, @pursuitofedge) | 2 | unique test | candidate (added from litmustrade) |
| 4 | Proof | Price above the 200 EMA + Parabolic SAR… | Bitcoin 4-hour (2017-2026) | 455 | 56% | 5 / 5 | Trading to Freedom (`tradingtofreedom7717`, @tradingtofreedom7717) | 2 | unique test | candidate (added from litmustrade) |
| 5 | Proof | Connors RSI | S&P 500 (SPY, 1993-2026) | 423 | 75% | 12 / 12 | Algorithmic Trading With Jeff Swanson (`algotradingwithjeff`, @AlgoTradingWithJeff) | 2 | unique test | candidate (added from litmustrade) |
| 6 | Proof | Turn of the month | S&P 500 (SPY, 1993-2026) | 405 | 63% | 12 / 12 | Quantified Strategies (`quantifiedstrategies`, @QuantifiedStrategies) | 2 | unique test | written source (already ours, not added) |
| 7 | Proof | Close under EMA10 | S&P 500 (SPY daily, 1993-2026) | 307 | 45% | 24 / 24 | Jonee de Leon (`1minutemarketmastery`, @1minutemarketmastery) | 3 | unique test | candidate (added from litmustrade) |
| 8 | Proof | RSI | S&P 500 (SPY daily, 1993-2026) | 263 | 76% | 16 / 16 | Backtested Strategies (`backtestedstrategieslab`, @BacktestedStrategiesLab) | 2 | unique test | candidate (added from litmustrade) |
| 9 | Proof | Connors RSI | S&P 500 (SPY, 1993-2026) | 263 | 75% | 12 / 12 | Rayna Insights (`tradingwithrayna`, @tradingwithrayna) | 3 | unique test | candidate (added from litmustrade) |
| 10 | Proof | Williams %R | S&P 500 (SPY daily, 1993-2026) | 237 | 81% | 8 / 8 | Critical Trading (`criticaltrading`, @CriticalTrading) | 2 | unique test | candidate (added from litmustrade) |
| 11 | Proof | Buy RSI | Nasdaq 100 (QQQ daily, 1999-2026) | 202 | 70% | 18 / 18 | Mastering TQQQ Trading (`masteringtqqqtrading`, @MasteringTQQQTrading) | 2 | unique test | candidate (added from litmustrade) |
| 12 | Proof | Williams VixFix spike | S&P 500 (SPY daily, 1993-2026) | 187 | 77% | 12 / 12 | Relaxed Trader (`relaxedtrader`, @relaxedtrader) | 2 | unique test | candidate (added from litmustrade) |
| 13 | Proof | RSI | S&P 500 (SPY daily, 1993-2026) | 168 | 76% | 16 / 16 | Project Trade (`projecttrade365`, @projecttrade365) | 4 | unique test | candidate (added from litmustrade) |
| 14 | Proof | Turtle breakout | Bitcoin 4-hour (2017-2026) | 166 | 39% | 6 / 6 | Nhuga (`nhugaofficial`, @NhugaOfficial) | 4 | unique test | candidate (added from litmustrade) |
| 15 | Proof | RSI | S&P 500 (SPY daily, 1993-2026) | 161 | 75% | 16 / 16 | Curtis Daniel Jr (`curtis_daniel_jr`, @curtis_daniel_jr) | 4 | unique test | candidate (added from litmustrade) |
| 16 | Proof | 3 lower highs | S&P 500 (SPY daily, 1993-2026) | 160 | 75% | 12 / 12 | TradingMarkets (`tradingmarkets7835`, @tradingmarkets7835) | 2 | unique test | candidate (added from litmustrade) |
| 17 | Proof | Swing pullback to 50 MA | S&P 500 (SPY, 1993-2026) | 102 | 47% | 36 / 36 | Adam Khoo (`adamkhoo`, @AdamKhoo) | 4 | unique test | candidate (added from litmustrade) |
| 18 | Proof | Close under the 20-day Donchian low | S&P 500 (SPY daily, 1993-2026) | 89 | 48% | 9 / 9 | Dillon Trades (`dillontrades`, @DillonTrades) | 4 | unique test | candidate (added from litmustrade) |
| 19 | Proof | Close beyond the 20-bar Donchian channel | Bitcoin daily (2017-2026) | 88 | 44% | 5 / 5 | TRADE AKR (`tradeakr`, @tradeakr) | 5 | unique test | candidate (added from litmustrade) |
| 20 | Proof | Donchian channel | Bitcoin daily (2017-2026) | 86 | 38% | 4 / 4 | MarketClub (`marketclub`, @marketclub) | 2 | unique test | candidate (added from litmustrade) |
| 21 | Proof | Close back | S&P 500 (SPY daily, 1993-2026) | 85 | 85% | 18 / 18 | TheJourneymanInvestor (`thejourneymaninvestor6087`, @thejourneymaninvestor6087) | 2 | unique test | candidate (added from litmustrade) |
| 22 | Proof | RSI pullback | S&P 500 (SPY, 1993-2026) | 49 | 80% | 72 / 72 | Rayner Teo (`tradingwithrayner`, @tradingwithrayner) | 2 | unique test | candidate (added from litmustrade) |
| 23 | Weak edge | Supertrend flip | Nifty 50 5-min (11 years, 2015-2026) | 5751 | 44% | 4 / 4 | The Den Of Traders (`thedenoftraders8893`, @thedenoftraders8893) | 4 | unique test | candidate (added from litmustrade) |
| 24 | Weak edge | Double Supertrend | Bitcoin 15-min (2017-2026) | 5744 | 31% | 0 / 3 | Forex Strategies Resources (`forexstrategiesresources7796`, @forexstrategiesresources7796) | 3 | unique test | candidate (added from litmustrade) |
| 25 | Weak edge | NY-open fair value gap | Nasdaq 100 1-min (16 years, 2010-2026) | 3807 | 33% | 10 / 12 | Craig Percoco (`craig_percoco`, @craig_percoco) | 6 | unique test | candidate (added from litmustrade) |
| 26 | Weak edge | Camarilla | Nasdaq 100 5-min (16 years, 2010-2026) | 2980 | 45% | 6 / 6 | FYERS Platforms (`fyers-platforms`, @FYERS-Platforms) | 6 | unique test | candidate (added from litmustrade) |
| 27 | Weak edge | Supertrend | Nifty 50 5-min (11 years, 2015-2026) | 2970 | 45% | 4 / 4 | Trade With Sidh (`tradewithsidh`, @TradeWithSidh) | 4 | unique test | candidate (added from litmustrade) |
| 28 | Weak edge | SMA14 on 15-min | Nifty 50 15-min (2015-2026) | 2933 | 44% | 8 / 8 | Wealth Z Trader (`wealthztrader`, @WealthZTrader) | 4 | unique test | candidate (added from litmustrade) |
| 29 | Weak edge | Buy Bank Nifty at the close in an uptrend | Bank Nifty daily (2015-2026) | 2921 | 54% | 7 / 7 | Sanket Thakar, CMT (`sanketthakar`, @sanketthakar) | 2 | unique test | candidate (added from litmustrade) |
| 30 | Weak edge | Candle strategy | Nifty 50 1-min (11 years, 2015-2026) | 2904 | 35% | 5 / 8 | Traders Life (`traderslife5030`, @traderslife5030) | 2 | unique test | candidate (added from litmustrade) |
| 31 | Weak edge | 15-min opening range | Nifty 50 1-min (11 years, 2015-2026) | 2876 | 45% | 12 / 12 | SAHI (`sahi_hq`, @Sahi_HQ) | 2 | unique test | candidate (added from litmustrade) |
| 32 | Weak edge | First 1-hour candle | Nifty 50 1-min (11 years, 2015-2026) | 2787 | 52% | 5 / 5 | SMART TRADER (`smarttrader`, @smarttrader) | 2 | unique test | candidate (added from litmustrade) |
| 33 | Weak edge | 9.45 candle break | Bank Nifty 5-min (11 years, 2015-2026) | 2668 | 39% | 4 / 6 | Jitendra Analysis (`jitendraanalysis`, @JitendraAnalysis) | 2 | unique test | candidate (added from litmustrade) |
| 34 | Weak edge | 30-min Supertrend in the 4-hour Supertrend | Nasdaq 100 30-min (16 years, 2010-2026) | 2240 | 38% | 5 / 6 | Trading Nerd (`tradingnerd`, @tradingnerd) | 7 | unique test | candidate (added from litmustrade) |
| 35 | Weak edge | 30-min RSI | S&P 500 30-min (16 years, 2010-2026) | 2145 | 45% | 26 / 27 | Art Collins Trading (`artcollinstrading`, @artcollinstrading) | 4 | unique test | candidate (added from litmustrade) |
| 36 | Weak edge | Narrow CPR day | Nifty 50 5-min (11 years, 2015-2026) | 1630 | 50% | 4 / 4 | Gomathi Shankar (CPR BY KGS) (`cprbykgs`, @cprbykgs) | 4 | unique test | candidate (added from litmustrade) |
| 37 | Weak edge | Green day | Bank Nifty 1-min (11 years, 2015-2026) | 1388 | 59% | 2 / 3 | Delta Gains (`deltagains`, @Deltagains) | 2 | unique test | candidate (added from litmustrade) |
| 38 | Proof | Double 7s | S&P 500 (SPY daily, 1993-2026) | 418 | 74% | 12 / 12 | Ali Casey \| StatOasis (`statoasis`, @StatOasis)<br>Shaun Overton (`shaunoverton`, @ShaunOverton) | 4<br>4 | shared test group | candidate (added from litmustrade)<br>candidate (added from litmustrade) |
| 39 | Proof | Ichimoku | Bitcoin 4-hour (2017-2026) | 282 | 32% | 5 / 5 | Learn To Trade Group (`learntotradeofficial`, @Learntotradeofficial)<br>Kevin Cortese (`kevincortese7751`, @kevincortese7751) | 6<br>6 | shared test group | candidate (added from litmustrade)<br>candidate (added from litmustrade) |
| 40 | Proof | Turtle / Donchian | Bitcoin daily (2017-2026) | 88 | 44% | 5 / 5 | Trading Psychology Stick (`tradingpsychologystick`, @TradingPsychologyStick)<br>ThinkMarkets (`thinkmarketsglobal`, @ThinkMarketsglobal)<br>Tradingade (`tradingadeofficial`, @TradingadeOfficial)<br>Financial Strategist (`financialstrategist04`, @FinancialStrategist04) | 2<br>2<br>2<br>2 | shared test group | candidate (added from litmustrade)<br>candidate (added from litmustrade)<br>candidate (added from litmustrade)<br>candidate (added from litmustrade) |

## Proof tests: rules as litmustrade states them

Snapshot 2026-12-31. These are the **25 unique Proof tests** (30 Proof channels; three shared-test groups count once). Facts come from the free pages only: the test table, the claim quote, the public notes and the locked Members-block heading. litmustrade keeps the exact rules in its paid report; every page shows "The exact entry, stop-loss, exit and filters behind every number on this page" behind a Members lock. We did not buy or access the paid report, and no number is guessed.

**Runnable as stated: 0 of 25.** Not runnable as stated: 25. Every test is missing at least the exact exit and stop-loss; most are also missing the exact entry trigger. No claim, spec or rule card was added, and the normal claims batch runner has nothing new to test.

| # | Test (litmustrade) | Channel(s) | Asset | Market | Timeframe | Period | Entry as stated | Exit as stated | Stop as stated | Numbers stated | Status | Missing |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | range breakout | Trading with FYERS (`tradingwithfyers`) | Nifty 50 | Nifty 50 | 1-min | 11 years, 2015-2026 | Test name "range breakout"; claim "Automated 11:15 breakout"; member heading "range breakout". The range, trigger and direction are not stated. | not stated (paid report) | not stated (paid report); the page says costs include "slippage on the breakout order and on the stop", so a stop is used but its level is not stated | 11:15 (claim quote) | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 2 | RSI crosses | Marvin (`marvin3209`) | SPY | S&P 500 | daily | 1993-2026 | Test name "RSI crosses"; member heading "RSI 2 cross". The cross direction and level are not stated. | not stated (paid report) | not stated (paid report) | RSI 2 (claim quote "RSI 2 strategy"; member heading "RSI 2 cross") | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 3 | Buy the open 2% under the close 2 days ago | Pursuit of Edge (`pursuitofedge`) | TQQQ | TQQQ (3x Nasdaq) | daily | 2010-2026 | Test name "Buy the open 2% under the close 2 days ago"; member heading "Buy-the-dip open". This is the full public entry statement (long only). | not stated (paid report) | not stated (paid report) | 2% under the close 2 days ago (buy the open) | not runnable as stated | the exact exit and stop-loss rules (paid report) |
| 4 | Price above the 200 EMA + Parabolic SAR below… | Trading to Freedom (`tradingtofreedom7717`) | BTC | Bitcoin | 4-hour | 2017-2026 | Test name "Price above the 200 EMA + Parabolic SAR below…" (cut off with an ellipsis on the page); claim title adds "MACD + Parabolic SAR + 200 EMA". The complete trigger is not stated. | not stated (paid report) | not stated (paid report) | 200 EMA (test name); 1:1 ("56% win at 1:1"); MACD, Parabolic SAR and 200 EMA (claim title) | not runnable as stated | the exact complete entry trigger, exit and stop rules (paid report) |
| 5 | Connors RSI | Algorithmic Trading With Jeff Swanson (`algotradingwithjeff`) | SPY | S&P 500 | daily | 1993-2026 | Test name "Connors RSI"; claim "Improving Connors RSI-2"; member heading "Connors RSI". The modified trigger is not stated. | not stated (paid report) | not stated (paid report) | RSI-2 (20/70) (public note "What we found") | not runnable as stated | the exact modified entry, exit and stop rules (paid report) |
| 6 | Turn of the month | Quantified Strategies (`quantifiedstrategies`) | SPY | S&P 500 | daily | 1993-2026 | Test name "Turn of the month"; member heading "Turn of the month". The exact entry days are not stated. | not stated (paid report); the page says the rule is invested about a third of the time | not stated (paid report) | about a third of the time in the market; 12 timing versions (the exact days are not stated) | not runnable as stated | the exact entry and exit days and the stop-loss rule (paid report) |
| 7 | Close under EMA10 | Jonee de Leon (`1minutemarketmastery`) | SPY | S&P 500 | daily | 1993-2026 | Test name "Close under EMA10"; claim "RSI2 mean reversion strategy"; member heading "RSI2 + EMA10 pullback". The RSI trigger and the pullback rule are not stated. | not stated (paid report) | not stated (paid report) | EMA10; RSI2 (claim and member heading) | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 8 | RSI | Backtested Strategies (`backtestedstrategieslab`) | SPY | S&P 500 | daily | 1993-2026 | Test name "RSI"; claim "Connors RSI(2): 73.8% win rate on SPY"; member heading "Connors RSI". No entry level or trigger is stated. | not stated (paid report) | not stated (paid report) | RSI(2) (claim quote) | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 9 | Connors RSI | Rayna Insights (`tradingwithrayna`) | SPY | S&P 500 | daily | 1993-2026 | Test name "Connors RSI"; claim "Larry Connors RSI-2 strategy"; member heading "Connors RSI". No entry level or trigger is stated. | not stated (paid report) | not stated (paid report) | RSI-2 (claim quote); "invested only a few days at a time" (public note) | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 10 | Williams %R | Critical Trading (`criticaltrading`) | SPY | S&P 500 | daily | 1993-2026 | Test name "Williams %R"; claim "Williams %R + 200-day: beat the index with less risk"; member headings "Williams %R dip buying" and "Bollinger 100 breakout". The Williams %R period, threshold and use of the 200-day filter are not stated. | not stated (paid report) | not stated (paid report) | 200-day (claim quote); "Bollinger 100 breakout" (second member heading on the page) | not runnable as stated | the Williams %R period and threshold, the exit and the stop-loss rules (paid report) |
| 11 | Buy RSI | Mastering TQQQ Trading (`masteringtqqqtrading`) | QQQ | Nasdaq 100 | daily | 1999-2026 | Test name "Buy RSI"; claim "RSI(2): my #1 short-term TQQQ indicator"; member heading "RSI 10/90". The page does not say whether 10 is the buy level and 90 the exit level. | not stated (paid report) | not stated (paid report) | RSI(2) (claim quote); 10/90 (member heading) | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 12 | Williams VixFix spike | Relaxed Trader (`relaxedtrader`) | SPY | S&P 500 | daily | 1993-2026 | Test name "Williams VixFix spike"; member heading "VixFix fear buy". The VixFix formula, period and spike threshold are not stated. | not stated (paid report) | not stated (paid report) | none stated | not runnable as stated | the VixFix period and threshold, the exit and the stop-loss rules (paid report) |
| 13 | RSI | Project Trade (`projecttrade365`) | SPY | S&P 500 | daily | 1993-2026 | Test name "RSI"; claim "Larry Connors RSI-2 daily strategy"; member heading "Connors RSI-2". No entry level or trigger is stated. | not stated (paid report) | not stated (paid report) | RSI-2 (claim quote) | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 14 | Turtle breakout | Nhuga (`nhugaofficial`) | BTC | Bitcoin | 4-hour | 2017-2026 | Test name "Turtle breakout". The breakout lookback, filter and direction are not stated. | not stated (paid report) | not stated (paid report) | none stated in the test name or table | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 15 | RSI | Curtis Daniel Jr (`curtis_daniel_jr`) | SPY | S&P 500 | daily | 1993-2026 | Test name "RSI"; claim "Larry Connors RSI-2 strategy"; member heading "Connors RSI-2". No entry level or trigger is stated. | not stated (paid report) | not stated (paid report) | RSI-2 (claim quote) | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 16 | 3 lower highs | TradingMarkets (`tradingmarkets7835`) | SPY | S&P 500 | daily | 1993-2026 | Test name "3 lower highs"; claim "3-day high/low: 87.5% winners on SPY"; member heading "3-day high/low pullback". The exact setup is not stated. | not stated (paid report) | not stated (paid report) | 3 lower highs (test name); 3-day high/low (claim quote and member heading) | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 17 | Swing pullback to 50 MA | Adam Khoo (`adamkhoo`) | SPY | S&P 500 | daily | 1993-2026 | Test name "Swing pullback to 50 MA"; member heading "Swing pullback to the 50-day average". The pullback depth and trigger are not stated. | not stated (paid report) | not stated (paid report) | 50 MA / 50-day average (test name and member heading) | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 18 | Close under the 20-day Donchian low | Dillon Trades (`dillontrades`) | SPY | S&P 500 | daily | 1993-2026 | Test name "Close under the 20-day Donchian low"; member heading "Donchian pullback". Long/short and the exact channel settings are not stated. | not stated (paid report) | not stated (paid report) | 20-day Donchian low (test name) | not runnable as stated | the exact exit and stop-loss rules (paid report) |
| 19 | Close beyond the 20-bar Donchian channel | TRADE AKR (`tradeakr`) | BTC | Bitcoin | daily | 2017-2026 | Test name "Close beyond the 20-bar Donchian channel"; public note calls it "a trend-following breakout, not a dip-buy". The direction and exact channel settings are not stated. | not stated (paid report) | not stated (paid report) | 20-bar Donchian channel (test name) | not runnable as stated | the exact exit and stop-loss rules (paid report) |
| 20 | Donchian channel | MarketClub (`marketclub`) | BTC | Bitcoin | daily | 2017-2026 | Test name "Donchian channel"; member heading "Top Technical Indicators". The period, trigger and direction are not stated. | not stated (paid report) | not stated (paid report) | none stated | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 21 | Close back | TheJourneymanInvestor (`thejourneymaninvestor6087`) | SPY | S&P 500 | daily | 1993-2026 | Test name "Close back"; claim "Basic Bollinger: 93% win rate on SPY"; member heading "Basic Bollinger". The band period, deviations, trigger and direction are not stated. | not stated (paid report) | not stated (paid report) | none stated | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 22 | RSI pullback | Rayner Teo (`tradingwithrayner`) | SPY | S&P 500 | daily | 1993-2026 | Test name "RSI pullback"; member heading "RSI pullback". Public note: "the entry waits for a dip that RSI marks as stretched, and trades the bounce." The RSI period and threshold are not stated. | not stated (paid report) | not stated (paid report) | none stated | not runnable as stated | the RSI period and threshold, the exit and the stop-loss rules (paid report) |
| 23 | Double 7s | Ali Casey \| StatOasis (`statoasis`)<br>Shaun Overton (`shaunoverton`) | SPY | S&P 500 | daily | 1993-2026 | Test name "Double 7s"; public note "buy short dips in an uptrend". The exact 7-day rule, long/short and direction are not stated. | not stated (paid report) | not stated (paid report) | 7 (test name "Double 7s") | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 24 | Ichimoku | Learn To Trade Group (`learntotradeofficial`)<br>Kevin Cortese (`kevincortese7751`) | BTC | Bitcoin | 4-hour | 2017-2026 | Test name "Ichimoku". The cloud, Tenkan, Kijun and span settings, trigger and direction are not stated. | not stated (paid report) | not stated (paid report) | none stated | not runnable as stated | the exact entry, exit and stop rules (paid report) |
| 25 | Turtle / Donchian | Trading Psychology Stick (`tradingpsychologystick`)<br>ThinkMarkets (`thinkmarketsglobal`)<br>Tradingade (`tradingadeofficial`)<br>Financial Strategist (`financialstrategist04`) | BTC | Bitcoin | daily | 2017-2026 | Test name "Turtle / Donchian"; public note "Turtle 20/10 breakout on Bitcoin daily since 2017". The page also mentions "system 1" and "system 2, 55/20" made +51R. The exact breakout and direction are not stated. | not stated (paid report) | not stated (paid report); the page says "Pyramiding was not tested" | 20/10 (public note); 55/20 and system 1/system 2 (public note on the ThinkMarkets page) | not runnable as stated | the exact entry, exit and stop rules (paid report) |

## Proof tests: our result against litmustrade

**Compared: 0 of 25 — agree 0, disagree 0, different data 0, not runnable 25.** We could not compare any Proof test because litmustrade does not state the entry, exit and stop rules on its free pages (paid report only) and we did not guess them. No spec ran, so there are no trades, win rate, profit factor or return at 5 bp or 2 bp, no agree/disagree count and no top three by our profit factor.

Our data: all 25 of 25 tests use a series we store (SPY daily, QQQ daily and BTC-USD daily; plus TQQQ daily, BTC-USD 4-hour and NIFTY 50 1-minute added 2026-12-31). Even if litmustrade stated those rules, the tests would still need the exact entry, exit and stop rules (paid report only) before they could be run.

| # | Test | Channel(s) | Their win rate | Their after-cost result (as stated) | Our trades | Our win rate | Our PF 5 bp | Our return 5 bp | Our PF 2 bp | Our return 2 bp | Our data | Comparison | Why not compared |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | range breakout | Trading with FYERS (`tradingwithfyers`) | 53% | +204R | — | — | — | — | — | — | stored (Nifty 50 1-min) | not runnable | the exact entry, exit and stop rules (paid report) |
| 2 | RSI crosses | Marvin (`marvin3209`) | 75% | +1,636% compounded | — | — | — | — | — | — | stored (SPY daily) | not runnable | the exact entry, exit and stop rules (paid report) |
| 3 | Buy the open 2% under the close 2 days ago | Pursuit of Edge (`pursuitofedge`) | 60% | +200% sum of trades | — | — | — | — | — | — | stored (TQQQ daily) | not runnable | the exact exit and stop-loss rules (paid report) |
| 4 | Price above the 200 EMA + Parabolic SAR below… | Trading to Freedom (`tradingtofreedom7717`) | 56% | +36.5R | — | — | — | — | — | — | stored (BTC-USD 4-hour) | not runnable | the exact complete entry trigger, exit and stop rules (paid report) |
| 5 | Connors RSI | Algorithmic Trading With Jeff Swanson (`algotradingwithjeff`) | 75% | profitable | — | — | — | — | — | — | stored (SPY daily) | not runnable | the exact modified entry, exit and stop rules (paid report) |
| 6 | Turn of the month | Quantified Strategies (`quantifiedstrategies`) | 63% | profitable | — | — | — | — | — | — | stored (SPY daily) | not runnable | the exact entry and exit days and the stop-loss rule (paid report) |
| 7 | Close under EMA10 | Jonee de Leon (`1minutemarketmastery`) | 45% | +284% compounded | — | — | — | — | — | — | stored (SPY daily) | not runnable | the exact entry, exit and stop rules (paid report) |
| 8 | RSI | Backtested Strategies (`backtestedstrategieslab`) | 76% | profitable | — | — | — | — | — | — | stored (SPY daily) | not runnable | the exact entry, exit and stop rules (paid report) |
| 9 | Connors RSI | Rayna Insights (`tradingwithrayna`) | 75% | profitable | — | — | — | — | — | — | stored (SPY daily) | not runnable | the exact entry, exit and stop rules (paid report) |
| 10 | Williams %R | Critical Trading (`criticaltrading`) | 81% | +178% sum of trades | — | — | — | — | — | — | stored (SPY daily) | not runnable | the Williams %R period and threshold, the exit and the stop-loss rules (paid report) |
| 11 | Buy RSI | Mastering TQQQ Trading (`masteringtqqqtrading`) | 70% | +119% sum of trades | — | — | — | — | — | — | stored (QQQ daily) | not runnable | the exact entry, exit and stop rules (paid report) |
| 12 | Williams VixFix spike | Relaxed Trader (`relaxedtrader`) | 77% | +159% sum of trades | — | — | — | — | — | — | stored (SPY daily) | not runnable | the VixFix period and threshold, the exit and the stop-loss rules (paid report) |
| 13 | RSI | Project Trade (`projecttrade365`) | 76% | +117% sum of trades | — | — | — | — | — | — | stored (SPY daily) | not runnable | the exact entry, exit and stop rules (paid report) |
| 14 | Turtle breakout | Nhuga (`nhugaofficial`) | 39% | +113R | — | — | — | — | — | — | stored (BTC-USD 4-hour) | not runnable | the exact entry, exit and stop rules (paid report) |
| 15 | RSI | Curtis Daniel Jr (`curtis_daniel_jr`) | 75% | profitable | — | — | — | — | — | — | stored (SPY daily) | not runnable | the exact entry, exit and stop rules (paid report) |
| 16 | 3 lower highs | TradingMarkets (`tradingmarkets7835`) | 75% | +88% sum of trades | — | — | — | — | — | — | stored (SPY daily) | not runnable | the exact entry, exit and stop rules (paid report) |
| 17 | Swing pullback to 50 MA | Adam Khoo (`adamkhoo`) | 47% | +39.9R | — | — | — | — | — | — | stored (SPY daily) | not runnable | the exact entry, exit and stop rules (paid report) |
| 18 | Close under the 20-day Donchian low | Dillon Trades (`dillontrades`) | 48% | +91% sum of trades | — | — | — | — | — | — | stored (SPY daily) | not runnable | the exact exit and stop-loss rules (paid report) |
| 19 | Close beyond the 20-bar Donchian channel | TRADE AKR (`tradeakr`) | 44% | +107R | — | — | — | — | — | — | stored (BTC-USD daily) | not runnable | the exact exit and stop-loss rules (paid report) |
| 20 | Donchian channel | MarketClub (`marketclub`) | 38% | +54.6R | — | — | — | — | — | — | stored (BTC-USD daily) | not runnable | the exact entry, exit and stop rules (paid report) |
| 21 | Close back | TheJourneymanInvestor (`thejourneymaninvestor6087`) | 85% | +218% sum of trades | — | — | — | — | — | — | stored (SPY daily) | not runnable | the exact entry, exit and stop rules (paid report) |
| 22 | RSI pullback | Rayner Teo (`tradingwithrayner`) | 80% | profitable | — | — | — | — | — | — | stored (SPY daily) | not runnable | the RSI period and threshold, the exit and the stop-loss rules (paid report) |
| 23 | Double 7s | Ali Casey \| StatOasis (`statoasis`)<br>Shaun Overton (`shaunoverton`) | 74% | +199% sum of trades | — | — | — | — | — | — | stored (SPY daily) | not runnable | the exact entry, exit and stop rules (paid report) |
| 24 | Ichimoku | Learn To Trade Group (`learntotradeofficial`)<br>Kevin Cortese (`kevincortese7751`) | 32% | +79.5R | — | — | — | — | — | — | stored (BTC-USD 4-hour) | not runnable | the exact entry, exit and stop rules (paid report) |
| 25 | Turtle / Donchian | Trading Psychology Stick (`tradingpsychologystick`)<br>ThinkMarkets (`thinkmarketsglobal`)<br>Tradingade (`tradingadeofficial`)<br>Financial Strategist (`financialstrategist04`) | 44% | +108R | — | — | — | — | — | — | stored (BTC-USD daily) | not runnable | the exact entry, exit and stop rules (paid report) |

Tests we could not compare: all 25. Each row says what is missing; in every case the exact entry, exit and stop settings sit in litmustrade's paid report. If Just wants a true comparison, the options are a paid report (not done: no paid spend), or a public rule statement from the creator's own video or post that we can quote and test as our own claim.

## Proof channels not in our lists (0)

None. All 30 Proof channels are now candidates, a skipped entry or a written source.

## Weak edge channels not in our lists (81)

| Channel | Slug | Handle | Subscribers | Strategy label | Main test | Trades | Claimed win | Measured win | Versions profitable | Shared-test note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Patrick Boyle | `pboyle` | PBoyle | 1.4M | Sell in May | S&P 500 (SPY daily, 1993-2026) | 33 |  |  | 0 / 4 |  |
| 5paisa | `5paisa` | 5paisa | 1.1M | Camarilla | Nasdaq 100 5-min (16 years, 2010-2026) | 2858 |  | 47% | 6 / 6 | same test shared with 3 other channels |
| Tori Trades | `toritrades` | ToriTrades | 739K | Trend line break | Gold (2021-26) | 176 |  | 44% | 14 / 18 |  |
| Jeffrey Benson Forex | `jeffreybenson` | JeffreyBenson | 616K | 4-hour | EURUSD 4-hour (2015-2026) | 619 |  | 31% | 4 / 4 |  |
| TradingView | `tradingview` | TradingView | 416K | Parabolic SAR flip on the side of the 50 EMA | Bitcoin 4-hour (2017-2026) | 850 |  | 40% | 5 / 5 |  |
| Pravin Khetan | `pravinkhetan` | PravinKhetan | 384K | First 30-minute candle high/low | S&P 500 1-min (16 years, 2010-2026) | 4008 |  | 42% | 0 / 8 | same test shared with 1 other channel |
| Bitcoin University | `bitcoin_university` | Bitcoin_University | 276K | Long Bitcoin while the 50-day MA… | Bitcoin daily (2021-26) | 5 |  | 60% | 2 / 7 |  |
| Transparent Fx Academy | `transparent_fx_academy` | transparent_fx_academy | 171K | Gold 5-min | Gold 5-min (2021-26) | 118 |  | 58% | 7 / 8 |  |
| Technical Analysis Institute | `technicalanalysisinstitute` | TechnicalAnalysisInstitute | 115K | Ichimoku lagging line crosses Span B | S&P 500 (SPY daily, 1993-2026) | 266 |  | 18% | 2 / 2 |  |
| TradeOS | `tradeos_ai` | TradeOS_AI | 106K | ATR | Bitcoin 4-hour (2017-2026) | 194 |  | 46% | 6 / 6 |  |
| Philakone | `philakonecrypto` | philakonecrypto | 86K | Chandelier Exit | Bitcoin daily (2017-2026) | 47 |  |  | 4 / 5 |  |
| Analyse with Rajesh | `analyse_with_rajesh` | analyse_with_rajesh | 70K | Supertrend | Nifty 50 1-hour (11 years, 2015-2026) | 452 |  |  | 6 / 6 |  |
| LosingLoonies | `losingloonies` | LosingLoonies | 66K | MACD cross | S&P 500 (SPY daily, 1993-2026) | 55 | 86% | 53% | 18 / 18 |  |
| TrendSpider | `trendspider` | TrendSpider | 60K | Turtle System 2 | S&P 500 (SPY, 1993-2026) | 178 |  | 35% | 4 / 4 |  |
| Nathan Winklepleck, CFA | `nathanwinklepleckcfa` | NathanWinklepleckCFA | 60K | Dual momentum | SPY/EFA/AGG monthly (2004-2026) | 37 |  | 70% | 0 / 9 | same test shared with 2 other channels |
| Live Options Trading with JR | `liveoptionswithjr` | LiveOptionsWithJR | 59K | VIX… | S&P 500 (SPY daily, 2006-2026) | 86 | 100% | 83% | 18 / 18 |  |
| Treyding Stocks | `treydingstocks` | TreydingStocks | 59K | Long when the MACD histogram turns green | S&P 500 (SPY daily, 1993-2026) | 360 | 38% | 44% | 4 / 4 |  |
| Jay Awtani | `jayawtani` | JayAwtani | 50K | Camarilla | Nasdaq 100 5-min (16 years, 2010-2026) | 2858 |  | 47% | 6 / 6 | same test shared with 3 other channels |
| Moocharoo | `moocharoo` | Moocharoo | 50K | Moving-average cross | Bitcoin 4-hour (2017-2026) | 118 |  |  | 4 / 6 |  |
| ChaosTrader63 | `chaostrader63` | ChaosTrader63 | 47K | Kumo (cloud) breakout, Kijun stop and exit | Gold 1h (2021-2026) | 953 |  | 30% | 9 / 12 |  |
| Ahead of the Trade | `aheadofthetrade` | AheadoftheTrade | 44K | Bollinger re-entry | Nasdaq 100 (QQQ daily, 1999-2026) | 110 | 51% | 29% | 7 / 8 |  |
| Quantopian | `quantopianvideos` | Quantopianvideos | 41K | Dual momentum | SPY/EFA/AGG monthly (2004-2026) | 37 |  | 70% | 0 / 9 | same test shared with 2 other channels |
| Himanshu Arora | `himanshuaroratrader` | HimanshuAroraTrader | 38K | EMA 50… | S&P 500 (SPY daily, 1993-2026) | 16 |  | 62% | 8 / 8 |  |
| Funded Trading Plus | `fundedtradingplus` | fundedtradingplus | 38K | 20-bar breakout in the direction of the 4-hour | Bitcoin 1-hour (2017-2026) | 832 |  | 39% | 5 / 5 |  |
| TraderPOV | `traderpov` | traderpov | 37K | Inside bar | Gold 4-hour (2015-2026) | 1045 |  | 36% | 4 / 5 |  |
| Jacob Amaral | `jacobamaral` | jacobamaral | 34K | Z-score | S&P 500 (SPY daily, 1993-2026) | 298 |  | 70% | 9 / 9 |  |
| On-Chain Mind | `onchainmind` | OnChainMind | 32K | Bitcoin weekly | Bitcoin weekly (2017-2026) | 272 |  |  | 3 / 3 | same test shared with 1 other channel |
| NeoTrader | `neotrader` | NeoTrader | 29K | Camarilla | Nasdaq 100 5-min (16 years, 2010-2026) | 2858 |  | 47% | 6 / 6 | same test shared with 3 other channels |
| WealthLab | `wealthlab` | WealthLab | 25K | Monthly rotation | ETFs EEM/EWJ/QQQ/TLT monthly (2003-2026) | 113 |  | 62% | 3 / 8 |  |
| Peak Trading Research | `peaktradingresearch` | PeakTradingResearch | 24K | Bollinger | Bitcoin 1-hour (2017-2026) | 764 |  | 32% | 4 / 4 | same test shared with 3 other channels |
| ATJ Research | `atjtraders618` | ATJTraders618 | 22K | Long Bitcoin while price… | Bitcoin daily (2021-26) | 24 |  | 21% | 2 / 7 |  |
| Profitunity | `profitunity` | Profitunity | 22K | Bill Williams | Bitcoin 4-hour (2017-2026) | 687 |  | 30% | 4 / 4 |  |
| Sacco Financial | `saccofinancial` | saccofinancial | 22K | Buy at the close | Nasdaq 100 (QQQ daily, 1999-2026) | 6959 |  | 55% | 4 / 5 | same test shared with 1 other channel |
| Janardhan Dhiman Official | `janardhandhimanofficial` | JanardhanDhimanOfficial | 22K | Close… | S&P 500 (SPY daily, 1993-2026) | 61 | 100% | 41% | 27 / 27 |  |
| Trading Learner | `trading_learner` | trading_Learner | 16K | First 30-minute candle high/low | S&P 500 1-min (16 years, 2010-2026) | 4008 |  | 42% | 0 / 8 | same test shared with 1 other channel |
| Wealthspace | `wealthspace` | wealthspace | 15K | Turtle System 1 | S&P 500 (SPY daily, 1993-2026) | 359 |  | 38% | 4 / 4 |  |
| Quant Tactics | `quanttactics` | QuantTactics | 12K | 50/200 SMA golden cross | Bitcoin 4h (2021-26) | 38 |  | 34% | 12 / 12 |  |
| StrategyQuant | `strategyquant` | StrategyQuant | 12K | Buy an open 2% under yesterday's low | Nasdaq 100 (QQQ daily, 1999-2026) | 46 |  | 61% | 10 / 12 |  |
| Crypto Goos | `cryptogooss` | CryptoGooss | 11K | Buy Bitcoin 500 days before each halving | Bitcoin daily (2017-2026) | 6 |  |  | 3 / 3 |  |
| DaveASXWatch | `daveasxwatch` | DaveASXWatch | 7K | Sell in May | S&P 500 (SPY daily, 1993-2026) | 33 |  |  | 0 / 4 | same test shared with 1 other channel |
| The Forex Geek | `forexgeek` | forexgeek | 6K | Bollinger | Bitcoin 1-hour (2017-2026) | 764 |  | 32% | 4 / 4 | same test shared with 3 other channels |
| Trading Edge by PhonePe Invest | `tradingedgebyphonepeinvest` | TradingEdgebyPhonePeInvest | 5K | 15-min | Bank Nifty 15-min (11 years, 2015-2026) | 548 |  | 50% | 8 / 8 |  |
| Steady Money | `steadymoneyinvesting` | SteadyMoneyInvesting | 5K | VIX… | S&P 500 (SPY daily, 1993-2026) | 28 |  | 93% | 12 / 12 |  |
| The Crypto Funda | `thecryptofunda` | TheCryptoFunda | 5K | 50/200 golden cross on Bitcoin | Bitcoin 1-hour (2021-2026) | 160 |  | 28% | 7 / 8 |  |
| Power Cycle Trading | `powercycletrading` | PowerCycleTrading | 4K | Gold seasonality | Gold daily (2015-2026) | 12 |  |  | 0 / 3 | same test shared with 2 other channels |
| Bonsai Trading | `iamgrxxt` | IamGrxxt | 4K | Moving-average cross | Bitcoin 4-hour (2017-2026) | 890 |  |  | 4 / 6 |  |
| LiberatedStockTrader | `liberatedstocktrader` | LiberatedStockTrader | 4K | Hold above the 200-day average, cash… | S&P 500 (SPY, 1993-2026) | 111 | 29% | 23% | 0 / 10 |  |
| factorlab | `factorlab_in` | factorlab_in | 4K | Hold the index… | S&P 500 (SPY daily, 1993-2026) | 128 |  |  | 5 / 5 |  |
| Quantpedia | `quantpedia` | Quantpedia | 4K | Dual momentum gold vs Bitcoin | Gold vs Bitcoin weekly rotation (2017-2026) | 69 |  |  | 4 / 4 |  |
| Eddy Pips Trading | `eddypipstrading` | EddyPipsTrading | 4K | Justin Chuk ORB | Nasdaq / MNQ 1-minute (May 2019-Sep 2026) | 805 | 56% | 54% | 12 / 12 |  |
| Just The Data | `justthedata` | justthedata | 3K | Sell in May | S&P 500 (SPY daily, 1993-2026) | 33 |  |  | 0 / 4 | same test shared with 1 other channel |
| The Pivot Trade | `thepivottrade` | ThePivotTrade | 3K | Camarilla | Nasdaq 100 5-min (16 years, 2010-2026) | 2858 |  | 47% | 6 / 6 | same test shared with 3 other channels |
| CoinEx Global | `coinexofficial` | CoinExOfficial | 3K | Turtle-style | Bitcoin daily (2017-2026) | 43 |  | 40% | 5 / 5 |  |
| Colm Murphy | `colm_utm` | Colm_UTM | 2K | Stochastic trend cross | Bitcoin 4-hour (2017-2026) | 366 | 89% | 30% | 12 / 12 |  |
| Work. Save. Bitcoin | `worksavebitcoin` | WorkSaveBitcoin | 2K | Bitcoin weekly | Bitcoin weekly (2017-2026) | 272 |  |  | 3 / 3 | same test shared with 1 other channel |
| Modestreturns | `modestreturns-bf4jg` | Modestreturns-bf4jg | 1K | Bitcoin weekly | Bitcoin weekly (2017-2026) | 84 |  |  | 1 / 3 |  |
| Trading Logic | `tradinglogicforex` | TradingLogicForex | 1K | EMA 105/140 cross taken only | Bitcoin 4-hour (2017-2026) | 62 |  | 19% | 5 / 5 |  |
| Eligible Economist | `eligibleeconomist` | eligibleeconomist | 1K | Bollinger | Bitcoin 1-hour (2017-2026) | 764 |  | 32% | 4 / 4 | same test shared with 3 other channels |
| Algotrader Martin | `algotradermartin-yg8sb` | algotradermartin-yg8sb | 682 | EMA 14… | Bitcoin daily (2017-2026) | 31 |  | 48% | 4 / 4 |  |
| MetaDuro | `metaduro` | metaduro | 670 | RSI momentum | Bitcoin daily (2017-2026) | 190 |  |  | 2 / 4 |  |
| GeneZ Finance | `genez.finance` | GeneZ.finance | 666 | 1-year ROC two days | Nasdaq 100 (QQQ daily, 1999-2026) | 75 |  | 32% | 16 / 16 |  |
| AlgoCloud | `algocloud` | AlgoCloud | 561 | Santa Claus rally | S&P 500 (SPY daily, 1993-2026) | 33 | 76% | 61% | 6 / 6 |  |
| Dr.Trader | `drtrader` | DrTrader | 287 | Ichimoku | Bitcoin daily (2017-2026) | 35 |  | 37% | 5 / 5 |  |
| TradeCraft | `tradingcraft98` | Tradingcraft98 | 146 | Stochastic K/D cross out of 20/80 | Gold 1-hour (2015-2026) | 62 |  | 42% | 4 / 4 |  |
| Trading Master | `trading_mastering` | trading_mastering | 133 | Price outside a same-colour Ichimoku cloud | Bitcoin 4-hour (2017-2026) | 424 |  | 37% | 3 / 3 |  |
| Flipside Finance | `flipside-finance` | flipside-finance | 124 | Moving-average cross | Bitcoin daily (2017-2026) | 146 |  |  | 4 / 6 |  |
| Kestutis Balciunas | `kestutisdigital` | KestutisDigital | 115 | Bollinger | Bitcoin 1-hour (2017-2026) | 764 |  | 32% | 4 / 4 | same test shared with 3 other channels |
| Moon The Train \| MT4 MT5 Indicators | `moonthetrain` | moonthetrain | 101 | Supertrend | Gold 4-hour (2015-2026) | 473 |  | 41% | 9 / 9 |  |
| SoloQuantTrader | `soloquanttrader` | SoloQuantTrader | 85 | NR7 + close above yesterday's high, 3x ATR | S&P 500 (SPY daily, 1993-2026) | 249 |  | 61% | 16 / 18 |  |
| Trade Technical | `tradetechnical007` | tradetechnical007 | 48 | Hull MA turns up | Bitcoin daily (2017-2026) | 76 |  |  | 2 / 4 |  |
| The Honest Backtest | `thehonestbacktest` | thehonestbacktest | 33 | Dual momentum | SPY/EFA/AGG monthly (2004-2026) | 37 |  | 70% | 0 / 9 | same test shared with 2 other channels |
| Roman - AlgoTrading Strategies | `algotradingstrategies` | AlgoTradingStrategies | 27 | Bitcoin daily | Bitcoin daily (2017-2026) | 79 |  |  | 12 / 12 |  |
| DanioX Academy | `danioxofficial` | danioxofficial | 22 | Daily close | Bitcoin daily (2017-2026) | 42 |  | 55% | 3 / 3 |  |
| Sort Finance | `sort_finance` | sort_finance | 21 | Turtle breakout | Ethereum daily (2018-2026) | 46 |  |  | 5 / 5 |  |
| Alpha Unpacked | `alphaunpacked` | AlphaUnpacked | 12 | EMA 17 crosses EMA 65 | Bitcoin 1-hour (2017-2026) | 1370 |  | 26% | 4 / 4 |  |
| Sigma Finance | `sigmafinace-c2d` | SigmaFinace-c2d | 11 | Buy the close | S&P 500 (SPY daily, 1993-2026) | 8501 |  | 55% | 2 / 3 | same test shared with 1 other channel |
| The Honest Quant | `honestquant` | HonestQuant | 10 | RSI14… | S&P 500 (SPY daily, 1993-2026) | 476 |  | 28% | 9 / 9 |  |
| Algo Trading Bots Lab | `algotradingbotslab` | algotradingbotslab | 10 | MACD line crosses zero | Bitcoin 4-hour (2017-2026) | 650 |  | 30% | 9 / 9 |  |
| Strategy Court | `strategycourt` | StrategyCourt | 7 | SMA 20… | Nasdaq 100 (QQQ daily, 2000-2026) | 66 |  | 53% | 6 / 6 |  |
| AvalonQuant | `avalonquant` | avalonquant | 3 | Every Sunday hold | 6 coins (BTC, ETH, SOL, XRP, BNB, DOGE) daily 2018-2026 | 353 |  |  | 3 / 3 |  |
| Trading Vox | `tradingvox` | TradingVox | 2 | 20 EMA pullback | S&P 500 (SPY daily, 1993-2026) | 565 |  | 38% | 16 / 18 |  |

## Honest limits

- **Verdicts are theirs, not ours.** We copy their labels (Proof, Weak edge, Breakeven, Didn't hold up, Too few trades) from the public pages. They are a starting point for which channels to test next, not a score for our site.
- **Their rules are locked.** The free pages show the claim quote, markets, trades, win rates, after-cost result, versions profitable and verdict. The exact entry, exit, stop and filter settings are behind their paid Pro plan. We did not buy or touch any paid plan, so we cannot check how they coded a rule.
- **Their markets:** the test rows in our snapshot cover US indexes (506 rows), Gold (405 rows), Bitcoin/crypto (379 rows), Forex (183 rows), India indexes (174 rows), Stock baskets (47 rows), Other mixes/indexes (for example DAX, ETF mixes) (18 rows). Their markets are forex, gold, bitcoin and US indexes; the pages also test India indexes (Nifty 50, Bank Nifty) and stock baskets, and many channels are tested on gold, BTC or short windows (for example 6 or 12 months), not only on US stock indexes.
- **Their costs and method:** their pages state a flat cost per trade (for example 0.04% round trip on SPY/QQQ), nearby-version checks and a random-entry control. We did not change any of our thresholds, caps, costs or scoring, and their cost model differs from ours.
- **Coverage is one rule per channel in most cases.** Their pages say how many videos they read (for example '10 of 786 videos read'); the verdict is for the tested rule, not for the whole channel. Some tests are shared with other channels (100 channels carry a shared-test note); a shared test is not an independent check of that channel.
- **Snapshot, not live.** Numbers are as fetched on 2026-12-31 and can change on their site. Missing numbers are left blank wherever a page did not state them.
