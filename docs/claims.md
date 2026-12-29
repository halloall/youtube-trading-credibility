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
