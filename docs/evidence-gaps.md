# What would change the list

Read-only evidence-gap report for Part 1. Every number below is read from stored files: `data/claims/index.jsonl`, `specs/` + `data/backtest/summary.json`, `docs/strategies/*.md`, `data/scorecards/index.json`, `data/youtube/` manifests and `config/claims_sources.yaml`. This report does not edit the pipeline, run a backtest, fetch data, change a label, threshold, fee, cost, cap or N.

## Summary

| Measure | Value |
| --- | ---: |
| Tracked channels in this report (canonical, merged aliases) | 41 |
| Main list channels | 8 |
| Main list channels with black label | 7 |
| Too little evidence channels | 33 |
| Extracted claims (tracked channels) | 24335 |
| Testable claims extracted | 911 |
| Claims with a rule card (markdown cards) | 492 |
| Rule cards that produced a counted tested result | 140 |
| Blocked rule cards (markdown cards) | 289 |
| Blocked specs (all blocked rule units) | 290 |
| Blocked specs without a markdown card page | 1 |
| Channels with 2 counted rules (1 rule short of 3) | 8 |
| Channels with 1 counted rule (2 rules short) | 4 |
| Channels with 0 counted rules (3 rules short) | 21 |

`data/youtube/sources.yaml` has 30 `tracked: true` channels and `data/scorecards/creator_rank.csv` has 41 rows (8 main + 33 Too little evidence). The files show 43 name labels only because `投机实验室 (Speculation Lab)` in the source list is the same channel as `投机实验室` in the ranking (same id `UCjQfmtuNPsHXVMhK74hFpog`); `老冯交易 | Laofeng Trading` in forward/claim rows is also the same id as `Laofeng Trading`. `罗尼交易指南` has two id strings in the files and is matched by name. This report merges those aliases so each real tracked channel is one row; no channel is dropped.

**8 channels are 1 counted rule from 3** (2 counted rules): Financial Wisdom, LiberatedStockTrader, Rayner Teo, Project Trade, Algorithmic Trading With Jeff Swanson, Critical Trading, Pursuit of Edge, Jonee de Leon.

## Claim-pool pass (2026-12-31)

Screened the **477** testable claims with no rule card or spec against stored claim text only (testable total **854**). **1** stated a complete executable rule, became **1** spec, and ran through the normal claims batch runner at 5 bp and 2 bp; **476** claims were left out. No parameter was guessed.

**Work order:** 已泰 (7 claims; closest to the 3-counted gate among channels with no-card claims (1 counted, 2 away)); 投机实验室 (434 claims; largest no-card pool; already above the gate at 28 counted rules); Algomatic Trading Database (20 claims; main-list channel with 20 no-card claims; above the gate); 罗尼交易指南 (13 claims; main-list channel with 13 no-card claims; above the gate); 投机实验室 (Speculation Lab) (3 claims; same channel id as 投机实验室; no separate gate).

| Testable claims with no card/spec, by channel | Claims |
| --- | ---: |
| 投机实验室 | 434 |
| Algomatic Trading Database | 20 |
| 罗尼交易指南 | 13 |
| 已泰 | 7 |
| 投机实验室 (Speculation Lab) | 3 |
| **Total** | **477** |

| Left-out reason | Claims |
| --- | ---: |
| Already represented by an existing same-source tested rule | 226 |
| Not a complete executable rule on second read | 210 |
| Stated asset or timeframe price series is not stored | 40 |
| **Total left out** | **476** |

Only **e5a30d4755130bf1** (投机实验室 BTC-USD 1d short; entry `prev_close_break`, exit `prev_close_exit(lookback=1)`, stop and target `none`) became a spec. It produced **1 new counted rule** at both cost levels. Channel gain: **投机实验室 (28 -> 29 counted rules, +1)**. Channels that reached 3 counted rules: **none**. Gate distance is unchanged: **8** channels are 1 counted rule short (2 counted) and **3** are 2 short (1 counted).

| New results | 5 bp | 2 bp |
| --- | ---: | ---: |
| Specs done | 1 | 1 |
| New counted rules | 1 | 1 |
| Trades | 412 | 412 |
| Profit factor | 0.7474 | 0.7790 |
| Total return | -77.28% | -70.87% |
| Average return per trade | -27.37% | -21.37% |
| Max drawdown | 85.45% | 82.13% |
| New counted rules with PF > 1 | 0 of 1 | 0 of 1 |

No label, verdict threshold, band definition, fee, cost, cap or multiple-testing N was changed; `data/claims/` and `src/claims/` were not edited and no price data was re-fetched.

## One-field gap fill pass (2026-12-31)

Deterministic fills of the one missing field in 14 Too-little channels, using stored text only. Every fill keeps its exact quote, character span and span source in `field_sources[field]`; claim IDs stay unchanged. No rule card, spec, backtest, fetch or threshold change was made for a fill. Full per-claim evidence is in `data/claims/gap_fill_report.json`; every stored-text fill has its exact quote, source file and source line in `data/claims/gap_fill_review.md` (96 fills: 59 prior + 37 this pass).

### Original 674-claim target (two passes)

Original target: **674** one-field-short claims. Filled across the two passes: **93** (59 prior + 34 this pass); **581** remain unfilled.

| Field | Original 674 filled | Prior pass | This pass (original 674) | This pass (12 newer claims) |
| --- | ---: | ---: | ---: | ---: |
| timeframe | 62 | 52 | 10 | 3 |
| assets | 28 | 7 | 21 | 0 |
| stop_rule | 1 | 0 | 1 | 0 |
| target_rule | 1 | 0 | 1 | 0 |
| exit_rule | 1 | 0 | 1 | 0 |
| **Total** | **93** | **59** | **34** | **3** |

### This pass (current 627 one-field-short claims)

**Testable claims (all tracked channels): 911 -> 911** (+0 this pass; the prior pass added 7, taking 847 -> 854); extracted claims stay **24335**. Current pass scope: **627** one-field-short claims in these 14 channels; filled **37**; one-field-short left **590** (581 original unfilled + 9 newer).

| Missing field group (schema names) | Before | Filled | Became testable | One-field-short after |
| --- | ---: | ---: | ---: | ---: |
| timeframe | 255 | 13 | 0 | 242 |
| assets | 227 | 21 | 0 | 206 |
| exit_rule, stop_rule, target_rule | 145 | 3 | 0 | 142 |
| **Total** | **627** | **37** | **0** | **590** |

| Field filled (this pass) | Fills |
| --- | ---: |
| timeframe | 13 |
| assets | 21 |
| stop_rule | 1 |
| target_rule | 1 |
| exit_rule | 1 |

| Channel | Before one-field-short | Filled | Became testable | Unfilled after |
| --- | ---: | ---: | ---: | ---: |
| The Algorithmic Advantage | 20 | 0 | 0 | 20 |
| 已泰 | 157 | 0 | 0 | 157 |
| Laofeng Trading | 38 | 10 | 0 | 28 |
| Financial Wisdom | 16 | 3 | 0 | 13 |
| The Inner Circle Trader | 304 | 8 | 0 | 296 |
| HangukQuant Research | 3 | 0 | 0 | 3 |
| Swing Trading and Coffee | 17 | 0 | 0 | 17 |
| Trade with Pat | 12 | 0 | 0 | 12 |
| Day Trading Geek | 47 | 16 | 0 | 31 |
| Simple Swing Trading | 2 | 0 | 0 | 2 |
| 交易倫 - AT | 1 | 0 | 0 | 1 |
| 美股大数据 | 6 | 0 | 0 | 6 |
| Data Trader | 3 | 0 | 0 | 3 |
| 罗尼的图表 | 1 | 0 | 0 | 1 |

Unfilled rule reasons (590 claims with no safe fill): `no_timeframe_stated` 236, `no_asset_stated` 199, `no_exit_or_stop_stated` 139, `ambiguous_asset` 7, `ambiguous_timeframe` 6, `ambiguous_exit_or_stop` 3.

## Missing engine-block pass (2026-12-31)

Of the **56** specs in the `Missing engine block or indicator definition` group, **11** specs are now runnable and ran through the normal claims batch runner at 5 bp and 2 bp (11 done). They produced **6 new counted results** at both cost levels. Channels that gained a counted rule: **Quantified Strategies (44 -> 50 counted rules, +6)**.

Blocks and the Choppiness Index indicator were added in the normal engine, with definitions and no-look-ahead notes in `docs/backtest-methods.md` and tests in `tests/test_backtest_missing_blocks.py`. One block group (1f566cb1bc01b34c (Quantified Strategies): stored exit, stop or target (stored exit_rule belongs to a different Monday-close strategy)) now has its missing indicator but stays blocked because no exit/stop is stated; **44** specs in **26** groups remain blocked because they need a value, definition or pattern the stored creator text does not state (the per-group needs are listed in `docs/backtest-methods.md`). No parameter was guessed.

| New results | 5 bp | 2 bp |
| --- | ---: | ---: |
| Specs done | 11 | 11 |
| New counted rules | 6 | 6 |
| Trades across new counted rules | 7065 | 7065 |
| New counted rules with PF > 1 | 3 of 6 | 3 of 6 |
| Median PF of new counted rules | 1.7318 | 1.9513 |
| Trades across all 11 new specs | 18252 | 18252 |
| New specs with PF > 1 | 5 of 11 | 5 of 11 |

No label, verdict threshold, band definition, fee, cost, cap or multiple-testing N formula was changed.

## Counts for every tracked channel

A **rule card** is a markdown page in `docs/strategies/` with a matching spec. **Counted tested results** are the scorecard's counted rules (done, at least 20 trades and not a duplicate). **Blocked rule cards** count markdown cards whose spec is blocked; **blocked specs** also include the blocked specs that have no markdown card page yet. Distance is `max(0, 3 - counted tested results)`.

| Channel | Gate | Label | Extracted claims | Testable claims | Claims with rule card | Counted tested results | Blocked rule cards | Blocked specs | Partly testable (one field short) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ali Casey \| StatOasis | Main | gray | 4 | 4 | 4 | 4 | 0 | 0 | 0 |
| PyQuant News | Main | black | 965 | 28 | 28 | 9 | 3 | 3 | 134 |
| Quantified Strategies | Main | black | 1223 | 135 | 136 | 50 | 59 | 59 | 219 |
| Financial Wisdom | Too little evidence | gray | 813 | 10 | 8 | 2 | 6 | 6 | 41 |
| LiberatedStockTrader | Too little evidence | gray | 2 | 2 | 2 | 2 | 0 | 0 | 0 |
| Rayner Teo | Too little evidence | gray | 2 | 2 | 2 | 2 | 0 | 0 | 0 |
| Project Trade | Too little evidence | gray | 2 | 2 | 2 | 2 | 0 | 0 | 0 |
| 美股大数据 | Too little evidence | gray | 88 | 0 | 0 | 0 | 0 | 0 | 10 |
| Algorithmic Trading With Jeff Swanson | Too little evidence | gray | 2 | 2 | 2 | 2 | 0 | 0 | 0 |
| Critical Trading | Too little evidence | gray | 2 | 2 | 2 | 2 | 0 | 0 | 0 |
| 投机实验室 | Main | black | 1916 | 557 | 172 | 38 | 122 | 122 | 154 |
| Algomatic Trading Database | Main | black | 409 | 34 | 14 | 5 | 8 | 8 | 25 |
| Day Trading Geek | Too little evidence | gray | 1829 | 7 | 5 | 0 | 5 | 5 | 115 |
| 已泰 | Main | black | 2959 | 9 | 8 | 3 | 5 | 5 | 163 |
| Pursuit of Edge | Too little evidence | gray | 2 | 2 | 2 | 2 | 0 | 0 | 0 |
| The Rumers | Main | black | 1866 | 45 | 48 | 8 | 35 | 36 | 218 |
| The Algorithmic Advantage | Too little evidence | gray | 360 | 2 | 2 | 1 | 0 | 0 | 20 |
| Jonee de Leon | Too little evidence | gray | 2 | 2 | 2 | 2 | 0 | 0 | 0 |
| Whitman Trading | Too little evidence | gray | 300 | 6 | 6 | 1 | 5 | 5 | 24 |
| Trading to Freedom | Too little evidence | gray | 1 | 1 | 1 | 1 | 0 | 0 | 0 |
| 罗尼交易指南 | Main | black | 649 | 31 | 20 | 3 | 16 | 16 | 190 |
| 美投讲美股 | Too little evidence | gray | 1796 | 0 | 0 | 0 | 0 | 0 | 25 |
| 老冯交易 \| Laofeng Trading | Too little evidence | gray | 1043 | 22 | 19 | 0 | 19 | 19 | 150 |
| Trade with Pat | Too little evidence | gray | 1279 | 3 | 3 | 0 | 3 | 3 | 89 |
| Darthh/NasdaqBacktests | Too little evidence | gray | 0 | 0 | 1 | 1 | 0 | 0 | 0 |
| 布欧的量化日记 | Too little evidence | gray | 25 | 0 | 0 | 0 | 0 | 0 | 2 |
| The Inner Circle Trader | Too little evidence | gray | 2799 | 3 | 3 | 0 | 3 | 3 | 371 |
| Swing Trading and Coffee | Too little evidence | gray | 3027 | 0 | 0 | 0 | 0 | 0 | 191 |
| Data Trader | Too little evidence | gray | 236 | 0 | 0 | 0 | 0 | 0 | 3 |
| Simple Swing Trading | Too little evidence | gray | 322 | 0 | 0 | 0 | 0 | 0 | 9 |
| 罗尼的图表 | Too little evidence | gray | 15 | 0 | 0 | 0 | 0 | 0 | 1 |
| HangukQuant Research | Too little evidence | gray | 73 | 0 | 0 | 0 | 0 | 0 | 3 |
| Brooks Trading Course | Too little evidence | gray | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Money or Life 美股频道 | Too little evidence | gray | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 交易倫 - AT | Too little evidence | gray | 323 | 0 | 0 | 0 | 0 | 0 | 32 |
| ARK Invest | Too little evidence | gray | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| AI賦能:量化交易策略Lab(原財富自由大師的頻道) | Too little evidence | gray | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 美股投资网 | Too little evidence | gray | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| StockTalkwithJay美股 | Too little evidence | gray | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| XTrader猫姐美股 | Too little evidence | gray | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 牛顿师兄 | Too little evidence | gray | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **Total** | | | **24335** | **911** | **492** | **140** | **289** | **290** | **2189** |

Note: the repo has 493 specs on tracked channels: 201 done (of which 140 counted tested results), 2 no signal and 290 blocked. The 492 markdown rule cards split into done/blocked/no-signal; 289 blocked cards plus 1 blocked specs without a card page make the 290 blocked specs below.

## Blocked rule cards by reason

Reason groups use the headings and review wording already in `docs/backtest-status.md`. The count column includes every blocked spec on a tracked channel; the card column is the subset with a markdown rule card page.

| Reason group | Blocked specs | Blocked rule cards | Channels |
| --- | ---: | ---: | --- |
| Missing engine block or indicator definition | 60 | 60 | 投机实验室 (36); The Rumers (9); Algomatic Trading Database (6); Quantified Strategies (3); 罗尼交易指南 (3); Financial Wisdom (2); PyQuant News (1) |
| Ambiguous timeframe | 49 | 49 | 投机实验室 (13); 老冯交易 \| Laofeng Trading (13); The Rumers (12); Day Trading Geek (4); Financial Wisdom (3); The Inner Circle Trader (2); Trade with Pat (1); 罗尼交易指南 (1) |
| No executable entry action | 41 | 40 | 投机实验室 (18); 已泰 (5); The Rumers (4); Whitman Trading (4); Quantified Strategies (3); 罗尼交易指南 (3); Day Trading Geek (1); Financial Wisdom (1); Trade with Pat (1); 老冯交易 \| Laofeng Trading (1) |
| Mechanical rule missing a numeric threshold, period, stop or target | 30 | 30 | Quantified Strategies (23); 投机实验室 (4); Algomatic Trading Database (1); The Rumers (1); Whitman Trading (1) |
| Needs paid data | 29 | 29 | 投机实验室 (15); Quantified Strategies (13); PyQuant News (1) |
| Discretionary commentary, narrative, summary or portfolio example | 21 | 21 | Quantified Strategies (8); 投机实验室 (6); 罗尼交易指南 (6); Algomatic Trading Database (1) |
| Missing executable exit or target definition | 19 | 19 | 投机实验室 (8); Quantified Strategies (7); 罗尼交易指南 (3); The Rumers (1) |
| Missing asset or direction | 16 | 16 | 投机实验室 (9); 老冯交易 \| Laofeng Trading (3); Quantified Strategies (2); The Inner Circle Trader (1); The Rumers (1) |
| Missing scan-universe policy fields | 9 | 9 | 投机实验室 (6); The Rumers (3) |
| Stored data plus engine/rule value both missing | 8 | 8 | The Rumers (5); 投机实验室 (3) |
| No stored price data | 7 | 7 | 投机实验室 (4); 老冯交易 \| Laofeng Trading (2); Trade with Pat (1) |
| Buy-and-hold exit convention | 1 | 1 | PyQuant News (1) |
| **Total** | **290** | **289** | |

## Too little evidence: distance to 3 counted rules and cheapest step

Every Too little evidence channel needs at least one new creator statement: no channel can reach 3 from an existing engine exit or a stored data series alone. Existing engine blocks and stored series (named in the detail column) lower the work after the creator statement. `Owner decision` is marked only where the channel has paid/login-only sources and scan:false.

| Channel | Counted | Distance | Testable claims | Blocked specs | Cheapest step | Detail | Owner decision |
| --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| Financial Wisdom | 2 | 1 | 10 | 6 | Creator statement missing | 6 blocked spec(s) exist (up to 1 could become counted); 0 more creator rule(s) still needed; SMCI stored: 1d, 1h; MRVL stored: 1d, 1h, 5m; engine exit close_vs_ma_exit and stop percent_from_entry exist elsewhere; 41 partly-testable claim(s) are one field short; 813 extracted claims; 29 blog posts, 80 stored transcripts | No |
| LiberatedStockTrader | 2 | 1 | 2 | 0 | Creator statement missing | no blocked spec; need 1 new counted rule(s) from creator statements; 2 extracted claims; 0 blog posts, 0 stored transcripts | No |
| Rayner Teo | 2 | 1 | 2 | 0 | Creator statement missing | no blocked spec; need 1 new counted rule(s) from creator statements; 2 extracted claims; 0 blog posts, 0 stored transcripts | No |
| Project Trade | 2 | 1 | 2 | 0 | Creator statement missing | no blocked spec; need 1 new counted rule(s) from creator statements; 2 extracted claims; 0 blog posts, 0 stored transcripts | No |
| 美股大数据 | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 10 partly-testable claim(s) are one field short; 88 extracted claims; 62 blog posts, 20 stored transcripts | No |
| Algorithmic Trading With Jeff Swanson | 2 | 1 | 2 | 0 | Creator statement missing | no blocked spec; need 1 new counted rule(s) from creator statements; 2 extracted claims; 0 blog posts, 0 stored transcripts | No |
| Critical Trading | 2 | 1 | 2 | 0 | Creator statement missing | no blocked spec; need 1 new counted rule(s) from creator statements; 2 extracted claims; 0 blog posts, 0 stored transcripts | No |
| Day Trading Geek | 0 | 3 | 7 | 5 | Creator statement missing | 5 blocked spec(s) exist (up to 3 could become counted); 0 more creator rule(s) still needed; no stored series for BTC; no stored series for GOLD; BTC-USD stored: 1d, 15m, 1h, 1m, 4h, 5m; 115 partly-testable claim(s) are one field short; 1829 extracted claims; 15 blog posts, 110 stored transcripts | No |
| Pursuit of Edge | 2 | 1 | 2 | 0 | Creator statement missing | no blocked spec; need 1 new counted rule(s) from creator statements; 2 extracted claims; 0 blog posts, 0 stored transcripts | No |
| The Algorithmic Advantage | 1 | 2 | 2 | 0 | Creator statement missing | no blocked spec; need 2 new counted rule(s) from creator statements; 20 partly-testable claim(s) are one field short; 360 extracted claims; 90 blog posts, 0 stored transcripts | No |
| Jonee de Leon | 2 | 1 | 2 | 0 | Creator statement missing | no blocked spec; need 1 new counted rule(s) from creator statements; 2 extracted claims; 0 blog posts, 0 stored transcripts | No |
| Whitman Trading | 1 | 2 | 6 | 5 | Creator statement missing | 5 blocked spec(s) exist (up to 2 could become counted); 0 more creator rule(s) still needed; 24 partly-testable claim(s) are one field short; 300 extracted claims; 32 blog posts, 0 stored transcripts | No |
| Trading to Freedom | 1 | 2 | 1 | 0 | Creator statement missing | no blocked spec; need 2 new counted rule(s) from creator statements; 1 extracted claims; 0 blog posts, 0 stored transcripts | No |
| 美投讲美股 | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 25 partly-testable claim(s) are one field short; 1796 extracted claims; 1679 blog posts, 2 stored transcripts; paid/login-only source needs owner decision | Yes: paid/login source |
| 老冯交易 \| Laofeng Trading | 0 | 3 | 22 | 19 | Creator statement missing | 19 blocked spec(s) exist (up to 3 could become counted); 0 more creator rule(s) still needed; NQ stored: 1d, 15m, 1h, 1m, 5m; no stored series for GOLD; BKR stored: 1d, 1h; no stored series for MNQ; NQ 15m not stored; 150 partly-testable claim(s) are one field short; 1043 extracted claims; 34 blog posts, 98 stored transcripts | No |
| Trade with Pat | 0 | 3 | 3 | 3 | Creator statement missing | 3 blocked spec(s) exist (up to 3 could become counted); 0 more creator rule(s) still needed; no stored series for GOLD; EURAUD stored: 1d; 89 partly-testable claim(s) are one field short; 1279 extracted claims; 13 blog posts, 99 stored transcripts | No |
| Darthh/NasdaqBacktests | 1 | 2 | 0 | 0 | Creator statement missing | no blocked spec; need 2 new counted rule(s) from creator statements; 0 extracted claims; 0 blog posts, 0 stored transcripts | No |
| 布欧的量化日记 | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 2 partly-testable claim(s) are one field short; 25 extracted claims; 0 blog posts, 12 stored transcripts | No |
| The Inner Circle Trader | 0 | 3 | 3 | 3 | Creator statement missing | 3 blocked spec(s) exist (up to 3 could become counted); 0 more creator rule(s) still needed; NQ stored: 1d, 15m, 1h, 1m, 5m; QQQ stored: 1d, 1h, 1m, 5m; 371 partly-testable claim(s) are one field short; 2799 extracted claims; 0 blog posts, 153 stored transcripts | No |
| Swing Trading and Coffee | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 191 partly-testable claim(s) are one field short; 3027 extracted claims; 28 blog posts, 294 stored transcripts | No |
| Data Trader | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 3 partly-testable claim(s) are one field short; 236 extracted claims; 37 blog posts, 17 stored transcripts | No |
| Simple Swing Trading | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 9 partly-testable claim(s) are one field short; 322 extracted claims; 3 blog posts, 43 stored transcripts | No |
| 罗尼的图表 | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 1 partly-testable claim(s) are one field short; 15 extracted claims; 20 blog posts, 10 stored transcripts | No |
| HangukQuant Research | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 3 partly-testable claim(s) are one field short; 73 extracted claims; 154 blog posts, 0 stored transcripts | No |
| Brooks Trading Course | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 0 extracted claims; 14 blog posts, 197 stored transcripts | No |
| Money or Life 美股频道 | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 0 extracted claims; 0 blog posts, 53 stored transcripts; paid/login-only source needs owner decision | Yes: paid/login source |
| 交易倫 - AT | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 32 partly-testable claim(s) are one field short; 323 extracted claims; 0 blog posts, 30 stored transcripts | No |
| ARK Invest | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 0 extracted claims; 351 blog posts, 202 stored transcripts | No |
| AI賦能:量化交易策略Lab(原財富自由大師的頻道) | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 1 extracted claims; 0 blog posts, 1 stored transcripts | No |
| 美股投资网 | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 0 extracted claims; 59 blog posts, 170 stored transcripts | No |
| StockTalkwithJay美股 | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 0 extracted claims; 0 blog posts, 19 stored transcripts; paid/login-only source needs owner decision | Yes: paid/login source |
| XTrader猫姐美股 | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 0 extracted claims; 0 blog posts, 20 stored transcripts; paid/login-only source needs owner decision | Yes: paid/login source |
| 牛顿师兄 | 0 | 3 | 0 | 0 | Creator statement missing | no blocked spec; need 3 new counted rule(s) from creator statements; 0 extracted claims; 0 blog posts, 13 stored transcripts; paid/login-only source needs owner decision | Yes: paid/login source |

## Ranked work list: 10 steps that unlock the most channels for the least work

Steps are ordered by number of channels moved, then by the smaller evidence distance. Several steps overlap by design: the first four move groups of channels cheaply; the last steps name the concrete single-channel work for the closest channels.

| Rank | Step | Channels moved | Count | Files / data needed | Detail |
| ---: | --- | --- | ---: | --- | --- |
| 1 | Fill the one missing field in near-complete claims from stored text | The Inner Circle Trader, Swing Trading and Coffee, 老冯交易 \| Laofeng Trading, Day Trading Geek, Trade with Pat, Financial Wisdom, 交易倫 - AT, 美投讲美股, Whitman Trading, The Algorithmic Advantage, 美股大数据, Simple Swing Trading, Data Trader, HangukQuant Research, 布欧的量化日记, 罗尼的图表 | 16 | data/claims/index.jsonl; data/youtube/transcripts/<channel_id>/*.jsonl; data/blog/<slug>/*.md | 1086 partly-testable claims are missing only exit/stop, timeframe or asset; each needs the creator statement. No new data fetch. |
| 2 | Manual complete-rule pass on scanned channels with extracted claims but 0 testable claims | 美股大数据, 美投讲美股, 布欧的量化日记, Swing Trading and Coffee, Data Trader, Simple Swing Trading, 罗尼的图表, HangukQuant Research, 交易倫 - AT, AI賦能:量化交易策略Lab(原財富自由大師的頻道) | 10 | data/claims/index.jsonl; data/youtube/transcripts/<channel_id>/*.jsonl; data/blog/<slug>/*.md | 5906 extracted claims; read the stored text and write only rules the creator states completely. |
| 3 | Enable claim scan for stored-text channels with scan:false in config/claims_sources.yaml | 美投讲美股, Brooks Trading Course, Money or Life 美股频道, ARK Invest, 美股投资网, StockTalkwithJay美股, XTrader猫姐美股, 牛顿师兄 | 8 | config/claims_sources.yaml; data/youtube/transcripts/<channel_id>/*.jsonl; data/blog/<slug>/*.md | Stored text already exists; this is a scan switch plus a claims extraction run, not a new data fetch. It can still yield 0 complete rules because several are commentary. |
| 4 | Unblock the existing blocked specs on Too-little channels | Day Trading Geek, Financial Wisdom, The Inner Circle Trader, Trade with Pat, Whitman Trading, 老冯交易 \| Laofeng Trading | 6 | specs/0ba727da62cb92f9.yaml; specs/0f0f8d704fb696bc.yaml; specs/2c17b7a89f8ed380.yaml; specs/2ca45b3143b693a1.yaml; specs/2ec73513c109ea46.yaml; specs/3171af8341ac5775.yaml; specs/37928231ea8b888e.yaml; specs/37a2ea9144ff6548.yaml; specs/42e1b1105fc17672.yaml; specs/4920e3d07cd19746.yaml; specs/4c0be4a928b9bb34.yaml; specs/4d536552500607b8.yaml; specs/510c713562a21104.yaml; specs/533fa367dd50fe3b.yaml; specs/544f2c38102b6f58.yaml; specs/580589a7dfcb1b44.yaml; specs/6beaea560919c782.yaml; specs/6c61610bffd2121e.yaml; specs/6d8bb8a4d5cf0109.yaml; specs/73e9d41f62ddd389.yaml; specs/770726ef600ab7de.yaml; specs/775eef2485eeb021.yaml; specs/77837c5e126a35ad.yaml; specs/826b9a33aa85df4e.yaml; specs/90fbaed092b7802b.yaml; specs/98adfb1cbd2c928e.yaml; specs/aaa1f0e18e509eea.yaml; specs/bb3d1c271f3911e0.yaml; specs/bda1be408b6151e0.yaml; specs/c1b5c8050ffccf71.yaml; specs/c3093ac385b572ba.yaml; specs/c8e3d1cc74e58dc5.yaml; specs/c9a1ebcb3045e4bb.yaml; specs/d02f64501b55b2fe.yaml; specs/d8dd784c8ae481b7.yaml; specs/d96b4e5e2f595a15.yaml; specs/e442e7d861177b45.yaml; specs/e709f68e8e940c50.yaml; specs/e93f094601278f32.yaml; specs/fb8c15a17904ee0f.yaml; specs/fee8ae8a0b51d4f0.yaml; data/claims/index.jsonl; data/backtest/summary.json; data/daily/ticker=MRVL/part.parquet; data/intraday/interval=1m/symbol=NQ/part.parquet | 41 blocked specs across 6 channels. Financial Wisdom can reuse existing engine blocks close_vs_ma_exit and percent_from_entry and stored MRVL 1d; the rest need the missing creator entry/timeframe statement. Missing series: 5m MRVL, EUR/AUD daily, NQ 15m. |
| 5 | Owner decision: use paid/login-only sources or keep these channels unranked | 美投讲美股, Money or Life 美股频道, StockTalkwithJay美股, XTrader猫姐美股, 牛顿师兄 | 5 | data/youtube/sources.yaml; config/claims_sources.yaml | These channels have no free fetchable source and scan:false; paid or login access needs owner approval before any future fetch. |
| 6 | Store the three series named by blocked Too-little specs: 5m MRVL, EUR/AUD daily, NQ 15m | Financial Wisdom, The Inner Circle Trader, Trade with Pat | 3 | data/intraday/interval=5m/symbol=MRVL/part.parquet; data/daily/ticker=EURAUD/part.parquet; data/intraday/interval=15m/symbol=NQ/part.parquet | These series are not stored (NQ 1m and MRVL 1d are stored; EURUSD daily is stored, not EUR/AUD). No new fetch was done in this read-only piece. |
| 7 | Add 2 counted rules for The Algorithmic Advantage from the 1 counted rule | The Algorithmic Advantage | 1 | data/claims/index.jsonl; data/backtest/summary.json | currently 1 counted; distance 2; 20 one-field-short claim(s); 90 blog posts and 0 stored transcripts |
| 8 | Get creator timeframe and entry statements for the 3 blocked NQ specs | The Inner Circle Trader | 1 | data/claims/index.jsonl; data/backtest/summary.json; specs/580589a7dfcb1b44.yaml; specs/73e9d41f62ddd389.yaml; specs/775eef2485eeb021.yaml | currently 0 counted; distance 3; 3 blocked spec(s); 371 one-field-short claim(s); 0 blog posts and 153 stored transcripts |
| 9 | Unblock Financial Wisdom's 2 blocked specs with reusable engine exit/stop and stored MRVL 1d, then add 1 rule | Financial Wisdom | 1 | data/claims/index.jsonl; data/backtest/summary.json; specs/3171af8341ac5775.yaml; specs/6beaea560919c782.yaml; specs/6d8bb8a4d5cf0109.yaml; specs/aaa1f0e18e509eea.yaml; specs/bda1be408b6151e0.yaml; specs/fb8c15a17904ee0f.yaml | currently 2 counted; distance 1; 6 blocked spec(s); 41 one-field-short claim(s); 29 blog posts and 80 stored transcripts |
| 10 | Unblock 已泰's 5 blocked specs (3 counted rules already) | 已泰 | 1 | data/claims/index.jsonl; data/backtest/summary.json | currently 3 counted; distance 0; 5 blocked spec(s); 163 one-field-short claim(s); 380 blog posts and 60 stored transcripts |

## What is needed from Just

- Decide whether the 8 stored-text channels with `scan: false` should have claim scanning enabled (5 of them are paid/login-only; 3 have free stored text).
- Decide whether to use paid/login-only sources for: 美投讲美股, Money or Life 美股频道, StockTalkwithJay美股, XTrader猫姐美股, 牛顿师兄, or keep them unranked.
- If creator statements name 5m MRVL, NQ 15m or EUR/AUD daily, approve the future free data fetch for those series (none was fetched in this read-only piece).
- No label, score threshold, fee, cost, cap or multiple-testing N change is requested.

## Method and limits

- Read-only: no edit to `src/backtest/`, `specs/`, `docs/strategies/`, `docs/claims/`, `data/litmustrade/`, `config/strategy_families.yaml`, `src/families/`, `src/marketdb/`, `data/daily/` or `data/intraday/`.
- No new rule was tested, no paid spend, no login and no new data fetch.
- Claim counts use the same channel match as the creator ranking: channel id or exact channel name, deduped by `claim_id`. Rule-card counts use `docs/strategies/*.md` excluding `index.md` and the two legacy pages without a spec. Blocked counts use `data/backtest/summary.json` and the matching `specs/*.yaml` rows.
- The 3-rule gate, labels, costs and N are unchanged.
