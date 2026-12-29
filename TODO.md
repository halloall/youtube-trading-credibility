# TODO: youtube-trading-credibility

Goal: find which trading YouTube channels are worth following and which are not. We collect what they publish, turn every testable claim into a rule card, backtest the claim on real market data, and score each creator. The end result is a red list (good, recommended), a black list (not recommended), a GitHub Pages site, and a daily English brief.

Legend: `[x]` done, `[~]` in progress, `[ ]` not started, `[?]` needs the owner's decision.

Working rules for every agent
- Read AGENTS.md and MEMORY.md first. Keep them current.
- Small data goes into git as Parquet with zstd 17. Only files above 100 MB go into a Release.
- Backtests run in GitHub Actions with `uv`, Python 3.12. No more than 8 parallel jobs in the repo; run one heavy job at a time.
- Never commit secrets. Keys live in repo secrets (APIFY_TOKEN, SUPADATA_API_KEY, TUBEALFRED_API_KEY).
- Before every push: `git fetch origin && git pull --rebase origin main`. Other chats work in the same repo at the same time.
- Every claim needs a written rule card before a backtest. State every choice. No look-ahead. Fees and slippage always on.
- Report real numbers, never estimates. If something was not verified, say so.

## Phase 0: Repo and docs
- [x] Public repo, README, AGENTS.md, MEMORY.md, PLAN.md, .gitignore
- [x] docs/data.md, docs/data-quality.md, docs/youtube-extraction.md
- [x] Makefile (all, refresh, validate, deep-validate, test)

## Phase 1: Market data (done)
- [x] Daily OHLCV for 521 tickers, 1962-01-02 to 2026-12-28, 4,457,696 rows
- [x] 5m BTC-USD from Binance since 2017-08, 983,477 rows
- [x] 1m BTC-USD rebuilt from Binance klines: 501,082 rows since 2026-01-15, 0 flat, 0 zero-volume, 0 gaps
- [x] 5m SPY 60 sessions, 5m QQQ 120 of 293 sessions, 1m SPY 7 sessions, 1m QQQ 240 of 242 sessions
- [x] Deep validation: 0 hard failures, 605 warnings, Yahoo cross-check exact
- [x] Full data copy in git: 527 Parquet files, 141.2 MB, largest 21.3 MB; data/README.md inventory; scripts/pull_data.sh sparse clone
- [x] Fresh sparse clone verified (AAPL daily 11,603 rows, BTC 1m 501,082 rows)

### Open data decisions for the owner
- [?] Intraday equity gaps: refill 5m QQQ (173 missing sessions), 1m SPY (short), 1m QQQ (2 days) from another source, or accept the short windows
- [?] Daily history before 2000 is partly close-only, and HUBB 1994-10-31 (+886%) and NVR 1993-10-01 (+2,633%) are unadjusted reverse splits. Suggested default OHLC backtest start: 2000-01-01
- [?] Daily BTC-USD (Yahoo) differs from Binance on 221 days. Pick one venue as the canonical BTC price
- [x] Repaired-row count fixed: manifest now says 14 repaired daily rows (full-build count), matching docs and MEMORY; the old 13 was refresh.py's 10-day incremental-window count
- [x] Data-freshness check in CI: `scripts/data/check_freshness.py` + `.github/workflows/data-freshness.yml` (daily 13:00 UTC and manual dispatch, read-only, 1 job; total 7 jobs). Fails if the newest daily equity date is older than 5 trading days or BTC 5m is older than 3 days; `--max-staleness-days` override; tests in `tests/test_freshness.py`

## Phase 2: Content collection
### YouTube transcripts (in progress)
- [x] Channel catalog: 11 seed channels in data/youtube/channels.yaml, 16 candidates in candidates.yaml, 165 RSS rows, 4,016 listed uploads
- [x] yt-dlp path (blocked from cloud IPs; kept as first try)
- [x] Apify `johnvc/YoutubeTranscripts` as the main source, up to 100 ids per call, metadata to the catalog
- [x] Supadata generate as the only fallback for captions-off videos, credit ledger, monthly cap 100
- [x] TubeAlfred client kept as an optional source, off by default, credit ledger, monthly cap 50
- [~] Backfill runs in youtube-backfill.yml: 236 transcripts so far (68 manual, 168 auto), Apify 233 of 1,800 runs (~$0.64), Supadata 62 of 100 credits
- [~] Keep dispatching runs until the pending backlog (117 rows, 70 of them captions-off) is small
- [ ] When Supadata credits reset in January, resume the captions-off queue (mostly 猫姐 and Money or Life)
- [ ] Skip cached captions-off rows in the attempt count while Supadata is capped
- [ ] Quality check on stored transcripts: flag transcripts much shorter than the video duration (the 946sFU0XHCc AI transcript was only ~1,100 chars for a 13 minute video), and re-fetch or mark partial
- [ ] Check the 32 transient Apify item errors and 13 `failed` rows; retry them
- [?] Choose which of the 16 candidate channels to promote into channels.yaml
- [ ] Promote chosen candidates and backfill them

### Blogs and written posts (in progress)
- [x] Find which channels have written versions: ARK Invest (ark-invest.com/articles), Brooks (brookspriceaction.com), 投机实验室 on X (@labspeculation, mirror haowenji.com), Money or Life on X and Patreon (partly paid), 猫姐 on X and Weibo, 罗尼 on Telegram (t.me/LNJYZN, public), Jay on X, 牛顿师兄 paid 知识星球
- [x] Telegram public channels read fine without login: `https://t.me/s/<channel>` returns the posts as HTML
- [x] X (Twitter) has no working free keyless route from a cloud IP: syndication, vxtwitter, fxtwitter, nitter forks and r.jina.ai all fail or return nothing
- [~] Build src/blog/ fetcher: RSS, sitemap, HTML index, Telegram; store clean text in data/blog/; daily workflow
- [ ] X access: add an Apify X scraper actor (small budget, e.g. apidojo/tweet-scraper) as an optional source behind a credit cap, or skip X if the cost is not worth it
- [ ] Decide how to treat X and Telegram posts that are shorter than the video (notes vs full text)
- [ ] Blog-to-video matching: link each post to the video on the same topic, and prefer the post when the text is a full version

## Phase 3: From text to claims
- [x] Claim schema: `schemas/claim.schema.json` + `docs/claims.md` (channel, source, timeframe, asset class, assets, direction/regime, entry/exit/stop/target/risk, filters, claimed result/numbers, testability, confidence, extractor, review)
- [x] Rule-based extractor (no key, no network): `src/claims/`, CLI `scripts/claims/extract.py`, incremental `data/claims/` (per-claim JSON, index.jsonl, processed.json, manifest.json), Parquet export, `.github/workflows/claims-daily.yml` (10:00 UTC), 6 offline fixtures, 16 offline tests; optional LLM pass documented only
- [x] Owner decisions (2026-12-29): keep all candidates (`--min-confidence` default 0); report default `--view testable` with `--view all`; Parquet leads with testable/partly_testable; scan filter `config/claims_sources.yaml` skips market-recap/news/research channels while text stays stored; `data/claims/review/needs-human.md` regenerated each run; quote cap 400 chars cut at sentence breaks (Chinese at commas, rule sentence whole); LLM pass stays out
- [x] Filter re-run on 580 stored sources: 13,496 candidates before -> 4,661 after (-8,835, -65.5%); 361 sources excluded, 219 scanned, 211 with claims; testable 70 / partly_testable 1,010 / not_testable 3,581 (before: 73 / 1,553 / 11,870)
- [x] First GitHub Actions manual dispatch of `claims-daily.yml`: run `52444137354` success (run 2; run 1 `52444006250` failed before `schemas/claim.schema.json` was pushed); tests passed, extract succeeded, summary written, data commit `3054993`; Parquet 4,661 rows / 859,193 bytes zstd:17; review markdown 4,591 needs_human claims
- [x] `docs/claims-shortlist.md`: top 15 testable claims ranked by ease on existing data (BTC 5m since 2017-08 / 1m since 2026-01-15, daily stocks 2000 onward)
- [ ] Optional LLM extractor pass behind a flag (same schema, validation, human review queue in `data/claims/review/`)
- [ ] Claim card writer: every claim gets a rule card in docs/strategies/ with all ambiguities resolved
- [ ] Claim deduplication and clustering (the same idea repeated across videos counts once for scoring, but the number of repeats matters)
- [ ] Triage: claims that can be backtested vs opinions and news talk that cannot
- [~] Manual review: generated queue `data/claims/review/needs-human.md` (4,591 claims, `decision:` lines) exists; no decisions recorded yet

## Phase 4: Backtests
- [x] First claim tested: MACD triple divergence (投机实验室, 946sFU0XHCc). Claim did not hold: 12 triple signals on 4h since 2022-07, not 4; 11 traded, 6 won, PF 1.02
- [x] Reusable pieces: resampling, cost model (0.05% taker per side + 1 tick slippage), 1% risk sizing, metrics, report writer, backtest-macd.yml workflow (36 s)
- [x] General backtest engine in src/backtest/: YAML specs, composable indicator/rule blocks (EMA, SMA, MACD, ADX, Stoch RSI, ATR, volume, swing, HTF filter), no-look-ahead bar loop, conservative intrabar stop/target, costs, fixed-risk 1x sizing, metrics, buy-and-hold benchmark, 200-run random-entry control, 70/30 walk-forward, yearly table, runner + workflow, offline tests; blocks cover the initial shortlist specs (extend as new claims need more)
- [x] Three initial claim specs + result cards: `2aa9e63198d017e3` (BTC 1h, 4h 200 EMA + ADX>50 + Stoch RSI cross), `93f4fb89a10d5b58` (BTC daily outside bar), `df5415f05762e4e7` (BTC daily buy-every-day control); specs in `specs/`, runner `scripts/backtest/run.py`, outputs `docs/strategies/<claim_id>.md` + `data/backtest/<claim_id>.json` + `data/backtest/summary.json`, workflow `.github/workflows/backtest.yml` (1 job, no secrets). No blocked specs. Results: 2aa9 -13.9% / 131 trades / PF 0.69; 93f4 +14.9% / 137 trades / PF 1.53 / 96th random percentile; df541 +34.3% / 1260 trades / PF 1.10 / 41st random percentile
- [x] Whole-shortlist specs: one YAML per claim in `docs/claims-shortlist.md` (all 15). 5 ready specs tested through the general engine: `0ea51420353dde27` (BTC 15m MACD triple divergence), `a5db66a995619ea6` (BTC 4h MACD triple divergence), `2aa9e63198d017e3` (BTC 1h), `93f4fb89a10d5b58` (BTC daily outside bar), `df5415f05762e4e7` (BTC daily buy-every-day control). 10 blocked specs with exact missing data/rule reasons (no proxy data, no guessing): `46fa43b22ad6b20d`, `609b561528766b13`, `242f92a1d357b3f2`, `447493867ff60685`, `6d2989961b8af214`, `095734a56b55dcf5`, `c81acb0abd8f34c9`, `1476abb0f1665be8`, `7c516c7303459e38`, `38c841fa9b3a680e`. Added `macd_triple_divergence` entry block reusing the existing causal detector; no other new indicators were needed (VWAP/Bollinger/ATR bands/Donchian/RSI divergence/previous-day high-low not required by a ready claim). Added `scripts/backtest/run_all.py`, workflow input `all: true`, combined `data/backtest/summary.json` with the required columns sorted by random-control percentile, `data/backtest/summary.md`, and `docs/backtest-methods.md` (multiple-testing caveat: 5 tests of 15 shortlist claims, 10 blocked). Reran all 5 ready specs (including the 3 existing) and full pytest: 204 passed. Results by random percentile: `93f4` 96.0% (+14.89%), `a5db` 66.5% (-13.50%), `0ea5` 44.0% (-96.56%), `df541` 41.5% (+34.28%), `2aa9` 36.5% (-13.93%).
- [ ] Add daily and 1h timeframes to the MACD rule card test (the first run only did 4h and 15m)
- [x] Rule-wording pass: read wider same-video transcript windows for 7 rule-blocked specs; 2 Qullamaggie claims moved to ready (`242f92a1d357b3f2`, `447493867ff60685`, TSLA daily, duplicate excerpts of one video, rule_source mixed, 35 trades, PF 1.97, +28.31%, 75.5th percentile). Added rule_source to every spec + summary column and one-line basis to every rule block; 5 specs stay blocked on rule detail, 3 on data with exact needed_data; docs/backtest-methods.md now says 7 tested / 8 blocked and that mixed/inferred rules are our reading.
- [~] Test the "10 indicators" video claim by claim as separate cards (tested shortlist items from this video: MACD triple divergence 15m/4h, ADX+Stoch RSI 1h, outside bar daily, buy-every-day control; other claims blocked on missing rule detail or data)
- [ ] Equity backtester: daily and intraday stock tests, long-only long/short, borrow and funding assumptions stated
- [ ] Forward-return scoring engine: for each channel's actionable call on a date, measure the return at 1 week, 1 month, 1 quarter, 1 year against a benchmark (SPY, BTC)
- [ ] Nightly or weekly batch runner that tests all new claims and stores results in a results index (data/results/)

## Phase 5: Scorecards and the red/black list
- [ ] Channel scorecard: number of claims tested, win rate, profit factor, average return at 1w / 1m / 1q / 1y vs benchmark, after costs, sample size, and a confidence note
- [ ] Scoring rules written down in docs/scoring.md before any list is published
- [ ] Red list = good, recommended creators; black list = not recommended; gray = too little data
- [ ] Generate list data (data/scorecards/index.json) from the results, never by hand
- [ ] Re-check and re-score every month

## Phase 6: GitHub Pages and the daily brief
- [ ] GitHub Pages site: red list and black list, each channel with score, tested claims, and links to the rule cards and the backtest reports
- [ ] Daily 08:00 ET English brief for red-list non-EN/ZH creators (new video, summary, any testable claim)
- [ ] Keep the nightly check that looks for new content and starts the classification step

## Phase 7: Maintenance
- [ ] Secrets rotation note in docs
- [ ] Budgets written down: Apify 1,800 runs/month free, Supadata 100 credits/month, TubeAlfred 50/month
- [ ] Remove temp bootstrap workflows after each use
- [ ] Archive old chats and keep MEMORY.md tidy

## Next up (in order)
1. Finish the transcript backfill run loop (chat: YouTube extractor and backfill).
2. Finish the blog and Telegram fetcher, and decide on X via Apify (chat: Blog sources for channels).
3. [done] Claim schema and extractor built; owner decisions applied; top-15 shortlist in `docs/claims-shortlist.md`.
4. General backtest engine and the forward-return scoring engine.
5. Scorecards, then the red/black list, then the Pages site.
