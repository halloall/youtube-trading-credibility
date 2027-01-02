# Claims: schema and rule-based extractor (Phase 3)

This step turns collected text (YouTube transcripts and written blog/Telegram posts) into structured trading claims. One claim is one testable statement. The schema is `schemas/claim.schema.json`; the deterministic extractor lives in `src/claims/` and the CLI is `scripts/claims/extract.py`. The extractor needs no API key and no network. It reads `data/youtube/` and `data/blog/` and never modifies them. `config/claims_sources.yaml` controls which sources are scanned for claims; excluded sources stay stored as text.

The rule extractor runs first. A language-model pass is a later, optional step (see the last section); it is not implemented and is not required for the current pipeline.

## Current claim counts (2027-01-02)

`data/claims/index.jsonl` currently holds **24,335 claims = 911 testable / 12,500 partly_testable / 10,924 not_testable** across 33 manifest channels, including the 2027-01-02 new stored-caption extraction pass below, the prior unprocessed-transcript extraction pass and the earlier promoted-five, Whitman Trading, 美投讲美股 and one-field gap-fill passes. No existing claim was re-extracted and no threshold, fee, cost, cap or N changed.

## New stored-caption extraction pass (2027-01-02)

- **Missing set:** `scripts/claims/extract_pending.py` compared the stored catalog (**1,936 `ok` transcripts**) with **928 processed video sources** before this run: **1,008 missing transcripts = 332 allowed / 676 excluded** by `config/claims_sources.yaml` (`scan:false` flags unchanged). Allowed IDs: Swing Trading and Coffee 232, Day Trading Geek 53, Trade with Pat 40, Financial Wisdom 2, Laofeng Trading 2, 布欧的量化日记 2, 罗尼的图表 1. The 2 stored 美投讲美股 gaps are excluded by `scan:false` (not processed); the single 罗尼的图表 transcript processed with 0 claims. All skipped transcripts are listed with exact reasons in `docs/claims-extraction-skips.md`: **676 excluded** (ARK Invest 202, Brooks Trading Course 197, 美股投资网 170, Money or Life 美股频道 53, XTrader猫姐美股 20, StockTalkwithJay美股 19, 牛顿师兄 13, 美投讲美股 2), **2 quality-skipped** (`Ku42KIIRYKk`, `xKCQgMS_rPE`, 布欧的量化日记), **3 processed with 0 new claims** (`Ajy131dIdRk`, `ZPrkIaMiCF8`, `wMMpaOhjpz4`); the appendix also lists **189 transcripts with 342 duplicate claim candidates**.
- **Extraction:** ran the existing extractor only on the 332 allowed stored transcripts (`scripts/claims/extract.py --source youtube --ids ... --export-parquet`); no matching rule changed, no excluded transcript touched, no paid spend or new API key. **332 seen, 2 quality-skipped, 330 processed, 327 with new claims, 3 processed with 0 claims; 3,693 new claims = 7 testable / 2,630 partly_testable / 1,056 not_testable** (342 duplicates skipped, 0 removed). By channel: Swing Trading and Coffee 2,274 (0/1,797/477), Day Trading Geek 881 (5/488/388), Trade with Pat 524 (2/338/184), Laofeng Trading 12 (0/6/6), Financial Wisdom 2 (0/1/1). Store totals **24,335 claims = 911 testable / 12,500 partly_testable / 10,924 not_testable** across 33 manifest channels; 4,461 processed sources (1,258 video), pending review 890; parquet 24,404 rows (8,216,317 bytes, zstd 17); `data/claims/extract_pending.json` refreshed to **678 missing = 2 allowed quality-skipped + 676 excluded**.
- **Clusters and specs:** `scripts/claims/build_clusters.py --idea-window-days 14` rebuilt **492 clusters on 911 testable claims**; the 7 new testable claims (Day Trading Geek 5, Trade with Pat 2: `1875294356afa44a`, `c3093ac385b572ba`, `1f9fabf8fe9a9c68`, `37928231ea8b888e`, `533fa367dd50fe3b`, `6c61610bffd2121e`, `d8dd784c8ae481b7`) merge into **5 new clusters**. `scripts/backtest/make_specs.py` created **13 specs** under unchanged caps (8/non-credible channel, 40 batch): 5 from the new clusters plus 8 waiting 投机实验室 clusters; **all 13 blocked (11 rule, 2 data), 0 ready, 0 ran at 5 bp or 2 bp**. New-cluster blockers: 4 rule (asset/timeframe missing: `c3093ac385b572ba`, `37928231ea8b888e`, `533fa367dd50fe3b`, `d8dd784c8ae481b7`) and 1 data (`6c61610bffd2121e`: no stored GLD 5m data). Auto-ready waiting spec `295eb8df86118991` was hand-blocked as a retrospective compilation of ten crypto-trader profiles; the generated 20-bar swing-level pullback, signal-bar-extreme stop and 1R target defaults were not stated in the quote. Full table of 13 exact blockers is in `docs/backtest-status.md`.
- **Queue and true totals:** post-spec queue **492 clusters = 465 eligible / 106 waiting / 348 covered / 11 held back / 27 incomplete**. Summary **493 specs = 201 done / 2 no_signal / 290 blocked / 0 not_run** (480 + 13 = 493); **140 counted rules**, **108,299 counted trades**, N = **201**; passes **56 at 5 bp / 72 at 2 bp / 56 both** (no new runs). Scorecards **25 channels** (5 bp 18 gray / 7 black / 0 red; 2 bp 19 gray / 6 black / 0 red); creator ranking 41 rows; forward bands 29 channels; rule cards/index **24,346 cards = 201 done / 289 blocked / 2 no signal / 23,854 card only** (24,348 files); evidence gaps **41 tracked channels, 24,335 extracted claims, 911 testable, 492 rule cards, 140 counted, 289 blocked rule cards, 290 blocked specs (1 without card)**, largest blocked group 56/56; families **493 -> 115 (111 rule + 4 blocked), 69 free variables, roundtrip 493/493 identical**; what-survives **140 rules, 56 pass both (130 distinct, 50 both)**; site **25,500 pages** (41 channels, 140 tested claims, 108,299 trades, 201 tested-rule rows, 24,348 rule cards, 115 family pages; Part 1 45 / Part 2 24,466); results index 493 rows; non-clear list 97 rows unchanged. Before/after: claims 20,642 -> 24,335 (0 old dropped), specs 480 -> 493 (0 old dropped). No threshold, fee, cost or weight changed; full `pytest` and `scripts/validate.py --samples` exit 0.

## Unprocessed transcript extraction pass (2027-01-02)

- **Missing set:** `scripts/claims/extract_pending.py` compared `data/youtube/catalog.jsonl` (1,603 `ok` transcripts) with `data/claims/processed.json` (718 video sources) and wrote `data/claims/extract_pending.json`: **885 missing transcripts = 212 allowed / 673 excluded** by `config/claims_sources.yaml` (`scan:false` flags unchanged). Per-channel counts, allowed/excluded video IDs and newer-than-newest rows are in the file. Biggest excluded gaps: ARK Invest 202, Brooks Trading Course 195, 美股投资网 170, Money or Life 美股频道 53; biggest allowed: Laofeng Trading 48, Financial Wisdom 32, 交易倫 - AT 28, 赛博泰 21, Swing Trading and Coffee 18, Day Trading Geek 17, Trade with Pat 16, The Inner Circle Trader 13, 投机实验室 8, Simple Swing Trading 4, 罗尼的图表 3, 布欧的量化日记 2, 罗尼交易指南 1, 美股大数据 1. One transcript newer than newest extracted (`2027-01-01T14:18:17Z`) was included: `kRMrNJI22sM` (Swing Trading and Coffee).
- **Extraction:** ran the existing extractor only for the 212 allowed IDs (`PYTHONPATH=src .venv/bin/python scripts/claims/extract.py --source youtube --ids ... --export-parquet`); no matching rule changed, no excluded transcript touched, no paid spend, no new API key. **210 transcripts processed**, 2 allowed transcripts quality-skipped (`Ku42KIIRYKk`, `xKCQgMS_rPE`, 布欧的量化日记; no usable text quality pass), **191 processed with claims**. **1,957 new claims = 28 testable / 1,154 partly_testable / 775 not_testable** (138 duplicate claim rows skipped). New testable by channel: Laofeng Trading 20, Financial Wisdom 6, 投机实验室 2. New claims channel totals: Laofeng Trading 566, 交易倫 - AT 300, Financial Wisdom 256, Trade with Pat 204, Day Trading Geek 183, The Inner Circle Trader 167, Swing Trading and Coffee 129, 投机实验室 57, 赛博泰 56, Simple Swing Trading 23, 罗尼交易指南 12, 罗尼的图表 2, 美股大数据 2. Store totals after the run: **20,642 claims = 904 testable / 9,870 partly_testable / 9,868 not_testable** across 33 manifest channels; 4,131 processed sources (928 video) and parquet `data/claims/parquet/claims.parquet` 20,711 rows (6,689,191 bytes, zstd 17).
- **Clusters and specs:** blog matching checked 3,629 posts (22 pairs, 0 both testable). `scripts/claims/build_clusters.py --idea-window-days 14` rebuilt **487 clusters on 904 testable claims**; 23 clusters contain new testable claims (Laofeng 17, Financial Wisdom 4, 投机实验室 2). `scripts/backtest/make_specs.py` created **32 specs**, all blocked: 18 老冯交易 | Laofeng Trading (16 rule, 2 data), 8 投机实验室 (5 rule, 2 indicator, 1 data), 4 Financial Wisdom (2 rule, 2 indicator), 2 Day Trading Geek (2 rule). **0 specs ran at 5 bp or 2 bp.** Auto-ready `d02f64501b55b2fe` was hand-blocked after review: it is a retrospective trade recap and the generated 20-bar breakout, signal-bar-extreme stop and 2R target were not stated in the source (`blocked_reason`: "Retrospective trade recap with no repeatable entry, numeric initial stop or executable target; the generated 20-bar breakout, signal-bar-extreme stop and 2R target defaults are not stated in the quote."). The other 31 auto-blocked specs were audited and stay blocked.
- **Queue and true totals:** post-spec queue **487 clusters = 460 eligible / 114 waiting / 335 covered / 11 held back / 27 incomplete**; all 114 waiting clusters are non-credible 投机实验室, 0 complete waiting clusters for credible creators; caps unchanged (8 non-credible per channel, 40 batch). Summary **480 specs = 201 done / 2 no_signal / 277 blocked / 0 not_run**; **140 counted rules**, **108,299 counted trades**, N = **201**; passes **56 at 5 bp / 72 at 2 bp / 56 both**; no threshold, fee, cost or weight changed. Scorecards **25 channels** (5 bp 18 gray / 7 black / 0 red; 2 bp 19 gray / 6 black / 0 red; Laofeng alias rows merged by channel id); creator ranking **41 rows** (5 bp 0 red / 34 gray / 7 black; 2 bp 0 red / 35 gray / 6 black); forward bands **29 channels**. Rule cards/index **20,653 cards = 201 done / 276 blocked / 2 no signal / 20,174 card only** (20,655 files). Evidence gaps **41 tracked channels, 20,642 extracted claims, 904 testable, 479 rule cards, 140 counted, 276 blocked rule cards, 277 blocked specs (1 without card)**, largest blocked group 55/55 missing engine block or indicator. Strategy families **480 -> 115 families (111 rule + 4 blocked), 69 free variables, roundtrip 480/480 identical**; what-survives **140 rules, 56 pass both (130 distinct, 49 pass both)**. Site **21,781 pages** (41 channels, 140 tested claims, 108,299 trades, 201 tested-rule rows, 20,655 rule cards, 115 family pages; Part 1 45 / Part 2 20,773) plus regenerated non-clear page; results index 480 rows.

## Promoted five channels one-field gap-fill review (2027-01-01)

The **191** new claims from 已泰 (89), Financial Wisdom (72) and Laofeng Trading (30); Data Trader and 交易倫 - AT had 0 new claims. All 191 were reviewed against stored transcript text only. Result: **2 fields filled** (`assets` = `DAX` on Financial Wisdom `8582ff2390a81f69` and `9b516f8d2642e337`), **0 became testable**, **80 stay partly_testable**, **111 stay not_testable**. The 2 fills record the exact quote, character span and `span_source: source_text` in `field_sources.assets`; 14 one-field-short claims with no stated value got a short reason. Review classification: 2 fill, 14 no_value, 71 multiple_missing, 104 opinion/no-rule. No claim reached testable, so **0 specs** were created; totals stay **17,020 = 867 / 7,662 / 8,491** and **429 specs = 195 done / 2 no_signal / 232 blocked / 0 not_run**. Full per-claim review: `data/claims/promoted_five_gap_review.json`; machine report: `data/claims/promoted_five_gap_report.json`; quote review: `data/claims/promoted_five_gap_review.md`; script: `scripts/claims/apply_promoted_five_gap_fills.py`. No threshold, band, cap, fee, score, fetch, paid spend or login was used.

**Current output totals after the 2027-01-01 14-cluster verification:** stored clusters **450** on **861** clustered testable claims; specs **429 = 195 done / 2 no signal / 232 blocked / 0 not run**; **134** counted rules / **97,321** trades; N = **195**; scorecards **24** channels (18 gray / 6 black / 0 red at both 5 bp and 2 bp). The historical 14 waiting credible clusters (Algomatic 2, PyQuant 3, Quantified Strategies 9) are already covered: **8 done, 6 blocked**, so this pass added **0 claims, 0 clusters and 0 specs**.

## Whitman Trading strategy-test pass (2027-01-01)

- **New candidates:** added to `data/youtube/candidates.yaml` with short notes: YouTube `@ChartTrials`, YouTube `@wisequant`, blog `kestutisbalciunas.com/trading-strategies`, blog `whitmantrading.com/research/strategy-tests`. No channel was promoted into `data/youtube/channels.yaml` and no `scan` switch changed. `data/youtube/sources.yaml` adds candidate blog source `web-whitmantrading` (`tracked: false`, sitemap `https://whitmantrading.com/sitemap.xml`, link pattern `/research/strategy-tests/[^/]+/$`).
- **Fetch:** the existing blog helper (`scripts/blog/fetch_blog.py --channel whitmantrading --blog-max-items 0 --export-parquet`) stored **32 strategy-test posts** (217,691 chars) under `data/blog/whitmantrading/`; `data/blog/index.jsonl` now has 3,588 rows. The public strategy-tests page lists 34 tests; the sitemap lists 32 strategy-test child pages, and all 32 were fetched and stored. The fetch needed one small parser fix: `parse_sitemap` in `src/blog/extract.py` now strips leading whitespace/BOM before XML parsing (the whitmantrading sitemap starts with a newline), with a test in `tests/blog/test_blog.py`.
- **Claims:** `scripts/claims/extract.py --source blog --ids ... --export-parquet` created **300 claims = 6 testable / 127 partly_testable / 167 not_testable**. The extractor's excluded-source cleanup pruned one stale XTrader post claim (`23c732a5db5d1792`); net change **+299**. Store totals **16,530 = 861 / 7,455 / 8,214 -> 16,829 = 867 testable / 7,582 partly_testable / 8,380 not_testable** (33 manifest channels; `whitmantrading` added); written-post claims **8,374 = 221 / 3,409 / 4,744 -> 8,673 = 227 / 3,536 / 4,910**; video claims unchanged 8,156 = 640 / 4,046 / 3,470. Outputs rewritten: `index.jsonl`, `manifest.json`, `processed.json`, `parquet/claims.parquet` (**16,898 rows**), `review/needs-human.md`, `testable_by_channel.md`. Triage of the 6 testable claims: **6 spec slots written = 1 ready done + 5 blocked rule** (within normal caps). Ready `2d875f4789aa124c` Donchian 20/20 ran on SPY daily proxy: 39 trades, PF 2.7590 / 2.8448 at 5 / 2 bp, counted, passes both, random pctl 39.0% (random median and buy-and-hold both higher). Blocked: `2c17b7a89f8ed380` and `510c713562a21104` (oversold bounce; duplicate Q&A), `2ca45b3143b693a1` (gap-down bounce), `c9a1ebcb3045e4bb` (duplicate Donchian comparison), `fee8ae8a0b51d4f0` (order block; quote is examples and faithful blocks missing). Rule cards updated with triage notes; see `docs/backtest-status.md`.
- **Rebuilt outputs:** scorecards, forward bands, creator ranking, rule cards, what-survives, strategy families, evidence gaps and site; results and totals are in `docs/backtest-status.md`.

## 美投讲美股 free written-post pass (2027-01-01)

The stored free written posts of 美投讲美股 (`data/blog/meitou/`: **466 `/whisper/` pages + 1,213 `/tofu/` pages = 1,679 posts**) were checked against the claims store by source id and URL: **0 already had claims and 0 were already processed**, so all **1,679** were extracted with the existing deterministic rule extractor (`source_type: blog`, strict sentence window, stored text only, URL and publish date stored, exact quote for every rule). No network, model, login, paid service or new extractor rule was used. The channel stays `scan: false` in `config/claims_sources.yaml`; `data/claims/processed.json` records the 1,679 source keys under `preserved_sources`, and `src/claims/runner.py` keeps preserved rows when a config run excludes that source, so a later daily extract does not prune them.

- **Run:** `PYTHONPATH=src .venv/bin/python scripts/claims/extract_meitou.py` (new offline script, 2027-01-01 02:54 UTC): **733 posts with claims, 946 posts with zero claims, 1,796 claims created, 428 duplicate signatures skipped**.
- **Claims:** **0 testable / 1,106 partly_testable / 690 not_testable**; **986 partly claims name the missing field** (6 are one-field-short with `missing_field` set). By post kind: `/whisper/` 466 posts → 78 with claims, 92 claims = 0 testable / 52 partly / 40 not (51 named, 1 one-field); `/tofu/` 1,213 posts → 655 with claims, 1,704 claims = 0 testable / 1,054 partly / 650 not (935 named, 5 one-field). Claims by shape (claims / testable / partly with missing field named): missing timeframe + entry + exit or stop 766 / 0 / 766; no asset and no timeframe 690 / 0 / 0; missing timeframe + entry 169 / 0 / 169; policy `trade_case_study` 89 / 0 / 0; missing timeframe + exit or stop 40 / 0 / 40; policy `own_position` 31 / 0 / 0; missing timeframe 5 / 0 / 5; missing entry + exit or stop 4 / 0 / 4; missing asset + entry + exit or stop 1 / 0 / 1; missing entry 1 / 0 / 1. Per-post table and full shape table: `docs/claims-meitou.md`; machine report: `data/claims/meitou_claims_report.json`.
- **Totals:** claims **14,734 = 861 testable / 6,349 partly / 7,524 not -> 16,530 = 861 testable / 7,455 partly / 8,214 not** across **33 channels** (new `meitou` channel). Written-post claims **6,578 -> 8,374 = 221 testable / 3,409 partly / 4,744 not**; video claims unchanged 8,156 = 640 / 4,046 / 3,470. Outputs rewritten: `index.jsonl`, `manifest.json`, `processed.json`, `parquet/claims.parquet` (**16,599 rows, 4,528,176 bytes, zstd:17**), `review/needs-human.md`, `testable_by_channel.md`. New tests: `tests/claims/test_meitou_claims.py` (2 tests: blog extraction with URL/date/quote and idempotent rerun; preserved sources survive an excluded-config run).
- **Clusters and specs:** `match_blogs.py` checked 3,556 posts, found 20 pairs, 0 both testable (美投 matched 1); `build_clusters.py --idea-window-days 14` rebuilt **450 clusters on 861 testable claims** (unchanged; 美投 has 0 testable claims, so it contributes 0 clusters). `make_specs.py` selected **8 waiting 投机实验室 clusters** from the existing queue (black-band per-channel cap 8, inside the 40-spec batch cap; no 美投 spec exists): **2 ready specs ran through `scripts/backtest/run.py`, 6 blocked with a dated `2027-01-01:` one-line reason and exact stored quote in the spec notes**. No threshold, band, cap, cost, scan switch or protected path changed. Results and rebuilt totals are in `docs/backtest-status.md`.

## Transcript extraction pass (2027-01-01)

The deterministic rule extractor ran over the stored transcripts that had not been extracted yet. No network, no model pass, no new extractor rule and no scan switch change.

- **Run:** `PYTHONPATH=src .venv/bin/python scripts/claims/extract.py --source youtube --export-parquet` on 2027-01-01 02:03 UTC: `sources_seen` 1,058, `sources_excluded` 519, `sources_skipped` 449 (already processed), `sources_quality_skipped` 2 (empty transcripts), `sources_processed` 88, `sources_with_claims` 84, **698 claims created**, 55 duplicates skipped, 0 claims removed. The extractor's excluded-source cleanup pruned the one pre-existing XTrader post claim `23c732a5db5d1792` (XTrader is `scan: false`); `scripts/claims/extract_x_posts.py` restored it and rebuilt the manifest and Parquet, so the net change is **+698 claims** and the 32 channels stay 32.
- **Claim counts:** before **14,036 = 854 testable / 5,894 partly_testable / 7,288 not_testable**; after **14,734 = 861 testable / 6,349 partly_testable / 7,524 not_testable**. The 698 new claims are **7 testable / 455 partly_testable / 236 not_testable**. New claims by channel: Laofeng Trading 117 (one testable, 114 partly, two not), Data Trader 109 (55 partly, 54 not), Swing Trading and Coffee 101 (66 partly, 35 not), The Inner Circle Trader 99 (81 partly, 18 not), Trade with Pat 74 (46 partly, 28 not), 投机实验室 52 (five testable, 20 partly, 27 not), Financial Wisdom 44 (27 partly, 17 not), Day Trading Geek 42 (15 partly, 27 not), Simple Swing Trading 29 (11 partly, 18 not), 罗尼交易指南 14 (one testable, 13 partly), 已泰 (stored channel name 赛博泰) 13 (four partly, nine not), 美股大数据 4 (three partly, one not). The seven new testable claims: `770726ef600ab7de` (Laofeng, NQ), `d4c4f5cf5a775553` (罗尼交易指南, GOLD 4h), and five 投机实验室 claims (`3457e1c7c5e6949d`, `4a25895482cff9f2`, `637f6177c621dadf`, `9337b0322929a1a3`, `ce834562ce9d438d`). No new testable claim came from 已泰, Financial Wisdom, Data Trader or 交易倫 - AT.
- **Outputs:** `data/claims/index.jsonl`, `manifest.json`, `processed.json`, `parquet/claims.parquet` (14,803 rows, 3,970,450 bytes, zstd:17), `review/needs-human.md` (13,873 claims) and `testable_by_channel.md` (861) rewritten. `scripts/claims/match_blogs.py` checked 3,556 posts, found 20 pairs, 0 with both sides testable. `scripts/claims/build_clusters.py --idea-window-days 14` rebuilt **450 clusters on 861 testable claims** (was 443 on 854).
- **Specs:** `scripts/backtest/make_specs.py` selected and created **10 specs** (inside the 40-spec batch cap): all **10 blocked** (9 rule, 1 data), 0 ready, 0 no_signal. Two specs the generator emitted as ready were reviewed by hand and changed to blocked with exact quotes in the note: `1005d2264e55746c` (投机实验室 BTC 1d; the quote gives no MACD parameters or executable target, so the generated default 12/26/9 and 2R target were not kept; the stored source states 12/26/9 and a discretionary wave/15-50-bar exit) and `fe0a406f1e5cf480` (投机实验室 BTC 5m; the generated entry block was a stop-loss sentence, the rule is long-only in an uptrend while the claim says both, the stored entry has no engine block and targets are discretionary). The other eight stay blocked for a stated missing item: direction (Laofeng `770726ef600ab7de`), unanchored percentage target (`67703e1488e21e18`), no matching exit (`3951d81c4139ea9f`, `073862ac87b03bd5`), missing asset/timeframe (`25df7b25bb46ab8f`, `68f90c5f22b0ea5f`, `876c5be355ad8a9e`), and no stored GLD 4h data (罗尼 `d4c4f5cf5a775553`). No backtest ran by this pass (0 newly ready specs; both cost levels unchanged). This commit is rebased over concurrent pass `91b6fe25a` (unblocked `9de8c230f77bfd60`, 191 done on 404 specs): merged `data/backtest/summary.json` is **414 specs = 191 done / 2 no_signal / 221 blocked / 0 not_run** (404 = 191 / 2 / 211 / 0 before these 10 blocked specs).
- **Scorecards, cards and site:** merged with `91b6fe25a`, scorecards are **22 channels** (21 before this pass; new gray zero-sample row `老冯交易 | Laofeng Trading` 0 tested claims / 0 trades from its first blocked spec), **16 gray / 6 black at both costs**, **130 counted rules, 92,529 trades, N = 191**; pass counts **55 at 5 bp / 67 at 2 bp / 55 both**. This pass added no counted rule, trade or N: the 129 -> 130 counted rule (92,451 -> 92,529 trades, N 190 -> 191) came from the concurrent `9de8c230f77bfd60` NQ daily unblock; no existing channel score or band changed (`投机实验室` stays black at both costs). Rule cards: 14,734 claim cards (698 written, 211 refreshed after the concurrent blocked-reason update, 14,523 unchanged on the final pass; 14,744 card files); index 14,742 cards = 190 done / 221 blocked / 2 no_signal / 14,329 card only. Strategy families: **414 specs -> 106 families (102 rule + 4 blocked), 61 free variables**. What-survives: **130 rules, 55 pass both, 120 distinct (49 pass both)**. Evidence gaps rebuilt: **413 rule cards, 130 counted, 221 blocked specs**, 39 tracked channels (7 main / 32 too little), 10 work steps (channel counts 15/11/8/5/5/3/1/1/1/1). Site rebuilt: **15,727 pages** (was 15,009; 39 channels, 130 tested claims, 92,529 trades, 14,744 rule cards; Part 1 43, Part 2 14,853).

## One-field stored-text gap-fill pass 2 and counts snapshot (2026-12-31)

`data/claims/index.jsonl` currently holds **14,035 claims = 854 testable / 5,894 partly_testable / 7,287 not_testable**, of which **6,575 written-post claims = 219 testable / 2,303 partly_testable / 4,053 not_testable**. This includes the 2026-12-31 daily extract and the second one-field stored-text gap-fill pass. No claim was re-extracted in the gap-fill pass; claim IDs, labels, thresholds, fees, costs, caps, specs, backtests and N were not changed by a fill.

The second deterministic one-field gap-fill pass filled **37** claims from stored text only: `timeframe` 13, `assets` 21, `stop_rule` 1, `target_rule` 1, `exit_rule` 1. Three fills are in the 12 newer daily-extract claims (`timeframe`) and 34 are in the original 674-claim target. Cumulative for the original target: **93 filled / 581 unfilled** (`timeframe` 62, `assets` 28, `stop_rule` 1, `target_rule` 1, `exit_rule` 1; prior pass 59 + this pass 34). Current 627-claim pass scope after fills: **590 one-field-short** (581 original + 9 newer). All 37 filled claims stay `partly_testable`, so this pass added **0 testable claims** (testable stays **854**; the prior pass added 7, 847 -> 854). Every fill carries the exact quote, character span and span source in `field_sources[field]`; all **96** stored-text fills (59 prior + 37 this pass) are listed with claim id, field, value, quote, source file and line in **`data/claims/gap_fill_review.md`** (`missing_source` 0). Machine report: `data/claims/gap_fill_report.json`.

Rebuilt outputs after the pass: clusters **443** (was 411) on 854 testable claims; `make_specs.py` created **16** specs (2 ready, 14 blocked: 12 rule, 2 indicator), total **404 specs = 190 done / 2 no_signal / 212 blocked / 0 not_run** (was 388 = 188 / 2 / 198 / 0). The two ready specs were run at 5 bp and 2 bp and both failed: 已泰 `38ed21c7199c673e` (EURUSD 4h, 131 trades, PF 0.00 at both costs, total return -90.53% at 5 bp / -89.78% at 2 bp) and 投机实验室 `72533a1d14ffc6a9` (XRP 1d, 194 trades, PF 0.6913 at 5 bp / 0.7010 at 2 bp, total return -36.04% / -34.86%). Scorecards: **21 channels, 15 gray / 6 black at both costs; 129 counted rules, 92,451 trades, N = 190** (was 127 / 92,126 / 188). Pass counts: **55 at 5 bp, 67 at 2 bp, 55 both** (unchanged). Forward bands: 26 channels. Rule cards: 290 (190 done, 98 blocked, 2 no signal, 0 ready); docs/strategies/index.md rebuilt. Site rebuilt: **1,255 pages** (was 1,219 HTML files / 1,218 builder pages). Full pytest, `scripts/validate.py --samples` and site rebuild checks pass; temp workflow deleted in cleanup commit.

## Written-post block-window pass (2026-12-30)

This pass adds a second, clearly separated field window for written posts while keeping every strict claim and strict testable count unchanged. **Result: 0 written-post claims become testable at the 3,000-character block window; 0 also pass strict; 0 new block rows.** Fewer than 10 block-window claims are genuinely testable, so no specs, backtests, scorecards or site were changed. No threshold, cap, cost, band rule or paid spend changed.

- **Method:** `src/claims/block_window.py` scans written sources with the unchanged strict rule/field analysis, then fills missing fields only from context sentences inside the same trade idea block, up to **3,000 characters** total (centered, clipped to the post). `extract_block_claims()` is separate from strict `extract_claims()`; `extract_claims(..., field_window="block")`, `scripts/claims/extract.py --window block`, and `src/claims/runner.py window="block"` expose it. Block claims use a distinct `block` claim ID prefix, so they can never overwrite strict rows. Every block claim records `field_window: "block"`, per-field exact quotes and `distance_chars` in `field_sources[field]` (window label `block_3000`); existing written-post claims are labelled `field_window: "strict"`. `scripts/claims/block_window.py` labels existing rows and writes `data/claims/block_window_report.json`.
- **Hard rules kept:** entry, exit **and** stop must all be present and strictly normalised from real quote sentences in the block (target-only is not an exit; a block with no exit stays not testable); the instrument must be named in the claim or its block (asset from the post header/title is rejected in block mode); lookup never crosses another trade block, another post or another section heading; questions, examples, other-trade markers, warnings, policy/benchmark/performance guards and conflicting fields stay rejected. Strict extraction was not loosened; no value was guessed.
- **Scope and scan:** all **3,001** non-empty stored written posts in `data/blog/index.jsonl` were scanned read-only (**1,432** processed written sources + **1,569** unprocessed sources), plus the written rows in the claim store. **0 block rows, 0 testable, 0 partly_testable, 0 not_testable; 0 overlap with strict.** Since there are zero testable block rows, there is no 10-row spot check to show (0 qualifying rows, `spot_check: []` in the report).
- **Strict unchanged:** existing **6,472 written-post claims** (6,457 blog + 15 Telegram) are unchanged and now carry `field_window: "strict"`; before/after strict counts are **202 testable / 2,258 partly_testable / 4,012 not_testable** (historical snapshot; current 2026-12-30 written counts are 6,477 = 202 / 2,260 / 4,015). Total claims in that pre-daily-extract snapshot stayed **13,603 = 821 testable / 5,620 partly / 7,162 not** (superseded: current 2026-12-30 totals are 13,625 / 821 / 5,639 / 7,165); strict testable count stays **821** and written strict testable stays **202** (the selected 124 new posts remain **1** testable, Telegram Trade with Pat `c1b5c8050ffccf71`). The script verifies every existing strict claim JSON and index row field (excluding the new `field_window` label) is byte-equivalent canonical data (`strict_claims_unchanged: true`).
- **Storage and docs:** `field_window` is in `src/claims/schema.py` `CLAIM_FIELDS` and accepted by runtime validation; `schemas/claim.schema.json` was not edited (outside allowed paths). `src/claims/exporter.py` adds `field_window` to Parquet and the parquet file was re-exported (same rows/testability as before plus the new column). No specs, backtest results, scorecards, forward bands or site pages changed; bands at 5 bp and 2 bp stay as reported in the paragraph/1,500-character pass section below.

## Audit of the 22 old written-post testable claims (2026-12-30)

This audit settles whether the 22 written-post claims that were testable before the two-sentence context pass were real or false positives. **They were false positives: 0 of 22 genuinely pass the current strict checks.** The written-post testable count stays **1** (Trade with Pat EUR/AUD Telegram `c1b5c8050ffccf71`), so no window widening, re-extraction, spec run, scorecard change or site rebuild was done. No threshold, cap, cost, band rule or the 30-call trust line changed.

- **Commit provenance (important):** at `035ff320`, the stored `data/claims/index.jsonl` filtered to the same 124 source posts has **322 claims = 0 testable / 127 partly_testable / 195 not_testable**. The 22 testable records are not present at `035ff320`: they were stored at **`7f3d5cde`** (2026-12-30 08:33 UTC, “Add written-source claims for 124 new posts”; 124 posts = 322 claims = **22 testable / 155 partly / 145 not**) and removed by **`3a044c5b`** (09:44 UTC, “Add two-sentence context lookup and provenance for claims”). The audit therefore rebuilt the 22 from the last stored claim JSON records that contain them (`7f3d5cde`), not from memory; the source post text is byte-identical across `7f3d5cde`, `3a044c5b`, `035ff320` and current HEAD for all seven source posts. On those seven source posts: `7f3d5cde` 74 claims = 22 testable / 31 partly / 21 not; `035ff320` 70 claims = 0 testable / 30 partly / 40 not; current HEAD 66 claims = 0 testable / 20 partly / 46 not.
- **Method:** for each stored old claim, `scripts/claims/audit_written_testable.py` reads the old claim JSON from `7f3d5cde` and the post text from `035ff320`, matches the old stored 7-sentence quote window to its central claim sentence, finds the exact source sentence for each old field value, and records `distance_chars` as the gap between the end of the claim sentence and the start of the quote sentence (0 when the same sentence; same convention as the extractor). The full machine-checkable evidence, including old field values, target quotes, context ranges and detailed failure reasons, is in `data/claims/audit_written_testable_22.json`. Run: `PYTHONPATH=src .venv/bin/python scripts/claims/audit_written_testable.py`.
- **Result:** **0 genuinely pass; 22 not testable.** Failed strict check: `field from another trade` 7, `missing field` 6, `other` 8, `no exit` 1, `negated stop` 0. The current extractor was also run on all seven stored posts: **0 testable claims** remain on them, and no old claim sentence belongs to a current testable claim. Since fewer than three pass, the window was not widened again.
- **No count change:** written-post testable remains 1 (existing Trade with Pat claim); total in that snapshot remains **13,603 claims = 821 testable / 5,620 partly / 7,162 not** (current 2026-12-30: 13,625 / 821 / 5,639 / 7,165), clusters **821 testable / 411 clusters**. No specs, backtests, scorecards, forward bands or site pages were changed; bands at 5 bp and 2 bp stay as reported in the paragraph/1,500-character pass section below.

| # | Claim id | Post (channel — title) | Asset | Timeframe | Entry | Exit | Stop | Verdict |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `433b5b021f093656` | Financial Wisdom — Consolidation Breakout Strategy: Rules Without Emotion | “Example 1: NVIDIA (2023–2024)” (d=1039) | “For weekly charts:” (d=113) | “When supply dries up, it takes only modest institutional buying to trigger a breakout.” (d=0)<br>“Entry Criteria: When to Take the Trade” (d=2) | — | “Ideal stop-loss distance: <15%” (d=877) | Not testable — **field from another trade** |
| 2 | `ec55f6b3333ba724` | Financial Wisdom — Consolidation Breakout Strategy: Rules Without Emotion | “Example 1: NVIDIA (2023–2024)” (d=999) | “For weekly charts:” (d=73) | “When supply dries up, it takes only modest institutional buying to trigger a breakout.” (d=2)<br>“Entry Criteria: When to Take the Trade” (d=0) | — | “Ideal stop-loss distance: <15%” (d=837) | Not testable — **field from another trade** |
| 3 | `0c4d17086333369a` | Financial Wisdom — Episodic Pivot Strategy: Qullamaggie Setup Explained | “The 10-day EMA above the 20-day EMA on the QQQ.” (d=313) | “The 10-day EMA above the 20-day EMA on the QQQ.” (d=313) | “Liquidity constraints prevent them from entering quickly.” (d=0) | — | “The stop-loss is placed at the low of the day.” (d=687) | Not testable — **other** |
| 4 | `cf461dcc67c71af3` | Financial Wisdom — Episodic Pivot Strategy: Qullamaggie Setup Explained | “The 10-day EMA above the 20-day EMA on the QQQ.” (d=1017) | “The 10-day EMA above the 20-day EMA on the QQQ.” (d=1017) | “An Episodic Pivot is a large price gap, typically above 10%, triggered by major news or earnings that causes a stock to reprice quickly and attract institutional buying.” (d=0) | — | “The stop loss is typically placed at the low of the day when entering on an opening range breakout.” (d=375) | Not testable — **missing field** |
| 5 | `0ec1f05a43771b83` | Laofeng Trading — ICT交易策略入门：从流动性、订单块到FVG的完整交易框架 - 老冯交易 | “假设 EUR/USD 在伦敦盘前形成明显前高” (d=983) | “不要一打开图表就盯着 1 分钟或 5 分钟” (d=153) | “再考虑入场” (d=13) | — | “那么止损通常应放在扫流动性的高点上方” (d=905) | Not testable — **field from another trade** |
| 6 | `47cd9c3fe1434001` | Laofeng Trading — ICT交易策略入门：从流动性、订单块到FVG的完整交易框架 - 老冯交易 | “交易外汇、黄金、指数、期货的人” (d=242) | “但如果你希望每天频繁交易” (d=287) | “看到 FVG 就直接入场” (d=0) | — | “那么止损通常应放在扫流动性的高点上方” (d=585)<br>“止损：扫流动性高点上方” (d=219) | Not testable — **other** |
| 7 | `4f54d6ae617af738` | Laofeng Trading — ICT交易策略入门：从流动性、订单块到FVG的完整交易框架 - 老冯交易 | “LH：更低高点” (d=684) | “不要一打开图表就盯着 1 分钟或 5 分钟” (d=228) | “而是作为回调入场区域” (d=0) | — | “那么止损通常应放在扫流动性的高点上方” (d=980) | Not testable — **other** |
| 8 | `a2eaf407044f6af7` | Laofeng Trading — ICT交易策略入门：从流动性、订单块到FVG的完整交易框架 - 老冯交易 | “交易外汇、黄金、指数、期货的人” (d=570) | “但如果你希望每天频繁交易” (d=615) | “就可以开始规划空头入场” (d=29) | — | “止损：扫流动性高点上方” (d=86) | Not testable — **missing field** |
| 9 | `bf79b6784c139509` | Laofeng Trading — ICT交易策略入门：从流动性、订单块到FVG的完整交易框架 - 老冯交易 | “假设 EUR/USD 在伦敦盘前形成明显前高” (d=252)<br>“交易外汇、黄金、指数、期货的人” (d=1031) | “但如果你希望每天频繁交易” (d=1076) | “ICT 交易不应该追着快速推动的 K 线进场” (d=65) | — | “那么止损通常应放在扫流动性的高点上方” (d=174) | Not testable — **field from another trade** |
| 10 | `c3c0cf2d0e903439` | Laofeng Trading — ICT交易策略入门：从流动性、订单块到FVG的完整交易框架 - 老冯交易 | “LH：更低高点” (d=358) | “不要一打开图表就盯着 1 分钟或 5 分钟” (d=552) | “交易者可以观察是否有继续做空机会” (d=1) | — | “支撑位下方的止损” (d=772)<br>“阻力位上方的止损” (d=762) | Not testable — **missing field** |
| 11 | `db7d3334a3ea1ee4` | Laofeng Trading — ICT交易策略入门：从流动性、订单块到FVG的完整交易框架 - 老冯交易 | “交易外汇、黄金、指数、期货的人” (d=417) | “但如果你希望每天频繁交易” (d=462) | “这个模型的重点不是“看到 FVG 就做空”” (d=0) | — | “止损：扫流动性高点上方” (d=35) | Not testable — **other** |
| 12 | `f404427bb63f1bae` | Laofeng Trading — FTMO Futures最新规则详解：Growth与Pro账户、出金、回撤 | “当价格接近 CME 当日价格涨跌停限制的 2% 范围内时” (d=24) | “评估阶段不想受 Daily Loss 硬限制约束” (d=777) | “使用不符合真实期货交易逻辑的极端加仓、单边押注、账户滚动和其他明显规避风险规则的行为” (d=3) | “或者通过快速开平仓规避收盘限制” (d=0) | — | Not testable — **other** |
| 13 | `07f088d18bd5b6ca` | Laofeng Trading — ICT Market On Close（MOC）宏观模型：收盘前10分钟交易框架 | “日内高低点、PM 区间、最后一小时区间已经在 15:50 前标出” (d=786) | “日内高低点、PM 区间、最后一小时区间已经在 15:50 前标出” (d=786) | “复盘时同时记录时区、区间画法、入场依据、止损距离、目标距离和最终是否在 16:00 前完成管理” (d=0) | — | “复盘时同时记录时区、区间画法、入场依据、止损距离、目标距离和最终是否在 16:00 前完成管理” (d=0) | Not testable — **other** |
| 14 | `3072ae430fb1c962` | Laofeng Trading — ICT Market On Close（MOC）宏观模型：收盘前10分钟交易框架 | “下方能看见相对等低点、PM 低点或前一个摆动低点等卖方流动性” (d=29) | “5 分钟结构向下转变” (d=16) | “入场可以放在 15:50–16:00 窗口内的确认之后” (d=0) | — | “止损应放在最近的有效摆动高点上方” (d=16) | Not testable — **missing field** |
| 15 | `37ea56377f96bfda` | Laofeng Trading — ICT Market On Close（MOC）宏观模型：收盘前10分钟交易框架 | “日内高低点、PM 区间、最后一小时区间已经在 15:50 前标出” (d=435) | “日内高低点、PM 区间、最后一小时区间已经在 15:50 前标出” (d=435) | “进场前不知道要去哪个流动性池” (d=0) | — | “止损应放在最近的有效摆动高点上方” (d=997)<br>“止损可以放在确认前最近的摆动低点下方” (d=781) | Not testable — **other** |
| 16 | `b57653de6ad0f4c3` | Laofeng Trading — ICT Market On Close（MOC）宏观模型：收盘前10分钟交易框架 | “并且前方存在相对等高点、PM 高点或其他可定义的买方流动性时” (d=18) | “或回到最后一小时区间的上半区” (d=106) | “不能因为价格处于折价就直接买入” (d=0) | — | “止损应放在最近的有效摆动高点上方” (d=255)<br>“止损可以放在确认前最近的摆动低点下方” (d=469) | Not testable — **field from another trade** |
| 17 | `bea65cf62d7fb2e1` | Laofeng Trading — ICT Market On Close（MOC）宏观模型：收盘前10分钟交易框架 | “并且前方存在相对等高点、PM 高点或其他可定义的买方流动性时” (d=219)<br>“七、把 MOC 放进 NQ/MNQ 的复盘流程” (d=821) | “随后 5 分钟级别向上突破短线结构” (d=123) | “重点不在于“创新高就立即做空”” (d=0) | — | “止损应放在最近的有效摆动高点上方” (d=456)<br>“止损可以放在确认前最近的摆动低点下方” (d=670) | Not testable — **field from another trade** |
| 18 | `56e1ad175eecad89` | Laofeng Trading — ICT Sick Sister策略详解：如何交易相关市场滞后者 | “先确认NQ、ES或YM中哪一个没有完成其他两个市场已经完成的卖方流动性” (d=127) | “周线或日内区间有重叠” (d=612) | “才有理由考虑做多” (d=1) | — | “止损应放在导致判断失效的摆动低点或价格反应区之外” (d=0) | Not testable — **missing field** |
| 19 | `7a45881e132db95b` | Laofeng Trading — ICT Sick Sister策略详解：如何交易相关市场滞后者 | “先确认NQ、ES或YM中哪一个没有完成其他两个市场已经完成的卖方流动性” (d=225) | “周线或日内区间有重叠” (d=528) | “不是单独的入场信号” (d=6)<br>“用低周期结构确认进场” (d=0) | — | “止损应放在导致判断失效的摆动低点或价格反应区之外” (d=74)<br>“止损放在使看跌假设失效的摆动高点或价格反应区之外” (d=341) | Not testable — **field from another trade** |
| 20 | `ea15245325a74695` | Laofeng Trading — ICT Sick Sister策略详解：如何交易相关市场滞后者 | “先确认NQ、ES或YM中哪一个没有完成其他两个市场已经完成的卖方流动性” (d=177) | “周线或日内区间有重叠” (d=572) | “用低周期结构确认进场” (d=34)<br>“才有理由考虑做多” (d=17) | — | “止损应放在导致判断失效的摆动低点或价格反应区之外” (d=26) | Not testable — **missing field** |
| 21 | `f9a09c7af7ab89d5` | Laofeng Trading — ICT Sick Sister策略详解：如何交易相关市场滞后者 | “固定比较对象：把NQ、ES和YM放在同一时间框架” (d=179) | “周线或日内区间有重叠” (d=864) | “不在刚进入溢价时提前做空” (d=0) | — | “止损放在使看跌假设失效的摆动高点或价格反应区之外” (d=3) | Not testable — **other** |
| 22 | `15c845217dff2ee2` | 美股大数据 — 艾夫斯力挺Alphabet(GOOGL)：云业务与自研AI芯片双引擎驱动，2027年股价有望上涨38% | “华尔街对Alphabet整体仍持乐观态度” (d=47) | “每天处理海量股票数据：挖掘潜力大牛股” (d=546) | “54位分析师对Alphabet股票给出的综合评级为“强力买入”” (d=1) | “平均目标价为393.96美元” (d=0)<br>“分析师给出的最高目标价为515美元” (d=34) | — | Not testable — **no exit** |

Key failure patterns behind the 22 (full details in the JSON):
- **Field from another trade (7):** #1/#2 use NVDA only from a later example and stop <15% outside ±750; #5 uses a hypothetical EURUSD example at 983 and stops/targets at 905/937; #9 uses hypothetical EURUSD and generic GOLD-audience/daily-promo text; #16/#19 combine opposite-side stops, and #17 uses the bullish scenario’s 5m sentence plus both-side stops.
- **Missing field (6):** #4 is an Episodic Pivot definition whose QQQ/daily quote is 1,017 away; #8 has an audience-list GOLD, promo daily and vague entry; #10 has stops outside ±750, false LH ticker and 1m warning; #14 has pre-market PM as asset, no concrete entry condition and 5m from the prior paragraph; #18/#20 use an ambiguous “weekly or intraday” timeframe and a three-market NQ/ES/YM quote, with vague entry clauses.
- **No exit (1):** #22 is an analyst rating and price target ($393.96 average / $515 high), not an entry/exit trade rule; stop is absent and “daily” comes from a promo sentence at 546.
- **Other (8):** #3 is a comment on institutional speed, not a trade rule; #6/#7/#11/#21 include warning-list/negated/fragment entries; #12 is an FTMO prohibited-conduct rule; #13 is a review checklist; #15 is a warning sentence with both-side stops outside ±750.
- **No negated-stop failure:** no old row failed because of a negated stop; negated entries and warning-list items are classified under `other`.

## Paragraph and 1,500-character lookup pass (2026-12-30)

This pass replaces the two-sentence lookup window for the same 124 written posts. It widens the same-post lookup while keeping every same-trade check and records the window kind and character distance for every fill.

- **Lookup rule:** a missing field may come only from the claim's own paragraph, or from a centered bounded window of about 1,500 characters total (about 750 characters on each side of the claim sentence, clipped to the post), whichever is smaller. A blank-line paragraph with other sentences and span <= 1,500 characters is used as `paragraph`; a one-sentence paragraph or a longer paragraph falls back to the centered window, labelled `bounded_1500`. Lookup never crosses a post boundary; candidates are tried nearest first, with paragraph candidates preferred. Questions, advice, examples, other trades, different tickers, opposite directions and conflicting repeated values stay rejected or missing. Every strict same-trade check from the two-sentence pass is unchanged, and no value is inferred or guessed.
- **Provenance:** each fill now records `window` (`paragraph` or `bounded_1500`) and `distance_chars` (gap from the claim sentence to the sentence that supplied the field) in `field_sources[field]`, and a new `context_fill_details[part]` object `{field, quote, window, distance_chars}`; the claimant schema and tests were updated for these fields. The full fill quote remains in `context_fill_quotes` and `context_fill_parts`.
- **Re-extraction:** `scripts/claims/extract.py --source blog --ids /tmp/new_blog_ids.txt --force --export-parquet` processed **124 sources**, **71 with claims**, created **307 claims** (295 blog + 12 Telegram; 307 removed, 11 duplicates). Before this pass (HEAD `035ff320`), those posts had **322 claims = 0 testable / 127 partly_testable / 195 not_testable**; now they have **307 = 1 testable / 99 partly / 207 not**. Written-post testable count is **0 -> 1** (Telegram Trade with Pat EUR/AUD `c1b5c8050ffccf71`, title “EUR/AUD | Potential Upward Movement”; blog-only remains 0 because the old 22 testable records were false positives: example/NVDA/QQQ quotes, fake tickers, analyst targets and ambiguous timeframes). Totals then: **13,603 claims = 821 testable / 5,620 partly / 7,162 not** (was 13,618 = 820 / 5,648 / 7,150; current 2026-12-30 counts: 13,625 / 821 / 5,639 / 7,165). Testable direction+entry claims (testable, direction long/short, non-empty entry rule): selected 124 posts **0 -> 1**; all channels **354 -> 355**.
- **Context fills:** **26 claims** have context-filled fields, **31 fills** in total: `entry_condition` 10, `stop` 10, `timeframe` 8, `exit` 2, `target` 1. Window counts: `paragraph` 20, `bounded_1500` 11. Distance distribution (distance_chars: fills): 1:9, 3:1, 4:1, 7:1, 14:2, 16:1, 17:1, 19:1, 21:1, 26:1, 33:1, 58:1, 69:1, 71:1, 219:1, 267:1, 324:1, 381:1, 401:1, 551:1, 564:1, 585:1, 649:1; buckets <=50:20, 51-100:3, 101-200:0, 201-400:4, 401-750:4, >750:0; max 649. Ten claims have a fill from outside the stored quote window; all ten were hand spot-checked and the field belongs to the same post's trade in all ten (Financial Wisdom weekly/daily timeframe and exit fills; Laofeng ICT/Sick Sister/ATM stop fills).
- **Matches and clusters:** `scripts/claims/match_blogs.py` checked **3,001 posts**, found **19 pairs**, **0 with both sides testable**. `scripts/claims/build_clusters.py --idea-window-days 14` rebuilt **821 testable claims / 411 clusters** (HEAD file: 816 / 406); the delta is 5 clusters: 4 pre-existing testable claims missing from the stale HEAD cluster file (Financial Wisdom 2, 已泰 2) plus the new Trade with Pat claim 1.
- **Specs and backtests:** `scripts/backtest/make_specs.py` selected/created **20 specs** (2 ready, 18 blocked: 17 rule, 1 indicator); the new Trade with Pat EUR/AUD claim created one blocked spec because no timeframe/stored EURAUD series can be selected. `scripts/backtest/run_all.py` ran all **104 ready specs**, exit 0: summary **237 specs = 104 done, 2 no_signal, 131 blocked, 0 not run**, multiple-testing N = 104. The two new ready specs are 已泰 `44a07b0f0ce0f294` (SPY 1d, 454 trades, 30.18% win, PF 1.148, +30.70% 5 bp, max DD 24.63%, pctl 45.5%, IS +9.50% / OOS +19.36%) and 投机实验室 `be1aea9a1e1d6fef` (QQQ 5m, 646 trades, 29.26% win, PF 0.493, -52.85% 5 bp, max DD 52.85%, pctl 28.5%, IS -41.89% / OOS -18.86%).
- **Scorecards, bands and site:** scorecards now cover **12 channels** (was 9). New rows: Financial Wisdom gray 0 tested / 0 trades at 5 bp and 2 bp; Trade with Pat gray 0/0; 已泰 gray 1 tested / 454 trades, score **48.51 at 5 bp** and **55.94 at 2 bp**. Changed rows: PyQuant News black **21.65 at 5 bp** (was 21.71) and **26.11 at 2 bp** (was 26.17), same 8 tested claims / 3,510 trades; 投机实验室 black **0.00 / 0.00** unchanged, tested claims 21 -> 22 and trades 25,867 -> 26,513. All other channel bands and scores unchanged; no band changed colour. Forward bands: 16 channels, no band or row-value change (only `generated_at`). Site rebuilt: **140 pages, 30 channels, 81 tested claims, 70,642 trades, 104 tested-rule rows, 108 rule cards** (was 138 / 30 / 79 / 69,542 / 102 / 106). Forward calls: 7 stored calls in `data/forward/calls.json` referenced old written claims removed or renamed by the stricter re-extraction (`39bf76c5ced4908e`, `49293c014f71e594`, `73dc8e784392856a`, `fffcf41a0e9c392d`, `c1353b5dd4f1f0dc`, `170be9aa749c5bec`, `d5b8a3641af0be07`); those 7 stale calls were pruned so the forward-call audit stays valid; `data/forward/summary.json`, forward bands and scores were not changed. Checks: full `uv run --frozen pytest -q` and `python scripts/validate.py --samples` pass before push.

## Surrounding-sentence context pass (2026-12-30)

The same 124 written posts were re-extracted with a lookup context limited to the two sentences before and the two sentences after the claim sentence, all within the same post. No existing YouTube or older written claim was re-extracted.

- **Fields and storage:** `src/claims/extractor.py` keeps each claim's existing sentence-window `quoted_text` and adds a separate `context` field (the two sentences before + two sentences after the claim sentence, whitespace-normalised, used only for lookup). New optional fields `context_fill_quotes` (part -> exact context sentence) and `field_sources` (field -> `{source, quote}`) record provenance; `field_source` now allows `context`. `context_fill_range`, `context_fill_parts`, `field_source_sentence` and `filled_from_context` continue to record the fill. `context` is stored in the full claim JSON and Parquet, and omitted from the light `index.jsonl` row. `src/claims/exporter.py` now exports `context`, `filled_from_context`, `context_fill_range_json`, `context_fill_parts`, `field_source`, `field_source_sentence`, `context_fill_quotes_json`, `field_sources_json`, `rules_normalised_json`, `missing_field` and `short_reason`.
- **Lookup rule:** a missing field is filled only from one plain context sentence about the same trade. The context sentence is analysed on its own and must state the field without guessing; its exact sentence is stored as the field quote with `field_source: context` and `field_sources[field].source == "context"`. Questions, advice-condition statements and ambiguous context are skipped; a different ticker, opposite direction, example/other-trade marker or different-trade wording stops that side of the lookup. Repeated conflicting field values stay missing, as do stop-distance statements mixed with a target word. Claims whose own sentence is an example/other-trade marker get no context fill. Rules normalisation uses the same sentence as the field quote. No threshold, cap, band rule, dedup rule or cost constant changed, and no value was guessed.
- **Run:** `scripts/claims/extract.py --source blog --ids /tmp/new_blog_ids.txt --force --export-parquet` processed **124 sources**, **71 with claims**, created **322 claims** (308 blog + 14 Telegram) and skipped **15 duplicates**. Totals: **9,476 claims / 816 testable / 3,954 partly_testable / 4,706 not_testable**, 18 channels, 1,300 processed sources (was 838 / 3,982 / 4,656). The 124 posts changed from **22 testable / 155 partly / 145 not** to **0 testable / 127 partly / 195 not**: the old 22 testable claims mostly came from the former broad +/-1000-character context fill, and their stop/target/asset/timeframe statements are outside the two-sentence window. No claim is guessed testable to keep the count up.
- **By creator (claims / testable / partly / not; context-filled):** Financial Wisdom 153 / 0 / 53 / 100 (57); Laofeng Trading 116 / 0 / 32 / 84 (34); 美股大数据 39 / 0 / 33 / 6 (6); Data Trader 6 / 0 / 5 / 1 (0); Day Trading Geek 5 / 0 / 4 / 1 (1); Trade with Pat 3 / 0 / 0 / 3 (3).
- **Context fills:** **101 claims** have at least one field filled from context, **125 field fills** in total: `entry_condition` 44, `timeframe` 31, `stop` 26, `exit` 12, `asset` 8, `target` 4. Scalar `field_source` is `context` for 96 claims, `post_header` for 32 and `null` for 194; every per-field context fill also has an exact sentence in `field_sources` and `context_fill_quotes`. 321/322 claims have a non-empty `context` field (one merged claim has no surrounding sentence).
- **Field changes:** 119 claims keep the same `claim_id`; 241 can be matched to a previous claim by `claim_id` or source + exact quote, and **141 of those changed at least one compared field** (126 changed a rule/content field, 15 changed provenance/context metadata only). Changed-field counts: `entry_rule` 58, `context_fill_parts` 80, `field_source` 75, `field_source_sentence` 69, `filled_from_context` 57, `testability` 42, `timeframe` 36, `assets` 31, `exit_rule` 29, `asset_class` 28, `stop_rule` 27, `risk_rule` 22, `short_reason` 19, `missing_field` 13, `target_rule` 11. The remaining 81 previous records and 81 new records have different quote anchors because merge strength changed when fields filled from context; totals stay 322.
- **Clusters and specs:** `scripts/claims/match_blogs.py` checked 1,033 posts and found 7 pairs (0 with both sides testable). `scripts/claims/build_clusters.py --idea-window-days 14` produced **406 clusters on 816 testable claims** (was 424 on 838); the six new creators contribute 0 testable claims and 0 clusters. `scripts/backtest/make_specs.py` selected/created **0 specs, 0 ready, 0 run**; the 10 blocked specs created in the previous pass reference removed claim IDs, so they were deleted. Summary is back to **217 specs = 102 done, 2 no_signal, 113 blocked (81 rule, 13 data, 10 indicator, 9 both), 0 not run**, multiple-testing N = 102.
- **Scorecards, bands and site:** no channel band or score changed at 5 bp or 2 bp per side. Laofeng Trading and 美股大数据 no longer have zero-sample scorecard rows (their only specs were the removed stale blocked specs); all 9 remaining channels are unchanged. Forward bands stayed at 11 channels with no band or row-value change (only `generated_at`). Site rebuilt: **138 pages, 30 channels, 79 tested claims, 69,542 trades, 102 tested-rule rows, 106 rule cards**. The section below describes the previous written-source pass and is superseded by this pass where counts or specs differ.

## New written-source claims pass (2026-12-30)

The 124 new posts from six creators (Financial Wisdom 14, Laofeng Trading 34, 美股大数据 StockWe 40, Day Trading Geek 14, Data Trader 11, Trade with Pat 11) were extracted with the existing rule extractor and quote policy. No existing claim was re-extracted.

- **Filter and config:** added `--ids` to `scripts/claims/extract.py` (comma-separated ids or a file path) and `source_ids` filtering to `src/claims/runner.py` (`collect_sources`, `run_extract`, `last_run.ids_filter`); test `test_runner_ids_filter_processes_only_selected_sources`. Enabled `scan: true` for 美股大数据 (`stockwe`) because the new StockWe `/doc/` posts are in scope; its note now says mostly market news/analysis.
- **Run:** `PYTHONPATH=src .venv/bin/python scripts/claims/extract.py --source blog --ids /tmp/new_blog_ids.txt --force --export-parquet` processed **124 sources**, **71 with claims**, created **322 claims** and skipped **15 duplicates**. All 322 carry the stored post URL, publish date and channel; source types are 311 `blog` and 11 `telegram` (Day Trading Geek 5, Data Trader 5, Trade with Pat 1). Totals: **9,476 claims** (was 9,154), **838 testable** (+22), **3,982 partly_testable** (+155), **4,656 not_testable** (+145), 18 channels, 1,300 processed sources.
- **By creator (testable / partly / not):** Financial Wisdom 154 (4 / 68 / 82); Laofeng Trading 118 (17 / 44 / 57); 美股大数据 39 (1 / 35 / 3); Day Trading Geek 5 (0 / 4 / 1); Data Trader 5 (0 / 4 / 1); Trade with Pat 1 (0 / 0 / 1). Posts with claims: Financial Wisdom 14, Laofeng 30, 美股大数据 18, Day Trading Geek 4, Data Trader 4, Trade with Pat 1.
- **Quotes and missing items:** quoted text is the existing stored sentence window; 160/322 match the stored post after whitespace normalisation and 162/322 differ only by the existing splitter removing punctuation (semicolon, Chinese enumeration comma, ellipsis), with no word or number changed. Context/header fills keep `filled_from_context`, `context_fill_range`, `context_fill_parts` and `field_source`. For the new partly_testable claims, all 155 keep the missing parts in `testability_reason`; **28 one-field-short claims** also record `missing_field`/`short_reason` after adding the six gray written-only channel names to `CREDIBLE_CHANNELS` in `src/claims/context_fill.py` (asset 14, timeframe 9, entry condition 4, exit or stop 1); 20 are policy cases (`trade_case_study` 18, `own_position` 2); the other 107 list multiple missing items.
- **Dedup and clusters:** `scripts/claims/match_blogs.py` checked 1,033 posts and kept 7 pairs (brooks 2, tradesmax 5; 0 have both sides testable). `scripts/claims/build_clusters.py --idea-window-days 14` produced **838 testable claims / 424 clusters** (was 816 / 395). New creators add **18 clusters** (Financial Wisdom 3, Laofeng Trading 14, 美股大数据 1; repeat clusters: Financial Wisdom 1, Laofeng 3, so 4 testable repeats merged into existing clusters instead of adding clusters). The full rebuild also added 11 clusters for older testable claims and replaced 18 old cluster groupings on existing channels (PyQuant 18->19, Quantified Strategies 72->73, 投机实验室 239->244, The Rumers 28->32).
- **Credibility policy:** the six new creators have no scorecard verdict yet and are credible (uncapped) under the existing priority rule; all 10 complete clusters got specs. No black-creator cap, repeat hold-back, dedup rule, threshold or cost constant changed.
- **Specs:** `scripts/backtest/make_specs.py --channel financial-wisdom,laofeng-trading,stockwe,day-trading-geek,data-trader,trade-with-pat` selected and created **10 specs, all blocked** (7 rule, 3 data; Laofeng 9, 美股大数据 1); **0 ready and 0 run**. Eight further clusters (Financial Wisdom 3, Laofeng 5) are incomplete because the rule has no target/exit (for example Financial Wisdom `ec55f6b3333ba724` and `cf461dcc67c71af3`), so no spec was created and no method or universe was guessed. All 10 blocked specs record the exact missing item; blocked claim IDs match `data/claims/index.jsonl` and `specs/*.yaml`. See `docs/backtest-status.md` for the table.
- **Result:** no new tested claim or spec run; scorecards, forward bands and bands are unchanged; two new channels appear as gray zero-sample rows (Laofeng Trading and 美股大数据). Site rebuilt with the same totals: 138 pages, 30 channels, 79 tested claims, 69,542 trades, 102 tested-rule rows, 106 rule cards.

## Entry-block and indicator pass (2026-12-30)

Five blocked specs became ready using only stored quote sentences and existing price data: `5964ba0d8dcba120` (Quantified Strategies, SPY 5m fair-value gap: three-candle midpoint, 12-bar wait, next-open entry, close of sixth bar as time exit), `a007832cdf55d720` (Quantified Strategies, SPY daily range-band + IBS: 10-day high minus 2.5 × 25-day average High−Low range, IBS < 0.3, close above yesterday’s high exit), `41af7ed9e8b73882` (Quantified Strategies, SPY daily OPEX week: Monday open to expiration-day close), `d2d9bf1272112636` (Quantified Strategies, SPY daily single OPEX day: close of day before expiration to close of expiration day, above 50-day SMA filter), and `3bd74b2975beb647` (PyQuant News, TLT daily month-start short/five-day cover and seven-day-before-month-end long/last-day exit at closing prices). All five use `field_source: quote`; the exact stored `field_source_sentence` is retained, and the OPEX-day claim (`d2d9bf1272112636`) now uses the exact stored sentence “Despite the historical bullishness of the week as a whole, the performance on the specific OPEX day, measured from the close of the day before to the close of the expiration Friday, is historically poor.” The claim JSON files and matching `data/claims/index.jsonl` rows now have `missing_field: null` and `short_reason: null`. No claim was re-extracted, no schema changed, and no threshold, cost, cap or band rule changed.

## Blocked-spec context review pass (2026-12-30)

All 130 blocked specs were re-read only from stored transcript, blog post and Telegram text within about 4,000 characters either side of each quote; no downloads, no new sources and no paid spend. **42 blocked claims received new quote fills**, every one with `field_source: quote`, an exact `field_source_sentence` checked as a substring of the stored text after whitespace normalisation, `filled_from_context: true`, and updated `data/claims/index.jsonl` rows:

- **10 specs became ready:** Quantified Strategies `070a4f933a35ffed` (SPY daily RSI(2)<9, above 200-day SMA, exit RSI(2)>70), Quantified Strategies duplicates `12dbe5d5ce9a591c`, `9fd477726b3fa164` (QQQ Strategy #1), `e64e69f71fef67a9` (SPY DeMarker), `992699b95352972a` (legacy Cutler RSI, no claim JSON/index row, so `field_source` is in the spec), `4285d4e62ac719ae` (USO futures-expiration legs; asset corrected from CL to USO); PyQuant News `99f40652e5f09068` (AAPL SMA 50/200), `2d7fd8dac1e3bcf9` (BTC 1h SMA 50/200, long-only as coded); Algomatic `4bf8aad438234c1b` (QQQ 3-period linear-regression hook, long, 5-SMA exit); 投机实验室 `c46f294ab4230d8a` (BTC 4h long triple-divergence, ATR 14 stop, 1.1R target, with documented MACD 12/26/9 default marked `interpretation: default`).
- **32 blocked specs received partial fills** (asset, timeframe, direction, entry/stop/target values and exact source sentence recorded) but stay blocked because an engine block, indicator definition, dataset or unstated rule detail is still missing. Examples: `2b30fb9c7de0d80a` asset NQ; `6d2d37c2099ab0f1` META 5m short; `381dc039380965f2` TSM; `39e71ecdd2371f00` YM; `0d1e7f02ea4e3a74` 20%-of-daily-ATR VWAP threshold; `f23b2e4713493d16` ADX 50; `7505c4d8eb0901e0` Vegas periods; `4188bc31ba3ce08a` OTE/Fib rules; `5964ba0d8dcba120` FVG midpoint rule. The other 88 blocked specs had no new explicit field in the ±4,000-character window and keep their exact missing-field reason.
- **Totals after the pass:** 75 claim records now carry `field_source: quote` with an exact sentence; no schema change. The 130-spec grouped table and outcomes are in `docs/backtest-status.md`; resulting scorecards and bands are there too.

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

## Credible-channel context fill pass (2026-12-29)

The six credible channels (red or gray forward band) were checked for one-field-short claims only. Each of the 343 one-field-short claims was read together with about 4000 characters before and after its stored quote, from the stored post text or video transcript. A missing field was filled only when the creator states it in that checked text. The new optional schema field `field_source` now accepts `quote` beside `post_header`; the claim also keeps `field_source_sentence` (the quoted sentence) and, when still short, `missing_field` and a written `short_reason`. No stop, period, threshold, asset or timeframe was inferred, and the completeness rule did not change.

The reviewed fills live in `src/claims/context_fills.json` and match claims by `channel|source_id|sha1(quoted_text)[:12]`, not by claim id. `src/claims/context_fill.py` loads them; `src/claims/extractor.py` applies a fill only to the missing field and only when the exact reviewed sentence is stated in the source context. The general prose rules stay as strict as before; `reviewed_exit_normalised` builds a minimal explicit exit condition only for a reviewed sentence that names a sell/exit/target action. A full `scripts/claims/extract.py --source all --force --export-parquet` and `scripts/claims/build_clusters.py --idea-window-days 14` re-extracted and re-clustered all sources.

### One-field-short summary after the context pass

| Channel | Before this pass | Filled from creator quote | Current one-field-short | Missing-field split |
| --- | ---: | ---: | ---: | --- |
| Quantified Strategies | 158 | 20 | 141 | exit or stop: 69, timeframe: 40, asset: 22, entry condition: 10 |
| PyQuant News | 64 | 2 | 62 | asset: 27, exit or stop: 23, timeframe: 11, entry condition: 1 |
| Algomatic Trading Database | 26 | 8 | 20 | exit or stop: 11, entry condition: 6, timeframe: 2, asset: 1 |
| The Algorithmic Advantage | 10 | 0 | 10 | exit or stop: 10 |
| The Rumers | 83 | 17 | 65 | target/exit: 42, stop/invalidation: 22, entry condition: 1 |
| HangukQuant Research | 2 | 0 | 2 | exit or stop: 2 |
| **Total** | **343** | **47** | **300** | |

Before counts are the 343 credible-channel one-field-short claims from the start of the pass: Quantified Strategies 158 (exit/stop 81, timeframe 41, asset 22, entry 14), PyQuant News 64 (asset 27, exit/stop 25, timeframe 11, entry 1), Algomatic Trading Database 26 (entry 12, exit/stop 11, timeframe 2, asset 1), The Algorithmic Advantage 10 (all exit/stop), The Rumers 83 (target/exit 59, stop/invalidation 22, entry 2), HangukQuant Research 2 (exit/stop 2). After the pass, 47 claims carry `field_source: quote`; 5 reviewed rules were already testable after the full re-extract, one reviewed fill was a duplicate rule already represented, and 9 current one-field-short claims are new quote windows from the re-extract. Nothing was inferred: every fill is a sentence the creator wrote or said within the checked context.

### Claims filled from the creator's own words (`field_source: quote`)

| Channel | Claim ID | Field filled | Source sentence kept with the claim |
| --- | --- | --- | --- |
| Quantified Strategies | `066299cf3dc5d91d` | exit | When the price at the end of the month is above the 200-day moving average, a long position is held for the next month. |
| Quantified Strategies | `10c6937ce7652fcf` | exit | The published test bought at the session open and held for 60 minutes. |
| Quantified Strategies | `2e1e0800c397265b` | entry | If today’s close is higher than yesterday’s close, short SPY at the close. |
| Quantified Strategies | `35303c03c0d6376b` | exit | Price above: Stay in the market (buy). Price below: Get out (sell). |
| Quantified Strategies | `499226753e4b4dd2` | entry | • Go long if the price breaks above the high when the initial range is bullish |
| Quantified Strategies | `50d350904572417b` | exit | Another buys below it and sells on that same recovery. |
| Quantified Strategies | `5964ba0d8dcba120` | timeframe | After a touch, go long for a bullish gap or short for a bearish gap at the next five-minute open. |
| Quantified Strategies | `5bef7ae008d5b9c5` | exit | The same study also tested selling Bitcoin short after a downside break and buying it back as the price recovered. |
| Quantified Strategies | `5eefad30b483a2a2` | exit | When the RSI reaches 50, sell. |
| Quantified Strategies | `68d47ced40806c08` | entry | The original test buys at the close of the first trading day after June 23 and sells at the close of the first trading day in July. |
| Quantified Strategies | `6ff48f234c17b473` | exit | Another buys below it and sells on that same recovery. |
| Quantified Strategies | `930afb32a1e0d7f1` | exit | If we instead hold only intraday (buy the open and sell the close), the performance is essentially flat, even though GLD has risen more than 976% over the test period. |
| Quantified Strategies | `9ba4ba09b0d19c74` | entry | Buy the stock at the opening price on the first trading day after official index inclusion. |
| Quantified Strategies | `a3b91fc14c0c9bbe` | exit | To test the idea, we look at the performance of buying the close and selling the next open in gold-related instruments. |
| Quantified Strategies | `b1277aff0ab481be` | timeframe | From our archive: what one basis point did to a one-minute RSI strategy We tested a familiar mean-reversion idea on a liquid US equity ETF. |
| Quantified Strategies | `bc41230b71c14191` | exit | Price above: Stay in the market (buy). Price below: Get out (sell). |
| Quantified Strategies | `d2d9bf1272112636` | exit | A simple quantified strategy involves buying S&P 500 stocks at the open of the options expiration week and selling them at the close of the expiration day. |
| Quantified Strategies | `d379d4356341c598` | exit | If we flip the test and hold only during the day (buy the open, sell the close), the results are negative. |
| Quantified Strategies | `e08e3495d4b7ad87` | entry | Buy the stock at the opening price on the first trading day after official index inclusion. |
| Quantified Strategies | `f3a68dbb70375802` | exit | When the RSI reaches 50, sell. |
| PyQuant News | `3bd74b2975beb647` | exit | Here, we get short the first trading day of every month and buy back the position after five trading days. |
| PyQuant News | `69995e3a5f9e4241` | exit | We set our position to -1 (sell) when SPY price is above resistance and 1 (buy) when it's below support. |
| Algomatic Trading Database | `2196c179aa56707b` | entry | The strategy buys when: The MACD line is above 0 The MACD histogram forms a "hook" (changes direction after a pullback) A Hull Moving Average then confirms the short-term trend. |
| Algomatic Trading Database | `4bf8aad438234c1b` | entry | Entry: Look for a specific pattern in the 3-period linear regression slope. Ensure the current day's close is lower than the open, indicating a potential down day. If both conditions are met, enter a long position. |
| Algomatic Trading Database | `6048d8676eb68e39` | entry | Long Entry: 10-day Moving Average is higher today than yesterday. A bullish RSI Divergence signal appears (using ProRealCode's indicator with settings [3, 40, 70, 20]). Short Entry: 40-day Moving Average is lower today than yesterday. A bearish RSI Divergence signal appears (using ProRealCode's indicator with settings [3, 40, 70, 20]). |
| Algomatic Trading Database | `75f21af0b12f394a` | entry | The strategy buys when: The MACD line is above 0 The MACD histogram forms a "hook" (changes direction after a pullback) A Hull Moving Average then confirms the short-term trend. |
| Algomatic Trading Database | `95b1fda376d71955` | entry | The strategy buys when: The MACD line is above 0 The MACD histogram forms a "hook" (changes direction after a pullback) A Hull Moving Average then confirms the short-term trend. |
| Algomatic Trading Database | `acac1e17008be39c` | entry | Entry: Look for a specific pattern in the 3-period linear regression slope. Ensure the current day's close is lower than the open, indicating a potential down day. If both conditions are met, enter a long position. |
| Algomatic Trading Database | `b5d1649e4818da09` | entry | Long Entry: 10-day Moving Average is higher today than yesterday. A bullish RSI Divergence signal appears (using ProRealCode's indicator with settings [3, 40, 70, 20]). Short Entry: 40-day Moving Average is lower today than yesterday. A bearish RSI Divergence signal appears (using ProRealCode's indicator with settings [3, 40, 70, 20]). |
| Algomatic Trading Database | `dd56bcca677a54fb` | entry | The strategy buys when: The MACD line is above 0 The MACD histogram forms a "hook" (changes direction after a pullback) A Hull Moving Average then confirms the short-term trend. |
| The Rumers | `1b1af4bfa1be32fb` | entry | If the price starts going below the low of this red candlestick, I will get back in the short and re-enter and I will put the stop loss again above this candlestick just like that. |
| The Rumers | `1d06f47299b8080d` | target | And the target price comes back down to the base of the range just like that. |
| The Rumers | `31c6b999cb9c567e` | target | So, based off of what I said, using no candlestick closures, no candlestick theories, no specific chart patterns, and no indicators, I will blindly buy this box down here with the same theory I had at the top, stop-loss below the low, target price somewhere in the middle or the top. |
| The Rumers | `381dc039380965f2` | target | And then we would target the very base of this box. |
| The Rumers | `4207323825924254` | target | That's the trade that I look for is buying on the break, stop goes below the low, and I look to target back to the high. |
| The Rumers | `4aead28691501412` | target | We move the target price back down to the original box that we had drawn, right? |
| The Rumers | `6526f7ad1e5b84ea` | target | That's the trade that I look for is buying on the break, stop goes below the low, and I look to target back to the high. |
| The Rumers | `66fbcf8c11e589a2` | target | That's the trade that I look for is buying on the break, stop goes below the low, and I look to target back to the high. |
| The Rumers | `7265874122edaca4` | target | The target goes at the upper part of the range. |
| The Rumers | `7c65c9220b6d7f42` | stop | We can just use that 9 EMA as a stop-loss and even a profit trailing guide. |
| The Rumers | `962a2382a8d74440` | exit | So we want to buy at the lower lines and sell at the upper lines. |
| The Rumers | `adb89b74dde7ac7e` | exit | You sell at the top, you buy at the bottom, stay the hell out of the middle. |
| The Rumers | `bf41de2ae5001ed0` | target | The target goes at the upper part of the range. |
| The Rumers | `d0257dfadc332837` | stop | Now, the management of this trade becomes that 9 EMA because the stoploss in this case would have to be at the low of day based off of technicals rather than risking that much. |
| The Rumers | `e8c8f701091ab197` | target | If the price is at the bottom of the box, I'm only looking to buy and my target is the top of the box. On the other hand, if the price is at the top of the box, I'm only looking to sell and my target is at the bottom of the box. |
| The Rumers | `f2eb96cd35bb62a1` | target | And the target price comes back down to the base of the range just like that. |
| The Rumers | `fcbcf704904da589` | exit | So we want to buy at the lower lines and sell at the upper lines. |

### Claims that stay one field short

| Channel | Claim ID | Missing field | Why it stays short |
| --- | --- | --- | --- |
| Quantified Strategies | `030b4bbd558caa7a` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `0413c4602bc8f293` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `0509597f93346440` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `07b273953e70be92` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `07c40718c2e25639` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `09dbb01a73bf89a6` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `0bc1ff5dcbb661b7` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `0d0557c34638d7aa` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `0f2c66ab2d66ace0` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `0fefac1c15395209` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `1391f209b19102b5` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `14bf71997c4da73f` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `16da2deee6740a6f` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `17b16d102cec334d` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `1e8564ac72082ef8` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `20b8c0eca0f4b62d` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `2657d2096dea4f5c` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `27c209645761c3b2` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `27f473b3d0a9066f` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `2c7458f8e48d2304` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `2cd18953dad8bba2` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `2e3e554e5f155d17` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `2e936f6d81b7c5f6` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `30856bc4a9a59a3b` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `30e7e24dcd89face` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `315c9eb485b221e1` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `31cd076badd0d80f` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `3434f75e76f8ba60` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `34fdea9cc89a2971` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `3d5a245480bf28ff` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `3f60902a0220d35f` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `411313312902b739` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `44a494d81d6202ac` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `4886c0a90562a08d` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `488dd12c72a6bf65` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `4a523120539e637f` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `4b5f67a5d177ba54` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `4ebb66a4205c8091` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `51e1b4f81b1ebe51` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `53391e35493c2d60` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `5664d3665842d789` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `56e32ffb43047ea0` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `585d2c32fc264e37` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `59fe65b3d9297cac` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `5af16f85cc431153` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `5d089c2e73cb03b1` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `5db2686269730bc0` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `5edf0f1d0d55abbe` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `5f9967af82240961` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `6107d443002580bd` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `6273db44d2acdf82` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `62b0c87ea0854575` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `67731c13de1bb46d` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `68e0947462b17152` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `6a607b827acf9223` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `6d02f204679d9eac` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `6d3cf43a21e7a9f4` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `6dd670a720ac86e7` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `6e1713f1d4753705` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `6e8d414ac95e4507` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `6f1bcbe0c5627a00` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `7108b3b5f801ab63` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `72e3e65a6c5345f9` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `73e22a4778b0cf79` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `7604d83a26ef4223` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `76ce0e4cc9314f41` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `76e9535a3b0af9ba` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `770614eba44530fe` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `78540145e959a4fe` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `7979c71b320594d5` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `7b6dd0d1986b87b2` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `7b9803f4377d9375` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `826539856c87d063` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `86e45d4a5ded152a` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `890d025c8378159b` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `8abe646e74e0653d` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `8c7e647682137f19` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `8c860e1636b9312d` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `8e42517d47162be0` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `94505be62875588a` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `94e1f35affdbccca` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `95a7932ff4d1f5ff` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `991ea6a489e7919f` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `9967934cd52eb2db` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `9bacc26c8082f1fd` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `a0a8563af7febf4e` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `a519673dacbcd0de` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `a5abac2b6700fa5c` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `a6ed6b4a7515d791` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `a7d804c291c75ab9` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `a7eafa91fd6e69d5` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `a9ef1ee2d5b07fed` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `abbd3eec21f08e6f` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `abc8e1d75abae965` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `ad489e1771b0e57b` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `ae074d48403d6838` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `b202847c0225a7d8` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `b227f4951778bc66` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `b2662fc154ea81a1` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `b444dc813caf8268` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `b698ea44e6b81843` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `b6e45fe25077e4f4` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `b70111cf3c343e55` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `bb71ec214db8ae95` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `bbb44d90e12423bf` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `bd2d4416a4c10e56` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `bd44f31ed5e6fd5c` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `c1fbde6f7ee0abd4` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `c3c0f291e0e3b44d` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `c5461f98c85030e1` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `c67c2fa4a4ebc3a0` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `c76df87243ac7ec7` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `c910c52382d9c2da` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `cd86ad98b02ed876` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `d3c4edd35c514d5e` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `d43947485c8d5ec8` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `d4d1792fbf7e2726` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `df551e4b64e5fb07` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `e120851de8f53a9e` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `e24125bed6d01d08` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `e27b3b87796bf477` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `e2f078de25e0a1c9` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `e3db548fd7c7bb45` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `e59e8efbf2567d71` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `e718571ece9e4b4b` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `e7671a2b12344c9c` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `e78329449e9a14d4` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `ea6b9b345ae50c54` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `eaf4ef70b0834099` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `eb101a68cac3a32d` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `eff87d83dd906483` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `effc0865faa597c4` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `f02437388bf58dac` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `f6bfdbe3102792cd` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `f72844c83469851a` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `f916387879082186` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `f96a43993079c895` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `fd3d01cdba589039` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `fe192e9e72a65558` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `fe6f55c31533f7e2` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Quantified Strategies | `feb7fcf75b5ab0fe` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `00f17b6bfe41d33b` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `01faa5f0b363daaa` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `0ec9c33dbbc624b6` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `1d3d45bea032cb76` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `1d6b81a7d7ca0d32` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `2a12dce35ca51a33` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `2ba93ee34d67413e` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `2c465f076269edff` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `2f07e967dca25e4c` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `322f6cb6c4c72f1a` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `32ea42e6fad44ef3` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `36b7c91cce25afd7` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `38de4d8038170bc8` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `3a4ae36220d79beb` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `41373ff82582c964` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `41c04c53bcdd04c9` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `439717ed7835d66d` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `4d606b44495eef81` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `4de622d17ac54ca8` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `53b61dbcf153d6c9` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `54c174a70f69df8e` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `5bda6cafa4a6df69` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `6197e348d8de16ec` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `62a40b160c8573b8` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `63f75a06f2fffe5f` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `6468d9b5d2d99a58` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `678d987803a25378` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `68b3f50b5b23df6f` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `6befcf2ae99fddf5` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `757633f286cc4186` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `7ad4aefe3d54574c` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `7ba799b6cfee233c` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `7c927718ea3be869` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `7de2d99ee78ddef9` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `83112050d74a8466` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `9026b31300b00fad` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `9085865544e8f0ac` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `95e17f2d43714004` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `967f18ad5ec4a1d9` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `a34813fc4dfff7a6` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `a3e4f8452fc1dbb5` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `a76a38acefc4825a` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `a7834f12dc27f279` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `a7a8144b070dd561` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `a98da84ad9dedb96` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `adeea89af70de9fe` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `afabbc1b11a3022e` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `b12afd22ad8b9f44` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `b3dfb7945ba88e25` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `b6ec801639c4fa10` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `b7369914bbb3c4af` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `bfbed9a5e51ab7e4` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `c1ceb296ad0ec64c` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `d33f6f700e8733bc` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `d810c9eee4272dcc` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `e8f6eeca3032261f` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `efd3b4e5c96af213` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `f0c9637954b9b145` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `f18280ac0f000373` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `fafd7027ebaff2b6` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `fb09655fd5ed1d16` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| PyQuant News | `fc0b1119832c4b5a` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `0eed8821c3d834b6` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `12ea0ee0258d2a8b` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `142ad2d0eb2a2581` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `259625c8465f7925` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `2b0c9b67e84c1e77` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `5bd8e98c027272b1` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `81be4613890f57aa` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `86d4dd5d8195fe8c` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `8bdc67e1869396bc` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `916a2c1b68f89b56` | timeframe | No explicit timeframe statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `98ec2c5cfaabc1f0` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `9e667b89b602f892` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `a989547869b1e8bc` | asset | No explicit asset statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `abcc8704c031fec1` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `af956d514d98ed97` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `bc52bccfe3b0a197` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `bd9a3d41c8d81835` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `cee2920552c71d86` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `d0c796de10f026cb` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| Algomatic Trading Database | `e9dfdc0bbb520f77` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| The Algorithmic Advantage | `010d4e4f2b0c70cc` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| The Algorithmic Advantage | `03864eb6af8b04fc` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| The Algorithmic Advantage | `0d645d5fdf6b6c55` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| The Algorithmic Advantage | `2d572893240a067a` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| The Algorithmic Advantage | `3fc8c6cc7317b07d` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| The Algorithmic Advantage | `56b268e6c99888e7` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| The Algorithmic Advantage | `a81080cf230b2639` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| The Algorithmic Advantage | `a9bcaa253ed31ede` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| The Algorithmic Advantage | `cb0a823f41f30fb0` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| The Algorithmic Advantage | `d515666c043b1bb1` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `0581c38144b9814e` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `08501da5b949f2c4` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `0bed28191ecdbedd` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `0f4512d6f0fbc6c0` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `1046ef8e70ef33ab` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `12effce3a2a0e26b` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `1485746ae196f516` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `194a82d738e02ca8` | entry condition | No explicit entry condition statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `19eb7de5af96831e` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `1d21bc200ed58c03` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `1d3d5d1edbe712df` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `1efc5f6c8fed061c` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `21384562f7d9c8de` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `3878674395b410a0` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `38d00ebb488c7480` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `40432d5ef1383e4d` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `40fd6df69fb28839` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `41c9ce60ee8d1a18` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `4266441e74800e05` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `434256ab99129068` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `4898949720d3c159` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `4af5e4b889759962` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `4e95c20a878fb94e` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `4f83104a9bea1172` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `4fe2bd3a00beb94e` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `519d6323faa519fa` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `53bda74eabd482e9` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `57e5644f016300b7` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `5b407b62be9b9ee1` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `60fb3d06acb1f30c` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `61cf8ce8bab6e8bd` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `660c725f932890df` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `6c4d42c4e49affe0` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `70940464cf382bb4` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `764cd4f7c93f4cff` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `76f63d8615342fef` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `77fb00b207cabc52` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `813be66140c07fed` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `84e6a318ae0a0a3b` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `86427b19e2b2ae29` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `98460c14cfe17771` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `98c884610cac84b8` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `a071e6dd52562b06` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `a532c2f4977ebeac` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `a6b827ec096f6ca4` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `aba036b6ae3fdb84` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `b0d47056cf7936a2` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `b99e88f23a5de1d4` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `ba5169b7bf55b5b3` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `bb1777ec6cd3c91c` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `bbb6c9a46ed96d2c` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `bd613371bd1f74a2` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `c71c3240e6ed2166` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `c760a842433d5a54` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `d8c054e0f73ce519` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `e216f179d59e7e0f` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `e25b799be7dd345d` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `e46e2ee310eb7171` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `e94adef47032ee99` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `ece5a67685736e17` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `ee97b6120ffc422a` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `f0fb2c416139f574` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `f392955ac9360c5d` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `fb6c9dec43c404a8` | stop/invalidation | No explicit stop/invalidation statement in the quote or checked context; left short, nothing inferred. |
| The Rumers | `fd9279dfcdb1ae43` | target/exit | No explicit target/exit statement in the quote or checked context; left short, nothing inferred. |
| HangukQuant Research | `4d9dc6a3e50f91ac` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |
| HangukQuant Research | `cea1e3ff140d7995` | exit or stop | No explicit exit or stop statement in the quote or checked context; left short, nothing inferred. |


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
| `field_source` | string or null | `"post_header"` when a missing asset or timeframe was read from the post title or a labelled Market/Timeframe section; `"quote"` when a missing field was filled from a reviewed sentence in the stored context (the sentence is kept in `field_source_sentence`); `null` otherwise (optional for legacy claims). |
| `field_source_sentence` | string or null | Exact creator sentence used for a reviewed `field_source: quote` fill; `null` otherwise. |
| `missing_field` | string or null | For a credible-channel claim that stays one field short, the single missing field (for example `exit or stop`, `timeframe`, `asset`, `entry condition`, `target/exit`, `stop/invalidation`); `null` otherwise. The credible set now also includes the six gray written-only creators added 2026-12-30. |
| `short_reason` | string or null | Written reason for a credible-channel claim that stays one field short; `null` otherwise. |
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
- `index.jsonl`: one light row per claim (all fields except `quoted_text` and `context`, plus `channel_slug`). This is the incremental state.
- `processed.json`: processed source keys (`video:<video_id>`, `blog:<item_id>`, `telegram:<item_id>`), including sources with zero claims, with claim and duplicate counts.
- `review/needs-human.md`: generated on every non-dry run. One section per `review=needs_human` claim with channel, confidence, testability, assets, timeframe, quote and a blank `decision: ` line. Set it to `accept` or `reject` (with an optional reason). The file path is recorded in `manifest.json` as `review_file` / `review_markdown`.
- `manifest.json`: counts (totals, per channel and testability, per source type, asset class, timeframe, review, last run).
- `parquet/claims.parquet`: optional Parquet export (zstd level 17), arrays as list columns and claimed numbers flattened plus JSON. Includes `context`, `field_window` (`strict` or `block` for written claims) and the context-fill provenance columns (`filled_from_context`, `context_fill_parts`, `field_source`, `field_source_sentence`, `context_fill_quotes_json`, `field_sources_json`, `context_fill_range_json`). Rows are sorted by testability rank (`testable` 0, `partly_testable` 1, `not_testable` 2, column `testability_rank`), then confidence descending, so testable and partly_testable claims lead the file. All stored claims are kept.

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

`.github/workflows/claims-daily.yml` runs at 10:00 UTC (after the YouTube daily at 06:00 and the blog daily at 07:00), and can be dispatched manually with inputs `source`, `channel`, `limit`, `min_confidence` and `force`. It is one job, uses no secrets, runs the offline claims tests, extracts claims from stored data with `--sources-config config/claims_sources.yaml --export-parquet`, writes a short summary to the run page (view=testable top 5, plus view=all for all stored claims), rebuilds `docs/evidence-gaps.md` from the updated store, uploads the run log/JSON, and commits `data/claims` with that report in a rebase-and-push retry loop. The run also regenerates `data/claims/review/needs-human.md`.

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

## Claim-card writer (2027-01-01)

`scripts/claims/write_claim_cards.py` (module `src/claims/card_writer.py`) turns every stored claim into one rule card at `docs/strategies/<claim_id>.md` using the existing card layout. It is a local pass over `data/claims/` only: no model, API, login or network fetch. Every field value comes from the claim record (the full per-claim JSON supplies the stored quote). A missing value is written as `missing — creator did not state ...`; no period, threshold, direction, ticker, venue or default is guessed. A card that misses any core field (`asset`, `timeframe`, `direction`, `entry`, `exit`, `stop`) gets a `Blocked:` line and stays out of backtests; a card with all core fields and no stored spec says `not yet run` for both 5 bp and 2 bp per side. Existing cards are updated at the same path, and hand-written `## Notes` (or other non-standard) sections are preserved. The writer rebuilds `docs/strategies/index.md` so every card is linked.

```sh
PYTHONPATH=src .venv/bin/python scripts/claims/write_claim_cards.py
PYTHONPATH=src .venv/bin/python scripts/claims/write_claim_cards.py --check
```

`--check` writes nothing and exits 1 when a card is missing, disagrees with its claim, or is not linked from the card index. Run over the whole claim set on 2027-01-01: **14,036 claims read -> 14,036 claim cards** (13,754 written, 282 existing claim cards updated; 8 pre-existing spec-only cards had no claim record and were left unchanged; 2 legacy non-hex MACD docs left unchanged; `docs/strategies/index.md` lists 14,044 rule cards = 190 done, 211 blocked, 2 no signal, 13,641 card only). Card completeness: **300 complete** (asset, timeframe, direction, entry, exit and stop all stated in the claim record) and **13,736 missing a core field** (missing field counts: asset 9,225; timeframe 10,057; direction 4,806; entry 5,666; exit 7,445; stop 11,194). `--check` passed with 0 problems; a second run wrote 0 and updated 0.

Rebuilt after the pass: scorecards **21 channels, 129 counted rules, 92,451 trades, N=190, passes 55 at 5 bp / 67 at 2 bp / 55 both** (unchanged); forward bands **26 channels**; what-survives **129 rules, 55 pass both**; evidence gaps **403 spec-backed cards** (211 blocked cards, 1 blocked spec without a card); strategy families **404 specs -> 106 families**; site **15,009 pages** (14,046 rule-card pages, Part 1 43, Part 2 14,155). No claim, spec, backtest result, threshold, cap, cost, `scan:` switch or result number was changed. Tests are in `tests/claims/test_write_claim_cards.py`.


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

## Discovery five promotion pass (2026-12-30)

- Five new channels were promoted and scanned: 已泰, Laofeng Trading, Financial Wisdom, Data Trader, 交易倫 - AT. Free whisper audio produced 3 transcripts (Laofeng 2, 交易倫 - AT 1); the other three channels have no stored text yet.
- New claims: 26 total, 0 testable. Laofeng 13 (10 partly_testable, 3 not_testable); 交易倫 - AT 13 (9 partly_testable, 4 not_testable). Totals 9,154 claims across 13 channels; testable 816 unchanged, partly_testable 3,827, not_testable 4,511. Clusters stay 395; there are 0 complete clusters from these five channels, so no new specs were built or run.
