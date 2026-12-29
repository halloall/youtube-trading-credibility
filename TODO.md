# TODO: youtube-trading-credibility

Goal: find which trading creators are worth following and which are not. We collect what they publish, turn every testable claim into a rule card, backtest the claim on real market data, score each creator at 1 week, 1 month, 1 quarter and 1 year, and publish a red list (good, recommended), a black list (not recommended) and gray (too little data).

Legend: `[x]` done, `[~]` in progress, `[ ]` not started, `[?]` needs the owner's decision.

Working rules for every agent
- Read AGENTS.md and MEMORY.md first. Keep them current.
- Small data goes into git as Parquet with zstd 17. Only files above 100 MB go into a Release.
- Backtests run in GitHub Actions with `uv`, Python 3.12. No more than 8 parallel jobs in the repo; run one heavy job at a time.
- Never commit secrets. Keys live in repo secrets (APIFY_TOKEN, SUPADATA_API_KEY, TUBEALFRED_API_KEY).
- Before every push: `git fetch origin && git pull --rebase origin main`. Other chats work in the same repo at the same time.
- Every claim needs a written rule card before a backtest. State every choice. No look-ahead. Fees and slippage always on.
- Report real numbers, never estimates. If something was not verified, say so.
- Speed matters: `uv`, ta-lib, numba, numpy, multicore where useful. Do not abuse free budgets.

## Phase 0: Repo and docs
- [x] Specialist-blocks pass (2026-12-29): added monthly last-N calendar entry/exit (`nth_last_trading_day`, `month: any`, `MONTH_TRADING_DAY_MAX=23`) and two-leg sequential positions (`sequential_legs`/`sequential_legs_exit`, `SEQUENTIAL_LEG_COUNT=2`, `SEQUENTIAL_TIME_EXIT_MAX_BARS=250`) with per-leg stats and random control; added HMA (`HMA_MIN_PERIOD=2`, `HMA_HALF_DIVISOR=2`, `HMA_SQRT_ROUNDING="nearest"`), MACD histogram-hook (`MACD_HOOK_MIN_PULLBACK_BARS=1`) and RSI-divergence (`RSI_DIVERGENCE_MIN_LOOKBACK=2`) blocks, all with explicit required claim parameters; tests `tests/test_backtest_specialist_blocks.py` 7 passed. Unblocked and ran 2 specs: `9c5f8d684510157a` QS SPY daily fifth-last/third-next-month 403 trades -25.53% PF 0.85 pctl 22.5% (default stop, counted); `ccef35102b853e9f` QS USO daily two-leg short pre-WTI-expiry / long next close 498 trades +17.20% PF 1.03 pctl 92.5% counted, leg1 short 249 trades PF 1.01 +11.40%, leg2 long 249 trades PF 1.06 +5.21%. HMA/MACD (`6bfc9527805424f0`), RSI divergence (`7c516c7303459e38`, `3122c5dca91047d0`, `ab029c390a2674bd`, `e6f037e942fc87b0`) and Nasdaq inclusion (4 specs) stay blocked for exact missing claim/data reasons in docs/backtest-status.md. No other small block unblocks 3+ specs. Summary 138 specs = 68 done, 5 no_signal, 65 blocked (59 rule, 3 indicator, 3 both, 0 data). Bands: Quantified Strategies black 18.91 (23 tested, 6,900 trades; was 18.22/21/5,999), others unchanged; forward bands unchanged. Site 102 pages, 25 channels, 59 tested claims, 40,393 trades, 68 tested-rule rows, 75 rule cards. Queue: 303 clusters = 298 eligible, 164 waiting (all 投机实验室), 0 credible waiting.
- [x] Owner test-policy pass: owner rule "If a youtuber is credible, do test them all. If a YouTuber is non-credible, you can just ignore some claims and only test a few you feel useful." Credible creators (forward band red at any horizon, plus every gray creator; red backtest also counts) have no per-channel cap and get every complete untested, non-held-back cluster tested. Non-credible creators (black band, no red forward band) keep the 8 tested-rule cap, new ideas only and black-band repeat holdback. A black creator can earn more tests if its forward band turns red. Batch cap raised from 20 to 40 new specs per run, one job per workflow. Credible channels: Algomatic Trading Database, The Algorithmic Advantage, PyQuant News, Quantified Strategies, The Rumers, HangukQuant Research. Non-credible: 罗尼交易指南, 投机实验室. Policy documented in docs/test-priority.md, MEMORY.md, TODO.md and docs/scoring.md.
- [x] Owner-policy queue run: built 40 new specs from credible creators (15 ready + 25 blocked), ran all 15 ready; summary now 111 specs = 56 done, 4 no signal, 51 blocked. Bands: Quantified Strategies black 17.71 (18 tested), PyQuant News gray->black 38.08 (6 tested), Algomatic gray 27.46 (1 tested), The Rumers gray 36.17 (2), 罗尼 black 6.95 (3), 投机 black 2.38 (19), Algorithmic/Hanguk gray 0. Queue now 191 waiting, 104 covered, 3 black repeats held back, 5 incomplete; credible waiting 14 (Algomatic 2, PyQuant 3, Quantified 9). Added engine blocks williams/bollinger/zscore/momentum/weekday/ORB with tests; site 80 pages, 49 tested claims, 37,122 trades. See docs/backtest-status.md.
- [x] Priority-queue backtest pass: created 20 new specs (7 ready + 13 blocked) from the front creators within the unchanged 8-per-channel / 20-per-run caps; added small engine blocks (`ema_vs_past`, `rolling_vwap_discount`, `demarker`, `close_lowest`, `rsi_exit`, `macd_cross_exit`, `ma_cross_exit`, `prev_high_exit`) with tests; ran all 7 ready specs; rebuilt scorecards, forward bands and site. Bands unchanged: Quantified Strategies black 22.12 (7 tested claims, was 18.35/5), PyQuant News gray 41.87 (3 tested claims, was 0), others unchanged. Queue now 231 waiting, 49 black repeats held back. See docs/backtest-status.md.
- [x] Public repo, README, AGENTS.md, MEMORY.md, PLAN.md, .gitignore
- [x] docs/data.md, docs/data-quality.md, docs/youtube-extraction.md
- [x] Makefile (all, refresh, validate, deep-validate, test)

## Phase 1: Market data
- [x] Daily OHLCV for 521 tickers, 1962-01-02 to 2026-12-28, 4,457,696 rows
- [x] 5m BTC-USD from Binance since 2017-08, 983,477 rows
- [x] 1m BTC-USD rebuilt from Binance klines: 501,082 rows since 2026-01-15
- [x] 5m SPY 60 sessions, 5m QQQ all 293 sessions (gap filled 2026-12-29 from derived syncster 1m), 1m SPY 7 sessions, 1m QQQ 240 of 242 sessions
- [x] Deep validation: 0 hard failures, 605 warnings, Yahoo cross-check exact
- [x] Full data copy in git: 549 Parquet files, 185.8 MB; data/README.md inventory; scripts/pull_data.sh sparse clone
- [x] Data-freshness check in CI: `scripts/data/check_freshness.py` + data-freshness.yml (daily 13:00 UTC, read-only, 1 job); tests
- [x] Daily series for the tickers new blog specs need (GLD, USO) from public sources, same layout and sanity checks (GLD 5,561 rows, USO 5,212 rows)
- [x] Six more daily series for forward scoring (TSM, TLT, DXY, DOGE-USD, SOL-USD, BNB-USD; 0.858 MB) and EURUSD (5,987 rows, 0.132 MB), Parquet zstd 17, in the manifest; daily totals 533 symbols, 4,528,599 rows, 1962-01-02..2026-12-29
- [x] Missing price data pass (2026-12-29): added XRP daily (3,338 rows, 2017-11-09..2026-12-29, Yahoo XRP-USD), ETH-USD 4h (20,513 rows, 2017-08-17..2026-12-29, Binance klines ETHUSDT), NQ 1m (3,666,547 rows, 2015-01-01..2025-07-25, HF mdelcristo MIT), CL 1h (13,501 rows, 2024-08-07..2026-12-29, Yahoo CL=F 730d), META 15m (70,646 rows, 2016-01-04..2026-10-23, derived from HF syncster META 1m, license other derived only), and filled QQQ 5m to all 293 sessions 2025-10-28..2026-12-28 (+13,499 rows derived from HF syncster QQQ 1m). Script `scripts/data/build_price_data_pass.py`; manifest `price_data_pass_2026_12_29`; docs/data.md updated. Daily 537 symbols / 4,550,446 rows; intraday 12 files / 5,397,189 rows; 549 files / 185.8 MB; validate --samples OK.
- [x] Unblocked `4848ec3bd05ff6d4` (XRP daily outside bar, 45 trades -48.05%, pctl 87.0%, counted) with new engine blocks `prev_bar_extreme_atr` and `fpo_exit` (tests/test_backtest_xrp_fpo.py). Full run_all rerun changed 3 QQQ intraday results because of the filled QQQ 5m data: `cab3112311184766` QQQ 5m 603 trades -49.14% pctl 32.0%; `f5f88f2fee09ca7b` QQQ 1h 131 trades -15.88% pctl 32.0%; `c00eaa4cf140ac2b` QQQ 15m 362 trades -43.30% pctl 3.5%. Summary 138 specs = 66 done, 5 no_signal, 67 blocked (60 rule, 4 indicator, 3 both). Bands: 投机实验室 black 2.21 (20 tested, 25,739 trades), The Rumers black 14.53 (3 tested, 870 trades), others unchanged; site 100 pages, 57 tested claims, 39,492 trades.
- [x] Still blocked with exact data/rule reasons (see docs/backtest-status.md): META 15m (rule candle/5m gap), ETH 4h (rule discretionary), CL 1h (rule discretionary), CL weekly (claim not weekly; daily resample would guess), NQ 1m (no 2026/30s data + Fib/divergence blocks), QQQ 1m IVB (missing 2 sessions raw-copy license + order-flow/value-area blocks), QQQ 5m MNQ filter (MNQ volume not found free + order-flow/GEX blocks). No data-only blocked spec remains.

### Open data decisions for the owner
- [x] 5m QQQ (173 missing sessions) refilled from derived syncster QQQ 1m; QQQ 5m now covers all 293 sessions
- [?] Intraday equity gaps remaining: 1m SPY (short), 1m QQQ (2 days), raw QQQ 1m earlier history (syncster 1m is license other, raw copy not allowed), and MNQ 5m volume for the 20k-contract filter (no free source found)
- [?] Daily history before 2000 is partly close-only, and HUBB 1994-10-31 (+886%) and NVR 1993-10-01 (+2,633%) are unadjusted reverse splits. Suggested default OHLC backtest start: 2000-01-01
- [?] Daily BTC-USD (Yahoo) differs from Binance on 221 days. Pick one venue as the canonical BTC price

## Phase 2: Content collection
### YouTube transcripts
- [x] Channel catalog: 20 tracked channels in data/youtube/channels.yaml (11 seed + 9 promoted from candidates on 2026-12-29), 24 candidates left in candidates.yaml (33 - 9 promoted; 16 original + 17 from discovery, each with `source`), RSS rows, listed uploads
- [x] Apify `johnvc/YoutubeTranscripts` as the main source (631 of 1,800 runs used), metadata to the catalog
- [x] Supadata fallback for captions-off videos, credit ledger, monthly cap 100 (98 used; resets in January)
- [x] TubeAlfred client kept as an optional source, off by default (50 credits/month)
- [x] Members-only failures marked terminal (`unavailable/members_only`, 19 videos)
- [x] Whisper route for captions-off videos: shortest-first queue, vad_filter, beam 1, int8, 45-minute clip on long videos with `partial` flag, `--resume`, catalog and queue saved after each transcript
- [~] Whisper backfill under way. 61 whisper transcripts in the catalog; four measured 90-minute batches did 57 videos (353.1 audio minutes, 75.9 wall minutes, realtime factor 0.17-0.29x, average 0.215x, 2 to 3 times faster than before); the retry run added 3 more
- [~] Whisper backfill real state (2026-12-29 snapshot): `whisper_queue.json` is **432 videos** (356 route whisper + 76 without route; 9,886.4 raw video minutes = 164.8 h; 8,585 effective audio min after the 45-minute clip), down from **442** (368 + 74) at task start. The scheduled run 52564265749 (16:30-17:08Z, on pre-route-change commit f9041f55, old pool-first order) did 11 whisper videos, 76.82 audio min in 36.58 wall min, realtime 0.476x, route proxy, queue 442 -> 432 (webdl 2 errors, ledger 83 -> 85/500). The 9 new channels add 0 whisper rows: their 135 RSS rows stay `pending` on the captions route because captions are unknown. Earlier measurements: four 90-min batches before the pool change: 4.65 audio min per wall min, realtime 0.215x; pool-first 20-min batch after: 2 videos, 8.7 audio min in 7.2 wall min (1.2 audio min/wall min), realtime 0.83x, 2 videos without audio; savenow-first 20-min temp batch (run 52566986863): 3 videos, 12.17 audio min in 21.71 wall min (0.56 audio min/wall min), realtime 1.785x, savenow 0 audio (no balance), proxy 20 tries / 3 worked. The 4-hour cron fired once by schedule (run 52564265749) on the old order; later runs use savenow first
- [x] Put the whisper backfill on a 4-hour schedule with a skip guard, a ledger guard and one run at a time (cron `17 */4 * * *` in youtube-backfill.yml, guards for empty queue, ledger cap and audio route failure)
- [x] Shared free proxy pool module `src/youtube/proxy_pool.py` (health record per proxy, 200-entry cap, auto refresh after 4 h, honest bot UA, tests, CLI `scripts/youtube/proxy_pool.py`); route order on 2026-12-29 is savenow first when `--webdl-max-requests` > 0, proxy pool fallback. Clean refresh 16:08 UTC: 650 tested, 13 worked/usable, kept 200/200. Pool-first 20-min batch: 2 videos, 8.7 audio min in 7.2 wall min (1.2 audio min/wall min; before four batches 4.65 audio min/wall min, one small batch only). Savenow-first re-measure on 20-min temp batch (run 52566986863, 16:46-17:08Z, temp data copy): 3 videos, 12.17 audio min in 21.71 wall min = 0.56 audio min/wall min, realtime 1.785x, route proxy; savenow 4 requests all `Not enough balance` (0 audio min, 0.0 rate), proxy fallback 20 downloads tried / 3 worked / 17 failed, 1 video no audio; mid-run pool refresh 594 tested / 52 worked / 49 usable / kept 200/200. First temp run 52564142909 was invalid (no ffmpeg on the temp runner). The account balance is the blocker for savenow-first throughput; repo ledger is 85/500 after the scheduled run, unchanged by this temp-copy measurement
- [x] Creator discovery script `scripts/youtube/discover.py` + `src/youtube/discovery.py`: YouTube channel/video search, related channels, RSS/channel pages, blog/Substack feeds, X account list only, ranking, candidate merge (`source` field); live run 186 channels collected, 36 enriched, 17 new candidates (33 total), 19 X accounts; Apify/Supadata/TubeAlfred/savenow spend 0
- [~] Transcript quality check: flags stored in `quality_flags.json`, 6 of 637 flagged
- [x] Transcript holes audit and retry (2026-12-29): 0 `failed` rows in the catalog and 0 error rows in `apify_cache.jsonl` at tip; the 13 historical failed rows (commit `fe5efd78`) are already resolved (2 transcripts, 10 terminal `members_only`, 1 moved to whisper queue). Run logs show 39 unique ids with transient Apify item errors: 17 now transcripts, 15 terminal `members_only`, 7 pending captions-off. Retried the 10 pending captions-off ids through the route order (0 Apify runs, Apify stayed unused; Supadata 0 credits at 98/100; whisper capped at 3): 3 got text, 1 stayed `no_captions`, 6 skipped after the whisper cap. 4 verified no-speech rows marked terminal `unavailable/no_audio`. Counts now: 698 with text, 401 without (100 unavailable + 301 pending/no_captions)
- [x] Owner chose the first promotion batch on 2026-12-29: 9 channels promoted into `channels.yaml` (Swing Trading and Coffee, Simple Swing Trading, Day Trading Geek, 美股大数据, 罗尼的图表, AI賦能:量化交易策略Lab(原財富自由大師的頻道), Trade with Pat, 布欧的量化日记, 美投讲美股); Quantified Strategies skipped (already tracked as a written channel); 24 candidates remain in `candidates.yaml` for review
- [x] Promoted 9 channels backfilled for free: 15 RSS rows each (135 total) and `/videos` upload listings cached (295 + 46 + 104 + 30 + 1 + 37 + 83 + 118 + 361; 罗尼的图表 has 1 regular video, its 15 recent clips are RSS rows only); 0 transcripts and 0 claims yet because captions are unknown from the cloud IP (null, not guessed); no Apify, Supadata, TubeAlfred or savenow spend. `config/claims_sources.yaml` leaves new channels at default `scan: true`, so the next normal claim run collects them once transcripts exist. Site rebuilt with 9 gray channel pages (badge gray, "no tested rule yet"); 25 published channel pages in total
- [ ] Get transcripts for the 9 new channels through the existing Apify captions / whisper path once captions are known; claim extraction and claim clusters follow automatically
- [ ] New Qwen candidates not ingested yet: @QuantifiedStrategies, @pyquantnews, @hangukquant (YouTube). Xueqiu, Uqer and JoinQuant block the cloud; Bilibili needs a fetcher

### Blogs and written posts
- [x] Find written versions for the seed channels (ARK, Brooks, speculation lab, Money or Life, cat sister, luoni Telegram, Jay, Newton)
- [x] `src/blog/` fetcher: RSS, sitemap, HTML index, Telegram; clean text in data/blog/; daily workflow
- [x] Five written-only creators added as tracked channels with `web-*` ids in data/youtube/sources.yaml (kept out of channels.yaml so whisper never touches them): Quantified Strategies, PyQuant News, Algomatic Trading Database, The Algorithmic Advantage, HangukQuant Research. 783 free posts stored (Quantified 78, PyQuant 408, Algomatic 64, Algorithmic Advantage 80, HangukQuant 153), 266 paid posts skipped
- [x] Paid-post filtering and written-only gray scorecard seeding
- [x] Runner fetch fixed: honest bot User-Agent `youtube-credibility-blog/1.0 (+repo)`, sitemap fallback only when robots.txt allows it, no bypass
- [ ] X access: add an Apify X scraper actor behind a credit cap, or skip X. X reads fine in the owner's browser only. `data/youtube/x_accounts.yaml` now lists 19 accounts from bios/links for the owner to check (no X fetch)
- [ ] Decide how to treat X and Telegram posts that are shorter than the video (notes vs full text)
- [x] Blog-to-video matching: link each post to the video on the same topic, and prefer the post when the text is a full version. Offline matcher `src/claims/matching.py` + `scripts/claims/match_blogs.py`, outputs `data/claims/blog_video_matches.json/.md`. Rule: same creator AND score >= 0.45 AND title_sim >= 0.50 AND text_sim >= 0.15. 825 posts checked, 7 pairs matched (brooks-trading-course 2, tradesmax 5), preferred side 6 post / 1 video / 0 equal. Links feed `src/claims/cluster.py` (14-day window, relaxed 0.35 threshold for matched pairs); 0 clusters collapsed because matched posts/videos are not scanned for claims; clusters stay 303 on 642 testable claims. Rule in `docs/claims.md`

## Phase 3: From text to claims
- [x] Claim schema `schemas/claim.schema.json` + docs/claims.md
- [x] Rule-based extractor (no key, no network): src/claims/, CLI scripts/claims/extract.py, incremental data/claims/, Parquet export, claims-daily.yml (10:00 UTC), offline fixtures and tests
- [x] Owner decisions (2026-12-29): keep all candidates, report default `--view testable`, scan filter skips recap and news channels while text stays stored, needs-human queue regenerated each run, LLM pass stays out
- [x] Filter re-run: 13,496 candidates before, 4,661 after (-65.5%)
- [x] Written-prose parsing: MA crosses and periods, short and cover, sell after N days, hold until, daily and timeframe phrases, ticker shapes ($SPY, SPX, QQQ, BTC, GLD, USO), 3-sentence blog window, negated stops not read as stops. Blog testable = asset + timeframe + entry + (exit or stop). Diagnosis and rules in docs/claims.md
- [x] Re-extraction after the prose fix: 5,525 claims in the manifest, 473 testable. Blog claims 381, of them 25 testable (Quantified Strategies 24, Algomatic 1)
- [ ] Optional LLM extractor pass behind a flag (same schema, validation, human review queue)
- [ ] Claim card writer: every claim gets a rule card in docs/strategies/ with all ambiguities resolved
- [~] Claim clustering: 412 testable claims to 132 clusters; blog clusters with exit but no stop supported
- [x] Cross-video idea dedup for backtesting: same normalised idea inside a 14-day rolling window collapses into one cluster with `latest_date`, `repeat_count` and `source_videos`; forward scoring stays per call. Rebuilt clusters on 604 testable claims: 284 clusters, 277 complete, 230 waiting
- [x] Claim deduplication for scoring: one call per idea per video or post (channel, source, asset, direction, normalised rule text), repeat count kept (`repeat_count`). Removed 122 repeat calls, 1,254 remain (from 1,376)
- [ ] Triage: claims that can be backtested vs opinions and news talk that cannot
- [~] Manual review: `data/claims/review/needs-human.md` exists; no decisions recorded yet

## Phase 4: Backtests
- [x] First claim tested: MACD triple divergence on the speculation-lab channel. Claim did not hold: PF 1.02 on 4h
- [x] General engine in src/backtest/: YAML specs, composable blocks (EMA, SMA, MACD, ADX, Stoch RSI, ATR, volume, swing, HTF filter), no-look-ahead bar loop, conservative intrabar stop and target, costs, 1% risk sizing, buy-and-hold benchmark, 200-run random-entry control, 70/30 walk-forward, yearly table
- [x] Whole-shortlist specs, including Qullamaggie TSLA daily `242f92a1d357b3f2` (PF 1.97, +28.31%, 75.5th percentile)
- [x] Combined summary and docs/backtest-methods.md with the multiple-testing caveat
- [x] Blog specs: 9 generated, 1 ready and run (`59e8a56be6858dfd`, Algomatic SPY daily, 2 trades), 8 blocked (6 on missing engine blocks, 2 on missing GOLD and USO daily data)
- [x] Current totals: 138 specs = 68 done, 5 no-signal, 65 blocked, 0 not run (full table in docs/backtest-status.md)
- [x] Test priority order in `src/backtest/priority.py`: forward-red or backtest red/gray creators first, no-verdict next, black-band creators last and only with a new idea; skip count printed as `skipped_black_band_repeat`; queue report `docs/test-priority.md` (41 black-band repeat clusters held back, front: Algomatic, Algorithmic Advantage, PyQuant, Quantified, The Rumers). Thresholds and cap unchanged
- [x] Default-interpretation pass: 11 vague-rule or missing-asset/timeframe specs unblocked with explicit `interpretation: default` + `defaults:` map; named constants in src/backtest/defaults.py; 11 run, 13 still blocked (order-flow/options, index calendar, two-leg, missing price data, no executable action)
- [x] Unblocking pass (2026-12-29): added monthly/weekly resampling, pair-flip two-position block, VIX term-structure block, FOMC calendar entry/exit and linreg-hook block with tests; added VIX, VIXY, VIX3M, IWM 1h and YM 5m data and `config/fomc_decision_dates.json` (source in docs/data.md). Reran 8 old blocked specs that became ready (7 counted, 2 duplicates excluded, 1 no-signal) and built 27 new specs from the 14 remaining credible clusters (2 ready, 25 blocked). Summary now 138 specs = 65 done, 5 no-signal, 68 blocked. Still blocked: 68 (56 rule, 4 indicator, 8 data); full reasons in docs/backtest-status.md. Credible queue waiting is now 0; 164 waiting clusters are all non-credible 投机实验室, with 3 black-band repeats held back.
- [ ] Add daily and 1h timeframes to the MACD rule card test
- [ ] Equity backtester: daily and intraday stock tests, long and short, borrow and funding assumptions stated
- [x] Forward-return scoring engine: each call measured at 1 week, 1 month, 1 quarter, 1 year against a benchmark
- [x] Forward dates: video publish date used when a claim has no date, `date_source` on every call (claim 590, video 667, post 0, none 0), 1,257 calls after dedup. All 371 no-date claims got real dates from the YouTube watch page `publishDate` through `scripts/forward/fetch_video_dates.py` (`data/forward/video_dates.json`); catalog rows had no upload date. 5 more video claims got watch-page dates after the wider alias map
- [x] Asset alias map (`config/asset_aliases.yaml` + `src/forward/aliases.py`): common names, $ tickers, index names (SPY/QQQ/DIA/IWM), crypto (BTC-USD/ETH-USD/DOGE-USD/SOL-USD/BNB-USD), gold/oil (GLD/USO), Simplified/Traditional Chinese; ambiguous text left empty with reason. Added DIA, IWM, ETH-USD daily via yfinance (3 files, 0.5 MB); added TSM, TLT, DXY (Yahoo `DX-Y.NYB`), DOGE-USD, SOL-USD, BNB-USD and EURUSD (`EURUSD=X`) (7 files, 0.990 MB). All 15 original unknown-ticker claims now get a price; `unknown_ticker` is 0
- [~] Forward sample sizes (deduped): 1 week 1,216, 1 month 1,125, 1 quarter 851, 1 year 162. At 1 week eight channels clear 30 (Quantified Strategies 270, Algomatic Trading Database 31, The Algorithmic Advantage 37, PyQuant News 85, The Inner Circle Trader 291, The Rumers 99, 投机实验室 229, 罗尼交易指南 171); HangukQuant Research stays thin at 3. At 1 month the same eight clear 30 (Quantified 244, Algomatic 30, Algorithmic 37, PyQuant 85, ICT 287, Rumers 99, 投机实验室 191, 罗尼 149). Thin rows stay marked
- [~] Excluded directional claims: 1,816 no asset (182 ambiguous), 0 no date, 0 unknown ticker. Per horizon still out (open/no price): 1w 41, 1m 132, 1q 406, 1y 1,095
- [ ] Nightly or weekly batch runner that tests all new claims and stores results in a results index

## Phase 5: Scorecards and the red/black list
- [x] Channel scorecard: tested claims, win rate, profit factor, average return at 1w, 1m, 1q, 1y against the benchmark, after costs, sample size
- [x] Scoring rules in docs/scoring.md before any list was published
- [x] Red list = good, recommended; black list = not recommended; gray = too little data
- [x] List data generated from results (`data/scorecards/`), never by hand
- [~] Current bands: 投机实验室 black 2.21 (20 tested, 25,739 trades), Quantified Strategies black 18.22 (21 tested, 5,999 trades), PyQuant News black 31.23 (7 tested, 3,528 trades, still credible through red forward bands), Algomatic Trading Database gray 24.39 (2 tested, 807 trades), 罗尼交易指南 black 6.95 (3 tested, 2,353 trades), The Rumers black 14.53 (3 tested, 870 trades, still credible through red forward band), The Algorithmic Advantage gray 58.13 (1 tested, 196 trades), HangukQuant Research gray (0 tested)
- [ ] Re-check and re-score every month

## Phase 6: GitHub Pages and the daily brief
- [x] GitHub Pages site: red list, black list and gray, with score, tested claims, rule cards and backtest reports. Live at https://halloall.github.io/youtube-trading-credibility/
- [x] Site wording: a call on an old video is scored from the video's date; the 30-call threshold stays; Too small to trust for thin samples
- [ ] Daily 08:00 ET English brief for red-list non-EN/ZH creators (new video, summary, any testable claim). Needs a red-list creator first
- [ ] Keep the nightly check that looks for new content and starts the classification step
- [ ] X posts: fetch in the owner's browser and save to the repo, since the runner cannot read X

## Phase 7: Maintenance
- [ ] Secrets rotation note in docs
- [~] Budgets written down: Apify 1,800 runs/month (699 used), Supadata 100 credits/month (98 used), TubeAlfred 50/month, savenow $0.005 credit plus 25 free requests (85 of 500 used, mostly out of balance; 2 of those from scheduled run 52564265749). This task spent 0 (measurement ran on a temp data copy)
- [ ] Remove temp bootstrap workflows after each use
- [ ] Archive old chats and keep MEMORY.md tidy
- [ ] Keep this TODO current after every finished piece

## Next up (in order)
1. Whisper backfill: put it on a 4-hour schedule and drain the 391-video queue.
2. Credible queue is clear (0 waiting complete clusters after the 2026-12-29 unblocking pass). Next: work the remaining 68 blocked specs only where honest (missing numeric thresholds/periods, order-flow/options, index-inclusion calendars, NQ/CL/ETH/XRP data), and decide on any new data sources for the 8 data-blocked specs.
3. Promote the chosen candidate channels, including the new Qwen finds.
4. Decide X access, and whether to add more assets named by unscored claims (1,816 no asset, 0 unknown ticker).
5. Fill the forward samples so more channels clear the 30-call threshold at 1 month and longer (most 1q/1y calls are still open on recent data).
6. Rebuild the list page from the new scores, then add the daily English brief.
