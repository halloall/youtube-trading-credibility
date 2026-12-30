# Creator discovery and rule-evidence shortlist (2026-12-30)

Goal: find more trading creators who state complete rules (asset, timeframe, entry, exit or stop), so the red and black list can grow. This run only screens and ranks candidates. **No channel was promoted; `data/youtube/channels.yaml` was not changed.**

## What was run

- Tool: `scripts/youtube/discover.py` + `src/youtube/discovery.py` (updated in this run).
- Robots and UA: the fetcher now reads `robots.txt` per host and sends the honest bot User-Agent `youtube-credibility-bot/1.0 (+https://github.com/halloall/youtube-trading-credibility)`. YouTube `robots.txt` disallows `/results` (global search) and `/feeds/videos.xml` (RSS) for bots, so those paths were **not** fetched.
- Allowed pages used instead: channel home, channel `/videos`, channel `/search?query=` (per-channel search, not `/results`), watch-page recommendations (`related` channels), and free blog/Substack feeds through the existing robots-checked `PoliteFetcher`.
- Terms used (English and Chinese, in `DISCOVERY_TERMS`): strategy rules, backtest, entry and exit rules, MA cross, RSI, breakout, opening range, monthly seasonality, stock picking rules, swing/day trading; `交易规则 入场 止损`, `策略 回测`, `均线 金叉 死叉 策略`, `RSI 指标 策略`, `突破 策略 回测`, `开盘区间 突破`, `月度季节性 策略`, `选股 规则`, `美股 交易策略`, `量化交易 策略`. Terms were used for per-channel searches and title/description matching.
- Seeds: 20 tracked channels + 24 old candidates (44 channels).
- Result: 194 related channels collected, **80 related channels enriched** (filtered to trading hints), 71 watch pages, 40 channels probed for free blog/Substack feeds (11 feeds found), 40 per-channel search pages, **121 channels screened** (44 seeds + 77 related), 0 fetch errors, 0 robots skips (no disallowed URL was requested).
- Budget spent: **0**. Ledgers unchanged: Apify 699/1800 runs, Supadata 98/100 credits, TubeAlfred 0/50, savenow 85/500 requests.
- Outputs: `data/youtube/discovery.json` (full report), `data/youtube/x_accounts.yaml` (X accounts only, no X fetch), `data/youtube/candidates.yaml` (**49 candidates** = 24 old + 25 new). Every candidate entry now has `rule_evidence`, `rule_score` and `last_checked` (`2026-12-30`), plus `videos_last_12mo`. The 24 old candidates were all re-screened.

## Rule-evidence screen

For each candidate I read free text only: channel description, recent video titles/descriptions from `/videos` and per-channel searches, and latest blog/Substack post titles and excerpts.

- `rule_score` is 0 to 4: one point each for **asset**, **timeframe**, **entry**, and **exit or stop** found in the free text, even across different items.
- Timeframe/entry/exit matches must appear in a strategy/rule context (words such as strategy, rules, setup, system, backtest, guide, how to, 策略, 系统, 规则, 教学, 回测, 方法, 战法). This cuts news and interview noise.
- `rule_evidence` lists up to four quotes with source URL and source type (channel description, video title/description, blog post).
- `rule_score` is a cheap pre-screen, not proof that a rule is complete. The shortlist below was reviewed by hand.

## Ranked shortlist: 10 best candidates to promote next

Cost = expected caption fetch cost if all recent videos go through Apify (`$0.00276` per successful transcript; errors and captions-off rows are free). YouTube only shows the latest 30 uploads, so `>=30` counts are lower bounds; estimates extrapolate from the age of the 30th video. Caption availability is **unknown** (`captions: null`) because watch pages returned the login check from this cloud IP.

| # | Candidate (status, channel id) | Score | Evidence (short quote and link) | Videos last 12 mo / caption cost | Issues |
| ---: | --- | ---: | --- | --- | --- |
| 1 | **已泰** (old, `UCLIFrck8EUhjRySvJAALa9Q`) | 4 | “【5分钟日内交易策略】实战教学：EMA20/50/100 + Williams Fractals威廉分型，趋势确认→回调买入→箭头信号，1.5倍盈亏比止盈止损（股票/外汇/加密通用）” — [video](https://www.youtube.com/watch?v=f-YB3Qdw_EU); also “锚定VWAP实战＋3大进场确认：回调买点＋假突破过滤” — [video](https://www.youtube.com/watch?v=wuRQwu3fLa8) | 30 (capped, 30th ≈ 1 year) ≈ $0.083 | Recent uploads are mostly AI and Hong Kong bank-account topics; trading is a small part. Rule names a generic asset list (stocks/forex/crypto), not one ticker. Chinese audio; captions may be off (whisper needed). |
| 2 | **Laofeng Trading** (old, `UC6WClMPoj6kuZCG556SWnBg`) | 4 | “full-time futures trader focused on MNQ and NQ — Nasdaq index futures” — [channel](https://www.youtube.com/channel/UC6WClMPoj6kuZCG556SWnBg); “How to Use FVG? Opening Range Gap, Entry Confirmation, and Take-Profit Logic” — [video](https://www.youtube.com/watch?v=tPUlR4Q30e4); “...Trailing Stop” — [video](https://www.youtube.com/watch?v=bMx1JumAW9M) | ≥30; est. ~120 (30 uploads cover ~91 days) ≈ $0.33 | Most videos are discretionary ICT live recaps. One clearly testable item: “MNQ Macro Automated Trading Strategy \| 3-Year Backtest and Parameter Settings”. Mixed English/Chinese; captions may be off. High upload rate. |
| 3 | **Financial Wisdom** (new, `UC3z9dDPBBClk-9IJJlXuMQg`) | 3 | “How I Trade NASDAQ Trends Using the 1-Hour Chart \| ~60 Trades Per Year” — [video](https://www.youtube.com/watch?v=_SITixqxJkM); “The Only Swing Trading Strategy You Need \| Weekly Breakout Strategy” — [video](https://www.youtube.com/watch?v=BrU_CeRB5qY); “I Tested The Darvas Box Strategy For 5 Years” | ≥30; est. ~36 (30 uploads cover ~304 days) ≈ $0.10 | Some videos are interviews or trader profiles (Minervini, Camillo). Exit/stop evidence not in free text; must read captions. New creator, not yet tracked. |
| 4 | **Data Trader** (new, `UCwIsRM8qBXobpAnzVJ0c4IQ`) | 3 | “Best Breakout Trading Strategy (MUST KNOW)” — [video](https://www.youtube.com/watch?v=nVNSAoFKKOk); “The BEST Day Trading Strategy For Beginners in 2026” — [video](https://www.youtube.com/watch?v=ExvoIqNglOk); “This Candlestick Pattern Will Change The Way You Trade (Works on Crypto, Forex & Stocks)” | **12 exact** (30 uploads cover ~5 years) ≈ $0.033 | Smallest and cheapest channel. Broad topic list (volume profile, scalping, Heikin Ashi), rules not verified in free text. No exit/stop evidence. Upload rate is low (latest ≈ 3 months ago). |
| 5 | **Raghee Horner** (old, `UC8YRFsqXIjtDIpfpfqyC0hg`) | 3 | “Master the Opening Range Breakout (ORB) Strategy \| Day Trading Step-by-Step” — [video](https://www.youtube.com/watch?v=1q82HzE7ru4); channel covers “stocks, ETFs, options, futures & forex” — [channel](https://www.youtube.com/channel/UC8YRFsqXIjtDIpfpfqyC0hg) | ≥30; est. ~45 (30 uploads cover ~244 days) ≈ $0.12 | The ORB video is not among the latest 30 (it is older); recent uploads are mostly broad education and psychology. Free blog exists (`ragheehorner.com/blog`) but posts are separate lessons, not video text. |
| 6 | **交易倫 - AT** (old, `UCGTDHRerNo4eIyaliexDxtA`) | 3 | “如何用「多時框分析」抓出原油 1:60++ 盈虧比？｜5分鐘精準進場策略大公開” — [video](https://www.youtube.com/watch?v=zgVlK7UBNTY); “日內交易止盈策略｜ICT系列第九集” — [video](https://www.youtube.com/watch?v=Q371XdV3apE) | ≥30; est. ~33 (30 uploads cover ~335 days) ≈ $0.09 | Traditional Chinese / Cantonese content. ICT and multi-timeframe methods are often discretionary. One “turtle trading strategy” test title; rules need captions. |
| 7 | **EllyDTrades** (old, `UCGv_7EUJY6QVJMTFMPHnPgQ`) | 1 | “Founder of the LE Model which is the use Level and EMAs” — [channel](https://www.youtube.com/channel/UCGv_7EUJY6QVJMTFMPHnPgQ); “The 3 Minute Breakout Trading Strategy That Works Everyday” — [video](https://www.youtube.com/watch?v=uG6kWxTTt80); “The ONLY 4 Key Levels I've Used for 7 Years” | ≥30; est. ~45 ≈ $0.12 | Low auto score because rules are spread across videos. Heavy options/0DTE content ($SPY, $QQQ); options data is not in the repo. Stop-loss evidence not in free text. |
| 8 | **Theta Profits** (new, `UCzGARfberQ8nRRbsjK90BHg`) | 2 | “Iron Condors Are Hard, Until You Learn This One Rule” — [video](https://www.youtube.com/watch?v=4p7erzrr5Uw); “Dale Perryman’s 0DTE Iron Fly Strategy: From $1.5M to $4M in Profits” — [video](https://www.youtube.com/watch?v=kNR2r8Nj3qI); “Inside Her Micron Trade: Take Profit, Roll, or Own It” | ≥30; est. ~180 (30 uploads cover ~61 days) ≈ $0.50 | Interview show: many guests, not one creator’s rule. Options strategies need option chains or an explicit underlying proxy; the repo has none. High upload rate. |
| 9 | **Louis Trading** (old, `UCJJ2W0jG0SQPV4_z0wMjL8Q`) | 3 | “黄金日内交易（XAUUSD Day Trading），通过 M15 时间框架 … SMC … 突破交易策略，打造 胜率高达80%的稳定系统” — [channel](https://www.youtube.com/channel/UCJJ2W0jG0SQPV4_z0wMjL8Q); “先看趋势再进场!0.715 抓回调的完整做法(SMC 策略)” | ≥30; est. ~360 (30 uploads cover ~30 days) ≈ $0.99 | Highest cost estimate. SMC/support-resistance rules are discretionary; no stop/exit evidence in free text. 80% win-rate claim is unverified. Many member-only videos not in the public list. |
| 10 | **mio来了** (old, `UCnKF3a8uDDkLBc9V5hTTM6Q`) | 3 | “3種雙頂完整教學｜雙頂＋道氏理論＋流動性獵取，看懂假突破與做空時機” — [video](https://www.youtube.com/watch?v=CsO-ORKPvHE); channel covers stocks, US stocks, ETFs, BTC, ETH — [channel](https://www.youtube.com/channel/UCnKF3a8uDDkLBc9V5hTTM6Q) | ≥30; est. ~72 (30 uploads cover ~152 days) ≈ $0.20 | Beginner education; timeframe evidence is only generic (“每天”). Rules are pattern lessons, not a tested system. Mixed assets (stocks/ETF/crypto). |

Near misses: **老赵美股研究院** (`UCe30h_Xj3jlQUKESq9OPU2w`, long-term/barbell strategy, est. ~72 videos, $0.20), **TheOneLanceB** (free blog feed, swing strategies, exit/stop not shown in titles), **TradingLab** (price action, entries unclear), **Options With Ravish** (options data issue), **Chart Fanatics** and **Christopher Creamer** (ICT/orderflow futures, likely discretionary).

## Recommendation: promote these 5 now

1. **已泰** — the only candidate with all four rule parts in one clear 5-minute strategy (EMA20/50/100 + Williams Fractals, pullback entry, 1.5R stop/target). Cost is small (~30 videos).
2. **Laofeng Trading** — clear MNQ/NQ asset and one automated strategy with a 3-year backtest and parameter settings; ICT lessons add entry/exit logic. Larger caption cost (est. ~120 videos), so cap the first backfill.
3. **Financial Wisdom** — explicit 1-hour NASDAQ trend rules and weekly breakout strategy; free titles already name the asset, timeframe and entry. Low cost.
4. **Data Trader** — cheapest candidate (12 videos, about $0.03) with clear breakout and day-trading strategy titles. Good low-risk test of the rule screen.
5. **交易倫 - AT** — active, explicit 5-minute crude oil entry strategy with a 1:60 risk-reward claim and ICT take-profit lessons. Low caption cost.

Estimated cost for these 5: 132 to 231 videos → about **$0.36 to $0.64** in Apify runs at $0.00276 each (if captions exist). Captions-off videos add no Apify cost for `TranscriptsDisabled` rows, but they move to the whisper queue; savenow has no balance and the free proxy route is slow, so check captions early.

Do **not** promote now: Theta Profits and EllyDTrades (options data missing), Louis Trading (high volume cost, discretionary SMC, no exit evidence), mio来了 (beginner pattern lessons, weak timeframe). Re-check them after captions or with a data decision.

## Promotion result (2026-12-30)

- Promoted exactly these 5 picks into tracking: **已泰** (`UCLIFrck8EUhjRySvJAALa9Q`, `@Yitalks`, rule_score 4), **Laofeng Trading** (`UC6WClMPoj6kuZCG556SWnBg`, `@laofengtrading`, 4), **Financial Wisdom** (`UC3z9dDPBBClk-9IJJlXuMQg`, `@FinancialWisdom`, 3), **Data Trader** (`UCwIsRM8qBXobpAnzVJ0c4IQ`, `@DataTraders`, 3), **交易倫 - AT** (`UCGTDHRerNo4eIyaliexDxtA`, `@LunTrading`, 3). Each entry in `channels.yaml` keeps the channel URL and rule score/evidence; all start gray (`band: gray`) with `scan: true` until a tested rule exists. `sources.yaml` and `config/claims_sources.yaml` have matching tracked/scanned entries.
- `candidates.yaml` now has 44 entries: only the 5 promoted entries were removed. The held channels (EllyDTrades, Theta Profits, Louis Trading, mio来了) are untouched, and Raghee Horner was not promoted or added.
- Free listing and whisper pass: `/videos` showed 73 / 294 / 171 / 56 / 74 uploads; RSS gave 15 / 15 / 15 / 4 / 15 rows in the last 12 months (64 rows queued, `route: whisper`). 3 transcripts stored (Laofeng 2, 交易倫 - AT 1), 2 rows unavailable after 3 proxy tries, 59 rows remain for these channels (582 in the queue overall). Claims: 26 (0 testable), so 0 complete clusters and 0 new specs. Site (30 channels, 121 pages, 71 tested claims, 56,886 trades) shows all 5 as gray; Laofeng has 1 forward call/row, the other four have no calls yet.

## Issues and limits

- YouTube global search and RSS are robots-disallowed, so discovery now uses related channels from watch recommendations and per-channel search. Fewer random new channels are found than with global `/results`, but every request is allowed and the fetcher refuses disallowed paths.
- Only the latest 30 uploads are visible on `/videos`; 12-month counts marked `capped` are lower bounds. Per-channel search pages were capped at 40 requests.
- Captions were `null` for every channel: watch pages returned the login check from this cloud IP. No caption claim is made.
- Rule evidence comes from titles, descriptions and blog excerpts only; a high score means “worth opening captions”, not “rule proven”.
- 25 new candidates were appended to `candidates.yaml`; the other enriched related channels without rule evidence were left out. All 49 entries were screened on `2026-12-30`.
- X accounts from bios are only listed in `x_accounts.yaml` for the owner’s browser; no X request was made.
