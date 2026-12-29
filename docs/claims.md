# Claims: schema and rule-based extractor (Phase 3)

This step turns collected text (YouTube transcripts and written blog/Telegram posts) into structured trading claims. One claim is one testable statement. The schema is `schemas/claim.schema.json`; the deterministic extractor lives in `src/claims/` and the CLI is `scripts/claims/extract.py`. The extractor needs no API key and no network. It reads `data/youtube/` and `data/blog/` and never modifies them. `config/claims_sources.yaml` controls which sources are scanned for claims; excluded sources stay stored as text.

The rule extractor runs first. A language-model pass is a later, optional step (see the last section); it is not implemented and is not required for the current pipeline.

## Claim schema

Every claim record validates against `schemas/claim.schema.json` (JSON Schema Draft 2020-12). All fields are present; unknown values are `null` or an empty list.

| Field | Type | Meaning |
| --- | --- | --- |
| `claim_id` | string, `^[0-9a-f]{16}$` | Stable id: first 16 hex chars of `sha1(channel_key + "\|" + normalised_rule_signature)`. `channel_key` is `channel_id` (fallback channel name). The signature is built from lower-cased, whitespace/punctuation-stripped direction, regime, timeframe, sorted assets, sorted filters and the entry/exit/stop/target/risk rule sentences. Re-running gives the same id. |
| `channel` | string | Channel name. |
| `channel_id` | string | YouTube channel id (or the blog item's channel id). |
| `source_type` | enum | `video`, `blog`, `telegram`, `post`. Blog RSS/HTML items are `blog`; Telegram posts are `telegram`; X-like posts are `post`. |
| `source_id` | string | `video_id` for a video; `item_id` for a blog or Telegram item. |
| `source_url` | string or null | URL of the video or written post. |
| `published_at` | date-time string (UTC) or null | Source publish time when known. |
| `title` | string | Video or post title. |
| `language` | string | Source language (`en`, `zh-Hans`, `zh-Hant`, ...). |
| `quoted_text` | string | The exact rule sentence plus the two sentences before and after (see "Claim window"). |
| `asset_class` | enum or null | `crypto`, `equity`, `etf`, `futures`, `fx`. |
| `assets` | array of strings | Canonical tickers/symbols named in the window: `SPY`, `QQQ`, `AAPL`, `BTC`, `ETH`, `GOLD`, `NQ`, `ES`, `GC`, `CL`, `DXY`, ... Chinese names map to symbols (`比特币` -> `BTC`, `黄金` -> `GOLD`, `标普` -> `SPY`, `纳指` -> `QQQ`). |
| `timeframe` | enum or null | `1m`, `5m`, `15m`, `1h`, `4h`, `daily`, `weekly`. First named timeframe in the window wins. |
| `direction` | enum or null | `long`, `short`, `both`, `neutral`. |
| `regime` | string or null | Market state named in the window (trend, range, bull/bear, 震荡, 趋势, ...). |
| `entry_rule` | string or null | Rule sentence(s) that name entry/buy/sell-to-open. |
| `exit_rule` | string or null | Rule sentence(s) that name exit/close/take profit. |
| `stop_rule` | string or null | Rule sentence(s) that name stop loss. |
| `target_rule` | string or null | Rule sentence(s) that name target/take profit. |
| `risk_rule` | string or null | Rule sentence(s) that name position size or risk per trade. |
| `filters` | array of strings | Detected indicator/pattern filters: `macd`, `rsi`, `atr`, `kdj`, `ema`, `sma`, `vwap`, `moving_average`, `divergence`, `breakout`, `pullback`, `golden_cross`, `death_cross`, `bollinger`, `gap_fill`, `gap`, `volume`, `support`, `resistance`, `fibonacci`, `trend`, `order_flow`. |
| `costs_mentioned` | boolean | True when fees, slippage, commission or spread are named. |
| `claimed_result` | string or null | Sentence(s) with the creator's stated result (win rate, return, trade count, period). |
| `claimed_numbers` | object | `{win_rate_pct, return_pct, multiple, trade_count, period, raw}`. Numbers are parsed from digit forms and Chinese forms (`百分之...`, `一万`, `1万`, `十万`, `两千二百二十二`, `四次`, `出了4次`, `翻倍`, `10倍`, `x3`, `从2022年7月`, `2021-01`, `140 trades`). `raw` keeps matched snippets. |
| `testability` | enum | `testable`, `partly_testable`, `not_testable`. |
| `testability_reason` | string | Short reason and missing parts. |
| `confidence` | number 0..1 | Heuristic score from concrete parts. |
| `extractor` | enum | `rule_based` or `llm`. |
| `extractor_version` | string | `rules-v1` for the current extractor. |
| `review` | enum | `pending`, `accepted`, `rejected`, `needs_human`. Default `pending` for testable claims with confidence >= 0.5, else `needs_human`. |

### Claim window

Text is split into sentences by punctuation (`.!?。！？；;`) and newlines. Unpunctuated Chinese transcripts (spaces between spoken phrases) are grouped into ~45-character sentence units, and Chinese text with no spaces at all is cut into 50-character units, so a window has enough context. A long unpunctuated Chinese sentence (over 60 characters) is also cut at commas (`，`/`,`) into shorter units. A candidate sentence can be the rule sentence; the quote is that sentence plus two sentences before and two after (or fewer at the edges).

The quote is exact source text, not a summary. It is capped at about 400 characters (`MAX_QUOTE_CHARS`): context is trimmed from the far ends at sentence breaks, and the rule sentence is kept whole. For an unpunctuated Chinese sentence longer than the cap, the split at commas keeps the rule sentence together as far as the cap allows. Uppercase tickers are checked against the repo ticker universe (`data/universe.json`) to avoid matching acronyms such as ADR or POC.

### Score and testability

Confidence starts at 0.10 and adds 0.20 for an asset, 0.15 for a timeframe, 0.15 for entry, 0.05 for exit, 0.10 for stop, 0.05 for target, 0.05 for risk, 0.05 for filters, 0.10 for claimed numbers, 0.05 for direction. It is capped at 1.0.

- No asset and no timeframe: confidence capped at 0.20; `not_testable`.
- Missing asset or timeframe: confidence capped at 0.55; `partly_testable`.
- Asset and timeframe and entry and at least one of exit/stop/target: `testable`.
- Everything else: `partly_testable`.

### Rule sentences and skipped text

A sentence is a candidate when it has core trading action vocabulary (`buy`, `sell`, `entry`, `exit`, `stop loss`, `take profit`, `target`, `买入`, `卖出`, `进场`, `出场`, `止损`, `止盈`, `目标`, ...), or an indicator/pattern plus a trigger (`when`, `if`, `break`, `cross`, `跌破`, `突破`, `形成`, `回调`, ...), or a position/risk statement with a number. Supporting vocabulary covers `MACD`, `RSI`, `ATR`, `KDJ`, `EMA`, `SMA`, `布林`, `均线`, `背离`, `缺口`, `缺口回补`, `金叉`, `死叉`, `突破`, `回调`, `仓位`, `风险`, `1m`/`5m`/`15m`/`1h`/`4h`/`daily`/`weekly` and Chinese forms `1分钟`, `5分钟`, `15分钟`, `一小时`, `4小时`, `日线`, `周线`.

Pure news, interviews, biography, greetings, promos and market commentary with no rule produce no claim. The negative fixture in the tests must yield zero claims.

## Storage

Under `data/claims/`:

- `<channel_slug>/<claim_id>.json`: one full claim per file.
- `index.jsonl`: one light row per claim (all fields except `quoted_text`, plus `channel_slug`). This is the incremental state.
- `processed.json`: processed source keys (`video:<video_id>`, `blog:<item_id>`, `telegram:<item_id>`), including sources with zero claims, with claim and duplicate counts.
- `review/needs-human.md`: generated on every non-dry run. One section per `review=needs_human` claim with channel, confidence, testability, assets, timeframe, quote and a blank `decision: ` line. Set it to `accept` or `reject` (with an optional reason). The file path is recorded in `manifest.json` as `review_file` / `review_markdown`.
- `manifest.json`: counts (totals, per channel and testability, per source type, asset class, timeframe, review, last run).
- `parquet/claims.parquet`: optional Parquet export (zstd level 17), arrays as list columns and claimed numbers flattened plus JSON. Rows are sorted by testability rank (`testable` 0, `partly_testable` 1, `not_testable` 2, column `testability_rank`), then confidence descending, so testable and partly_testable claims lead the file. All stored claims are kept.

The runner reads `data/claims/index.jsonl` and `processed.json`, skips already processed sources unless `--force`, and never writes to `data/youtube/` or `data/blog/`. With `--force`, old claim files and index rows for a reprocessed source are removed before the new claims are written. Globally identical rule signatures in the same channel collide on `claim_id`; the first occurrence is kept and later repeats count as duplicates. When the scan config excludes a channel or source type, claims for those sources are pruned from `data/claims` on the next run (`claims_pruned_excluded` in the summary) and their processed entries are removed.

## Scan filter config

`config/claims_sources.yaml` is a per-channel and per-source-type switch in the style of `data/youtube/sources.yaml`. The video and blog pipelines still collect and store all text; this config only decides what the claim extractor scans.

Precedence for a source:

1. channel entry `source_types.<source_type>` (`video`, `blog`, `telegram`, `post`)
2. channel entry `scan`
3. top-level `source_types.<source_type>`
4. top-level `default_scan`

Current decisions:

- Scanned: 投机实验室 (Speculation Lab), 罗尼交易指南, The Inner Circle Trader, The Rumers videos only (`video: true`; their blog/telegram/post off, so the newsletter/commentary is stored but not scanned).
- Stored but not scanned: Brooks Trading Course (daily reports, video + blog), ARK Invest, StockTalkwithJay美股, 美股投资网 (tradesmax, videos + articles), XTrader猫姐美股, Money or Life 美股频道, 牛顿师兄.
- `--sources-config ""` disables the filter; this is how the before/after candidate counts in the report were measured.

## CLI

```sh
# all sources, scan config on, store every candidate, write data/claims and Parquet
python3 scripts/claims/extract.py --source all --export-parquet

# one channel, limited sources
python3 scripts/claims/extract.py --source blog --channel 罗尼交易指南 --limit 5

# dry run (no writes)
python3 scripts/claims/extract.py --source all --dry-run --limit 10

# reprocess sources already handled
python3 scripts/claims/extract.py --source youtube --force

# report counts per channel and per testability, plus top 5 claims (default view=testable)
python3 scripts/claims/extract.py --report --top 5

# report all stored claims, including not_testable
python3 scripts/claims/extract.py --report --view all --top 0

# measure the drop caused by the scan config (filter off)
python3 scripts/claims/extract.py --source all --force --sources-config ""

# Parquet only
python3 scripts/claims/export_parquet.py
```

Options: `--source youtube|blog|all`, `--channel` (all, or comma-separated id/name/slug), `--limit` (max sources this run, 0 = all), `--min-confidence` (0..1, default `0.0`: store every candidate), `--view testable|all` (report view, default `testable`), `--force`, `--dry-run`, `--report`, `--top`, `--export-parquet`, `--data-dir`, `--sources-file`, `--sources-config` (default `config/claims_sources.yaml`; empty string turns the filter off), `--out`.

## Owner decisions applied (2026-12-29)

1. **Keep all candidates, stricter default view.** `--min-confidence` defaults to `0.0`, so the daily job stores every candidate. `--view` defaults to `testable`: the report shows only `testable` and `partly_testable` (hiding `not_testable`, with the hidden count printed), and the Parquet file leads with testable/partly_testable claims. `--view all` restores the full view.
2. **No market-recap scanning.** `config/claims_sources.yaml` excludes daily market reports, newsletters, research and news channels at the scan step; the text remains in `data/youtube` and `data/blog`. On the current 580 stored sources (2026-12-29) the candidate count dropped from 13,496 to 4,661. Filter off: 580 sources processed, 488 with claims, 13,496 claims (73 testable / 1,553 partly_testable / 11,870 not_testable). Filter on (workflow run): `sources_seen` 580, `sources_excluded` 361, `sources_processed` 219, `sources_with_claims` 211, `claims_created` 4,661, `claims_duplicates` 262; 4,661 stored claims (70 testable / 1,010 partly_testable / 3,581 not_testable). A filter-on run over already stored claims pruned 8,835 excluded claims (`claims_pruned_excluded`).
3. **LLM pass stays out.** The LLM section below remains documentation only; no LLM code is enabled.
4. **Review markdown.** `data/claims/review/needs-human.md` is regenerated on every non-dry run with every `needs_human` claim, channel, confidence, quote and a blank `decision: ` line.
5. **Tighter quote window.** Quotes are capped at about 400 characters and trimmed at sentence breaks; unpunctuated Chinese is cut at commas while keeping the rule sentence whole.
6. **Workflow run.** `claims-daily.yml` was dispatched manually after this code landed. Run `52444137354` (run number 2, commit `821e8fd`) succeeded: offline tests passed, extract succeeded, summary written, and `data/claims` was committed as `3054993`. Summary: total 4,661 claims | view=testable (1,080 shown, hidden not_testable=3,581); testable 70 / partly_testable 1,010 / not_testable 3,581; Parquet 4,661 rows, 859,193 bytes zstd:17; `needs-human.md` 4,591 claims. A first attempt (`52444006250`) failed because `schemas/claim.schema.json` was not yet pushed; the schema was added in `821e8fd` and the workflow was re-run.

## Daily workflow

`.github/workflows/claims-daily.yml` runs at 10:00 UTC (after the YouTube daily at 06:00 and the blog daily at 07:00), and can be dispatched manually with inputs `source`, `channel`, `limit`, `min_confidence` and `force`. It is one job, uses no secrets, runs the offline claims tests, extracts claims from stored data with `--sources-config config/claims_sources.yaml --export-parquet`, writes a short summary to the run page (view=testable top 5, plus view=all for all stored claims), uploads the run log/JSON, and commits `data/claims` with a rebase-and-push retry loop. The run also regenerates `data/claims/review/needs-human.md`.

## Tests

`tests/claims/test_claims.py` is offline and uses 6 hand-written fixtures: two Chinese transcripts, one English video, one Telegram post, one English article, and one negative news/interview text that must yield no claims. Tests cover schema validation, the claim window cut, the 400-character quote cap, Chinese comma splitting, Chinese number parsing, field extraction, idempotency (second run skips sources; `--force` gives the same claims without duplicates), scan-config exclusion and pruning, review markdown generation, report views (`testable` vs `all`), Parquet testability order, and the input directories unchanged. Current result: 16 passed.

## LLM pass: later option only

Not implemented in this phase. The rule extractor is the source of truth first.

If the owner later wants higher recall or better field filling, add an optional model pass behind a flag, for example `python3 scripts/claims/extract.py --extractor llm --llm-model <model> --llm-max-sources N`. Rules:

- Off by default. The rule extractor stays the baseline.
- Same output schema (`schemas/claim.schema.json`); every model claim must pass schema validation before it is stored.
- Keep `extractor: "llm"` and a model identifier in `extractor_version`.
- API keys stay in repo secrets or environment variables, never in the repo.
- Store the same `data/claims/<channel_slug>/<claim_id>.json`, `index.jsonl` and `manifest.json` layout.
- Write ambiguous or low-confidence model claims to the human review queue in `data/claims/review/` (one JSON per item, same schema plus review notes). A person sets `review` to `accepted` or `rejected`; only accepted claims enter the backtest pipeline.
- The rule extractor's `review: "needs_human"` claims already have the generated markdown queue `data/claims/review/needs-human.md` (channel, confidence, quote, blank `decision:` line). The LLM pass can reuse the same folder.

## What a claim card still needs for a backtest

A claim record is structured input, not a full rule card. The backtest pipeline still needs the explicit choices that `docs/strategies/macd-triple-divergence.md` lists: data venue, bar alignment, indicator parameters, entries, stops, targets, sizing, costs, and robustness variants. A `testable` claim has enough fields for that card-writing step; a `partly_testable` claim goes to human review first.


## Blog prose diagnosis (2026-12-29, first pass)

This is the first, 20-post pass. The later 60-post sample and second reader pass are in "15-post sample per written creator (2026-12-29)" below.

### Why 344 claims became 0 testable

The 344 claims were real claims (not an empty scan): all five new channels have `scan: true` and `source_types.blog: true` in `config/claims_sources.yaml`; no post was excluded by the channel/skip filter. On the 20 most rule-like posts below, the scan filter only dropped promo/news sentences, not rule sentences. The failure was in the strict rule detector and the blog testability rule:

- The parser looked for speech-shaped phrases and missed written-prose shapes: bare `short SPY` and `cover the short position`, `initiate a short position`, `20-period moving average crosses above`, `sell after N days`, `hold until ...`, `on the daily chart` / `trading day`, `$SPY`, `SPX`, `Nasdaq-100`/`QQQ`, and `BTC`.
- The strict check required **both** a stop and a target/exit. Written strategy posts usually state entry + exit (`buy when ...; sell after 5 days`) and often say `no stop-loss`; that was treated as a missing stop or, worse, the negation was read as a stop. A blog rule is now testable with entry + exit **or** stop, plus asset and timeframe; absent fields still stay partly/not testable.
- Some posts only state an entry example (Algomatic entry list) or only exits (Algomatic exit list), or are research/commentary without a single rule (most Algorithmic Advantage and HangukQuant posts). Those correctly remain partial or untestable.

### 20 rule-like posts (before -> after this change)

Required fields for a testable rule: asset, timeframe, entry condition, and exit or stop (the old detector also demanded a separate stop and target).

| # | Source / post | Claim text (short) | Strict fields needed | Missing before -> after |
| --- | --- | --- | --- | --- |
| 1 | Quantified Strategies - Does Short Selling Work Better in Bear Markets? | "If today's close is higher than yesterday's close, short SPY at the close. Cover the short position at the close of the following trading day." | asset SPY, timeframe, entry short on up day, exit cover next day | timeframe + parser (bare short/cover) + old stop requirement; after: testable (exit, no stop stated) |
| 2 | Quantified Strategies - A 24-Hour Trading Strategy in USO | "We buy USO at the close of the first trading day after WTI crude oil futures expiration. We sell at the close of the following trading day." | asset USO/CL, timeframe, entry, exit | timeframe + generic calendar entry not parsed; after: testable, spec blocked (calendar/time exit not an engine block) |
| 3 | Quantified Strategies - What Happens to Stocks When They Are Added to the Nasdaq-100? | "We buy when it is included and sell after N days." / "Buy the stock at the close N trading days before it enters the index. Sell at the close on the last trading day before official index inclusion." | asset QQQ, timeframe, entry, exit | timeframe + "sell after N days"/event entry + stop; after: testable, spec blocked (event entry/time exit) |
| 4 | Quantified Strategies - Gold's December-January Rally | "Buy at the close on the first trading day after calendar day 15 in December. Sell at the close on the first trading day in January after calendar day 15." | asset GOLD, timeframe, entry, exit | timeframe + stop; after: testable, spec blocked (no stored GOLD daily data) |
| 5 | Quantified Strategies - The Santa Claus Rally In Stocks | "Buy at the close ... Sell at the close ..." | asset SPY, timeframe, entry, exit | timeframe + stop; after: testable, spec blocked (calendar/time exit) |
| 6 | Quantified Strategies - A Crude Oil Trading Strategy: Weakness And Rebound | "Short USO at the close before futures expiration. Cover the short position at the close ... and immediately go long. Sell the long position at the close of the next day." | asset USO/CL, timeframe, entry, exit | timeframe + bare short/cover + stop; after: testable, spec blocked (no stored USO daily data) |
| 7 | PyQuant News - Evaluate A Real Trading Strategy With Python and Pandas | "Buy and hold TLT during the last week of the month. Short and hold TLT during the first week of the month." | asset TLT, timeframe, entry, exit or stop | exit/stop absent (hold period is not a sell rule); stays partly_testable |
| 8 | PyQuant News - Build and run a backtest like the pros | "daily portfolio weights ... out-of-sample data ..." | asset, timeframe, entry, exit | no entry/exit rule (method article); not testable |
| 9 | PyQuant News - 10 ways to find systematic trading strategies | "The system will buy when the price is too low and sell when it returns to fair value." | asset, timeframe, entry, exit | asset + timeframe + stop absent; stays not/partly testable |
| 10 | PyQuant News - The 8-step framework for algo trading strategies | "Step 5: The backtest setup ..." | asset, timeframe, entry, exit | no concrete asset/entry/exit; not testable |
| 11 | Algomatic Trading Database - 11 Essential Exits for Trend-Following Strategies | "Exit: When price closes below the highest high since entry minus a multiple of ATR." / "Exit: When price closes back below the moving average..." | asset, timeframe, entry, exit | entry absent (post only lists exits) + asset/timeframe absent; stays partly/not testable |
| 12 | Algomatic Trading Database - 8 Simple Entry Signals for Trend-Following Strategies | "For example, buy when the 20-period moving average crosses above the 50-period moving average." | asset, timeframe, entry, exit or stop | asset/timeframe + exit/stop absent (entry-only post); parser now recognises MA cross, still partly |
| 13 | Algomatic Trading Database - If I Started Algo Trading From Zero in 2027 | "You buy after a few down days or when the close is near the bottom of the day's range, and you sell when the price bounces back." | asset SPY/QQQ, timeframe daily, entry, exit | stop absent + prose entry/exit not parsed; after: testable (exit close_in_profit default, signal-bar stop default for engine), one ready spec ran |
| 14 | Algomatic Trading Database - Your Filter Probably Isn't Working | "There's a filter in it: the entry only fires if 2-day RSI is below 90." | asset COIN/QQQ, timeframe daily, entry, exit or stop | exit/stop absent (filter discussion, no complete rule); stays partly |
| 15 | The Algorithmic Advantage - Part 8: Dials, Not Edges | "everything in my research just blocks entries when the regime shifts. Let the open trades exit naturally." | asset QQQ/SPY, timeframe weekly, entry, exit or stop | no single explicit entry/exit/stop rule (research discussion); stays not testable |
| 16 | The Algorithmic Advantage - Part 5: Half a Million Backtests & a Coin Flip | "The regime's real job is the tail, not the return." | asset, timeframe, entry, exit | no rule sentence (results discussion); no claim / not testable |
| 17 | The Algorithmic Advantage - Part 2: The Questions Before the Backtest | "weekly rotation ... SPX ..." | asset, timeframe, entry, exit | no entry/exit/stop rule; not testable |
| 18 | The Algorithmic Advantage - Part 9: The Reckoning | "Position count ... ranking pays ... stop extreme events ..." | asset, timeframe, entry, exit | no executable entry/exit/stop; not testable |
| 19 | HangukQuant Research - HFT MM: Detailed Guide to Queue Modelling and Calibration | "The following invariants must hold..." | asset, timeframe, entry, exit | no trading rule (technical research); not testable |
| 20 | HangukQuant Research - HFT Event Journaling / Introduce QuantTerminal | "The compiler then appends the original binary records to a daily .qet file." | asset, timeframe, entry, exit | no entry/exit/stop rule; not testable |

**Result after fixes:** 381 blog claims across the five channels, **25 testable** (24 Quantified Strategies, 1 Algomatic Trading Database; PyQuant/Algorithmic Advantage/HangukQuant 0 because those posts contain no complete executable rule). 9 new specs were generated (1 ready, 8 blocked by missing engine block/data); the new ready spec ran on SPY daily (2 trades, too few for scoring). All five new channels stay gray (fewer than 3 tested claims / insufficient trades).

### What changed for blog prose

- `src/claims/complete_rules.py`: added moving-average names and periods (`20-period moving average`), `\$SPY`/`SPX`/`Nasdaq-100`/`BTC` asset recognition via `src/claims/extractor.py`; `short SPY`/`initiate a short`/`cover` entry/exit shapes; `sell after N days`, `hold until ...`, `sell at the close`, `cover the short position`; `on the daily chart`, `trading day`, `N-day` daily timeframe; multi-sentence rule windows (blog window 3 sentences before/after); negated `no stop-loss`/`no profit target` no longer fills a stop or target.
- `src/claims/extractor.py`: blog testability requires asset + timeframe + entry + (exit **or** stop); video/telegram/post scoring is unchanged; `source_type: blog` is preserved; claim window for blog is 3 sentences before/after and adjacent rule sentences join.
- `src/claims/cluster.py`: blog clusters with entry + exit are eligible for spec generation even without a separate stop.
- `scripts/backtest/make_specs.py`: parses `20-period moving average` periods; for blog claims without a stop uses the documented plain default signal-bar extreme stop; handles discretionary bounce exits with the existing `close_in_profit` block; blocked specs still record why no existing block fits.
- Skip filter: all five channels are scanned (`scan: true`); no post-level skip was active on the 20 posts. Sentence skipping only removed promo/no-rule text; no rule sentence was dropped as news/opinion. No loosening was needed beyond the parser/negation fixes above.


## 15-post sample per written creator (2026-12-29)

This is the second written-prose pass. It starts from the stored manifest at `075fde49` (8,380 claims, 604 testable) and asks why four tracked written-only creators are still gray: The Algorithmic Advantage (80 free posts stored), PyQuant News (408), HangukQuant Research (153), Algomatic Trading Database (64). For each creator, 15 free posts were sampled evenly across the chronological list and read whole (60 posts total; only stored free text, no paid posts, no network). Quotes below are real source sentences; `docs/claims.md` records the shapes, not a substitute for the stored post.

### Sentence shapes by creator

| Creator | Entry in words | Named indicator / period | Stop | Exit / holding time | Named asset / timeframe | Result of the 15-post sample |
| --- | --- | --- | --- | --- | --- | --- |
| The Algorithmic Advantage | "if a market is above its one-year moving average, they go long; if below, they go short." (`f85aa53a2d6c805d`) | "one-year moving average" (same quote); "Entry and exit rules are clearly defined using Keltner Channels and Donchian Channels (a combined approach – whichever is hit first)." (`3b6bb9aee7af0bc5`) | No concrete numeric/price stop in the sample; the Gary Antonacci post discusses "volatility-targeted position sizing", which is sizing, not a stop. | No executable exit sentence in the sample; the Keltner/Donchian sentence names entry and exit channels but gives no rule levels. No explicit holding time. | "this model trades 22 futures markets across currencies, bonds, and commodities." (`f85aa53a2d6c805d`) — no single ticker and no bar timeframe tied to the rule. | Most sampled posts are interviews/research/Part Time Trader essays. No new complete testable rule in these 15. The existing 2 testable claims come from a post that explicitly names SPX/VIX/SPY, daily bars, entry and exit (`54906bf20717604f`). |
| PyQuant News | "At the close of the second-to-last trading day each month, go long TLT and short SPY in equal dollar amounts." (`e3e22de47fd85faf`); "The strategy buys when the z-score drops below -1.5 and exits when the price returns to its average (the z-score crosses above 0)." (`26a9b9bbc8060e1f`) | "A buy signal occurs when the 50-day SMA crosses above the 200-day SMA, and a sell signal occurs when the 50-day SMA crosses below the 200-day SMA." (`ec991f5a5907fdda` — this post names no asset, so it stays `partly_testable`) | "we'll implement a 20% trailing stop loss (TSL)." (`67a2ba44a847a464`, already testable TSLA 1h) | "At the close on the first trading day of the new month, close both trades and flip—now go long SPY, short TLT." (`e3e22de47fd85faf`); "Hold through the last day." (same post) | TLT and SPY; "trading day each month" (`e3e22de47fd85faf`) and "On the daily chart" in several tutorials. | Many tutorials name no asset (e.g. `ec991f5a5907fdda`, `8aeb04336c5a561f`, `58ca97c432a4182c`) and honestly stay partial. Real rules with asset + timeframe + entry + exit now parse: TLT/SPY swap, SPY z-score, MSFT/SPY moving-average examples, AAPL MACD/MA tutorials, BTC 1h MA cross. |
| HangukQuant Research | "we want to go long the most negative FR pair, so we get paid funding." (`2d5364a4a6dcc851`) | "A reasonable approach would be to take the Bollinger band of the price basis, which we can take as a proxy for both the price and funding arbitrage as exit rule." (`2d5364a4a6dcc851`) — indicator named, no period | No stop rule in the sampled posts. | The Bollinger sentence is an exit idea, not a fully specified exit; no holding time. | No single ticker or bar timeframe is tied to a rule; the post discusses generic funding pairs (BIN/HYP, ema_diff/fr_diff). | All 15 sampled posts are infrastructure, execution notes, promotions or research. No post states a complete testable rule. HangukQuant stays 0 testable out of 153 free posts; this is an honest no-rule result, not a parser failure. |
| Algomatic Trading Database | "The strategy buys when:" followed by "The MACD line is above 0", "The MACD histogram forms a \"hook\" (changes direction after a pullback)", "A Hull Moving Average then confirms the short-term trend." (`6db27042d10066c0`); "It buys when 10-day momentum crosses above zero and exits when the close rises above the high of five days earlier, with ATR-based position sizing." (`f93db0285d7a22e1`) | "10-day momentum" (`f93db0285d7a22e1`); MACD and Hull Moving Average (`6db27042d10066c0`, no periods stated in that post) | No stop in `6db27042d10066c0` or `f93db0285d7a22e1`; "ATR-based position sizing" is sizing, not a stop. A premium teaser mentions "ATR-based stop loss." without enough free detail. | "Sell after three bullish days in a row, OR" / "Sell after 10 trading days" (`6db27042d10066c0`); "exits when the close rises above the high of five days earlier" (`f93db0285d7a22e1`) | GOLD (`6db27042d10066c0`), daily from "10 trading days"/"3-Day or 10-Day Exit"; "trades the Nasdaq 100 CFD on daily bars, long only." (`f93db0285d7a22e1`) | Real rule posts exist and are now parsed. Marketing teasers stay out: "This daily swing system buys oversold pullbacks in an up-trend and exits on either a quick rebound or a moving-average cross." / "All rules and code in welcome mail when you subscribe." (`bec31bece2f82875`) and "Enters deep dips in strong uptrends, exits on quick rebounds." (`ef63c8f1ad95ea69`) have no concrete period/level and are premium teasers. |

### Patterns added (blog prose only)

All new patterns apply only when `source_type == "blog"`; video/telegram/post parsing keeps the old patterns. Paid/premium windows stay skipped. Testability is unchanged: asset + timeframe + entry + (exit or stop).

| Phrase shape | Maps to | Claim fields filled | Real example |
| --- | --- | --- | --- |
| Third-person written action verbs: `buys`, `enters`, `goes long`, `goes short`, `sells`, `exits` | entry or exit action | `entry_rule` / `exit_rule`; `rules_normalised.entry_blocks` / `target_rule` (`exit_condition`); `direction` | "The strategy buys when:" (`6db27042d10066c0`); "When the 14-day moving average crosses over a 50-day moving average, the strategy buys 100 shares." / "it sells them." (`fdc16e05b20f9122`); "It buys when 10-day momentum crosses above zero and exits when..." (`f93db0285d7a22e1`) |
| Signal-noun phrasing: `buy signal`, `sell signal`, `it's a sell signal`, `counts as a sell signal`, `sell signal occurs` | entry/exit action; `sell signal` and `crosses above/below` count as target/exit content | `entry_rule` / `exit_rule`; `rules_normalised.target_rule` (`exit_condition`) | "A buy signal occurs when the 50-day SMA crosses above the 200-day SMA, and a sell signal occurs when the 50-day SMA crosses below the 200-day SMA." (`ec991f5a5907fdda`); "Conversely, when it crosses below, it's a sell signal." (`e0d1214a40baa636`); "The reverse counts as a sell signal." (`91194b36b0279496`) |
| Multi-trade close: `close both trades`, `close both positions`, `close all positions`, `close the trades` | exit action | `exit_rule`; `rules_normalised.target_rule` (`exit_condition`); no look-ahead added | "At the close on the first trading day of the new month, close both trades and flip—now go long SPY, short TLT." (`e3e22de47fd85faf`) |
| Written shorthand `short-term average` / `long-term average` | moving-average condition (MA) | condition content and crossover block; fills `entry_blocks` | "buys when the short-term average crosses above the long-term average" (`91194b36b0279496`) |

Guards kept and added with these phrases:
- An entry clause is separated from an exit clause in the same sentence (`"buys when ... and exits when ..."`), so an exit-side word such as "rebound" cannot satisfy the entry condition. This keeps vague teasers (`bec31...`, `ef63...`) out.
- Hyphenated words such as `re-enters` do not match `enters`; the generic noun phrase `buy/sell signals` does not match the action verb `buy`.
- A free post window that explicitly says the rule is premium (`Access via Premium subscription`, `Premium members get full access to the exact rules`, `Premium members will receive`, `Upgrade to Premium to unlock`, `All rules and code in welcome mail when you subscribe`) is skipped, so paid teasers do not become free testable claims.
- The 8-per-channel/20-overall clustering selection cap is untouched. No specs were written and no backtests were run.

### Extraction before and after

Before = stored `data/claims/manifest.json` at `075fde49`; after = full blog re-extraction `scripts/claims/extract.py --source blog --force --export-parquet` in this pass (all five written channels; video/telegram claim records were left as stored). Candidates and claims are the stored claim records; the testable definition is the same blog rule (asset + timeframe + entry + exit or stop), and the stricter non-blog rule is unchanged.

| Measure | Before (`075fde49` stored) | After full re-extract |
| --- | ---: | ---: |
| Total claims / candidates | 8,380 | 8,522 |
| Testable claims | 604 | 642 |
| Partly testable | 2,732 | 2,726 |
| Not testable | 5,044 | 5,154 |
| PyQuant News: claims / testable | 931 / 12 | 963 / 26 |
| Algomatic Trading Database: claims / testable | 382 / 16 | 406 / 22 |
| The Algorithmic Advantage: claims / testable | 310 / 2 | 348 / 2 |
| HangukQuant Research: claims / testable | 71 / 0 | 73 / 0 |

The blog re-extract also refreshed previously stored blog claims that were behind the current stored post set and added 18 testable claims in Quantified Strategies (another written channel, 92 -> 110). On the four creators the new testable rules are in PyQuant News (8 new testable source posts, net +14 claims) and Algomatic Trading Database (2 new testable source posts, net +6 claims); The Algorithmic Advantage stays at its 2 existing testable claims and HangukQuant stays at 0. New testable rule records include:

- PyQuant News: `e3e22de47fd85faf` TLT/SPY daily long-short swap; `26a9b9bbc8060e1f` SPY daily z-score; `91194b36b0279496` MSFT daily short/long-average crossover; `fdc16e05b20f9122` SPY daily 14/50 MA cross; `031bbf9300ebddca` AAPL daily MACD 12/26/9 cross; `e0d1214a40baa636` BTC 1h short/long MA cross; `e0454ebf20931fba` AAPL daily short/long MA cross; `ed5a05fba2144364` BTC/ETH daily 50/200 MA cross.
- Algomatic Trading Database: `6db27042d10066c0` GOLD daily MACD/Hull hook with 3-day/10-day exits; `f93db0285d7a22e1` QQQ daily 10-day momentum with five-day-high exit.
- Existing testable posts also gained new windows from the broadened prose shapes (for example `ad0cada53a5fb199`, `8cd2d77446ebc0bc`, `233480a8ab11684c`, `f6a6412324c34b78` in Algomatic; `7f74b2e916b723b3` in PyQuant). These are repeat claim records, not new strategies.

The new claims are written as structured rule records / rule cards in `data/claims/` (quote, entry blocks, exit/stop, asset, timeframe, direction) and were put through the existing pipeline up to clustering. `specs/` and the backtest engine were not touched, the 8-per-channel selection cap was not lifted, and no backtests were run. Clustering rebuilt `data/claims/clusters.json` and `clusters.md`: 200 clusters from 642 testable claims overall. Per the four creators: **PyQuant News 11 clusters** (from 26 testable claims), **Algomatic Trading Database 10 clusters** (from 22), **The Algorithmic Advantage 2 clusters** (from 2), **HangukQuant Research 0 clusters**. The per-channel selection cap remains 8.

### Tests added

`tests/claims/test_blog_prose.py` now covers the new shapes (`close both trades`, third-person `buys`/`exits`, signal nouns, `short-term average`, premium teaser skip) and has a positive and a negative fixture post in the style of each of the four creators: PyQuant tutorial, Algomatic strategy/portfolio promo, Algorithmic Advantage research note and HangukQuant execution note.
