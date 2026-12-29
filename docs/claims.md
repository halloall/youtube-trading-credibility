# Claims: schema and rule-based extractor (Phase 3)

This step turns collected text (YouTube transcripts and written blog/Telegram posts) into structured trading claims. One claim is one testable statement. The schema is `schemas/claim.schema.json`; the deterministic extractor lives in `src/claims/` and the CLI is `scripts/claims/extract.py`. The extractor needs no API key and no network. It reads `data/youtube/` and `data/blog/` and never modifies them. `config/claims_sources.yaml` controls which sources are scanned for claims; excluded sources stay stored as text.

The rule extractor runs first. A language-model pass is a later, optional step (see the last section); it is not implemented and is not required for the current pipeline.

## Free-archive mining pass (2026-12-29)

The five `web-*` written channels were re-mined from their free archives with the polite fetcher and the committed prose patterns unchanged. Discovery checked Substack archive API pagination against sitemap XML and RSS for Quantified Strategies (694 total / 133 free), Algomatic Trading Database (87 / 64), The Algorithmic Advantage (90 / 90) and HangukQuant Research (312 / 153), and PyQuant News's sitemap (439 locations, 407 post-like URLs: 173 newsletter + 234 free-python-resources). 65 missing free posts were fetched (55 Quantified Strategies, 10 The Algorithmic Advantage); 743 paid/members-only posts were skipped and counted in the blog manifest (`skipped_paid`); 0 fetch errors. No matching rule was loosened.

`python3 scripts/claims/extract.py --source blog --channel quantified-strategies,algomatic-trading-database,algorithmic-advantage,hangukquant-research,pyquant-news --export-parquet` processed the 65 new posts (40 with claims) and created **111 claims** (101 Quantified Strategies, 10 The Algorithmic Advantage), with 23 duplicates: 2 testable, 42 partly_testable, 67 not_testable. `python3 scripts/claims/build_clusters.py --idea-window-days 14` then produced 669 testable claims and 319 clusters (was 642 / 303; the rebuild also clustered 16 older testable claims in non-credible channels). The only new complete untested cluster from the five written channels is Quantified Strategies Keltner Channel `cl_018ace2d1abf` (claim `740e62e5d7ea3d59`), now a ready spec after adding the Keltner entry and typical-price exit blocks. The remaining new partly_testable claims keep their exact missing-field reasons (for example Williams %R `5ebaada0e9796209` missing entry condition; OPEX Seasonality `62a4ba431ffe30ee` missing timeframe; The Algorithmic Advantage `f195420fda59d8e3` missing asset, entry condition, exit or stop).

## One-field-short prose pass (2026-12-29)

This pass widened the prose extractor only for real quoted sentences, and read the post's own labelled Market/Timeframe header when the rule sentence omitted it. `field_source` is now an optional schema field (`"post_header"` or `null`; legacy claims stay valid). Five `web-*` channels keep 162 -> **169 testable claims** (+9 new testable records, 2 old performance-summary records reclassified `not_testable`; net +7).

New quoted shapes and claims:
- **Williams %R threshold + exit** (Quantified Strategies `d80724427ae8b260`): “Entry is at the close when the Williams %R is below -90 and exit, when we sell, is when today's close is higher than yesterday's high or when the Williams %R closes above -30.” The rule gives no period; the spec records the plain 14 default and existing `prev_high_exit`/`williams_r_exit` blocks.
- **Cutler RSI purchase + preceding-close exit** (Quantified Strategies `3e5764b3d4ffed5d`, `8e081a0c5922ecc6`): “For the Cutler reversal, calculate three-day Cutler RSI from QQQ daily closes. A reading below 10 signals a purchase at the following open. After entry, wait for a daily close above the preceding close and sell at the next open.” New engine block `prev_close_exit` (constant `PREV_CLOSE_LOOKBACK = 1`) exits at the next open after a prior close above the preceding close.
- **Monthly last trading day** (Quantified Strategies `5ee894fef00f3bb8`): “If we invest at the close on the second last trading of the month and sell at the close of the last trading day (sell at the close of the month), we get the compounded return in the S&P 500 as shown in the image below.” Uses existing `calendar_entry`/`calendar_exit` (`nth_last_trading_day`, `month: any`, entry nth 2, exit nth 1).
- **Algomatic linear-regression hook** (Algomatic `c075675a2ccc8c49`, `4563b15bebdf10db`): “Look for a specific pattern in the 3-period linear regression slope. Ensure the current day's close is lower than the open, indicating a potential down day. If both conditions are met, enter a long position.” Asset/timeframe QQQ daily come from the labelled post header (`field_source: post_header`); the cluster joins the already-tested linear-regression cluster `cl_09ec45767055` (existing spec `72f7f1619a73a26d`), so no duplicate spec is built.
- **FTSE labelled header** (Algomatic `a265da77929f591d`, `ea5f0ca4c3070e77`): “Exit (Long or Short): An opposing RSI Divergence signal appears. This means long exits will be a -1 and short exits will be a 1 on the RSI Divergence indicator. Stop-Loss: 5% stop-loss for long positions.” Asset FTSE and daily timeframe come from the labelled header (`field_source: post_header`); the spec stays blocked on the unsupported RSI divergence indicator.
- **OPEX week** (Quantified Strategies `41af7ed9e8b73882`): “A simple quantified strategy involves buying S&P 500 stocks at the open of the options expiration week and selling them at the close of the expiration day.” The rule is testable but stays blocked as a generic/weekly calendar rule, because no exact weekday/open-of-week definition is stated.

Guardrails kept: performance summaries with “recorded N trades” / “profit factor” and no executable action stay `not_testable`; a linear-regression claim that refers to “both conditions” without stating the red-candle or slope condition stays partly_testable; hypothetical “Suppose…” sentences and Williams mentions without a threshold stay blocked; rule-text matching and 14-day dedup thresholds did not change. Remaining partly_testable claims in the five channels: **260 are one field short** (129 missing exit or stop, 54 timeframe, 50 asset, 27 entry condition); 957 miss more than one field. Direction is not a required testability field in the current extractor, so 0 claims are blocked on direction alone.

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
| `field_source` | string or null | `"post_header"` when a missing asset or timeframe was read from the post title or a labelled Market/Timeframe section; `null` otherwise (optional for legacy claims). |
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


## Blog prose diagnosis (2026-12-29)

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

## Cross-video idea dedup for backtesting (2026-12-29)

Backtest clusters (`src/claims/cluster.py`, `scripts/claims/build_clusters.py`)
now add a second dedup level on top of the per-claim clustering. Claims from
the same channel with the same normalised idea (channel, asset, side,
normalised rule text, and the same stop and exit values) inside a rolling
**14-day** window collapse into one cluster. The window is 14 days because a
creator often publishes several videos on the same view in one burst; the same
idea 30 days later is a new cluster. Claims without a stored date stay in the
same idea cluster because no date is guessed.

Each cluster stores `latest_date` (the newest claim's date), `repeat_count`
(number of claims), `source_videos` (list of distinct source video/post URLs
or ids) and `source_video_count`. A cluster that already has a spec adds no new
spec and no new backtest. Channel pages and rule cards show the idea's source
count, for example "1 rule, said in 4 videos".

This dedup is backtesting-only. Forward scoring (`src/forward/scorer.py`)
still keeps one call per idea per source video or post, so the 1w to 1y record
does not change. Run the cluster builder with
`python scripts/claims/build_clusters.py --idea-window-days 14` to rebuild
`data/claims/clusters.json` and `data/claims/clusters.md`; the summary includes
`multi_video_clusters` per channel. Test priority for which cluster gets a spec
next is documented in `docs/scoring.md` and `docs/test-priority.md`.


## Blog-to-video matching (2026-12-29)

Some creators publish the same idea as a written post and as a video. Without a
link, a post claim and a video claim can count as two ideas. The offline matcher
`src/claims/matching.py` (CLI `scripts/claims/match_blogs.py`) links each stored
post in `data/blog/` to at most one YouTube video in `data/youtube/` (catalog +
transcripts) of the same channel or the same creator. It uses only rule text,
extracted tickers, normalised titles and dates. No LLM, no API key, no network.
`data/blog/` and `data/youtube/` are read only; neither stored text is changed.

### Confidence rule

A pair is kept only when all of these hold:

1. Same creator: same channel id, or the same normalised channel name (per
   `data/youtube/sources.yaml`, written-only creators such as `web-quantifiedstrategies`
   have no catalog videos, so they cannot match today).
2. `score >= 0.45`, where
   `score = 0.35*text_sim + 0.40*title_sim + 0.15*asset_sim + 0.10*date_sim`.
3. `title_sim >= 0.50`: token Jaccard of the normalised titles (channel suffix,
   date suffix, hashtags and stopwords removed; CJK text uses bigrams).
4. `text_sim >= 0.15`: `max(shingle_containment, 0.6*token_coverage)` of the 3-token
   shingles / content tokens of the shorter text. This lets a written post match
   a spoken transcript that is not word-for-word.
5. `asset_sim` is the Jaccard of the tickers found by the claim extractor in
   title + text on both sides (0 when either side names no ticker).
6. `date_sim = 1 - gap_days/14` inside the 14-day window, else 0. A missing post
   date is not guessed; the pair can still match on title and text (this is why
   undated 美股投资网 posts match by headline).

Links are one-to-one: the highest score is assigned first, so a post and a video
are each used at most once. Every pair records `score`, `evidence`
(`same_channel_id`, `same_channel_name`, `title_similarity`, `text_similarity`,
`shingle_containment`, `token_coverage`, `shared_assets`, `asset_similarity`,
`date_gap_days`, `date_similarity`, `creator_match`) and `preferred_source`.

### Preferred side

`preferred_source` is `post`, `video` or `equal`, with `preferred_reason`.
The post is preferred when its text is at least 1.10x longer than the video
transcript, or when it has strictly more rule parts and is at least 0.90x the
length; the video wins under the same rule in reverse; otherwise `equal`. Rule
parts (out of 7) come from the existing extractor vocabulary: asset, timeframe,
direction, entry, exit, stop, target. The reason string records both lengths,
both rule-part counts and whether the video transcript is `partial`.

### Cluster merge

`src/claims/cluster.py` loads `data/claims/blog_video_matches.json` when it
exists (`load_match_links`). Inside the unchanged per-channel 14-day rolling
idea dedup, a post claim and its matched video claim are eligible to join one
cluster even when the normalised idea key differs, and their rule-text shingle
threshold is relaxed to `MATCH_LINK_JACCARD = 0.35` (same asset, timeframe and
direction are still required). The cluster keeps `repeat_count`,
`source_videos` and `source_video_count`, and adds `preferred_source`,
`preferred_reason`, `source_types` and `cross_source_links`. The preferred side
leads representative selection, so the fuller text is the cluster representative.
If the pair's dates are more than 14 days apart, it does not collapse. Forward
scoring is unchanged (per call, per video or post). `data/claims/clusters.json`
records `blog_video_matches` (`matches_loaded`, `collapsed_clusters`,
`by_channel`) and per-channel `cross_source_clusters`.

### Current result (2026-12-29)

- Posts checked: **825** (all stored posts across 8 channel slugs); 42 posts
  belong to creators with stored videos with text; videos with transcript text:
  766.
- Matched pairs: **7** (brooks-trading-course 2, tradesmax 5; the other 35 of the 42
  posts whose creator has stored videos have no pair above the rule). 罗尼交易指南
  (5 Telegram notes) and the five written-only Substack creators (Quantified
  Strategies, PyQuant News, Algomatic Trading Database, The Algorithmic
  Advantage, HangukQuant Research) produced no pairs: the written-only creators
  have no catalog videos, and 罗尼 notes did not clear the rule.
- Preferred side: 6 `post`, 1 `video` (a 146-character Brooks "special" post
  against a long video transcript), 0 `equal`.
- Clusters collapsed: **0**, per channel all zero. Reason: all 7 matched posts
  belong to Brooks Trading Course and 美股投资网, which are stored but excluded
  from claim scanning in `config/claims_sources.yaml` (`scan: false`), so none of
  the matched posts or videos has a stored testable claim. Re-clustering gives
  the same 303 clusters on 642 testable claims (unchanged); the merge path is
  covered by tests and will collapse pairs when scanned posts and videos both
  carry testable claims.

Outputs: `data/claims/blog_video_matches.json` and
`data/claims/blog_video_matches.md`. Re-run with
`python3 scripts/claims/match_blogs.py`, then
`python3 scripts/claims/build_clusters.py --idea-window-days 14`.
