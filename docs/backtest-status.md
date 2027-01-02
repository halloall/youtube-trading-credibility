# Backtest status and blocked-spec reports (2027-01-02; target data-gap fill GLD 5m + PEOPLE, new stored-caption extraction pass, unprocessed transcript extraction pass, video-frame review round 2 and merged non-clear list, video-frame round 1, credible waiting-cluster check, Too-little blocked-spec audit, NQ 5m tail fill and noise-band rerun)

## Target data-gap fill (2027-01-02): GLD 5m and PEOPLE stored; QQQ 1m, XAUUSD 30m, NQ/MNQ 1m not free; 0 specs unblocked, 0 new runs

**Scope and rules.** Free sources only, no paid data/key/card trial, paid spend **$0**, no
threshold/cap/cost change, no protected path or `config/claims_sources.yaml` change. The
2027-01-02 pass stored six Parquet **zstd level 17** files (976,638 rows / 15,321,744 B) with
source notes, true first/last timestamps and source row-count checks in manifest pass
`target_gap_fill_2027_01_02`; no bar was filled, forward-filled or invented.

| Target | Result | Rows / true range | Source / check |
| --- | --- | --- | --- |
| **GLD 5m** | **Stored** | 214,823 rows, 2016-01-04T14:30Z..2026-12-31T20:55Z, 4,005,418 B | Yahoo GLD 5m 60d (4,604 rows) preferred on overlap + derived syncster GLD 1m older bars (1,105,886 source rows -> 210,219 older rows; 453 partial buckets counted, 1,014 overlap timestamps dropped); 210,219 + 4,604 = 214,823 matches |
| **PEOPLE daily** | **Stored** | 1,836 rows, 2021-12-23..2027-01-01, 71,359 B | Binance PEOPLEUSDT 1d (`data-api.binance.vision`, free, no key); 1,836 API = 1,836 closed; volume float64 |
| **PEOPLE 5m** | **Stored** | 528,680 rows, 2021-12-23T06:00Z..2027-01-01T23:55Z, 7,098,698 B | Binance PEOPLEUSDT 5m; 528,681 API = 528,680 closed + 1 in-progress dropped |
| **PEOPLE 15m** | **Stored** | 176,227 rows, 2021-12-23T06:00Z..2027-01-01T23:45Z, 2,974,747 B | Binance PEOPLEUSDT 15m; 176,228 API = 176,227 closed + 1 in-progress dropped |
| **PEOPLE 1h** | **Stored** | 44,057 rows, 2021-12-23T06:00Z..2027-01-01T23:00Z, 892,391 B | Binance PEOPLEUSDT 1h; 44,058 API = 44,057 closed + 1 in-progress dropped |
| **PEOPLE 4h** | **Stored** | 11,015 rows, 2021-12-23T04:00Z..2027-01-01T20:00Z, 279,131 B | Binance PEOPLEUSDT 4h; 11,016 API = 11,015 closed + 1 in-progress dropped |

**Could not get free (specs stay blocked with that reason):**

- **QQQ 1m:** stored file (93,219 rows, 2026-01-12..2026-12-28) still misses **801 bars**
  (2026-02-02 and 2026-02-03 full sessions = 780, plus 21 scattered). Yahoo 1m covers only
  the latest ~8 days (2,550 rows Dec 22-31 2026), cannot reach February; HF syncster raw 1m
  is license `other` (not copied). No free licensed source for the missing sessions.
- **XAUUSD 30m:** no keyless direct spot XAUUSD 30m: Yahoo `XAUUSD=X` 404; `GC=F` 30m is
  futures only (~60 days); Stooq daily only; Dukascopy/HistData 1m/tick would need resampling;
  engine/schema grid supports 5m/15m/1h/4h/1d, not 30m. No data-only XAUUSD 30m spec.
- **NQ 1m:** stored NQ 1m (3,666,547 rows) ends 2025-07-25; syncster NQ 1m (3,622,049 rows,
  2016-05-29..2026-10-20) is license `other` (raw not copied); Yahoo NQ=F 1m only ~8 days
  (8,439-row probe Dec 22-31 2026); engine grid excludes 1m. Full 2026 NQ 1m is not free.
- **MNQ 1m:** Yahoo MNQ=F 1m only ~8 days (8,439-row probe Dec 22-31 2026); no free full
  2026 MNQ 1m; engine grid excludes 1m; no data-only MNQ 1m spec.

**Specs whose only block was one of these datasets (all 7 data-only specs checked; none became runnable):**

| Spec | Channel / asset | Before | After this pass | Ran? |
| --- | --- | --- | --- | --- |
| `6c61610bffd2121e` | Trade with Pat / GOLD 5m | blocked data (only GLD 5m) | **blocked rule**: "Entry rule is only a generic mention with no executable condition." (spec regenerated; blocker data -> rule, needed_data removed) | no |
| `11f29203505ac6d7` | QQQ 1m | blocked data | stays **blocked data**: 801 bars still missing free; engine grid excludes 1m; reason/needed_data updated | no |
| `8108a2bd8c1ae68f` | NQ 1m | blocked data | stays **blocked data**: full 2026 NQ 1m not free; engine grid excludes 1m; reason/needed_data updated | no |
| `72c0caf1eb91e68b` | NQ 1m | blocked data | same as above | no |
| `90fbaed092b7802b` | NQ 1m | blocked data | same as above | no |
| `e442e7d861177b45` | NQ 1m | blocked data | same as above | no |
| `6cfaa7badadffa98` | GLD 1m (stale data-only) | blocked data | stays **blocked data**: free data partial/engine grid excludes 1m; reason updated | no |
| `d4c4f5cf5a775553` | GOLD 4h (stale data-only, GLD 4h already stored) | blocked data | **blocked rule**: no existing backtest stop block matches the percentage stop (spec regenerated; data -> rule) | no |

Both-blocked target specs `1476abb0f1665be8` (QQQ 1m), `2b30fb9c7de0d80a` (NQ 1m) and
`7c516c7303459e38` (NQ 1m/30s) keep `blocker: both` with updated not-free/engine-grid reasons;
`4c0be4a928b9bb34` (XAUUSD 30m note) and PEOPLE rule specs `f355067c5b299187`,
`838a3f34c4da7379`, `923ce8301b7b791b` keep `blocker: rule` and only their notes/reasons were
updated to remove stale "no stored data" text. **0 specs unblocked and 0 backtests ran at
either 5 bp or 2 bp; no new 5 bp/2 bp results exist.**

**True totals (after = before):** specs **493 = 201 done / 2 no_signal / 290 blocked / 0 not_run**;
counted rules **140**, counted trades **108,299**, N **201**; passes **56 at 5 bp / 72 at 2 bp /
56 both** (unchanged); scorecards **25 channels** (5 bp 18 gray / 7 black / 0 red; 2 bp 19 gray /
6 black / 0 red); blocker breakdown **257 rule / 15 indicator / 8 data / 10 both** (before
255 / 15 / 10 / 10). Rebuilt owned outputs: clusters (492 on 911 testable, generated_at only),
summary, results index (493 rows), rule cards (14 specs/cards updated; 24,346 cards / 24,348
files; index 201 done / 289 blocked / 2 no_signal / 23,854 card-only), scorecards (25 channels),
creator ranking (41 rows), forward bands (29 channels), evidence gaps (**41 tracked, 24,335
extracted, 911 testable, 492 rule cards, 140 counted, 289 blocked cards, 290 blocked specs
(1 without card), biggest group 60/60**, was 56/56), families (**493 -> 115 = 111 rule + 4
blocked, 69 free variables, 493/493 roundtrip**), what-survives (**140 rules, 56 pass both,
130 distinct, 50 both**), docs/strategies (14), site (**25,500 pages**), and non-clear list
(**97 rows unchanged**, no diff); `docs/data.md`, `docs/data-gaps.md`, this file, `TODO.md`,
`MEMORY.md` and test count literals updated.

**Checks:** full `PYTHONPATH=src:src/site .venv/bin/python -m pytest -q` exit 0; `PYTHONPATH=src
.venv/bin/python scripts/validate.py --samples` exit 0 (samples 3/620 problems 0; daily 574
files / 4,782,840 rows; intraday 599 / 13,070,294 rows; problems 0). Price totals now **1,173
files / 17,853,134 rows / 336,965,302 bytes** (daily 574 / 4,782,840 / 114,702,487; intraday 599 /
13,070,294 / 222,262,815); largest file NQ 1m 39,129,411 B < 100 MiB. A targeted deep-check of
the six new files found no FAIL checks (only expected warning classes); the deep-check script
still reports 8 pre-existing grid/calendar hard failures on other intraday 1h/4h datasets,
untouched by this pass. Reproduce with
`PYTHONPATH=src .venv/bin/python scripts/data/build_target_gap_fill.py --repo-root .`; offline
tests `tests/test_marketdb_target_gap_fill.py` (5 passed).

## New stored-caption extraction pass (2027-01-02): 24,335 claims, 493 specs = 201 done, 2 no signal, 290 blocked; 0 new runs

**Scope and missing set.** `scripts/claims/extract_pending.py` compared the stored catalog (**1,936 `ok` transcripts**) with **928 processed video sources** before this pass: **1,008 stored transcripts had no claims = 332 allowed / 676 excluded** by `config/claims_sources.yaml` (`scan:false` flags unchanged). The allowed IDs were Swing Trading and Coffee 232, Day Trading Geek 53, Trade with Pat 40, Financial Wisdom 2, Laofeng Trading 2, 布欧的量化日记 2 and 罗尼的图表 1. This is **332 allowed, not 327**: **327 processed with new claims**, **3 processed with 0 new claims** and **2 quality-skipped**. The 2 stored 美投讲美股 gaps are excluded by `scan:false` (not processed); the single 罗尼的图表 transcript processed with 0 claims. All **676 excluded** (ARK Invest 202, Brooks Trading Course 197, 美股投资网 170, Money or Life 美股频道 53, XTrader猫姐美股 20, StockTalkwithJay美股 19, 牛顿师兄 13, 美投讲美股 2), the **2 quality-skipped** (`Ku42KIIRYKk` flags empty; `xKCQgMS_rPE` flags empty + too_short) and the **3 zero-claim** transcripts (`Ajy131dIdRk`, `ZPrkIaMiCF8`, `wMMpaOhjpz4`) are listed by ID with the exact reason in `docs/claims-extraction-skips.md` (**681 skipped transcripts**; plus 189 transcripts with 342 duplicate claim candidates in the appendix). No transcript was dropped silently; only stored transcript text was read.

**Extraction.** Ran the existing extractor only for the 332 allowed IDs (`scripts/claims/extract.py --source youtube --ids ... --export-parquet`): **332 seen, 0 excluded in the run, 0 skipped, 2 quality-skipped, 330 processed, 327 with claims, 3,693 new claims, 342 duplicate candidates skipped, 0 removed, 0 pruned**. New claims = **7 testable / 2,630 partly_testable / 1,056 not_testable**. Claim store **20,642 -> 24,335** (+3,693; **0 old claims dropped**, old ID hash matched baseline); manifest totals **24,335 = 911 testable / 12,500 partly / 10,924 not** across 33 channels, 4,461 processed sources (1,258 video), pending review 890; parquet 24,404 rows (8,216,317 bytes, zstd 17). `data/claims/extract_pending.json` refreshed to **678 missing = 2 allowed quality-skipped + 676 excluded**.

| Channel | Allowed transcripts | Processed | With new claims | Testable | Partly | Not | New claims |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Swing Trading and Coffee | 232 | 232 | 231 | 0 | 1,797 | 477 | 2,274 |
| Day Trading Geek | 53 | 53 | 53 | 5 | 488 | 388 | 881 |
| Trade with Pat | 40 | 40 | 40 | 2 | 338 | 184 | 524 |
| Laofeng Trading | 2 | 2 | 2 | 0 | 6 | 6 | 12 |
| Financial Wisdom | 2 | 2 | 1 | 0 | 1 | 1 | 2 |
| 布欧的量化日记 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| 罗尼的图表 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| **Total** | **332** | **330** | **327** | **7** | **2,630** | **1,056** | **3,693** |

**New testable claims and specs.** The 7 testable claims (Day Trading Geek 5, Trade with Pat 2: `1875294356afa44a`, `c3093ac385b572ba`, `1f9fabf8fe9a9c68`, `37928231ea8b888e`, `533fa367dd50fe3b`, `6c61610bffd2121e`, `d8dd784c8ae481b7`) merge into **5 new clusters** (two clusters hold 2 new testable claims each; all 7 are covered). `scripts/claims/build_clusters.py --idea-window-days 14` rebuilt **492 clusters on 911 testable claims**. `scripts/backtest/make_specs.py` created **13 specs** under the unchanged caps (8 per non-credible channel, 40 batch): **5 from the new clusters** plus **8 waiting 投机实验室 clusters** selected by the same queue. All **13 are blocked (11 rule, 2 data), 0 ready, 0 run at 5 bp or 2 bp**, so there are no new 5 bp or 2 bp results. Exact blockers:

| Spec id | Channel | Asset / timeframe | Blocker | Exact reason |
| --- | --- | --- | --- | --- |
| `c3093ac385b572ba` | Day Trading Geek | BTC / missing | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| `37928231ea8b888e` | Day Trading Geek | missing / 1d | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| `533fa367dd50fe3b` | Day Trading Geek | GOLD / missing | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| `d8dd784c8ae481b7` | Trade with Pat | GOLD / missing | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| `6c61610bffd2121e` | Trade with Pat | GOLD / 5m | data | No stored '5m' data for GLD; the engine has no intraday series for this asset. |
| `258352c5cfd42e20` | 投机实验室 | SPY / 5m | rule | Entry rule is only a generic mention with no executable condition. |
| `6691565c589fd7f4` | 投机实验室 | missing / 1m | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| `295eb8df86118991` | 投机实验室 | BTC-USD / 15m | rule | Retrospective compilation of profiles of ten crypto traders with no repeatable entry, numeric initial stop or executable target for one stated rule; the generated 20-bar swing-level pullback entry, signal-bar-extreme stop and 1R target defaults are not stated in the quote. |
| `a07868e060daaf4b` | 投机实验室 | QQQ / 5m | rule | Direction is missing and cannot be inferred from the entry rule. |
| `2932f31e7ac52e88` | 投机实验室 | BTC / 1d | rule | No existing backtest stop block matches the claim stop rule (percentage / no indicator). |
| `72c0caf1eb91e68b` | 投机实验室 | NQ / 1m | data | No stored '1m' data for NQ; the engine has no intraday series for this asset. |
| `6083acc44ddb8968` | 投机实验室 | missing / 1d | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| `57972a67a71933b0` | 投机实验室 | BTC / 15m | rule | Direction is missing and cannot be inferred from the entry rule. |

Auto-ready `295eb8df86118991` (投机实验室) was hand-blocked after audit: it is a retrospective compilation of ten crypto-trader profiles and the generated 20-bar swing-level pullback, signal-bar-extreme stop and 1R target defaults were not stated in the source; all other 12 auto-blocked specs were audited and stay blocked. No threshold, cap or cost changed.

**Queue and true totals.** Post-spec queue **492 clusters = 465 eligible / 106 waiting / 348 covered / 11 held back / 27 incomplete**; caps unchanged. Summary **493 specs = 201 done / 2 no_signal / 290 blocked / 0 not_run** (480 + 13 = 493). Counted rules **140**, counted trades **108,299**, N **201**; passes **56 at 5 bp / 72 at 2 bp / 56 both** (unchanged because 0 new specs ran). Scorecards **25 channels** (5 bp 18 gray / 7 black / 0 red; 2 bp 19 gray / 6 black / 0 red); creator ranking **41 rows** (0 red / 34 gray / 7 black at 5 bp); forward bands **29 channels**; rule cards/index **24,346 cards = 201 done / 289 blocked / 2 no signal / 23,854 card only** (24,348 files); evidence gaps **41 tracked channels (8 main / 33 too little), 24,335 extracted claims, 911 testable, 492 rule cards, 140 counted, 289 blocked rule cards, 290 blocked specs (1 without card)**, largest blocked group **56/56**; families **493 -> 115 families (111 rule + 4 blocked), 69 free variables, roundtrip 493/493 identical**; what-survives **140 rules, 56 pass both (130 distinct, 50 pass both)**; site **25,500 pages** (41 channels, 140 tested claims, 108,299 trades, 201 tested-rule rows, 24,348 rule cards, 115 family pages; Part 1 45 / Part 2 24,466); results index **493 rows** (38,818 bytes, zstd 17); non-clear list unchanged **97 rows** in 9 channels (27 clear still blocked / 1 clear data missing / 45 partly readable / 9 video not downloaded / 10 frame unreadable / 5 no video source).

**Checks and limits.** Full `pytest` and `scripts/validate.py --samples` both exit 0; test count literals updated to 493 specs, 290 blocked specs, 289 blocked cards, 492 rule cards, 24,346 index cards and 493-spec families roundtrip; no assertion weakened or test removed. Before/after diff: claim store 20,642 -> 24,335 (0 old dropped), specs 480 -> 493 (0 old dropped; 13 new). No paid spend, login, threshold/cap/cost change or claim-source flag change; protected `src/youtube`, `scripts/youtube`, `data/youtube` and `youtube-backfill.yml` untouched. Skipped transcripts are listed in `docs/claims-extraction-skips.md`.

## Video-frame review round 2 and merged non-clear list (2027-01-02): 0 specs resolved, 62 claims read, 97 rows on one list

**Scope.** Reviewed the **32 newly blocked specs** from the 885-transcript extraction (老冯交易 | Laofeng Trading 18, 投机实验室 8, Financial Wisdom 4, Day Trading Geek 2) plus **30 old blocked specs** whose block reason names a missing number, threshold, period, stop, target or lookback (投机实验室 21, The Rumers 8, 罗尼交易指南 1; the 35 round-1 rows were excluded). Total **62 claims on 38 unique videos** (39 batch video entries; `3Fxp9ZWWD3A` appears in two batches). Each claim was assigned to one of 8 subagents, which wrote a report with frame paths, timestamps, exact readings, what the frame showed and why the gap remains.

**Route and frames.** All **38 unique videos** were downloaded through the same free-proxy route with yt-dlp as video-only 360p files (`-f 134/160/269`; 4 were already cached in the batch folder when their batch ran), and frames were cut with ffmpeg at transcript moments and read as images. The reports reference **577 frame images** (417 unique paths; 413 files remain on disk, plus 991 PNGs including extra crops/zooms). Frame images stayed outside git; text readings are committed in `data/claims/frame_review_round2.json` and the 62 spec notes; helper `scripts/claims/frame_review.py`. No paid spend, no login, no invented numbers; `config/claims_sources.yaml` flags unchanged.

**Honest result: 0 specs became fully defined; 0 new runs at 5 bp or 2 bp.** Some block reasons became clearly readable and were recorded exactly: SMCI 2024 1D `ENTRY: 1-min ORH ($36)`; SNDK/BE 1D examples with `EMA 10/20/50 close` and `ADR > 10%`; MACD 12/26/9 with stop at the third swing high; four Stochastic settings `9,3,1 / 14,3,1 / 40,4,1 / 60,10,1` with 20/80 thresholds, EMA 20/50/200 and RR >= 1:1; ADX threshold **50** (community ADX 70 vs built-in 59.5) with entry 103,230/stop 101,982; PLTR entry 67.88/stop 64.17, 5.5% risk, 3–5 day exit, 10/20/50-day MAs and 1-week box; Laofeng tickers MNQ1!/MGC1! on 1m/15m/1h charts (example RR 2.76 etc.); Day Trading Geek XAUUSD 1D at 05:10, 30m at 05:40–06:00, 15m at 06:20 (no BTC chart); META 5m ATR 16.00 with 669.49/672.52/665.94; AAPL 5m 287.15/288.65/286.11. In every case the remaining gap is a discretionary or unsupported rule block/indicator (ICT entries/exits, stochastic divergence, MA/ADX/ATR blocks, fixed-dollar stops, partial exits) or unstored data (NQ/MNQ 1m, QQQ 1m, XAUUSD 30m, PEOPLE bars), so no spec was made ready or rerun.

**One merged list.** Round 1 (35 rows) + round 2 (62 rows) = **97 rows in 9 channels**, grouped by channel easiest-to-settle first (channel rank = easiest row's status rank, then alphabetical; rows inside channel by status rank then claim id). Status counts: **27 `frame_clear_still_blocked`, 1 `frame_clear_data_missing`, 45 `frame_partly_readable`, 9 `video_not_downloaded`, 10 `frame_unreadable`, 5 `no_video_source`**. Round 2 alone is 27 clear-still-blocked + 35 partly readable. Outputs refreshed: `docs/non-clear-list.md`, `site/non-clear-list.html`, `data/claims/non_clear.parquet` (97 rows, same 7 columns, zstd 17, 27,944 B). All 62 specs got one new dated round-2 note; their blockers/status were not changed.

**Rebuilt and true totals.** Clusters **487** on 904 testable claims; queue **460 eligible / 114 waiting / 335 covered / 11 held back / 27 incomplete**; summary/results index **480 specs = 201 done / 2 no_signal / 277 blocked / 0 not_run** (results index 480 rows); **140 counted rules**, **108,299 counted trades**, N = **201**; passes **56 at 5 bp / 72 at 2 bp / 56 both**. Scorecards **25 channels** (5 bp 18 gray / 7 black / 0 red; 2 bp 19 gray / 6 black / 0 red); creator ranking **41 rows**; forward bands **29 channels**; rule cards/index **20,653 cards = 201 done / 276 blocked / 2 no signal / 20,174 card only** (20,655 files); evidence gaps **41 tracked channels, 20,642 extracted claims, 904 testable, 479 rule cards, 140 counted, 276 blocked rule cards, 277 blocked specs (1 without card)**, 10 work steps; strategy families **480 -> 115 families (111 rule + 4 blocked), 69 free variables**; what-survives **140 rules, 56 pass both (130 distinct, 50 pass both)**; site **21,781 pages** (41 channels, 140 tested claims, 108,299 trades, 201 tested-rule rows, 20,655 rule cards, 115 family pages; Part 1 45 / Part 2 20,773) plus regenerated non-clear page. No threshold, cost, weight, cap, period or cron change; no paid spend, login or claim-source flag change; protected `src/youtube`, `scripts/youtube`, `data/youtube` and `youtube-backfill.yml` untouched. Full `pytest` and `scripts/validate.py --samples` exit 0; committed, pushed and remote tip verified.

## Unprocessed transcript extraction pass (2027-01-02): 480 specs = 201 done, 2 no signal, 277 blocked; 32 new blocked specs, 0 new runs

**Missing set.** `scripts/claims/extract_pending.py` compared `data/youtube/catalog.jsonl` (1,603 `ok` transcripts) with `data/claims/processed.json` (718 video sources) and wrote `data/claims/extract_pending.json`: **885 missing transcripts = 212 allowed / 673 excluded** by `config/claims_sources.yaml` (`scan:false` flags unchanged). Per-channel counts, allowed/excluded IDs and the one newer-than-newest transcript (`kRMrNJI22sM`, Swing Trading and Coffee, after `2027-01-01T14:18:17Z`) are in the file. Biggest excluded gaps: ARK Invest 202, Brooks Trading Course 195, 美股投资网 170, Money or Life 美股频道 53; biggest allowed: Laofeng Trading 48, Financial Wisdom 32, 交易倫 - AT 28, 赛博泰 21, Swing Trading and Coffee 18, Day Trading Geek 17, Trade with Pat 16, The Inner Circle Trader 13, 投机实验室 8, Simple Swing Trading 4, 罗尼的图表 3, 布欧的量化日记 2, 罗尼交易指南 1, 美股大数据 1.

**Extraction.** Ran the existing extractor only for the 212 allowed IDs (`scripts/claims/extract.py --source youtube --ids ... --export-parquet`); no matching rule changed, excluded transcripts untouched, no paid spend, no new API key. **210 transcripts processed**, 2 allowed quality-skipped (`Ku42KIIRYKk`, `xKCQgMS_rPE`, 布欧的量化日记), 191 with claims. **1,957 new claims = 28 testable / 1,154 partly_testable / 775 not_testable** (138 duplicates skipped); new testable by channel: Laofeng Trading 20, Financial Wisdom 6, 投机实验室 2. Store totals **20,642 claims = 904 testable / 9,870 partly_testable / 9,868 not_testable** across 33 manifest channels; 4,131 processed sources (928 video); parquet 20,711 rows (6,689,191 bytes, zstd 17).

**Clusters and specs.** Blog matching checked 3,629 posts (22 pairs, 0 both testable). `build_clusters.py --idea-window-days 14` rebuilt **487 clusters on 904 testable claims**; 23 clusters contain new testable claims (Laofeng 17, Financial Wisdom 4, 投机实验室 2). `make_specs.py` created **32 specs, all blocked, 0 run at 5 bp or 2 bp**:

| Channel | New specs | Blockers |
| --- | ---: | --- |
| 老冯交易 \| Laofeng Trading | 18 | 16 rule, 2 data |
| 投机实验室 | 8 | 5 rule, 2 indicator, 1 data |
| Financial Wisdom | 4 | 2 rule, 2 indicator |
| Day Trading Geek | 2 | 2 rule |

Auto-ready `d02f64501b55b2fe` (Day Trading Geek) was hand-blocked after audit: it is a retrospective trade recap and the generated 20-bar breakout, signal-bar-extreme stop and 2R target were not stated in the source. `blocked_reason`: "Retrospective trade recap with no repeatable entry, numeric initial stop or executable target; the generated 20-bar breakout, signal-bar-extreme stop and 2R target defaults are not stated in the quote." The other 31 auto-blocked specs were audited and stay blocked. The generated Laofeng specs use the existing canonical channel label `老冯交易 | Laofeng Trading` so the new specs join the existing channel row.

**Queue and true totals.** Post-spec queue: **487 clusters = 460 eligible / 114 waiting / 335 covered / 11 held back / 27 incomplete**; all 114 waiting clusters are non-credible 投机实验室, 0 complete waiting clusters for credible creators; per-channel 8-rule cap, batch cap 40 and all thresholds unchanged. Summary: **480 specs = 201 done / 2 no_signal / 277 blocked / 0 not_run**; **140 counted rules**, **108,299 counted trades**, N = **201**; passes **56 at 5 bp / 72 at 2 bp / 56 both**. Scorecards **25 channels** (5 bp 18 gray / 7 black / 0 red; 2 bp 19 gray / 6 black / 0 red); creator ranking **41 rows** (0 red / 34 gray / 7 black at 5 bp); forward bands **29 channels**; rule cards/index **20,653 cards = 201 done / 276 blocked / 2 no signal / 20,174 card only** (20,655 files). Evidence gaps **41 tracked channels, 20,642 extracted claims, 904 testable, 479 rule cards, 140 counted, 276 blocked rule cards, 277 blocked specs (1 without card)**, biggest blocked group 55/55; strategy families **480 -> 115 families (111 rule + 4 blocked), 69 free variables, roundtrip 480/480 identical**; what-survives **140 rules, 56 pass both (130 distinct, 50 pass both)**. Site **21,781 pages** (41 channels, 140 tested claims, 108,299 trades, 201 tested-rule rows, 20,655 rule cards, 115 family pages; Part 1 45 / Part 2 20,773) plus regenerated non-clear page; results index 480 rows.

**Outputs and checks.** Summary/results index; rule cards/index; scorecards; creator ranking; forward bands; evidence gaps; strategy families; what-survives; priority report; site and non-clear page. Hardcoded test counts updated to 480 specs, 277 blocked, 479 rule cards, 276 blocked cards and 480-spec family roundtrip; no assertion weakened or test removed. Full `pytest` and `scripts/validate.py --samples` exit 0. Protected `src/youtube`, `scripts/youtube`, `data/youtube` and `youtube-backfill.yml` untouched.

## Video-frame review and non-clear list (2027-01-02): 0 specs resolved, 35 claims on the list

**Scope and route.** Reviewed the 11 blocked Too-little specs first, then 24 blocked specs on 8 additional videos whose blocker is a missing number or timeframe a chart could show. **11 videos tried** (3 core + 8 other; under the 40-video cap), **9 downloaded** as lowest video-only format (256x144) through the free proxy route with yt-dlp, and **68 frames** cut with ffmpeg at transcript moments and read as images. Videos `71ZqpbXvN9E` and `pIc7mHp7kUk` did not finish downloading and have untimed transcripts; their 9 claims are marked `video_not_downloaded`. The 5 已泰 claims are Chartmini blog posts with no embedded video (`no_video_source`). Frame images were kept outside git; the text readings are in the 35 spec notes and the non-clear list outputs.

**What was readable.** No chart price axis, timeframe title or small chart label was clearly readable at 144p, so no price, level or period was accepted from those charts. Some large text/slides/diagrams were clear and recorded exactly: Tksy `Indicators, metrics, and strategies` (dialog only); yQpl `Tradingview指标说明`, `Instructions for use`, `BTC/USD 图表`; S9 `5 minutes`, `1 hour`, `ENTRY`, `STOP LOSS`, `SHORT ENTRY`; 8xEw `average daily range in % over the past 20 sessions`, `1-3 months`, `30-100%+`, `5分钟的高点`, `开盘区间高点（1分钟）`, `1 倍 ADR`; Ldx `在百分之二十五 五十 七十五各画一条线`, `P&L: $145`, `28,589.31`, `28,587.50` (example trade panel). These do not complete any missing entry/stop/target rule. The Telegram chart for Trade with Pat clearly reads **`EURAUD, 15 · FOREXCOM`**, resolving the timeframe to 15 minutes, but no EURAUD 15-minute bars are stored, so `c1b5c8050ffccf71` stays blocked (`timeframe: 15m`, `blocker: data`, `needed_data: EURAUD 15-minute OHLCV bars`).

**Outputs.** `docs/non-clear-list.md`, `site/non-clear-list.html`, `data/claims/non_clear.parquet` (35 rows, 7 columns, zstd 17, 6,444 B): 10 `frame_unreadable`, 10 `frame_partly_readable`, 1 `frame_clear_data_missing`, 5 `no_video_source`, 9 `video_not_downloaded`. **0 specs became fully defined; 0 backtests ran at 5 bp or 2 bp; no new spec numbers were invented.** Counts unchanged: specs **448 = 201 done / 2 no signal / 245 blocked**, counted rules **140**, counted trades **108,299**, N **201**, passes **56 at 5 bp / 72 at 2 bp / 56 both**; no channel band moved. Rebuilt summary, `c1b5c8050ffccf71` rule card, evidence gaps, strategy families and site (17,904 generated pages plus the non-clear page); protected paths untouched. Full pytest and `scripts/validate.py --samples` exit 0.

## Credible waiting-cluster check (2027-01-02): 0 waiting complete clusters; historical 14 covered 8 done / 6 blocked; 0 new specs or reruns

**Queue built from the source of truth.** `backtest.priority.build_queue` from `data/claims/clusters.json` gives **450 clusters**: 423 eligible, **297 already covered**, **116 waiting**, 10 black-band repeats held back, 27 incomplete. All 116 waiting clusters belong to non-credible `投机实验室` (113) and `投机实验室 (Speculation Lab)` (3). For the six named creators — Algomatic Trading Database, The Algorithmic Advantage, PyQuant News, Quantified Strategies, The Rumers, HangukQuant Research — **0 clusters are waiting** (complete, untested, non-held-back), so there is nothing to write or run.

| Creator | Current docs band / credible? | Total clusters | Eligible | Waiting | Held back | Covered by existing spec | Incomplete |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Algomatic Trading Database | black / no (no red forward) | 17 | 14 | **0** | 0 | 14 | 3 |
| The Algorithmic Advantage | gray / yes | 2 | 2 | **0** | 0 | 2 | 0 |
| PyQuant News | black / yes (red forward) | 19 | 18 | **0** | 0 | 18 | 1 |
| Quantified Strategies | black / yes (red forward) | 73 | 71 | **0** | 0 | 71 | 2 |
| The Rumers | black / yes (red forward) | 32 | 32 | **0** | 0 | 32 | 0 |
| HangukQuant Research | gray / yes | 0 | 0 | **0** | 0 | 0 | 0 |

**Why the earlier “14 waiting” is stale.** The 14 were from the 2026-12-29 queue snapshot after the 40-spec batch cap (Algomatic 2, PyQuant 3, Quantified Strategies 9). All 14 are now covered by existing specs and match current `already_tested_cluster` rows: **8 done** (`72f7f1619a73a26d`, `2d7fd8dac1e3bcf9`, `77c49dd516ddb9d9`, `8079c398e6e3c308`, `d0fecb79ec7e47f5`, `02ed90d7d29b6c2f`, `9c5f8d684510157a`, `e64e69f71fef67a9`) and **6 blocked** (`8fa4366805a035b1`, `55bcb5a8210b6a6d`, `82b09a70151586df`, `87b46f83d5bd132c`, `981f993b53252bfe`, `5f20080ff1a1c2b7`). Adding duplicate specs for covered clusters would break the dedup rule. No new complete cluster appeared for these six since then; the 15 testable claims in `data/claims/index.jsonl` absent from the older 450-cluster file belong to other channels (`投机实验室` 6, Whitman Trading 6, Day Trading Geek 2, Laofeng Trading 1), so 0 testable claims for the six are unclustered.

**6 historical blocked specs stay blocked (dated `2027-01-01` reasons in their specs/cards; rechecked 2027-01-02).** No stored text or existing engine block supplies the missing fields: `8fa4366805a035b1` — “Identify a ‘hook’ in the linear regression slope … Multiple exit variants (trend-based & price-based)” gives no period, exit level or stop; detailed rule is tested by `72f7f1619a73a26d`. `55bcb5a8210b6a6d` — “SetHoldings(\"AAPL\", 1.0) tells QuantConnect to target a portfolio weight of 100% in Apple” is buy-and-hold with no exit or stop. `82b09a70151586df` — “buys a market already moving fast enough to break its upper price band” gives no Bollinger period/width or exit, and `defaults.py` has no Bollinger default. `87b46f83d5bd132c` and `981f993b53252bfe` — “We buy when it is included and sell after N days.” need a historical Nasdaq-100 additions calendar and added/delisted constituent bars, not stored. `5f20080ff1a1c2b7` — “We buy delisted stocks N days before it gets included in Nasdaq-100 and We buy when it is included and sell after N days.” needs Norgate historical constituents, not stored. A further 59 eligible covered clusters have only blocked specs (Algomatic 8, PyQuant 2, Quantified Strategies 24, The Rumers 25); checking their 106 blocked specs found **0** matching the newer `wedge_breakout`, `order_block_retest`, `absolute_price_*` blocks or newly stored 5m MRVL / EURAUD daily / NQ 15m series.

**Incomplete clusters (6 for these six creators) stay incomplete/blocked; exact stored quotes.** Algomatic `cl_3fd75c12356b` (claim `1dcac69e846ee1c9`, NQ 1d) lacks RSI period/threshold, MA period and ATR period; text only says “RSI confirms oversold conditions” and “ATR-based stop loss” (exit next trading day stated). Algomatic `cl_287bec81676d` (`31aa630c58c9ce2c`, DOW/IWM/QQQ) lacks MA period and stop percentage; text only says “below its moving average” and “stop that is a percentage-based loss limit”, with claim weekly vs article 1-hour and no exit. Algomatic `cl_605ed38c0fc9` (`b5d1649e4818da09`, FTSE 1d) gives MA filters, RSI divergence settings `[3, 40, 70, 20]`, ±1 exit and 5%/2.5% stops, but “The RSI Divergence indicator is very simple, you can find it in the ProRealCode forum.” leaves the indicator/pivot definition missing while `rsi_divergence` needs explicit `rsi_period` and `lookback`; same source as blocked `ea5f0ca4c3070e77`. Quantified Strategies `cl_5d14b6d491c1` (`1247869344578033`, SPY) and `cl_cbe6ddd460a6` (`f63337e73d146b44`, SPY short) say “For a detailed breakdown of the exact trading rules, we recommend reviewing the Python code.”; boundary formula/width is deferred to code, only the 14-day average move from open is stated, no target/exit, and hourly VWAP stop/semi-hourly execution lack matching blocks. PyQuant News `cl_aecdc98c4f46` (`c6dd2378ce5e5807`, TSLA 1h) says “instruct VBT to calculate the fast and slow SMA indicators across multiple timeframes” with no SMA periods, no exit rule, and no matching block for the 20% trailing stop or 5%/10%/20% timeframe allocations.

**Specs, results and bands.** **0 new specs written, 0 ready specs, 0 backtests rerun.** No threshold, period, stop, target, universe, default, cap, cost or policy was changed; no paid data or login was used. Counts unchanged: specs **448 = 201 done / 2 no signal / 245 blocked / 0 not run**; counted rules **140**; counted trades **108,299**; N **201**; passes **56 at 5 bp / 72 at 2 bp / 56 both**; scorecards 24 channels **17 gray / 7 black / 0 red at 5 bp** and **18 gray / 6 black / 0 red at 2 bp**; creator ranking 41 channels (0 red / 34 gray / 7 black); forward bands 29 channels; 115 strategy families; 16,840 rule cards; site **17,904 pages**. **No channel band moved.** Per-creator bands unchanged at 5 bp / 2 bp: Algomatic black / black (17.02 / 25.91), The Algorithmic Advantage gray / gray (58.13 / 60.56), PyQuant News black / black (13.98 / 18.50), Quantified Strategies black / black (0.00 / 1.11), The Rumers black / black (9.64 / 17.16), HangukQuant Research gray / gray (none / 0.00). Outputs rebuilt: summary/results index, rule cards index, scorecards, creator ranking, forward bands, evidence gaps, families, what-survives, priority report and site (site strategies index synced one previously updated card wording, 15-minute -> fifteen-minute).

## Too-little blocked-spec audit (2027-01-02): 0 new unblocks, 11 stay blocked, 3 named series stored

**Scope and honest result.** Audited the 12 specs in TODO.md item 5: Financial Wisdom `aaa1f0e18e509eea`, `fb8c15a17904ee0f`; The Inner Circle Trader `580589a7dfcb1b44`, `73e9d41f62ddd389`, `775eef2485eeb021`; Trade with Pat `c1b5c8050ffccf71`; 已泰 `06510f62dace7168`, `0a40d9d2b2e36534`, `1685cf36fe43c450`, `656a5c6645cfa930`, `9d3c02db643496d5`, `efd22f7a0fe6a899`. **`06510f62dace7168` was already `ready`/done and counted since 2027-01-01**, so only **11** were blocked. Under the strict rule (every stated field must be in stored claim text and an existing engine block; no invented threshold, period, stop, target or universe), **0 new specs were unblocked and 0 backtests were rerun**. Existing `06510f62dace7168` numbers stay: 604 trades; 5 bp PF 0.9041, return -24.54%, max DD 30.98%, matched-exit pctl 0.0%; 2 bp PF 1.0224, return +6.17%, max DD 21.39%, matched-exit pctl 85.0%.

**Stored series verified (TODO item 6 ticked).** `data/intraday/interval=5m/symbol=MRVL/part.parquet`: 4,530 rows, 2026-10-07T13:30Z..2026-12-30T20:55Z. `data/daily/ticker=EURAUD/part.parquet`: 6,005 rows, 2003-12-01..2026-12-30. `data/intraday/interval=15m/symbol=NQ/part.parquet`: 3,690 rows, 2026-11-01T23:00Z..2026-12-31T04:45Z. No fetch was made in this pass.

**11 blocked specs and reasons.** Each has a dated `2027-01-02` reason in `specs/<id>.yaml`, `data/backtest/summary.json`, its rule card and its site page; exact stored source quotes are in the spec notes/card. Existing blocks checked: `percent_from_entry`, `close_vs_ma_exit`, `absolute_price_entry`/`absolute_price_stop`/`absolute_price_target`, `order_block_retest`; no block was added.

| Spec id | Channel | Asset / timeframe | Why it stays blocked (quotes in spec/card) |
| --- | --- | --- | --- |
| `aaa1f0e18e509eea` | Financial Wisdom | MRVL named / mixed daily+5m | `2%` stop and close-below-9-EMA exit match existing blocks, but no chart timeframe is stated and the five-minute candle breakout level and "stabilized near its nine EMA" trigger are unquantified; stored 5m MRVL bars do not define them. |
| `fb8c15a17904ee0f` | Financial Wisdom | MRVL / 1d | Direction is long ("He bought"); `percent_from_entry` and `close_vs_ma_exit` cover the 2% stop and 9 EMA close exit, but the five-minute breakout level and "stabilized near its nine EMA" trigger are unquantified. |
| `580589a7dfcb1b44` | The Inner Circle Trader | NQ / unstated | Discretionary post-trade review with no chart timeframe, numeric entry level or repeatable trigger (a visual green-shaded gap high), and no stated numeric stop or target; NQ 15m bars are now stored but do not supply them; `order_block_retest` needs explicit numeric fields absent from the quote. |
| `73e9d41f62ddd389` | The Inner Circle Trader | NQ / unstated | No chart timeframe; discretionary construction/trade-review commentary with no repeatable entry trigger, exit, stop or target (a visual green-shaded imbalance high); NQ 15m bars are now stored but do not make the rule executable. |
| `775eef2485eeb021` | The Inner Circle Trader | QQQ vs NQ title / unstated | Hypothetical retrospective commentary with no stated chart timeframe, numeric level, repeatable entry, stop or exit; the title names NQ futures while the claim stores QQQ; NQ 15m bars are now stored but do not fix the missing rule. |
| `c1b5c8050ffccf71` | Trade with Pat | EURAUD / unstated | Stored EURAUD daily bars and `absolute_price_entry`/`stop`/`target` cover the stated 1.65160 entry, 1.64611 stop and 1.65707 target, but no timeframe is stated; choosing daily would invent it. |
| `0a40d9d2b2e36534` | 已泰 | EURUSD / 15m | Stored quote is a support/resistance explanation only (no executable entry trigger, stop or target); the article's support/resistance strategy is 4h/daily (not 15m) with unresolved 2-4 week, two-touch, 10-15 pip and target options, and its 15m London-breakout has undefined session-window/full-body rules and no matching engine coverage. |
| `1685cf36fe43c450` | 已泰 | QQQ / 1d | Quote is a QQQ/SQQQ hedge example ("Buy $5,000 of SQQQ") plus the sector-ETF exit below its 21 EMA; no QQQ entry, hedge ratio/size rule beyond the example, stop or target; the article sector-rotation rule has an incomplete ETF universe ("XLF, XLE, XLK, etc.") and undefined "clear uptrends", relative strength and 50-EMA/Fibonacci pullback choices; SQQQ is not stored. |
| `656a5c6645cfa930` | 已泰 | EURUSD / 1h | Article gives 20 EMA on EURUSD 1h but leaves unresolved ranges/options (3-4 swings, 2-3 pips, close full or half and trail, three trigger candles, close or break-above-high entry); swing-structure trend, pin bar and pips-buffered pullback-low stop lack existing engine coverage; no default is stated. |
| `9d3c02db643496d5` | 已泰 | SPY / 5m | No objective trend-day definition (pre-market gap, first 30-minute candle vs doji/spinning top, 15m MACD histogram building/flat are qualitative); pullback entry is 9 or 21 EMA; below-pullback-low stop lacks existing engine coverage; exit alone does not fix the undefined entry/trend filter. |
| `efd22f7a0fe6a899` | 已泰 | EURUSD / 1h | Single replay-journal example with fixed historical prices; "established uptrend" and "bullish pin bar" are unquantified, pin-bar entry conditions have no engine coverage, and fixed example prices are not a repeatable rule with a creator-stated stop and exit. |

**Counts unchanged.** Specs **448 = 201 done / 2 no signal / 245 blocked**; counted rules **140**; counted trades **108,299**; N **201**; passes **56 at 5 bp / 72 at 2 bp / 56 both**. Channel counts: **Financial Wisdom 2 (<3)**, **The Inner Circle Trader 0 (<3)**, **Trade with Pat 0 (<3)**, **已泰 3 (>=3, main list)**. No paid data, login, cap or cost change; `src/youtube`, `scripts/youtube`, `data/youtube` and `src/scoring` were untouched.

**Outputs rebuilt.** Summary/results index; 11 blocked rule cards and `docs/strategies/index.md`; scorecards; creator ranking; forward bands; evidence gaps; strategy families (115 families, 448 specs); what-survives; priority report; site 17,904 pages. The regenerated `docs/evidence-gaps.md` now shows MRVL stored 1d/1h/5m and NQ stored 1d/15m/1h/1m/5m without the stale per-channel "not stored" notes; its protected generator (`src/scoring/evidence_gaps.py`, not edited per hands-off) still hardcodes "Missing series: 5m MRVL, EUR/AUD daily, NQ 15m" and "These series are not stored" in ranked work-list steps 5-6, so that stale wording remains in the generated output. Full pytest and `scripts/validate.py --samples` exit 0.

## NQ 5m tail fill and noise-band rerun (2027-01-02): 1,751 -> 1,752 trades, still counted

**Premise correction.** The 12-trade result for `0ad0489a1d882c31` came from the old 11,013-row
Yahoo NQ 5m file. It was already superseded on 2027-01-01 by the full NQ 5m history rebuild
(843,192 bars, 2015-01-01..2026-12-31, 3,732 New York sessions; 1,751 trades). The stored file
was therefore **not** too short on current main. This pass adds the real free Yahoo `NQ=F` 5m
bars still missing from it: the **2026-12-31 New York session (203 bars)** plus **5 single
missing bars** (2026-10-30, 2026-11-04, 2026-11-11, 2026-11-12, 2026-12-28) = **208 bars**,
taking the file to **843,400 rows, 2015-01-01T23:00Z..2026-12-31T21:55Z, 3,733 sessions,
2,980 full 09:30-16:00 sessions**. No pre-2015 free NQ 5m/1m source exists (searched Yahoo,
HF mdelcristo/syncster/search, GitHub Uwater1/kfccolonel1 and others; paid/login sources were
not used; see `docs/data.md`). Existing bars were kept unchanged on all 13,136 overlaps; no
bar was duplicated, interpolated or invented.

**Rerun scope.** Reran **only** `specs/0ad0489a1d882c31.yaml` with the same rule, block
values, defaults, sizing and fee rule; no threshold, cap, cost, fee, weight or cutoff changed.
The spec file was not edited (hands off `specs/`), so its notes still say 843,192 bars / 3,732
sessions; the result `meta.data` and `meta.window` record the new 843,400-bar file. Signals
5,765 -> **5,773** (+8); trades **1,751 -> 1,752** (+1); the new last trade signals
2026-12-31T16:00Z, enters 16:05Z and exits 18:30Z on `atr_trail_stop` (+$2.58).

| Cost (per side) | Trades | Profit factor | Total return | Max drawdown | Win rate | Matched-exit percentile (scored) | Legacy random percentile | Expectancy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp + 1 tick (headline) | 1,751 -> **1,752** | 0.7618 -> **0.7619** | -58.833% -> **-58.808%** | 61.396% -> **61.396%** | 34.09% -> **34.13%** | 0.0% -> **0.0%** (raw 100.0%) | 0.0% -> **0.0%** (raw 100.0%) | -0.1862R -> **-0.1860R** |
| 2 bp + 1 tick (low-cost) | 1,751 -> **1,752** | 1.0514 -> **1.0518** | +17.462% -> **+17.606%** | 19.325% -> **19.325%** | 37.24% -> **37.27%** | 100.0% -> **100.0%** | 100.0% -> **100.0%** | +0.0528R -> **+0.0529R** |

For reference, the older 12-trade result (11,013 bars) was: 5 bp PF 1.4781, return +1.394%,
max DD 2.068%; 2 bp PF 1.8730, return +2.125%, max DD 1.890%; win rate 33.33% both; legacy
random percentile 85.5%. At 5 bp the rule still loses; at 2 bp it is slightly positive and
still trails buy-and-hold. **Counted: yes (1,752 >= 20 trades).** Counted rules stay **140**;
counted trades **108,298 -> 108,299** (+1); N = **201**; passes **56 at 5 bp / 72 at 2 bp /
56 both** (unchanged). **Darthh/NasdaqBacktests** score **13.82 -> 13.83** at 5 bp and
**69.42 -> 69.47** at 2 bp, band **gray -> gray** at both costs (still 1 tested claim, below
the 3-claim minimum). All 24 channel bands are unchanged: 5 bp **17 gray / 7 black / 0 red**,
2 bp **18 gray / 6 black / 0 red**.

**Outputs rebuilt:** results index 448 rows; rule cards 16,842 files / index 16,840 cards
(201 done, 244 blocked, 2 no signal, 16,393 card only); scorecards; creator ranking 41
channels (0 red / 34 gray / 7 black); forward bands 29 channels; evidence gaps 41 channels /
18,685 claims / 876 testable / 447 rule cards / 140 counted / 245 blocked specs / 10 work
steps (8 channels one rule short of 3); what-survives 140 rules, 56 both (130 distinct, 50
both); strategy families 448 -> 115 (111 rule + 4 blocked), 69 free variables; site 17,904
pages (Part 1 45 / Part 2 16,960), 41 channels, 140 counted tested claims, 108,299 trades,
201 tested-rule rows, 16,842 rule cards, 115 family pages. Full pytest and
`scripts/validate.py --samples` exit 0; no paid spend, login or protected-path change. See
`docs/data.md` for the source, rows, dates, sha256 and manifest record.

## 2027-01-02 free-series gap audit: 0 free series added, 0 real unblocks

**What changed.** Audited all **245 blocked specs** (448 specs total) and their stored claim records against the stored daily/intraday series, the FOMC calendar and `data/manifest.json`. **No blocked spec has a missing free price series as its only gap.** Free-storable series are already stored or appear only in examples/incomplete rules, so **0 series were added (0 files, 0 bytes), 0 specs were unblocked, 0 specs were rerun, and no spec, result, claim, threshold, cap, cost, fee or cron setting changed.** Scorecards, creator ranking, evidence gaps, strategy families and the site were rebuilt; computed-on date moved to 2027-01-02 and `data/backtest/what_survives.csv` gained the 3 counted rows that were absent from the CSV (`06510f62dace7168`, `bf5eb1791572f10f`, `112753a266df1794`; the page already read 140 rules).

**Blocked split:** **220 rule / 11 indicator / 10 both / 4 data**. Every blocked spec already has a dated one-line reason; no blocker was reclassified.

**Distinct missing/unstored series or data groups in blocked specs.** All entries stay blocked; spec ids are exact.

| Missing series / data | Spec ids | Status and one-line reason |
| --- | --- | --- |
| `SQQQ` | `1685cf36fe43c450` | Free-storable, but named only in a $5,000 QQQ/SQQQ hedge example (10% drop -> about 30% rise); no QQQ entry, hedge ratio/size rule, stop or target is stated, so no rule is executable and no file was added. |
| `USDJPY` | `16883c57d299fbed` | Free-storable, but only a context mention beside EURUSD; no timeframe is stated and the entry needs live order-flow/low-volume-node confirmation. |
| `PEOPLE` | `1f79f64c794c7db5`, `838a3f34c4da7379`, `923ce8301b7b791b`, `f355067c5b299187` | Worked example token; discretionary volume/platform entry and undefined support, no numeric threshold; not stored. |
| NQ 30-second and 2026 NQ 1-minute bars | `7c516c7303459e38`, `2b30fb9c7de0d80a`, `8108a2bd8c1ae68f` | Not free: stored HF MIT NQ 1m ends 2025-07-25; no free 30s source; rule also needs pivot/divergence lookback, Fibonacci/IFVG blocks. |
| QQQ 1m two missing sessions (2026-02-02, 2026-02-03) | `1476abb0f1665be8` | Raw HF syncster 1m is license `other` and cannot be copied; order-flow/options and value-area/POC blocks also missing. |
| GLD 1m full rule window | `6cfaa7badadffa98` | Stored GLD 1m covers only 2026-12-24..2026-12-30 (1,366 rows); older free 1m is not stored; rule also lacks direction, key level, numeric stop/target. |
| EURUSD 30m | `4188bc31ba3ce08a` | 30m is not a validated/stored interval (15m/1h/4h stored); rule also needs the OTE/Fibonacci entry block. |
| MenthorQ Gamma support/resistance levels | `69995e3a5f9e4241` | Paid MenthorQ data; not a free source. |
| Order-flow/footprint/delta, value-area/POC, options GEX and options data | `1476abb0f1665be8`, `16883c57d299fbed`, `2898e44b7bd296ec`, `2b30fb9c7de0d80a`, `3f4910ea6fc35ff9`, `8477b0908b514df5`, `860d1638fc9dc24e`, `a64118e0dd753009`, `b971e4fa09ce47ef`, `c81acb0abd8f34c9`, `c8d70d7a1b7bddb7`, `d30d097c57720926`, `daa6bc9c8d34da4d`, `f16903b942f2cf3a` | Not free public series / no engine block (gold-option examples included); MNQ=F 5m volume is now stored for `c81acb0abd8f34c9`, but footprint/delta/POC/GEX remain unavailable. |
| Nasdaq-100 historical additions calendar + added/delisted constituent bars | `4780868ba7dbd38f`, `5480611e380b8a47`, `5f20080ff1a1c2b7`, `87b46f83d5bd132c`, `981f993b53252bfe`, `9ba4ba09b0d19c74`, `9e94d679be19444a`, `a35d814ba5f974b0`, `c439e3fd426bb635`, `c92189cd56c7c913`, `c9603be479c5e50b`, `d8c56c6818576de2`, `e08e3495d4b7ad87` | Licensed Norgate historical constituents / delisted bars; index members are a separate issue, not stored. |

**Already stored free series checked (so not missing):** `VIX` daily 9,343 rows 1990-01-02..2026-12-22 (125,730 B), `VIX3M` 5,146 rows 2006-07-17..2026-12-29, `VIXY` 4,020 rows 2011-01-04..2026-12-29; `TNX` 16,238 rows 1962-01-02..2026-12-31 (235,159 B); FOMC decision dates 48 dates 2021-2026 in `config/fomc_decision_dates.json` (1,414 B) and `data/daily/fomc_decision_dates.parquet` (1,733 B); `TLT` 6,143 rows, `GLD` 5,564 rows (plus stored 1m/15m/1h/4h), `SPY` 8,539, `QQQ` 6,997, `IWM` 6,689, `DIA` 7,280; 11 SPDR sector ETFs 68,411 rows / 1,713,757 B; futures `ES=F` 6,636, `NQ` 6,636, `CL=F` 6,615, `YM=F` 6,227, `GC=F` 6,609, `SI=F` 6,610 plus micros and intraday files. The 2 VIX specs (`34886288fa24e0e4`, `3752d7c70de0ed63`) stay rule-blocked: no breakout threshold, lookback or stop is stated. The 2 TLT specs (`1964df721b64778a`, `50d7f47efbca0cd0`) stay rule-blocked: no eligible weekday, numeric IBS threshold, entry timing or previous-high lookback.

**Earlier free data fills that closed the series gap but still leave the spec blocked on rule/engine fields:** `1d06f47299b8080d`, `f2eb96cd35bb62a1` (AAPL 15m stored; power-of-tower/John Wick entry, ATR period, target range missing); `4207323825924254`, `6526f7ad1e5b84ea` (TSLA 5m stored; candle/stop/target/direction discretionary); `6d2d37c2099ab0f1` (META 5m stored; ATR period and stop/target alternatives); `d4c4f5cf5a775553` (GLD 4h stored; no executable direction/entry/stop/target); `c81acb0abd8f34c9` (MNQ=F 5m volume stored; order-flow/POC/GEX missing); `4a2d64586f793f45`, `f7b2d7db13ae8827` (META 15m/5m stored; power-of-tower/ATR/target missing); `4d0bb112c0f237eb` (NVDA 4h stored; exit/target and Supertrend/AI block missing); `0e1ebac63e564586` (ES=F daily stored; no gap size, entry, stop or exit); `fee8ae8a0b51d4f0` (NET/SAP/SNOW/TEAM/ZS daily stored; exact 508-stock roster and `sizing.risk_pct` number still missing).

**Counts and both cost levels (unchanged).** Specs **448 = 201 done / 2 no signal / 245 blocked / 0 not run**; rule cards **447** (244 blocked cards, 1 blocked spec without a card); **140 counted rules**; **108,287 counted trades**; N = **201**; passes **56 at 5 bp / 72 at 2 bp / 56 both**. Scorecards: **24 channels**, 5 bp **17 gray / 7 black / 0 red**, 2 bp **18 gray / 6 black / 0 red**. Creator ranking: **41 channels** (8 main / 33 too little), labels **0 red / 34 gray / 7 black**. Evidence gaps: **41** tracked channels, **18,685** extracted claims, **876** testable, **447** rule cards, **140** counted, **244** blocked cards, **245** blocked specs, **10** work steps. Strategy families: **448 -> 115** (111 rule + 4 blocked), **69** free variables, roundtrip **448/448 identical**. What survives: **140** rules, **56** pass both, **130** distinct (**50** pass both). Site: **17,904 pages** (Part 1 45 / Part 2 16,960), **41** channels, **140** tested claims, **108,287** trades, **201** tested-rule rows, **16,842** rule cards, **115** family pages. Forward bands: 26 channels unchanged.

**Checks.** Full `pytest` **exit 0**; `scripts/validate.py --samples` **exit 0**. No paid spend, login-only data, Apify or Supadata; `src/youtube`, `scripts/youtube` and `data/youtube` untouched.

## 2027-01-01 order-block plan pass: dynamic block stop, 3R next-open target, 20-day next-open exit, stated universe, 已泰 label fix

**What changed.** Added `src/backtest/order_block_plan.py` with explicit blocks `order_block_low_stop` (required `trigger: close_through_block`, `execution: next_open`) and `order_block_r_target` (required `r_multiple`, `trigger: close_at_target`, `execution: next_open`). `src/backtest/order_block_retest.py` now exposes the whole-candle block low/high at each signal bar so both blocks are tied to the entry signal's dynamic block, not a later block. The engine uses close-triggered next-open exits for both new blocks and disables intrabar wick/touch fills for them; the existing `time_exit` block with `bars: 20`, `execution: next_open` covers the stated 20-trading-day holding-time exit (an exit, not an entry limit). Added `src/backtest/stock_universe.py` with the explicit `stock_universe` field (`block: stated_stock_list`, required `count`, `symbols`): it validates roster/count, rejects prohibited plain futures roots (`GC`, `SI`, `HG`, `NG`, `ZB`, `ZN`, `6E`, `6J`), resolves all listed symbols against stored daily bars, and loads their synthetic-bar-tested daily OHLCV frames; it selects no proxy universe and the single-symbol runner refuses specs that use it until a fixed-notional multi-symbol portfolio runner exists. Each field has synthetic-bar tests in `tests/test_backtest_order_block_plan.py` and `tests/test_backtest_stock_universe.py`. Limit: the post's edge case where the next open is at or below the block low is not modeled; the engine rejects a long entry at or below its dynamic stop (`skipped_invalid_stop`) so risk stays positive, and fixed-notional $10,000 sizing has no runner path. No threshold, cap, cost or cron changed; no paid spend or login; no dropped symbol or prohibited plain futures contract was added.

**`fee8ae8a0b51d4f0` stays blocked; no new result.** The stored post rule now has all of its executable engine numbers covered: `order_block_retest` with `swing_bars: 5`, `lookback: 20`, `invalidation_bars: 30`; `order_block_low_stop`; `order_block_r_target` with `r_multiple: 3.0`; and `time_exit` with `bars: 20`, `execution: next_open`. The spec still cannot run because (1) **no number exists for `sizing.risk_pct`**: the post states **$10,000 fixed notional per trade**, not a percentage of equity, and `validate_spec` requires `sizing.risk_pct > 0`; the runner also has no fixed-notional multi-symbol execution path; and (2) **the exact 508-stock symbol list is not stated in the order-block post** (it gives only the count 508 and says mostly S&P 500), and 5 implied symbols (**NET, SAP, SNOW, TEAM, ZS**) have no stored daily bars, so the stated universe cannot be resolved. The blocked reason and rule card name these missing items; no threshold was invented. **Specs stay 448 = 201 done / 2 no signal / 245 blocked; 140 counted rules; 108,287 counted trades; N = 201; passes 56 at 5 bp / 72 at 2 bp / 56 both.** Because no backtest ran, there is no new 5 bp or 2 bp result; scorecards stay 24 channels, 5 bp 17 gray / 7 black / 0 red and 2 bp 18 gray / 6 black / 0 red. `c1b5c8050ffccf71` timeframe and `efd22f7a0fe6a899` numbers were not touched.

**已泰 evidence-gap label fix.** Removed the stale hard-coded `Add 2 counted rules for 已泰 (unblock 1 blocked spec and add 1 complete creator rule)` step in `src/scoring/evidence_gaps.py`; the step is now generated from the current row and reads **`Unblock 已泰's 5 blocked specs (3 counted rules already)`**. Regenerated `docs/evidence-gaps.md` and the site evidence-gap page; no test pinned the old text. Because the updated `fee8ae8a0b51d4f0` blocked reason now names the missing `sizing.risk_pct` number, its blocked-reason group moves from `Missing engine block or indicator definition` (52 -> 51 specs/cards) to `Mechanical rule missing a numeric threshold, period, stop or target` (29 -> 30); total blocked stays 245. Updated the two count assertions in `tests/test_evidence_gaps.py` to 51.

**Checks.** Full `pytest` and `scripts/validate.py --samples` both exit 0.

## 2027-01-01 engine-block pass: wedge, order-block retest and absolute price-level blocks

**What changed.** Added three reusable, tested engine blocks in `src/backtest/`: `wedge.py` (`wedge_breakout`, `wedge_structural_stop`, `measured_move`), `order_block_retest.py` (`order_block_retest`) and `price_level.py` (`absolute_price_entry`, `absolute_price_stop`, `absolute_price_target`). Each block requires explicit numeric fields (or an absolute price); there are no added defaults. All three are listed in `src/backtest/spec.py` and dispatched in `src/backtest/engine.py`. Synthetic-bar unit tests are in `tests/test_backtest_wedge_blocks.py`, `tests/test_backtest_order_block_retest.py`, `tests/test_backtest_price_level.py` and `tests/test_backtest_engine_blocks.py`. No threshold, cap, cost or cron was changed; no paid spend or login; no plain `GC`, `SI`, `HG`, `NG`, `ZB`, `ZN`, `6E` or `6J` contract and no dropped symbol.

**What each block can and cannot express.**

- **`wedge_breakout` + `wedge_structural_stop` + `measured_move`.** Required entry fields: `min_bars`, `max_bars`, `min_touches`, `min_reward_risk` (all explicit, no defaults). Reaction highs/lows are strict one-bar local extremes; the upper/lower trendlines connect the first and last reaction points in the 15-50 bar window and must slope in the same direction while converging. Long triggers on a close above a falling wedge upper line; short triggers on a close below a rising wedge lower line, only after the prior close was inside the boundary. The R:R filter uses the breakout close, base height (pattern high minus low) and the structural stop. Stop is the most recent internal reaction extreme or the breakout bar extreme (farther of the two); target is breakout close plus/minus base height. It can express the stored 15-50 candle duration, at-least-2 reaction highs/lows, confirmed-close breakout, structural stop and 1:2 minimum measured-move target. It cannot express the article's volume contraction/surge filter (no numeric threshold is stated), the descriptive 60%-75% breakout-location note (not enforced), a tuned wick-touch tolerance, multi-wave Elliott labels, or discretionary wedge drawing; a claim without numeric wedge criteria stays blocked.
- **`order_block_retest`.** Required fields: `swing_bars`, `lookback`, `invalidation_bars` (all explicit, no defaults). A confirmed swing high/low is broken by a close; the block is the last opposing candle within `lookback` bars before the break; the first valid return within `invalidation_bars` bars signals at that bar's close. A return bar must touch the whole-candle block (`low <= block_high` and `high >= block_low` for long) and close not through the block; a close through the block skips that bar but does not invalidate the block. A newer break replaces an older block. It expresses the stored entry trigger only. It cannot express a dynamic stop below/above the block after a close-through, a 3R next-open target, a 20-day next-open limit, order-block volume filters, or the 508-stock scan universe; a claim needing those stays blocked.
- **`absolute_price_entry` + `absolute_price_stop` + `absolute_price_target`.** Each requires a positive numeric `price` in the asset's own quote currency, with no default or percentage conversion. Entry triggers once on the first fresh touch/cross of the level (bar 0 never triggers); stop and target return the exact stated prices. When absolute entry and absolute stop/target are paired, spec validation checks long stop < entry < target (and reverse for short). It can express fixed-price limit-style entries, stops and targets. It cannot infer a timeframe, queue priority or partial fills, separate long and short price ladders in one block, or a discretionary entry condition such as a pin bar or judged uptrend; claims missing any of those stay blocked.

**Blocked-spec audit (all 246 before this pass, 4 candidates with stored numbers).** A keyword scan of every blocked spec plus the prior full-text candidate audit found 4 blocked wedge/order-block/absolute-level candidates; only 1 was fully buildable. **Unblocked: 1 of 246 (`06510f62dace7168`, 已泰 SPY 1h wedge) -> specs 448 = 201 done / 2 no signal / 245 blocked (blocked 246 -> 245, -1).** Still short: **3 of the 4 audited candidates** and therefore 245 blocked specs remain. The remaining candidates stay blocked with no invented numbers:

| Spec | Channel | Stored numbers present | Why still blocked |
| --- | --- | --- | --- |
| `fee8ae8a0b51d4f0` | Whitman Trading | Full post has 5-before/5-after swing, 20-day block lookback and 30-day retest/invalidation | Follow-up pass added the dynamic block-low stop, 3R next-open target, 20-day next-open time exit and stated-universe block; still blocked because the post gives no `sizing.risk_pct` number (only $10,000 fixed notional), the exact 508-stock roster is not stated in that post, and 5 implied symbols lack stored daily bars. |
| `c1b5c8050ffccf71` | Trade with Pat | Fixed prices 1.65160 / 1.64611 / 1.65707 | `absolute_price_entry`, `absolute_price_stop` and `absolute_price_target` now cover the prices, but the claim states no timeframe; choosing stored EURAUD daily would invent it. |
| `efd22f7a0fe6a899` | 已泰 | Fixed example prices 1.0847 / 1.0821 / 1.0895 | Absolute blocks cover the levels, but the entry is "pullback to 20 EMA in established uptrend + bullish pin bar" with no numeric uptrend/pin-bar definition and no pin-bar entry block; the example is a replay journal. |

**New result: `06510f62dace7168` (已泰, SPY 1h, long+short, next open, 604 trades).** The spec uses `min_bars: 15`, `max_bars: 50`, `min_touches: 2`, `min_reward_risk: 2.0`, `wedge_structural_stop` and `measured_move`; all values come from the stored article and the 1:2 rule in the stored claim quote. Volume expansion is omitted because the article gives no numeric threshold.

| Cost (per side) | Trades | Win rate | Profit factor | Expectancy (R) | Total return | Max drawdown | Legacy random pctl | Matched-exit pctl |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp + 1 tick (headline) | 604 | 15.40% | 0.90 | -0.69 | -24.54% | 30.98% | 88.0% | 1.5% |
| 2 bp + 1 tick (optimistic) | 604 | 15.40% | 1.02 | -0.34 | 6.17% | 21.39% | 88.0% | 85.0% |

**Counts before -> after.** Specs **448**: done **200 -> 201**, no signal **2**, blocked **246 -> 245**, not run **0**. Rule cards **447**; counted rules **139 -> 140**; counted trades **107,683 -> 108,287** (+604); passes **56 -> 56 at 5 bp**, **71 -> 72 at 2 bp**, **56 both**. Scorecards rebuilt: **24 channels**, at 5 bp **17 gray / 7 black / 0 red** (已泰 moved gray -> black) and at 2 bp **18 gray / 6 black / 0 red**; N = **201**; 已泰 is now 3 tested claims / 1,189 trades (score 32.30 black at 5 bp, 41.27 gray at 2 bp). Creator ranking/evidence gaps rebuilt: **41 channels (8 main / 33 too little)**, **140 counted rules**, **244 blocked rule cards**, **245 blocked specs**. Strategy families: **448 specs -> 115 families** (111 rule + 4 blocked), **69 free variables**, roundtrip **448/448 identical**. Site rebuilt: **17,904 pages** (Part 1 45 / Part 2 16,960), 41 channels, 140 tested claims, 108,287 trades, 16,842 rule cards. Every other blocked spec in the repo remains blocked for its stored missing number, definition, block or data.

**Checks.** Full `pytest` and `scripts/validate.py --samples` both exit 0 (see below for the synced counts).

## 2027-01-01 sync pass: generated files refreshed, expected counts updated, full pytest green

**What changed.** Regenerated `config/strategy_families.yaml`, `docs/strategy-families.md`, `docs/evidence-gaps.md` and `docs/test-priority.md` from the current **448-spec** store (**200 done / 2 no signal / 246 blocked**). Updated only the expected count literals in `tests/test_data_block_rerun.py`, `tests/test_evidence_gaps.py` and `tests/test_strategy_families.py`; no assertion was weakened and no test was deleted. The 8 new blocked specs are unchanged from the waiting-cluster batch below; no backtest ran this pass, so all 5 bp and 2 bp results are unchanged.

**Generated counts.** Strategy families: **448 specs -> 114 families** (110 rule + 4 blocked), **69 free variables**, roundtrip **448/448 identical**. Evidence gaps: **447 rule cards**, **139 counted rules/cards**, **245 blocked rule cards**, **246 blocked specs** (1 blocked spec without a card), **448 specs total**; biggest blocked group **52 specs / 52 cards**. Queue (`docs/test-priority.md`): **450 clusters**, 423 eligible, **297 already covered**, **116 waiting**, 10 black repeats held back, 27 incomplete; caps unchanged (8 per non-credible channel, 40 overall).

**Held waiting queue.** The remaining **116** waiting complete clusters, all from black-band `投机实验室` (113 under `投机实验室` and 3 under `投机实验室 (Speculation Lab)`), are held as blocked for missing numbers. No more per-cluster spec files will be added for them. The **8-per-non-credible-channel policy stays unchanged for now**, and the store stays **448 specs = 200 done / 2 no signal / 246 blocked**.

**Scorecards and site.** Rebuilt scorecards stay **24 channels, 18 gray / 6 black / 0 red at both 5 bp and 2 bp per side**, N = **200**, **139** counted rules, **107,683** counted trades, passes **56 at 5 bp / 71 at 2 bp / 56 both**. Site pages are rebuilt from the refreshed config and evidence gaps. No threshold, cap, cost or cron changed; no paid spend; no login; no plain `GC`, `SI`, `HG`, `NG`, `ZB`, `ZN`, `6E` or `6J` contract and no dropped symbol.

**Checks.** Full `pytest` and `scripts/validate.py --samples` both exit 0 (see below for the synced counts).

## Waiting-cluster batch (2027-01-01): named 14 already covered; next 8 waiting clusters blocked (0 ready); counts 440 -> 448

**Requested 14 first.** The 14 named credible waiting clusters (Algomatic Trading Database 2, PyQuant News 3, Quantified Strategies 9) are already covered on current `main`: **8 done / 6 blocked**. Their 5 bp and 2 bp per-side numbers are unchanged in the `Requested 14-cluster verification` section below. Credible creators have **0** waiting complete clusters, so no duplicate specs were added.

**Next waiting complete clusters.** Before this pass **124** complete clusters were waiting, all on black-band non-credible `投机实验室` (121 under `投机实验室` and 3 under `投机实验室 (Speculation Lab)`). The existing policy was kept unchanged: 8 new specs per non-credible channel per batch and 40 overall. The next 8 clusters were selected and triaged from stored claim text only. All 8 miss at least one required number, definition or data/engine block, so all 8 are recorded as blocked specs with a dated `2027-01-01:` reason; **0 ready specs and 0 new backtests ran**. No threshold, period, side, exit or default was invented.

| Spec | Cluster | Asset / timeframe | Why it cannot be built (one line) |
| --- | --- | --- | --- |
| `20f35e0ec77a749e` | `cl_09483f4814b9` | BTC / 1d | Two-week box and 3x 7-day volume are quoted, but box high/low, post-breakout pullback trigger, numeric stop and second target are missing; the quote says not to chase the breakout. |
| `7e9213ab4b02c5cd` | `cl_d7d9b492d06d` | none / 1h | No traded asset or venue is stated; sweep entry has no numeric trigger or lookback, and liquidity-pool target, 5-10% partial exit and trailing stop are discretionary. |
| `d9f1c8a98381c4ac` | `cl_569da581355b` | none / 1d | Retrospective journal of one trade with fixed example prices; no asset, side or repeatable entry, stop or target, and the narrative charts are 1h. |
| `e0f24744accb9ae6` | `cl_94293ed65d2e` | BTC / 15m | Stabilization-inflection breakout is qualitative with no numeric convergence, trigger, stop or exit; the 20-bar breakout, signal-bar stop and 2R target would be generator defaults not in the claim. |
| `c58681b8d4a58612` | `cl_c001ca62b5ca` | SPY / 1d | Options-spread short commentary with no numeric trigger, exit, target, strike or expiry; SPY daily is context-filled and the quote says he does not short stock directly. |
| `12d8a46c7d4eba79` | `cl_d6798964a835` | QQQ / 5m | Rule needs footprint/Delta bars, POC/value-area and GEX data plus numeric absorption thresholds; none of those data or engine blocks exist. |
| `e0db8c0630c261d1` | `cl_a912fcb682dc` | BTC / 1d | Exit-only quote with no entry, side or stop definition; prior-high/chip-zone lookback and stop percentage are unspecified. |
| `0afcee4038ae1024` | `cl_b52215bd84f5` | ES=F / 1d | Original ES rule has no fixed-dollar stop amount and no open-below-signal-close entry block; the BTC adaptation cuts off at the 14-day ATR fragment and repeats same-video tested BTC specs. |

**Counts before -> after.** Specs **440 -> 448** = **200 done / 2 no signal / 238 -> 246 blocked / 0 not run**; results index **440 -> 448** rows; incremental state tracks **448** claims and **321** clusters. **Scorecards rebuilt:** 24 channels, **18 gray / 6 black / 0 red at 5 bp** and **18 gray / 6 black / 0 red at 2 bp** per side, N = **200**, **139** tested/counted rules, **107,683** counted trades, passes **56 at 5 bp / 71 at 2 bp / 56 both** (unchanged because no backtest ran). **Site rebuilt:** **17,903** pages (Part 1 45 / Part 2 16,959), 41 channels, 139 tested claims, 107,683 trades, 16,842 rule cards. **Queue after:** 450 clusters, 423 eligible, **297 already covered**, **116 waiting** (all `投机实验室`), 10 black repeats held back, 27 incomplete; credible waiting **0**.

**Checks.** Every new spec passes `load_spec` validation. `PYTHONPATH=src:src/site .venv/bin/python -m pytest -q` **exit 1**: 11 failures, all in out-of-scope sync expectations (`tests/test_data_block_rerun.py`, `tests/test_evidence_gaps.py`, `tests/test_strategy_families.py`) that still expect 440 specs / 238 blocked / old evidence-gaps, strategy-family config and doc counts; those files (`tests/`, `config/strategy_families.yaml`, `docs/evidence-gaps.md`, `docs/strategy-families.md`) are outside this pass's allowed path list and were not edited. `PYTHONPATH=src .venv/bin/python scripts/validate.py --samples` **exit 0** (samples files=3 rows=620 problems=0; daily/intraday 0 problems). No paid data, login, plain prohibited futures contract or dropped symbol was used; no threshold, cap, cost or cron changed.

## Gray-channel and promoted-channel blocked-spec review (2027-01-01): 0 unblocked, 238 still blocked

**Counts before and after.** Current `main` (`db3de7b81b`) has **440 specs = 200 done / 2 no signal / 238 blocked / 0 not run**. The prompt's 232-blocked snapshot predates `d1c7ddc10`, which added 8 specs (2 done, 6 blocked). This pass reviewed the **18 blocked specs on gray channels**, including the five promoted channels, in order; **0 specs qualified to unblock**, so the blocked count is **238 -> 238** and **0 backtests ran**. `Data Trader` and `交易倫 - AT` have 0 blocked specs; the other 12 gray channels also have none. The 220 blocked specs on black-band channels were not changed in this pass. No threshold, cap, cost, cron, score weight or band cutoff changed; no paid data or login was used; no plain `GC`, `SI`, `HG`, `NG`, `ZB`, `ZN`, `6E` or `6J` contract and no dropped symbol was used.

**Why the 18 stay blocked (one line each).**

| Spec | Channel | Asset / timeframe | Why it stays blocked |
| --- | --- | --- | --- |
| `2c17b7a89f8ed380` | Whitman Trading | SPY / 1d | Needs a numeric RSI cutoff, RSI period, average-volume window and the stored 503-stock survivor list, plus an RSI rank screen that the engine does not have. |
| `2ca45b3143b693a1` | Whitman Trading | SPY / 1d | Gap filter and 25-day hold are quoted, but the same RSI/volume numbers and 503-stock list are missing and the engine has no RSI rank screen. |
| `510c713562a21104` | Whitman Trading | SPY / 1d | Duplicate extraction of an exit Q&A from the oversold-bounce post; it has no standalone entry rule and its short direction contradicts the long-only source. |
| `c9a1ebcb3045e4bb` | Whitman Trading | BTC / 1d | Comparison quote only; it states no Donchian 20/20 entry or exit, which are already tested by `2d875f4789aa124c`. |
| `fee8ae8a0b51d4f0` | Whitman Trading | MSFT / 1d | Full order-block rule is in the stored post, but the exact 508-stock tested universe and its whole-candle retest, 3R dynamic-risk target and next-open exit blocks are not in the repo; the claim quote is only Apple/Microsoft examples. |
| `580589a7dfcb1b44` | The Inner Circle Trader | NQ / no timeframe | Discretionary trade-review commentary around a hindsight gap; it states no timeframe, repeatable entry, stop or target. |
| `73e9d41f62ddd389` | The Inner Circle Trader | NQ / no timeframe | Discretionary imbalance commentary; NQ 15m bars exist, but the quote gives no timeframe, entry, stop or target. |
| `775eef2485eeb021` | The Inner Circle Trader | QQQ / no timeframe | Retrospective hypothetical quote with no timeframe or repeatable entry, and the title names NQ futures while the claim stores QQQ. |
| `c1b5c8050ffccf71` | Trade with Pat | EURAUD / no timeframe | Quote gives absolute entry, target and stop prices but no creator-stated timeframe; EURAUD daily bars exist, but no engine block supports absolute price-level limit/stop/target orders and choosing daily would invent the timeframe. |
| `06510f62dace7168` | 已泰 | SPY/QQQ/EURUSD / 1h | Direction is missing, wedge geometry and volume expansion have no numeric definition, and no wedge or base-height measured-move block exists; the article worked example is QQQ 1h. |
| `0a40d9d2b2e36534` | 已泰 | EURUSD / 15m | Quote is only a generic support/resistance explanation with no trigger, stop or target; the article's support/resistance rules are 4h/daily while 15m belongs to a different London-breakout strategy. |
| `1685cf36fe43c450` | 已泰 | QQQ / 1d | QQQ/SQQQ hedge example gives no QQQ entry, stop or target, SQQQ bars are not stored, and the $5,000 hedge size is an example rather than a sizing rule. |
| `656a5c6645cfa930` | 已泰 | EURUSD / 1h | Pullback rule stays inside ranges/options (3-4 swings, 2-3 pips, close full or half and trail, three trigger candles) with no creator-stated default and no buffered swing-low stop or pin-bar block. |
| `9d3c02db643496d5` | 已泰 | SPY / 5m | "Trend day" has no objective definition, 9 vs 21 EMA is unresolved, and first-30-minute direction and MACD histogram "building or flat" have no numeric rules. |
| `efd22f7a0fe6a899` | 已泰 | EURUSD / 1h | Single replay-journal example with fixed historical prices; "established uptrend" and the pin bar are not quantified and the engine has no pin-bar entry or prior-swing-low stop block. |
| `770726ef600ab7de` | Laofeng Trading | NQ / no timeframe | Discretionary multi-timeframe ICT review with no fixed timeframe, side or entry and a conditional 70-90 point stop, so any FVG wait, stop or timeframe choice would be invented. |
| `aaa1f0e18e509eea` | Financial Wisdom | MRVL / 1d | MRVL is an April 1 example; the five-minute breakout level and "stabilized near nine EMA" trigger are unquantified, and stored MRVL 5m starts 2026-10-07 so the example window is not covered. |
| `fb8c15a17904ee0f` | Financial Wisdom | MRVL / 1d | Five-minute breakout near nine EMA has no breakout level, direction or definition of "stabilized"; stored MRVL 5m starts 2026-10-07 and does not cover the April example. |

**Checks.** No new engine block was added: every missing rule still needs a numeric value, pattern definition or universe the creator did not state. Stored free series checked include SPY/QQQ 1d and 5m, EURAUD 1d, MRVL 1d/1h/5m (5m starts 2026-10-07), NQ 1m/5m/15m/1h/1d and GLD/NQ rows relevant to other channels; data availability does not fix the missing rule fields above. Scorecards were rebuilt and stay **24 channels, 18 gray / 6 black / 0 red at both 5 bp and 2 bp per side**, N = **200**, **139** counted rules, **107,683** counted trades, passes **56 at 5 bp / 71 at 2 bp / 56 both**. Site output was rebuilt; no green spec was added this turn, so no new green spec rests on an invented number.

## MACD triple-divergence timeframe test (2027-01-01): 5m added beside 4h + 15m + daily + 1h; all five lose, 137 counted rules, N = 198

**What changed.** Added rule-card spec `b0bbaed167d70704` (BTC-USD 5m) for the same 投机实验室 MACD triple-divergence rule as existing `a5db66a995619ea6` (4h), `0ea51420353dde27` (15m), `291adf25ce37f936` (1d) and `cbfc32a8f262d12a` (1h). It copies the existing rule text, stops (`signal_bar_extreme`), target (`r_ladder` 1.1R full exit), exit (`[]`), side (`both`), entry timing (`next_open`), sizing (1% risk, 1x cap), fee (0.05% / 5 bp headline; 2 bp optimistic) and 1-tick slippage; entry, side and hold logic are identical across all five timeframes. No rule field was unstated at a new timeframe, so no new interpretation or default was added. The 5m spec is a spec-only extension: the stored claim index has no separate 5m claim record for video `XGprSA41GNA`, so it uses that stored video and rule card with no new claim record. No threshold, cap, fee rate, weight or band cutoff changed.

**Borrow and funding.** Shorts do not assume free borrow. All five specs set `costs.short_borrow_rate_annual: 0.03` (3.0%/yr on short entry notional while held, equal to repo constant `DEFAULT_SHORT_BORROW_RATE_ANNUAL`). The 4h and 15m specs were rerun with the same borrow in the prior pass, so all five rows are apples-to-apples. Funding does not apply: this is a spot 1x borrow model, not perpetual futures.

**Timeframes that can honestly run with stored data.** The stored Binance BTC-USD 5m file (`data/intraday/interval=5m/symbol=BTC-USD/part.parquet`, 983,477 rows, 2017-08-17..2026-12-28) covers **5m directly and resamples to 4h, 15m, 1h and 1d**. All five now have rule-card specs. Missing: **1m full history** (stored 1m BTC-USD covers only 2026-01-15..2026-12-28, 501,082 bars, so it cannot cover the 2017-08 or creator 2022-07 windows), and **30s, 2h, 3h, 6h and 12h** bars are not stored. Direct stored 1h/4h/15m files and the Yahoo BTC daily file exist, but the rule-card specs use the one 5m source for all five timeframes.

**Results (same window, rule, stops, targets, exits and side across timeframes).**

| Timeframe | Spec | Trades | PF 5 bp | Return 5 bp | Max DD 5 bp | Matched-exit pctl 5 bp | PF 2 bp | Return 2 bp | Max DD 2 bp | Matched-exit pctl 2 bp |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4h | `a5db66a995619ea6` | 271 | 0.85 | -13.73% | 20.93% | 98.5% | 0.99 | -1.11% | 18.04% | 98.5% |
| 15m | `0ea51420353dde27` | 3,272 | 0.60 | -96.57% | 96.64% | 99.0% | 0.78 | -76.04% | 77.48% | 99.0% |
| 1d (daily) | `291adf25ce37f936` | 52 | 0.78 | -5.61% | 12.71% | 79.5% | 0.85 | -3.73% | 11.69% | 80.5% |
| 1h | `cbfc32a8f262d12a` | 1,055 | 0.52 | -79.70% | 80.25% | 14.0% | 0.65 | -63.05% | 64.17% | 13.0% |
| 5m | `b0bbaed167d70704` | 8,116 | 0.51 | -99.96% | 99.96% | 100.0% | 0.74 | -94.94% | 94.96% | 100.0% |

**Plain finding.** No tested timeframe is profitable at 5 bp or 2 bp, and 4h is the least bad (it reaches -1.11%, PF 0.99 at 2 bp, but still loses). 5m loses almost the full account (-99.96% / -94.94%, PF 0.51 / 0.74). Daily also loses (-5.61% / -3.73%), so the creator's claim that only daily and 4h stay profitable does not reproduce here. 1h (-79.70% / -63.05%) and 15m (-96.57% / -76.04%) lose heavily at both costs. The rule works on no tested timeframe under this implementation.

**Scorecards before -> after.** Specs **431 -> 432** (done 197 -> 198, no signal 2, blocked 232); results index 431 -> 432 rows; N **197 -> 198**; counted rules **136 -> 137**; counted trades **98,431 -> 106,547**; passes **56 at 5 bp / 70 at 2 bp / 56 both** (unchanged). Channels **24**, **18 gray / 6 black / 0 red** at both costs before and after; **0 channel band moves**. `投机实验室`: 35 -> 36 tested claims, 33,650 -> 41,766 trades, winning claims 12 at 5 bp / 14 at 2 bp unchanged, score 0.00 black -> 0.00 black at 5 bp and 0.00 -> 0.14 black at 2 bp. Other score moves from N 197 -> 198: The Rumers 9.70 -> 9.68 at 5 bp and 17.22 -> 17.20 at 2 bp; Whitman Trading 70.37 -> 70.25 at 5 bp and 70.58 -> 70.45 at 2 bp; no band moved.

**Forward bands before -> after.** **26 channels, 104 channel-horizon cells, 0 band moves**; distributions unchanged: 1w 14 gray / 10 black / 2 red, 1m 16/8/2, 1q 18/6/2, 1y 24/2/0.

**Outputs rebuilt.** Results index, summary, 5m rule card (`b0bbaed167d70704`), `docs/strategies/index.md`, scorecards, forward bands, creator ranking, evidence gaps (431 rule cards, 137 counted, 231 blocked cards, 232 blocked specs), what-survives (137 rules, 56 pass both, 127 distinct, 50 both), strategy families (432 specs -> 112 families = 108 rule + 4 blocked, 69 free variables), site, cards and docs. TODO updated. Full pytest and `scripts/validate.py --samples` green. No paid data, no login, no new download; `data/intraday/`, `data/daily/`, `data/options/` and manifest untouched.

## Requested 14-cluster verification (2027-01-01): all 14 already covered, 8 done / 6 blocked; counts unchanged

The requested 14 waiting complete clusters for credible channels (Algomatic Trading Database 2, PyQuant News 3, Quantified Strategies 9) match the 2026-12-29 queue snapshot after the 40-spec batch cap was reached. On current `main` all 14 are already covered by existing specs: **8 done, 6 blocked**. No new specs, results, claims, clusters or defaults were added; adding duplicate specs for covered clusters would break the dedup rule. The 6 blocked clusters stay blocked because the stored source gives no executable number/default or the required data is not stored; no threshold, band cutoff, cap, fee, weight or pass rule changed.

### Done specs from the 14 (existing results at both costs)

All 8 counted except `e64e69f71fef67a9` (17 trades, below the 20-trade minimum). Percentile is the scored matched-exit random-control percentile, with the legacy random-control percentile in parentheses. Pass means total return above zero at that cost.

| Spec | Channel | Asset / timeframe | Trades | 5 bp PF | 5 bp return | 5 bp max DD | 5 bp pctl | 5 bp pass | 2 bp PF | 2 bp return | 2 bp max DD | 2 bp pctl | 2 bp pass |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| `72f7f1619a73a26d` | Algomatic Trading Database | QQQ / 1d | 373 | 0.7137 | -35.733% | 35.733% | 27.5% (51.5%) | fail | 0.8237 | -21.923% | 23.086% | 34.5% (51.5%) | fail |
| `2d7fd8dac1e3bcf9` | PyQuant News | BTC-USD / 1h | 269 | 1.9703 | +319.745% | 23.476% | 94.5% (97.5%) | pass | 2.2424 | +390.165% | 21.038% | 94.5% (97.5%) | pass |
| `77c49dd516ddb9d9` | PyQuant News | MSFT / 1d | 24 | 8.3601 | +208.919% | 23.839% | 90.0% (69.0%) | pass | 8.8030 | +211.983% | 23.835% | 90.0% (69.0%) | pass |
| `8079c398e6e3c308` | Quantified Strategies | SPY / 1d | 1,045 | 0.7867 | -69.106% | 69.106% | 17.0% (6.0%) | fail | 0.8784 | -46.101% | 50.345% | 19.5% (6.0%) | fail |
| `d0fecb79ec7e47f5` | Quantified Strategies | QQQ / 1d | 251 | 1.3000 | +20.318% | 6.870% | 100.0% (99.5%) | pass | 1.5548 | +35.421% | 4.691% | 100.0% (99.5%) | pass |
| `02ed90d7d29b6c2f` | Quantified Strategies | IWM / 1d | 27 | 0.6871 | -5.403% | 7.535% | 36.0% (33.0%) | fail | 0.7547 | -3.960% | 6.623% | 37.5% (33.0%) | fail |
| `9c5f8d684510157a` | Quantified Strategies | SPY / 1d | 403 | 0.8537 | -25.531% | 33.918% | 24.0% (22.5%) | fail | 0.9635 | -6.494% | 30.321% | 24.5% (22.5%) | fail |
| `e64e69f71fef67a9` | Quantified Strategies | SPY / 1d | 17 | 0.7678 | -1.332% | 2.141% | 46.5% (47.0%) | fail | 0.8933 | -0.572% | 1.801% | 47.5% (47.0%) | fail |

### Blocked clusters from the 14 (one plain reason each)

| Spec | Channel | Asset / timeframe | Blocker | Reason |
| --- | --- | --- | --- | --- |
| `8fa4366805a035b1` | Algomatic Trading Database | GOLD / 1d | rule | The post only summarizes the linear-regression hook strategy and gives no numeric period, exit level or stop; the detailed rule is already carried by tested spec `72f7f1619a73a26d`. |
| `55bcb5a8210b6a6d` | PyQuant News | AAPL / 1d | rule | The example is buy-and-hold with no stated exit or stop, so it cannot be sized as a fixed-risk trade without inventing one. |
| `82b09a70151586df` | Quantified Strategies | BTC / 1d | rule | The post gives no Bollinger period or width and no exit rule; `src/backtest/defaults.py` defines no Bollinger default (the block 20/2.0 values are engine parameter fallbacks, not documented claim defaults). |
| `87b46f83d5bd132c` | Quantified Strategies | QQQ / 1d | rule | The post gives the post-inclusion entry rules and tests 1-21 day holds (with a 5-day illustration), but the required historical Nasdaq-100 additions calendar and added/delisted constituent bars are not stored. |
| `981f993b53252bfe` | Quantified Strategies | QQQ / 1d | rule | The post says to buy an added stock at the next open and sell at the close of day N, testing 1-21 days, but no historical Nasdaq-100 additions calendar or added/delisted constituent bars are stored. |
| `5f20080ff1a1c2b7` | Quantified Strategies | QQQ / 1d | rule | The article tests pre-inclusion entries 1 to 21 days before inclusion using Norgate historical constituents, but the repo stores no per-row additions calendar or added/delisted constituent daily bars. |

### Queue, scorecards, forward bands and totals after verification

- **Queue (`docs/test-priority.md`, regenerated):** **450** clusters, 423 eligible, **280 already covered**, **134 waiting**, 9 black-band repeats held back, 27 incomplete. Credible waiting is **0**: Algomatic 0 waiting (14 already tested clusters, 3 incomplete), PyQuant News 0 (18 already, 1 incomplete), Quantified Strategies 0 (71 already, 2 incomplete). All 134 waiting clusters belong to 投机实验室.
- **Scorecards before -> after:** **24 channels**, 18 gray / 6 black / 0 red at 5 bp and **18 gray / 6 black / 0 red** at 2 bp, unchanged; N = **195**, 134 counted rules, 97,321 trades; passes 56 at 5 bp / 70 at 2 bp / 56 both. **No channel band moved** because no new specs or results were added.
- **Forward bands before -> after:** **26 channels**, 104 channel-horizon cells, **0 band moves**; 1w 14 gray / 10 black / 2 red, 1m 16 / 8 / 2, 1q 18 / 6 / 2, 1y 24 / 2 / 0, unchanged.
- **Totals:** claims store **16,829 = 867 testable / 7,582 partly / 8,380 not**; stored clusters **450** on **861** clustered testable claims; specs **429 = 195 done / 2 no signal / 232 blocked / 0 not run**. No paid spend, login or protected path was touched.

## Noise-band rule rerun on full NQ 5m history (2027-01-01): 12 uncounted -> 1,751 counted trades; 134 counted rules, 97,321 trades, N = 195

**Spec and data.** Reran `specs/0ad0489a1d882c31.yaml` (Darthh/NasdaqBacktests noise-band trend rule: ER20 > 0.40, 14-session noise boundary, 2x ATR14 initial stop, 3.5x ATR14 trail, 15:55 exit, rearm block) on the full stored NQ 5m file: **843,192 bars, 3,732 New York session dates, 2,979 full 09:30-16:00 sessions** (`data/intraday/interval=5m/symbol=NQ/part.parquet`; range 2015-01-01T23:00Z..2026-12-31T04:55Z, window 2015-01-01..2026-12-31). The first 14 full sessions warm up (**2,965 full sessions tradable**); the 100 early closes and 11 other short RTH dates are excluded from the 14-session noise history. **Only the spec `notes` changed** (bar/session/early-close counts); rule blocks, thresholds, band, cap, sizing, fee rule, tick metadata and defaults are unchanged. No data, manifest, `src/marketdb` or `src/site/site_builder.py` change.

| Cost (fee per side) | Trades old -> new | PF old -> new | Return old -> new | Max DD old -> new | Random pctl old -> new | Win rate old -> new | Counted? |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 5 bp + 1 tick (headline) | 12 -> 1,751 | 1.4781 -> 0.7618 | +1.394% -> -58.833% | 2.068% -> 61.396% | 85.5% -> 100.0% | 33.33% -> 34.09% | Yes: 1,751 >= 20 trades |
| 2 bp + 1 tick (optimistic) | 12 -> 1,751 | 1.8730 -> 1.0514 | +2.125% -> +17.462% | 1.890% -> 19.325% | 85.5% -> 100.0% | 33.33% -> 37.24% | Yes: 1,751 >= 20 trades |

Signals were **5,765** (3,222 long / 2,543 short); 1,751 trades; `skipped_rearm` **195**; `skipped_position_open` 3,819. The old run had 44 signals, 12 trades and 0 skipped_rearm. At 5 bp the rule loses (-58.833%, PF 0.7618, max DD 61.396%); at 2 bp it is slightly positive (17.462%, PF 1.0514, max DD 19.325%) and the strategy still trails buy-and-hold (555.39% return, 37.29% max DD) over the same window.

**Counted and channel band.** **The rule now counts** (1,751 trades, above the 20-trade minimum after warmup). Counted rules **133 -> 134**; counted trades **95,570 -> 97,321**; N stays **195**; passes **56 at 5 bp / 69 -> 70 at 2 bp / 56 both** (it fails at 5 bp, passes at 2 bp only). **Channel band:** Darthh/NasdaqBacktests moved from 0 tested claims / 0 trades to **1 tested claim / 1,751 trades**, score **38.82** at 5 bp / **69.42** at 2 bp; its band is **gray -> gray at both cost levels** (still below the 3-tested-claim minimum; total trades now clear 100). **No channel band changed** (24 channels: 18 gray / 6 black at both costs, 0 red).

**Outputs rebuilt.** Results index **429 rows**; scorecards **24 channels, 134 counted rules, 97,321 trades, N = 195**, passes **56 / 70 / 56**; rule card `0ad0489a1d882c31` updated (843,192 bars; 3,732 sessions / 2,979 full sessions; 100 early closes; 1,751 trades; PF 0.76 / 1.05), index **16,839 cards = 195 done / 0 ready-pending / 231 blocked / 2 no signal / 16,411 card only** (16,841 files); strategy families **429 -> 110 (106 rule + 4 blocked), 61 free variables** (unchanged); what-survives **134 rules, 56 pass both, 124 distinct (50 both)**; evidence gaps **428 rule cards, 134 counted, 231 blocked cards, 232 blocked specs, 41 tracked channels (7 main / 34 too little), 9 channels 1 step from 3, 10 work steps**; creator ranking **41 channels (labels 0 red / 35 gray / 6 black)**; forward bands **26**; site **17,860 pages** (Part 1 45 / Part 2 16,954; 41 channels, 134 tested claims, 97,321 trades, 16,841 rule cards). Full pytest and `scripts/validate.py --samples` green; no paid spend, login or new download; `data/intraday/`, `data/daily/`, `data/options/` and manifest untouched; temp push workflow deleted in second commit.

## Symbol-label audit (2027-01-01): 14 futures-root specs re-pointed, 3 rerun, 0 newly blocked; 133 counted rules, 95,570 trades, N = 195

**Finding and fix.** Plain `CL` daily is Colgate-Palmolive stock, plain `ES` daily is Eversource Energy stock and plain `YM` is Full Truck Alliance stock. The audit found **14 specs** that named a futures root in `asset` but would resolve to equity: **6 CL** (2 done `0ab8021fcb04eb4d`, `45e03c54e4d4f62c` + 4 rule-blocked), **6 ES** (1 done `acac1e17008be39c` + 5 rule-blocked), **2 YM** (both rule-blocked). All needed real contract series were already in the store, so all 14 were **re-pointed** (`CL` -> `CL=F`, `ES` -> `ES=F`, `YM` -> `YM=F`); **0 specs were newly blocked for the wrong asset**. The 11 already-blocked specs stay blocked for their existing rule/indicator reasons; their asset fields now point to the real contract. No threshold, band, cap or fee rule changed; `CL=F` uses tick 0.01 / $10.00 tick value and `ES=F` tick 0.25 / $12.50, with fee rate, cost bps and slippage ticks unchanged.

**Reruns at 5 and 2 bp.**

| Spec | Contract | Trades old -> new | Cost | Old PF | New PF | Old return | New return | Old max DD | New max DD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `0ab8021fcb04eb4d` | CL=F 1d | 1199 -> 544 | 5 bp | 0.3208 | 0.8989 | -98.641% | -33.822% | 98.679% | 44.297% |
| `0ab8021fcb04eb4d` | CL=F 1d | 1199 -> 544 | 2 bp | 0.3455 | 0.9424 | -97.846% | -20.281% | 97.909% | 36.397% |
| `45e03c54e4d4f62c` | CL=F 1d | 763 -> 346 | 5 bp | 0.3713 | 0.9609 | -93.182% | -9.144% | 93.258% | 29.083% |
| `45e03c54e4d4f62c` | CL=F 1d | 763 -> 346 | 2 bp | 0.4031 | 1.0072 | -90.939% | +1.709% | 91.084% | 23.154% |
| `acac1e17008be39c` | ES=F 1d | 362 -> 348 | 5 bp | 0.6566 | 0.7652 | -46.147% | -25.051% | 50.220% | 25.519% |
| `acac1e17008be39c` | ES=F 1d | 362 -> 348 | 2 bp | 0.7459 | 0.9198 | -34.209% | -8.338% | 40.149% | 13.183% |

Random-control percentiles: `0ab...` 73.5% -> 60.5%, `45e...` 18.0% -> 60.0%, `acac...` 17.0% -> 56.0%. Checked other potential collisions: `FTSE` is the stored FTSE 100 index series, `EURUSD`/`EURAUD` are stored FX series, `GOLD` uses the stored GLD proxy, and `NQ`/`NQ=F` are stored futures; no other mismatch was found. Plain `GC`, `SI`, `HG`, `NG`, `ZB`, `ZN`, `6E` and `6J` have no specs in the repo.

**Code and test guard.** New `scripts/backtest/audit_symbol_labels.py` (audit over all 429 specs; a blocked wrong-asset spec is accepted only with a dated one-line reason saying the stored series is the wrong asset) and `tests/test_backtest_symbol_audit.py` (catches a ready `CL` spec, proves `validate_spec` rejects a stock-labelled futures spec, checks the repo has no unresolved labels, tests generator contract mapping and missing-contract block). `validate_spec` now rejects a ready stock-labelled futures root; `src/backtest/instruments.py` maps all listed continuous contracts to real ticks; `scripts/backtest/make_specs.py` and `src/incremental/cards.py` map plain colliding roots to the stored contract or raise a dated wrong-asset block.

**New totals.** Summary **429 specs = 195 done / 2 no_signal / 232 blocked**; results index 429 rows; scorecards **24 channels (18 gray / 6 black both costs, 0 red), 133 counted rules, 95,570 trades, N=195; passes 56 at 5 bp / 69 at 2 bp / 56 both** (counted rules and N unchanged; trades 96,656 -> 95,570, -1,086; 2 bp passes 68 -> 69 from `45e03c54e4d4f62c` PF 1.0072); rule cards **16,841 files**, index **16,839 = 195 done / 0 ready-pending / 231 blocked / 2 no signal / 16,411 card only**; strategy families **429 -> 110 (106 rule + 4 blocked), 61 free variables**; what-survives **133 rules, 56 pass both, 123 distinct (50 both)**; evidence gaps **428 rule cards, 133 counted, 231 blocked cards, 232 blocked specs (1 without card), 41 tracked channels (7 main / 34 too little), 10 work steps**; creator ranking **41 channels (7 main, 34 too little; labels 0 red / 35 gray / 6 black)**; site **17,860 pages** (Part 1 45 / Part 2 16,954; 41 channels, 133 tested claims, 95,570 trades, 16,841 rule cards). Full pytest and `scripts/validate.py --samples` green; no paid spend, login or new data download; `data/intraday/`, `data/daily/` and the manifest untouched.

> Site split (2026-12-31): the public site now has two separate parts, **Creators: who to follow** (`site/creators.html`) and **Strategies and ideas: what tested well** (`site/strategies.html`). The home page opens with those two entry points only, the page header of every page links both parts, creator pages and strategy pages cross-link in both directions, and Part 2 groups tested strategies by family (`config/strategy_families.yaml`; 83 families have a tested strategy) and shows the engine block fields per family. See `docs/site.md`. No rule, spec, fee, cost, threshold or cap changed, and no backtest ran for this split; all result numbers below are unchanged.

## Futures tick, noise-band rearm and Whitman triage pass (2027-01-01): 429 specs = 195 done, 2 no signal, 232 blocked

**Fix 1, futures tick metadata.** New `src/backtest/instruments.py` table: NQ 0.25 points / $5.00 tick / $20 point, ES 0.25 / $12.50 / $50, MNQ 0.25 / $0.50 / $2, MES 0.25 / $1.25 / $5; GLD ETF and equities 0.01 / $0.01. Stored plain `ES` is Eversource Energy stock and stored plain `CL` is Colgate-Palmolive stock; continuous futures (`NQ`, `NQ=F`, `ES=F`, `CL=F`, `YM=F`, `MNQ=F`, `MES=F`, `GC=F`, `SI=F` and the other `=F` roots) resolve to real contract metadata. The symbol-label audit above later corrected the 2 CL and 1 ES specs from those wrong stock labels. Spec validation now defaults `tick_size` and `tick_value`, rejects non-positive values, and carries both fields into results and the engine context (`tick_value`, `point_value`); adverse slippage uses the real tick size. Reran all 4 done specs whose source/channel labels them futures at 5 bp and 2 bp: **2 changed** (`0ad0489a1d882c31` NQ 5m, `9de8c230f77bfd60` NQ 1d), **2 unchanged** (`0ab8021fcb04eb4d`, `45e03c54e4d4f62c` CL 1d; stored `CL` is Colgate-Palmolive equity data, tick 0.01 unchanged). GLD 9 done specs are ETF tick 0.01 (unchanged). No threshold, band, cap or fee rule changed.

| Spec | Cost | Old PF | New PF | Old return | New return | Old max DD | New max DD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `0ad0489a1d882c31` NQ 5m (+ rearm) | 5 bp | 1.4879 | 1.4781 | 1.415% | 1.394% | 2.062% | 2.068% |
| `0ad0489a1d882c31` NQ 5m (+ rearm) | 2 bp | 1.8872 | 1.8730 | 2.146% | 2.125% | 1.885% | 1.890% |
| `9de8c230f77bfd60` NQ 1d | 5 bp | 0.3936 | 0.3828 | -25.160% | -25.881% | 26.986% | 27.686% |
| `9de8c230f77bfd60` NQ 1d | 2 bp | 0.4342 | 0.4219 | -22.347% | -23.101% | 24.261% | 24.991% |

Trades stayed 12 for NQ 5m and 78 for NQ 1d.

**Fix 2, general rearm rule.** Added top-level spec block `rearm: {trigger: noise_band_inside, reset_on_new_session: true}`: one position at a time; after a position opens the setup is unarmed; while flat and unarmed later qualifying signals are skipped (`skipped_rearm`), until a bar closes inside the noise band or the first bar of a new NYSE session rearms it. Tested in `tests/test_backtest_rearm.py` (validation, old 3 trades vs new 2, `skipped_rearm == 1`, session reset mask) and applied to `specs/0ad0489a1d882c31.yaml`. On the stored 5m sample rearm skipped 0 signals (no later same-day qualifying signal before an inside close); the old vs new difference above is entirely the NQ 0.25-point tick fix (rearm-only result is byte-identical in trades/PF/return to the new run).

**Fix 3, 6 testable Whitman Trading claims.** Triage in `specs/` and rule cards: 1 ready + 5 blocked (within the normal 8/channel and 40/batch caps). Ready `2d875f4789aa124c` is the Donchian 20/20 rule from the stored post (close above prior 20-day high -> buy next open; close below prior 20-day low -> sell next open; long only, no stop, no target) on the repo default SPY daily proxy (the source 20-stock list is not stored; the record's BTC asset was a context artifact and the post excludes Bitcoin). New `prev_low_exit` block in `tests/test_backtest_donchian.py`. Result: **39 trades, PF 2.7590 at 5 bp / 2.8448 at 2 bp, return 117.21% / 122.30%, max DD 14.16% / 14.01%, random pctl 39.0%; counted, passes both costs, but random median 142.32% and SPY buy-and-hold 288.83% both beat it**. Blocked (blocker rule): `2c17b7a89f8ed380` oversold bounce, `510c713562a21104` duplicate oversold Q&A, `2ca45b3143b693a1` gap-down bounce (all missing numeric RSI/volume thresholds and 503-stock five-lowest-RSI scan), `c9a1ebcb3045e4bb` duplicate Donchian comparison quote, `fee8ae8a0b51d4f0` order block (quote is examples; faithful rule needs new swing-high/retest/block-low/3R blocks). No thresholds guessed.

**New totals.** Summary **429 specs = 195 done / 2 no_signal / 232 blocked**; results index 429 rows; scorecards **24 channels (18 gray / 6 black both costs, 0 red), 133 counted rules, 96,656 trades, N=195; passes 56 at 5 bp / 68 at 2 bp / 56 both** (Whitman Trading gray, 1 counted rule / 39 trades / 1 pass both); rule cards **16,841 files**, index **16,839 = 195 done / 0 ready-pending / 231 blocked / 2 no signal / 16,411 card only**; strategy families **429 -> 110 (106 rule + 4 blocked), 61 free variables**; what-survives **133 rules, 56 pass both, 123 distinct (50 both)**; evidence gaps **428 rule cards, 133 counted, 231 blocked cards, 232 blocked specs (1 without card), 41 tracked channels (7 main / 34 too little), 10 work steps (17/11/8/6/5/3/1/1/1/1), biggest group 50/50**; forward bands 26 channels; creator ranking **41 channels (7 main, 34 too little; labels 0 red / 35 gray / 6 black)**; site **17,860 pages** (Part 1 45 / Part 2 16,954; 41 channels, 133 tested claims, 96,656 trades, 16,841 rule cards). Full pytest and `scripts/validate.py --samples` green; no paid spend, login or new data download.

## Noise-band written rule pass (2027-01-01): 423 specs = 194 done, 2 no signal, 227 blocked; 1 new spec run, 12 trades (not counted)

**Part A, new sources and whitmantrading fetch.** Added 4 discovery candidates to `data/youtube/candidates.yaml` with short notes (no promotion to `channels.yaml`, no `scan` switch changed): YouTube `@ChartTrials` (puts popular strategies on trial; no free blog), YouTube `@wisequant` (links to paid lab.wisequant.app; tests noise-band rules on NQ/ES/YM/RTY), blog `kestutisbalciunas.com/trading-strategies` (free TradingView scripts and 100+ trade tests), blog `whitmantrading.com/research/strategy-tests` (rule strategy-test pages with exact settings and trade counts). Added candidate blog source `web-whitmantrading` in `data/youtube/sources.yaml` and fetched with the existing helper: **32 of 32 strategy-test pages listed in the sitemap stored** (217,691 chars; the public page lists 34 tests) under `data/blog/whitmantrading/`; `parse_sitemap` now strips leading whitespace/BOM (new test). Extraction created **300 claims = 6 testable / 127 partly / 167 not**; the extractor pruned one stale XTrader post claim `23c732a5db5d1792`, so the claims store went **16,530 -> 16,829** (+299 net): **867 testable / 7,582 partly / 8,380 not**; written-post claims **8,673**, video claims unchanged 8,156. No whitmantrading spec was generated.

**Part B, Darthh/NasdaqBacktests noise-band rule.** New spec `specs/0ad0489a1d882c31.yaml` transcribes the published rule (Zarattini, Aziz and Barbon 2024) on the stored NQ **5m** series (`data/intraday/interval=5m/symbol=NQ/part.parquet`; 11,013 bars, 2026-11-01..2026-12-31; 39 full XNYS sessions plus 2 early closes excluded from the noise history; first 14 full sessions warm up, 25 tradable). `rule_source: mixed`: every rule value is quoted, and every default chosen by the repo engine is recorded in `interpretation: default`, the `defaults` map and 12 notes (EMA SMA seed, next-bar-open entry fill, causal 14-full-session band, trailing update at completed bars, 15:55 bar-open exit, omitted source rearm rule, repo 1% risk / 10,000 equity / 1 tick = 0.01 cost convention vs NQ tick 0.25). New small general engine features (no threshold, band, cap or cost changed), covered by 7 tests in `tests/test_backtest_noise_band_rule.py`: `efficiency_ratio`, `noise_band` (XNYS calendar-aware, early closes excluded), `entry_time_window`, `breakout.require_cross: false`, `atr_trail` stop (2 x ATR14 initial, 3.5 x current ATR14 tighten-only), and `time_of_day_exit.execution: open`.

| Cost (fee per side) | Trades | PF | Return | Max drawdown | Random percentile | Counted? |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 5 bp + 1 tick (headline) | 12 | 1.4879 | 1.415% | 2.062% | 85.5% | No: 12 < 20 trades |
| 2 bp + 1 tick (optimistic) | 12 | 1.8872 | 2.146% | 1.885% | 85.5% | No: 12 < 20 trades |

44 signals (28 long / 16 short) produced 12 trades, win rate 33.33%, expectancy -0.05R, first trade 2026-11-20; exits were stop_loss, atr_trail_stop (2) and time_of_day_exit. The result is **not counted** (`fewer_than_20_trades`), so no counted rule, trade count, channel score or pass total changed; N moved 193 -> 194 because N counts done specs.

### Summary change

| Metric | Before | After |
| --- | ---: | ---: |
| Specs | 422 | 423 |
| Done | 193 | 194 |
| No signal | 2 | 2 |
| Blocked | 227 | 227 |
| Not run | 0 | 0 |
| Claims | 16,530 | 16,829 |
| Testable claims | 861 | 867 |
| Scorecard channels | 22 | 23 |
| Counted rules | 132 | 132 |
| Trades | 96,617 | 96,617 |
| N | 193 | 194 |
| Bands (5 bp / 2 bp) | 16 gray / 6 black / 0 red | 17 gray / 6 black / 0 red |
| Pass 5 bp / 2 bp / both | 55 / 67 / 55 | 55 / 67 / 55 |

The new `Darthh/NasdaqBacktests` scorecard row is gray at both costs (0 tested claims, 0 trades; one done spec below 20 trades). Forward bands remain 26 channels; creator ranking **40 channels** (7 main, 33 too little; labels 0 red / 34 gray / 6 black). Rebuilt outputs: rule cards **16,841 files**; index **16,839 cards = 194 done / 0 ready-pending / 226 blocked / 2 no signal / 16,417 card only**; strategy families **422 -> 423 specs, 108 -> 109 families (105 rule + 4 blocked), 61 free variables**; what-survives **132 rules, 55 pass both, 122 distinct (49 both)**; evidence gaps **422 rule cards, 132 counted, 226 blocked cards, 227 blocked specs (1 without card), 40 tracked channels (7 main / 33 too little), 10 work steps (channel counts 16/11/8/5/5/3/1/1/1/1), biggest group 49/49**; site **17,847 pages** (was 17,541; Part 1 45 / Part 2 16,953; 41 channels, 132 tested claims, 96,617 trades, 16,841 rule cards). Docs updated: `docs/claims.md`, `docs/backtest-status.md`, `docs/blog-sources.md`, `docs/scoring.md`, `docs/creator-ranking.md`, `docs/evidence-gaps.md`, `docs/strategy-families.md`, `docs/strategies/index.md`, `TODO.md`, `MEMORY.md`. Tests updated for the new totals in `tests/test_evidence_gaps.py`, `tests/test_data_block_rerun.py`, `tests/test_claim_pool_pass.py`, `tests/test_creator_ranking.py`, `tests/test_strategy_families.py`, `tests/blog/test_blog.py`; new `tests/test_backtest_noise_band_rule.py`.

## 美投讲美股 free written-post pass (2027-01-01): 422 specs = 193 done, 2 no signal, 227 blocked; 2 new ready specs run, 6 blocked

Checked all **1,679 stored free 美投讲美股 written posts** (`data/blog/meitou/`: 466 `/whisper/` + 1,213 `/tofu/`) against the claims store by source id and URL: **0 already had claims, 0 already processed**. All 1,679 were extracted with the existing deterministic rule extractor through the new offline `scripts/claims/extract_meitou.py` (`source_type: blog`, strict sentence window, stored text only, URL/date/quote kept; no network, model, login, paid service or new extractor rule): **733 posts with claims, 946 zero claims, 1,796 claims created, 428 duplicate signatures skipped** = **0 testable / 1,106 partly / 690 not** (986 partly name the missing field; 6 one-field-short). `/whisper/`: 466 posts, 78 with claims, 92 claims = 0 / 52 / 40 (51 named); `/tofu/`: 1,213 posts, 655 with claims, 1,704 claims = 0 / 1,054 / 650 (935 named). Per-post table and shape table: `docs/claims-meitou.md`. Claims store **14,734 -> 16,530 = 861 testable / 7,455 partly / 8,214 not** across 33 channels; written-post claims 8,374 = 221 / 3,409 / 4,744; video claims unchanged 8,156 = 640 / 4,046 / 3,470. The channel keeps `scan: false`; its 1,679 processed keys are listed in `processed.json` `preserved_sources` and `src/claims/runner.py` preserves them on excluded-config runs (2 new tests in `tests/claims/test_meitou_claims.py`).

`match_blogs.py` checked 3,556 posts, found 20 pairs, 0 both testable (美投 matched 1); clusters rebuilt with the 14-day idea window: **450 clusters on 861 testable claims** (unchanged; 美投 has 0 testable claims, so it contributes 0 clusters). `make_specs.py` selected **8 waiting 投机实验室 clusters** from the existing queue (black-band per-channel cap 8, inside the 40-spec batch cap): **2 ready specs ran through `scripts/backtest/run.py`, 6 blocked with a dated `2027-01-01:` one-line reason and exact stored quote in the spec notes**; no 美投 spec exists because 美投 has no testable claim.

### New ready spec results (5 bp / 2 bp per side)

| Spec | Channel | Asset / timeframe / side | Rule and defaults | Trades | Return 5 bp / 2 bp | PF 5 bp / 2 bp | Max DD 5 bp / 2 bp | Random pctl | Counted? |
| --- | --- | --- | --- | ---: | --- | --- | --- | ---: | --- |
| `2451b597e3e2f822` | 投机实验室 | QQQ / 5m / long | generated `price_action` `close_beyond_range` entry, `signal_bar_extreme` stop, 2R target (plain defaults in basis; `rule_source: mixed`) | 1,742 | -87.67% / -64.92% | 0.4283 / 0.6508 | 87.87% / 66.30% | 3.5% | Yes (>=20 trades) |
| `b197b088eb6d3014` | 投机实验室 | GLD / 15m / long | generated 20-bar `breakout` high entry, `signal_bar_extreme` stop, 2R target (plain defaults in basis; `rule_source: mixed`) | 2,346 | -90.51% / -61.26% | 0.5566 / 0.7911 | 90.94% / 64.32% | 46.0% | Yes (>=20 trades) |

### New blocked specs (6)

| New spec | Channel | Blocker | Exact dated one-line reason |
| --- | --- | --- | --- |
| `c38779b75e6431b3` | 投机实验室 | indicator | 2027-01-01: Rule needs indicator(s) the existing backtest engine does not support: MA. |
| `12db3a92b4b0e410` | 投机实验室 | rule | 2027-01-01: Asset or timeframe is missing from the rule, so no market data can be selected. |
| `72568017ad13035e` | 投机实验室 | rule | 2027-01-01: No existing backtest stop block matches the claim stop rule (percentage / no indicator). |
| `8108a2bd8c1ae68f` | 投机实验室 | data | 2027-01-01: No stored '1m' data for NQ; the engine has no intraday series for this asset. |
| `1ed16eea02722981` | 投机实验室 | indicator | 2027-01-01: Rule needs indicator(s) the existing backtest engine does not support: VWAP. |
| `07edb3c6c8cabc84` | 投机实验室 | indicator | 2027-01-01: Rule needs indicator(s) the existing backtest engine does not support: VWAP. |

Each blocked spec note carries `Blocked 2027-01-01. Exact stored quote: ...` copied from its claim's stored quote. No existing blocked spec file, threshold, band, cap, cost, scan switch or protected path changed.

### Summary change

| Metric | Before | After |
| --- | ---: | ---: |
| Specs | 414 | 422 |
| Done | 191 | 193 |
| No signal | 2 | 2 |
| Blocked | 221 | 227 |
| Not run | 0 | 0 |
| Claims | 14,734 | 16,530 |
| Testable claims | 861 | 861 |
| Scorecard channels | 22 | 22 |
| Counted rules | 130 | 132 |
| Trades | 92,529 | 96,617 |
| N | 191 | 193 |
| Bands (5 bp / 2 bp) | 16 gray / 6 black / 0 red | 16 gray / 6 black / 0 red |
| Pass 5 bp / 2 bp / both | 55 / 67 / 55 | 55 / 67 / 55 |
| 投机实验室 counted / trades | 31 / 28,455 | 33 / 32,543 |

Both new results are counted (>=20 trades) and fail at both costs; `投机实验室` stays black at both cost levels (winning claims 12 at 5 bp / 14 at 2 bp unchanged). Forward bands remain 26 channels; creator ranking remains 39 channels (labels 0 red / 33 gray / 6 black). Rebuilt outputs: rule cards **16,540 files** (16,530 claim cards; 1,796 written on the extraction pass, 8 updated, index **16,538 cards = 193 done / 0 ready-pending / 226 blocked / 2 no signal / 16,117 card only**); `data/backtest/results_index.parquet` rebuilt (422 rows); strategy families **422 -> 108 families (104 rule + 4 blocked), 61 free variables**; what-survives **132 rules, 55 pass both, 122 distinct (49 both)**; evidence gaps **421 rule cards, 132 counted, 226 blocked cards, 227 blocked specs (1 without card), biggest group 49/49 missing engine block or indicator, 10 work steps**; site **17,541 pages** (was 15,727; Part 1 43 / Part 2 16,651; 39 channels, 132 tested claims, 96,617 trades, 16,540 rule cards). Docs updated: `docs/claims.md`, `docs/claims-meitou.md`, `docs/scoring.md`, `docs/evidence-gaps.md`, `docs/strategy-families.md`, `docs/strategies/index.md`, `docs/backtest-status.md`, `TODO.md`, `MEMORY.md`. Tests updated for the new totals in `tests/test_evidence_gaps.py`, `tests/test_data_block_rerun.py`, `tests/test_claim_pool_pass.py`, `tests/test_strategy_families.py`; 2 new tests in `tests/claims/test_meitou_claims.py`.

## Transcript extraction pass (2027-01-01): 414 specs = 191 done, 2 no signal, 221 blocked; 10 new specs all blocked

The incremental rule extractor processed 88 stored transcripts (449 already processed, 2 empty skipped) and added **698 claims** (7 testable, 455 partly, 236 not): **14,734 claims = 861 testable / 6,349 partly / 7,524 not** (before 14,036 = 854 / 5,894 / 7,288). `build_clusters.py --idea-window-days 14` rebuilt **450 clusters on 861 testable claims** (was 443 on 854).

`scripts/backtest/make_specs.py` created **10 new specs** (inside the 40-spec batch cap): **10 blocked (9 rule, 1 data), 0 ready, 0 no signal; no backtest ran by this pass**. Two auto-ready specs were reviewed and hand-blocked with exact stored quotes: `1005d2264e55746c` and `fe0a406f1e5cf480`. `data/backtest/summary.json` (rebased over `91b6fe25a`): **414 specs = 191 done / 2 no_signal / 221 blocked / 0 not_run** (404 = 191 / 2 / 211 / 0 before the 10 blocked specs).

| New spec | Channel | Blocker | Why blocked |
| --- | --- | --- | --- |
| `770726ef600ab7de` | 老冯交易 \| Laofeng Trading | rule | direction missing |
| `67703e1488e21e18` | 投机实验室 | rule | unanchored % target |
| `3951d81c4139ea9f` | 投机实验室 | rule | no matching exit |
| `073862ac87b03bd5` | 投机实验室 | rule | no matching exit |
| `25df7b25bb46ab8f` | 投机实验室 | rule | asset/timeframe missing |
| `1005d2264e55746c` | 投机实验室 | rule | hand-blocked: no MACD parameters or target in quote |
| `68f90c5f22b0ea5f` | 投机实验室 | rule | asset/timeframe missing |
| `876c5be355ad8a9e` | 投机实验室 | rule | asset/timeframe missing |
| `fe0a406f1e5cf480` | 投机实验室 | rule | hand-blocked: stop sentence as entry, side conflict, discretionary target |
| `d4c4f5cf5a775553` | 罗尼交易指南 | data | no stored GLD 4h series |

Scorecards: **22 channels, 16 gray / 6 black at both costs, 130 counted rules, 92,529 trades, N = 191; passes 55 at 5 bp / 67 at 2 bp / 55 both** (merged with `91b6fe25a`; this pass added only the gray `老冯交易 | Laofeng Trading` row and changed no score or band). What-survives: **130 rules, 55 pass both, 120 distinct (49 both)**. Site: **15,727 pages**.

## Blocked-spec sort and free-series unblock (2027-01-01): 404 specs = 191 done, 2 no signal, 211 blocked; 1 spec unblocked

All **212** blocked specs were sorted against stored free data and existing engine blocks. **1 spec moved to ready and ran** (`9de8c230f77bfd60`); **211 stay blocked**, each with a plain one-line reason dated `2027-01-01:` that names the real missing field, block or dataset. No default, threshold, cost, cap, `scan:` switch or engine block was changed; no paid API, login, new secret or Apify was used; `data/youtube/`, `data/claims/`, `docs/strategies/` and `site/` were not touched.

- Group (a), unblockable from stored data or an existing engine feature: **1 spec** — `9de8c230f77bfd60` (投机实验室, NQ 1d short, MACD triple divergence). Stored NQ daily bars (`data/daily/ticker=NQ`, 6,636 rows, 2000-09-18..2026-12-30) already cover the window, and the engine already has `macd_triple_divergence`. It keeps the stated MACD 12/26/9 parameters, `confirmation_bars` 2, `signal_bar_extreme` stop and 2R target, matching the four ready QQQ cards from the same video (`36b0616e442cdbe1`, `a705487a122f33fb`, `e51a061daccde2a2`, `03f9535c9f3f7d33`).
- Group (b), stays blocked: **211 specs** — the claim lacks a field, needs an options/order-flow/two-position feature, or needs an engine block under no existing name. No blocked spec got invented values, partial-claim fields or defaulted thresholds. `blocker` and `needed_data` were corrected to match the current reason; **11** blocked specs retain explicit `needed_data` and all 211 reasons start `2027-01-01:` and fit on one line.

### Summary change

| Metric | Before | After |
| --- | ---: | ---: |
| Specs | 404 | 404 |
| Done | 190 | 191 |
| No signal | 2 | 2 |
| Blocked | 212 | 211 |
| Not run | 0 | 0 |
| Blocked reason `rule` / `data` / `both` / `indicator` | 177 / 14 / 9 / 12 | 192 / 1 / 10 / 8 |
| Blocked specs with dated one-line reason | 0 | 211 |

### Unblocked spec result (5 bp / 2 bp per side)

| Spec | Channel | Asset / timeframe / side | Rule and defaults | Trades | Return 5 bp / 2 bp | PF 5 bp / 2 bp | Max DD 5 bp / 2 bp | Random pctl | Counted? |
| --- | --- | --- | --- | ---: | --- | --- | --- | ---: | --- |
| `9de8c230f77bfd60` | 投机实验室 | NQ / 1d / short | `macd_triple_divergence` MACD 12/26/9, `confirmation_bars` 2; `signal_bar_extreme` stop; `r_ladder` 2R (fraction 1.0); `next_open` fill | 78 | -25.16% / -22.35% | 0.3936 / 0.4342 | 26.99% / 24.26% | 15.5% | Yes (>=20 trades) |

### Scorecard and rebuilt outputs

| Metric | Before | After |
| --- | ---: | ---: |
| Scorecard channels | 21 | 21 |
| Counted rules | 129 | 130 |
| Counted trades | 92,451 | 92,529 |
| Multiple-testing N | 190 | 191 |
| Passes at 5 bp / 2 bp / both | 55 / 67 / 55 | 55 / 67 / 55 |
| Band counts at both costs (gray / black / red) | 15 / 6 / 0 | 15 / 6 / 0 |

`投机实验室`: tested claims **30 -> 31**, total trades **28,377 -> 28,455**, counted rules **30 -> 31**; score **0.00 black** at both costs (unchanged), winning claims **12 -> 12** at 5 bp / **14 -> 14** at 2 bp. No other channel moved.

| Channel | Counted before -> after | Trades before -> after | Score 5 bp before -> after | Band 5 bp | Score 2 bp before -> after | Band 2 bp |
| --- | ---: | ---: | --- | --- | --- | --- |
| 投机实验室 | 30 -> 31 | 28,377 -> 28,455 | 0.00 -> 0.00 | black -> black | 0.00 -> 0.00 | black -> black |

- Results index: **404 rows**; `data/backtest/summary.json` and `data/backtest/summary.md` rebuilt.
- Scorecards: **21 channels, 130 counted rules, 92,529 trades, N = 191**, passes **55 at 5 bp / 67 at 2 bp / 55 both**; forward bands: **26 channels**; what-survives: **130 rules**, **55 pass both**, **120 distinct (49 pass both)**.
- Evidence gaps rebuilt: **403** rule cards, **130** counted rules, **210** blocked rule cards, **211** blocked specs, **1** blocked spec without a card. Current blocked-reason groups:

| Reason group | Specs | Cards |
| --- | ---: | ---: |
| Missing engine block or indicator definition | 44 | 44 |
| Mechanical rule missing a numeric threshold, period, stop or target | 28 | 28 |
| Needs paid data | 28 | 28 |
| No executable entry action | 26 | 25 |
| Ambiguous timeframe | 21 | 21 |
| Discretionary commentary, narrative, summary or portfolio example | 19 | 19 |
| Missing executable exit or target definition | 17 | 17 |
| Missing scan-universe policy fields | 9 | 9 |
| Stored data plus engine/rule value both missing | 8 | 8 |
| Missing asset or direction | 7 | 7 |
| No stored price data | 3 | 3 |
| Buy-and-hold exit convention | 1 | 1 |
| **Total** | **211** | **210** |

- Strategy families rebuilt: **404 specs -> 106 families (102 rule + 4 blocked), 58 free variables**.
- Tests: **2 new tests** (`9de8...` keeps MACD 12/26/9, `confirmation_bars` 2, 2R, NQ 1d short; `4207323825924254` stays blocked with its dated reason and `needed_data`) plus updated hardcoded count assertions. `docs/strategies/index.md` keeps its old `Total cards: 14044 (190 done, 0 ready/pending backtest, 211 blocked, 2 no signal, 13641 card only).` line because `docs/strategies/` was not touched.

## Numeric-rule default pass (2026-12-31): 366 specs = 155 done, 2 no signal, 209 blocked; 8 specs moved out of blocked

All **30** specs in the "Mechanical rule missing a numeric threshold, period, stop or target" group were reviewed against `src/backtest/defaults.py`, `docs/backtest-methods.md` and ready rule cards from the same creator or stored source. **8 specs moved to ready and ran**; **22 stay blocked** with a one-line reason that names the missing number, block or dataset. The rewrite logic is `scripts/backtest/apply_stated_defaults.py`: it writes the ready specs, rewrites the 22 blocked reasons and writes their blocked rule cards. Every choice is recorded in the spec's `defaults` map (`interpretation: default`), block `basis` and `notes`, and each rule card shows it under `## Ambiguity`. No fee, cost, cap, threshold, engine block or data file changed; no paid spend; `src/marketdb/`, `docs/equity-backtest.md`, `data/litmustrade/`, `docs/litmustrade-cross-check.md` and `data/forward` were not touched.

- `data/backtest/summary.json`: **366 specs = 155 done, 2 no signal, 209 blocked, 0 not run** (before: 147 done, 2 no signal, 217 blocked, 0 not run). Results index: **366 rows / 29,526 bytes** (zstd 17).
- Multiple-testing attempts N = **155** (before 147). Counted claims **99** (before 92); counted trades **79,302** (before 76,515). Median counted-claim profit factor / total return: **0.854 / -13.57%** at 5 bp per side and **0.968 / -2.14%** at 2 bp per side. Band counts stay **6 black / 6 gray / 0 red** at both cost levels; only scores moved (below).
- Rule cards: **266** = 155 done, 109 blocked, 2 no signal, 0 ready/pending (before 236 = 147 done, 87 blocked, 2 no signal). 257 cards are on testable claims; 9 are on claims with no current testable index row.
- Runner: the 7 claims with a claim record ran through the normal `scripts/incremental/run_batch.py`; `9d27f260b2d41899` has no claim record in `data/claims/index.jsonl`, so it ran through `scripts/backtest/run.py` on the same engine after its rule card was written. Both use `backtest.runner.build_result`, the same 200 random runs and seed 20261229, and store both 5 bp and 2 bp per side.
- Next normal batch run is a no-op: `pending_before` 0; it skips 41 `already_done`, 114 `already_has_result`, 208 `already_blocked`, 2 `already_no_signal` and 465 `missing_rule_card`.

### Specs moved out of blocked (5 bp / 2 bp per side)

| Spec | Channel | Asset / timeframe / side | Stated rule and source of default | Trades | Return 5 bp / 2 bp | PF 5 bp / 2 bp | Random pctl | Counted? |
| --- | --- | --- | --- | ---: | --- | --- | ---: | --- |
| `1a738d761dc090f6` | Quantified Strategies | SPY / 1d / long | Study 9: buy a downward SMA cross, exit after a fixed hold. `ma_cross` SMA 50/200 bearish (50/200 spec default used by ready `3ace55e26575b86a` and `da08cc56fd3b8ff1`); `time_exit` 5 bars (`DEFAULT_HOLD_BARS=5`); `signal_bar_extreme` stop; `next_open` fill. | 15 | 7.55% / 8.28% | 1.923 / 2.059 | 89.0% | No — 15 trades (<20 minimum) |
| `77c49dd516ddb9d9` | PyQuant News | MSFT / 1d / long | Short/long SMA cross with reverse-cross exit. `ma_cross` SMA 50/200 bullish (same ready-PyQuant 50/200 default); `ma_cross_exit` SMA 50/200 bearish; `signal_bar_extreme` stop; `next_open` fill. | 24 | 208.92% / 211.98% | 8.360 / 8.803 | 69.0% | Yes |
| `f6f28751b9f7c62d` | Algomatic Trading Database | QQQ / 1d / long | Quoted 10-day momentum > 0 entry; `prev_high_exit` lookback 5 fills placeholder X from the same creator's stored follow-up article `f93db0285d7a22e1` and ready card `9d140ae408cb2c8f`; `position_sizing` fixed-risk 1% default (ATR sizing not implemented); `signal_bar_extreme` stop; `next_open` fill. | 434 | -25.96% / -10.76% | 0.804 / 0.919 | 57.0% | Yes |
| `8079c398e6e3c308` | Quantified Strategies | SPY / 1d / long | New high then pullback. `pullback_depth` lookback 20, `depth_pct` 3.0 (`PULLBACK_DEPTH_PCT=3.0`, 20-bar lookback as in ready `67fe9990807db390`); `time_exit` 5 bars (`DEFAULT_HOLD_BARS=5`); `signal_bar_extreme` stop; `next_open` fill. | 1045 | -69.11% / -46.10% | 0.787 / 0.878 | 6.0% | Yes |
| `248187a69d902636` | 投机实验室 | AMD / 1d / long | Same video and rule as ready `67fe9990807db390`: `pullback_depth` lookback 20 / 3.0, `price_vs_ma` SMA 20 above, `signal_bar_extreme` stop, `r_ladder` 4R (lower bound of the quoted 20-25% gain vs 5% stop). Asset AMD is stated by the claim. | 228 | 30.65% / 38.24% | 1.146 / 1.181 | 79.0% | Yes |
| `66fbcf8c11e589a2` | The Rumers | TSLA / 1d / long | Quoted buy-the-break = `price_action close_beyond_range`; quote stop below the low = `signal_bar_extreme`; quote target back to the high has no lookback, so `DEFAULT_TARGET_R=2.0`; `next_open` fill. | 437 | -9.35% / -1.38% | 0.966 / 0.995 | 17.0% | Yes |
| `962a2382a8d74440` | The Rumers | QQQ / 1h / short | Quoted: wait for one red candle and short below its low = `price_action close_beyond_range` with `prev_color: red`; stop slightly above = `signal_bar_extreme`; discretionary support-zone target = `DEFAULT_TARGET_R=2.0`; `next_open` fill. | 128 | -4.00% / 3.31% | 0.923 / 1.067 | 82.5% | Yes |
| `9d27f260b2d41899` | The Rumers | SPY / 1h / long | Quoted RSI <=30 buy and >=70 sell; RSI period 14 is the standard TradingView setting after the video says to leave the settings "as they are the standard way"; `rsi_threshold` / `rsi_exit` period 14; `signal_bar_extreme` stop; `next_open` fill. No ES futures 1h bars are stored (stored symbol ES is Eversource Energy stock), so `DEFAULT_ASSET=SPY` with the quoted 1h timeframe is used. | 491 | 32.93% / 77.30% | 1.177 / 1.423 | 96.5% | Yes (no claim record; result card/channel from spec) |

The 8 new specs total **2,802 trades** (2,787 counted; `1a738d761dc090f6` has 15 trades and is below the 20-trade minimum). Median across the 8 new specs: PF **1.056** / return **1.77%** at 5 bp per side; PF **1.124** / return **5.80%** at 2 bp per side. All 8 have `status: done`. The random-control percentiles are not evidence of an edge.

### 22 specs that stay blocked (one line each)

| Spec | Channel | Asset / timeframe | Reason it stays blocked |
| --- | --- | --- | --- |
| `0d1e7f02ea4e3a74` | The Rumers | YM / 5m | No engine block for VWAP distance in daily-ATR units (percent-only block); no ATR period; two targets in the text. |
| `0e1ebac63e564586` | Quantified Strategies | ES / 1d | Article gives only counts for the gap-down reversal; no gap size, entry time, stop or exit; no gap default. |
| `10c6937ce7652fcf` | Quantified Strategies | QQQ / 1d | No numeric gap-down threshold; first-hour rebound study names NQ futures, not QQQ daily. |
| `1964df721b64778a` | Quantified Strategies | TLT / 1d | No eligible weekday, IBS threshold, entry timing or previous-high lookback; no IBS-weekday default. |
| `34eea1e183ebc253` | 投机实验室 | QQQ / 1d | No stored earnings dates or PEAD block; box length, contractions, exit day, partial, trailing MA and move lookback all open. |
| `34886288fa24e0e4` | Quantified Strategies | SPY / 1d | No VIX breakout threshold or lookback; no VIX-breakout entry block; no VIX default. |
| `368b44bc7323a92d` | Quantified Strategies | QQQ / weekly | 52-week-high distance has no entry threshold, holding period, exit or rebalance rule. |
| `3752d7c70de0ed63` | Quantified Strategies | SPY / 1d | No VIX breakout threshold or lookback for the short signal; no VIX-breakout entry block. |
| `50d350904572417b` | Quantified Strategies | SPY / 1d | Excerpt contrasts buying above and below an average without choosing a rule, period, direction or exit. |
| `6bfc9527805424f0` | Algomatic Trading Database | GOLD / 1d | No Hull MA period; no three-consecutive-bullish-days exit block; MACD 12/26/9 and one-bar hook defaults cannot fill these. |
| `7c1be617e41ab824` | Quantified Strategies | SPY / 1d | Only the SPY afternoon-momentum study title; no entry trigger, distance threshold, average period or exit. |
| `7c65c9220b6d7f42` | The Rumers | RKLB / None | No numeric separation threshold or timeframe for the 9 EMA extension; no EMA-distance default. |
| `82b09a70151586df` | Quantified Strategies | BTC / 1d | No Bollinger period or width and no exit rule; no Bollinger default (block 20/2.0 are engine fallbacks, not documented claim defaults). |
| `9ff1a89390a267ad` | Quantified Strategies | GOLD / 1d | Two alternative SMA crosses with no chosen study, and no stored GOLD daily bars (only GLD). |
| `aabf672662394194` | Quantified Strategies | BTC-USD / 1d | No Bollinger period or width and no middle-average exit threshold; no Bollinger or middle-band default. |
| `b149452a848ff79c` | 投机实验室 | QQQ / 1d | Target "10% of the day's decline" is not anchored to entry; small-cap thresholds are not defined for QQQ. |
| `b20b3bed1dd401f8` | Quantified Strategies | SPY / 1d | No RSI lookback or oversold threshold ("sharply oversold"); no RSI period or threshold default. |
| `d107a6244f95cd06` | Quantified Strategies | BTC-USD / 1d | No Bollinger period or width and no recovery exit threshold; no Bollinger default. |
| `d66ee8fb44a53a92` | Quantified Strategies | BTC-USD / 1d | No Bollinger period or width and no recovery exit threshold; no Bollinger default. |
| `d984144ef4209d2f` | Quantified Strategies | SPY / 1d | No oversold threshold or recovery exit level for the 3-day RSI; no RSI threshold default. |
| `f3a68dbb70375802` | Quantified Strategies | SPY / 1d | 5-day RSI, 30 entry, 50 exit and 200-day filter stated, but the entry confirmation trigger is undefined. |
| `f7b257ac02d48bb2` | Quantified Strategies | BTC / 1d | 200-day trend filter stated, but no Turtle breakout lookback and no exit rule. |

Blocked rule cards for these 22 are written in `docs/strategies/<id>.md`. No default in `src/backtest/defaults.py` or ready card supplies the missing value. For `9ff1a89390a267ad` the missing GOLD daily dataset was also checked; for `9d27f260b2d41899` the missing ES futures 1h dataset was replaced by the documented SPY default, so it is unblocked above.

### Per-channel change: done specs, trades, score and band at 5 bp / 2 bp

`Done specs` and `done trades` count every done spec row; `counted` columns and `score`/`band` are the unchanged scorecard view.

| Channel | Done specs before -> after | Done trades before -> after | Counted claims before -> after | Counted trades before -> after | Score 5 bp before -> after | Band 5 bp before -> after | Score 2 bp before -> after | Band 2 bp before -> after |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Algomatic Trading Database | 5 -> 6 | 1,661 -> 2,095 | 4 -> 5 | 1,288 -> 1,722 | 12.39 -> 13.67 | black -> black | 20.44 -> 22.02 | black -> black |
| Financial Wisdom | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | — -> — | gray -> gray | — -> — | gray -> gray |
| HangukQuant Research | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | — -> — | gray -> gray | — -> — | gray -> gray |
| PyQuant News | 24 -> 25 | 8,200 -> 8,224 | 8 -> 9 | 3,510 -> 3,534 | 15.40 -> 15.38 | black -> black | 19.86 -> 19.82 | black -> black |
| Quantified Strategies | 64 -> 66 | 52,147 -> 53,207 | 43 -> 44 | 39,712 -> 40,757 | 0.00 -> 0.00 | black -> black | 0.14 -> 0.06 | black -> black |
| The Algorithmic Advantage | 2 -> 2 | 207 -> 207 | 1 -> 1 | 196 -> 196 | 58.13 -> 58.13 | gray -> gray | 60.56 -> 60.56 | gray -> gray |
| The Inner Circle Trader | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | — -> — | gray -> gray | — -> — | gray -> gray |
| The Rumers | 10 -> 13 | 3,268 -> 4,324 | 5 -> 8 | 1,459 -> 2,515 | 1.31 -> 9.63 | black -> black | 9.89 -> 17.15 | black -> black |
| Trade with Pat | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | — -> — | gray -> gray | — -> — | gray -> gray |
| 已泰 | 1 -> 1 | 454 -> 454 | 1 -> 1 | 454 -> 454 | 48.51 -> 48.51 | gray -> gray | 55.94 -> 55.94 | gray -> gray |
| 投机实验室 | 37 -> 38 | 32,836 -> 33,064 | 27 -> 28 | 27,543 -> 27,771 | 0.00 -> 0.00 | black -> black | 0.00 -> 0.00 | black -> black |
| 罗尼交易指南 | 4 -> 4 | 2,364 -> 2,364 | 3 -> 3 | 2,353 -> 2,353 | 6.95 -> 6.95 | black -> black | 9.17 -> 9.17 | black -> black |
| **Total** | **147 -> 155** | **101,137 -> 103,939** | **92 -> 99** | **76,515 -> 79,302** | | **6 black / 6 gray / 0 red -> 6 black / 6 gray / 0 red** | | **6 black / 6 gray / 0 red -> 6 black / 6 gray / 0 red** |

**No band or red/black label changed at 5 bp or 2 bp.** Score changes come from the new counted rows and from multiple-testing N rising 147 -> 155. `9d27f260b2d41899` has no claim record; its result carries channel The Rumers from its spec and is counted as a The Rumers row in the scorecard view.

**Note on the older blocked-spec table below:** the 12-30 tables are historical. The current total is 209 blocked specs: 22 from the numeric-rule group above plus 187 from the earlier groups. The 22 remaining numeric-rule specs were not re-grouped into other groups.

## Second blocked-spec review (2026-12-30): 245 specs = 113 done, 2 no signal, 130 blocked; 5 specs moved out of blocked

All **135** specs that were blocked at the start of this pass were reviewed again. **5 specs moved to ready and ran** (`da08cc56fd3b8ff1`, `87b1d8fd9b58ec79`, `58ab545adf0dfe81`, `b6303b2784f99fa5`, `22b65b03c9dadd2f`); **130 stay blocked**. Every moved spec is a same-source or same-cluster duplicate of a rule already in the repo: it copies the ready spec's existing blocks, exits and documented defaults and adds no new engine block, default constant, threshold or guessed price level. No data file changed and no paid data or spend was used. `data/forward`, `src/forward`, `docs/forward-returns.md`, `src/claims` and `data/youtube` were not touched; no cap, threshold, cost setting or band definition changed. `data/backtest/summary.json`: **245 specs = 113 done, 2 no signal, 130 blocked, 0 not run**. Results index: **245 rows / 25,060 bytes** (zstd 17). Multiple-testing attempts N = **113** (all done rows, including duplicates and the below-20-trade row).

### Start-of-pass 135 blocked specs grouped by reason

Counts include all 135 specs that were blocked before this review (moved specs are the first row; the remaining rows sum to 130). Each remaining spec's exact missing value or block is in its `blocked_reason`; stale reasons on `248187a69d902636`, `34eea1e183ebc253`, `8b93d7c58e3d741d`, `e7ae0bab3518585e`, `fb8c15a17904ee0f`, `977cced420f866c0`, `4786d6ed9a74a9e4`, `4a2d64586f793f45`, `7505c4d8eb0901e0`, `1685cf36fe43c450`, `6e4d703c654981c1`, `075f5b1c6a06b2ba` and `8cc20ee4a5e2223e` were corrected to name the actual missing number or block.

| Reason group | Specs | Repo alone / owner value / data |
| --- | ---: | --- |
| Same-source or same-cluster rule already tested (duplicate) | 5 | **Repo alone: YES** — copied exact existing blocks/defaults from the ready twin and moved to done this pass. |
| Mechanical rule missing a numeric threshold, period, stop or target | 30 | **Needs owner value:** the claim does not state a number and no ready rule/default covers it; exact missing item is named in each spec. Not repo-alone, not data. |
| Missing engine block or indicator definition | 21 | **Not repo-alone:** needs new engine code/indicator definition (forbidden this pass); not data or an owner number. |
| Discretionary commentary, narrative, summary or portfolio example | 23 | **Needs owner value:** a concrete mechanical rule/entry and levels must be supplied or the spec stays blocked; no number exists in the claim. |
| Unknown ticker or missing asset/timeframe/direction | 15 | **Needs owner value:** exact ticker, timeframe and direction; `381dc039380965f2` also needs TSM intraday bars and `b1277aff0ab481be` also needs a named ETF plus older 1m history. |
| Missing scan-universe policy fields | 8 | **Needs owner values:** fixed stored watchlist/universe, rank or filter, `max_holdings` integer and rebalance schedule (some also need a numeric entry threshold). |
| Buy-and-hold exit convention | 1 | **Needs owner value:** choose hold-to-end-of-data, fixed N-bar hold or another exit for the buy-and-hold AAPL example; no exit/stop is stated. |
| Missing stored intraday/futures bars | 14 | **Needs data:** NQ 1h, NQ 5m, NQ 1d, ES 1h/15m, AAPL 15m, TSLA 5m, META 5m, GOLD 1h/15m and NVDA 4h are not stored. |
| Order-flow, options/GEX, Gamma, Level-2 or news/float data | 7 | **Needs data (some paid):** footprint/delta, value-area/POC, options GEX/Gamma, MenthorQ Gamma, Level-2/order-book or news/float data; the engine also lacks order-flow blocks. |
| Nasdaq-100 additions calendar and constituent bars | 5 | **Needs data:** per-row historical additions calendar with source plus daily bars for added/delisted constituents (Norgate, paid). |
| Missing weekly/FX data plus a rule/owner value | 2 | **Needs data and a rule/owner value:** BTC weekly bars/timeframes for `133d61d8098dad49`; EURAUD daily bars, timeframe and a limit-order block for `c1b5c8050ffccf71`. |
| Stored data plus engine/rule value both missing | 4 | **Needs data and an engine/period value:** ES 1h/RSI period (`12347f0f41fb8cd8`), NQ 1m after 2025-07-25 plus IFVG block (`2b30fb9c7de0d80a`), EURUSD 15m/30m plus OTE/Fib block (`4188bc31ba3ce08a`), NQ 1m/30s plus pivot/Fib block (`7c516c7303459e38`). |
| **Total** | **135** | |

#### Spec IDs in each group

- **Same-source or same-cluster rule already tested (5; unblocked this pass):** `da08cc56fd3b8ff1`, `87b1d8fd9b58ec79`, `58ab545adf0dfe81`, `b6303b2784f99fa5`, `22b65b03c9dadd2f`
- **Mechanical rule missing a numeric threshold, period, stop or target (30):** `0d1e7f02ea4e3a74`, `0e1ebac63e564586`, `10c6937ce7652fcf`, `1964df721b64778a`, `1a738d761dc090f6`, `248187a69d902636`, `34886288fa24e0e4`, `34eea1e183ebc253`, `368b44bc7323a92d`, `3752d7c70de0ed63`, `50d350904572417b`, `66fbcf8c11e589a2`, `6bfc9527805424f0`, `77c49dd516ddb9d9`, `7c1be617e41ab824`, `7c65c9220b6d7f42`, `8079c398e6e3c308`, `82b09a70151586df`, `962a2382a8d74440`, `9d27f260b2d41899`, `9ff1a89390a267ad`, `aabf672662394194`, `b149452a848ff79c`, `b20b3bed1dd401f8`, `d107a6244f95cd06`, `d66ee8fb44a53a92`, `d984144ef4209d2f`, `f3a68dbb70375802`, `f6f28751b9f7c62d`, `f7b257ac02d48bb2`
- **Missing engine block or indicator definition (21):** `1f7d5f1e9df4a0ff`, `3122c5dca91047d0`, `379ba5de8f0d8d81`, `39e71ecdd2371f00`, `4786d6ed9a74a9e4`, `4a2d64586f793f45`, `6048d8676eb68e39`, `6a22e371a10acab1`, `6e4d703c654981c1`, `7505c4d8eb0901e0`, `8b93d7c58e3d741d`, `977cced420f866c0`, `ab029c390a2674bd`, `adb89b74dde7ac7e`, `e6f037e942fc87b0`, `ea5f0ca4c3070e77`, `f23b2e4713493d16`, `fb8c15a17904ee0f`, `fcbcf704904da589`, `075f5b1c6a06b2ba`, `8cc20ee4a5e2223e`
- **Discretionary commentary, narrative, summary or portfolio example (23):** `0665fe0baeeda459`, `15a0e1be6d4ee4e7`, `1685cf36fe43c450`, `29701cf3e07336d8`, `4aead28691501412`, `4db51ce26cac1524`, `580589a7dfcb1b44`, `71a036839ceda9d3`, `775eef2485eeb021`, `7dd7a2e59fa9c354`, `7f0e337371e892c5`, `7fbcd28d7060e30e`, `828481f65ad47b1b`, `8bbb9c03af4f2f80`, `8e845fcbc489dd7e`, `8fa4366805a035b1`, `ad8736b53615f2f4`, `b6c033757dba3b7f`, `d81a435260975a9d`, `daf9ffa034ac3465`, `e7ae0bab3518585e`, `e94db514f94d59e6`, `f0d296ec90d2c781`
- **Unknown ticker or missing asset/timeframe/direction (15):** `0ad769c4e05ddc45`, `31c6b999cb9c567e`, `381dc039380965f2`, `3f4910ea6fc35ff9`, `48ea91169b62dd9a`, `6d22629753820372`, `8df7d38883a68b5d`, `9cf3bd72ebe969ea`, `aaa1f0e18e509eea`, `b1277aff0ab481be`, `ba1d93ebe1fd19db`, `c7ea89b2802ed2b8`, `cc1846b029c1f5b3`, `d5bd66e125fa8865`, `faeed49f5ecc3643`
- **Missing scan-universe policy fields (8):** `1ba34fb5609c1898`, `1d95ad66bb2012ee`, `1f79f64c794c7db5`, `62fabcf407558fbb`, `7265874122edaca4`, `b998bd3bfdc8412c`, `e8c8f701091ab197`, `eabf8a3475c19c76`
- **Buy-and-hold exit convention (1):** `55bcb5a8210b6a6d`
- **Missing stored intraday/futures bars (14):** `06c9dd802ffd914c`, `0dade134e3b77712`, `1d06f47299b8080d`, `3dac300833062768`, `4207323825924254`, `4d0bb112c0f237eb`, `553e07db42ba7fb1`, `6526f7ad1e5b84ea`, `6d2d37c2099ab0f1`, `843aff8604e1485e`, `8939411ec25d22be`, `9de8c230f77bfd60`, `c3533c6ccf4afa5a`, `f2eb96cd35bb62a1`
- **Order-flow, options/GEX, Gamma, Level-2 or news/float data (7):** `1476abb0f1665be8`, `16883c57d299fbed`, `69995e3a5f9e4241`, `8477b0908b514df5`, `a64118e0dd753009`, `c81acb0abd8f34c9`, `daa6bc9c8d34da4d`
- **Nasdaq-100 additions calendar and constituent bars (5):** `4780868ba7dbd38f`, `5f20080ff1a1c2b7`, `87b46f83d5bd132c`, `981f993b53252bfe`, `9ba4ba09b0d19c74`
- **Missing weekly/FX data plus a rule/owner value (2):** `133d61d8098dad49`, `c1b5c8050ffccf71`
- **Stored data plus engine/rule value both missing (4):** `12347f0f41fb8cd8`, `2b30fb9c7de0d80a`, `4188bc31ba3ce08a`, `7c516c7303459e38`

### Specs moved out of blocked (5 bp / 2 bp per side)

| Spec | Channel | Asset / timeframe / side | Rule used and source of values | Trades | Return 5 bp / 2 bp | PF 5 bp / 2 bp | Max DD 5 bp / 2 bp | Random pctl | Counted? |
| --- | --- | --- | --- | ---: | --- | --- | --- | ---: | --- |
| `da08cc56fd3b8ff1` | PyQuant News | AAPL / 1d / long | Duplicate of `99f40652e5f09068`; same stored Backtrader article code gives `short_period` 50 and `long_period` 200. Uses `ma_cross` 50/200 bullish, `ma_cross_exit` 50/200 bearish, and the ready spec's default `signal_bar_extreme` stop and `next_open` timing. | 13 | +466.04% / +469.21% | 16.385 / 17.279 | 28.48% / 28.20% | 78.5% | No — duplicate of `99f40652e5f09068`; also 13 trades (<20 minimum) |
| `87b1d8fd9b58ec79` | PyQuant News | TLT/SPY / 1d / both | Duplicate of `60ed419f58f29bf4`; same stored Fund flows article and existing owner-decided `pair_flip` schedule: long TLT/short SPY, open at close of the 7th-to-last trading day, close both on the first trading day of the new month, cash between legs (`opening_nth_last: 7`, `flat_between_legs: true`). | 293 | -54.27% / -45.48% | 0.676 / 0.737 | 58.10% / 50.32% | 53.0% | No — duplicate of `60ed419f58f29bf4` |
| `58ab545adf0dfe81` | Quantified Strategies | SPY / 5m / both | Duplicate of `709048237771f867`; same stored How To Trade Stocks In Play article: `opening_range_breakout` 1 bar, `session_end_exit`, `signal_bar_extreme_atr` ATR(14) x 1.0. The 14-period/1.0x ATR default comes from ready `709048237771f867`; the article gives no ATR lookback or multiplier. | 2,360 | -90.79% / -62.26% | 0.578 / 0.798 | 91.24% / 65.09% | 66.0% | Yes — counted copy of the `709048237771f867` pair (58ab is lexicographically earlier; `709048` is now marked duplicate) |
| `b6303b2784f99fa5` | 投机实验室 | BTC-USD / 5m / long | Duplicate of cluster representative `934503589fb9492a` in `cl_25032b08d19f`: same stored video and `pullback_depth` 288/48/3.0 plus SMA(50) `pullback`, `signal_bar_extreme` stop and `r_ladder` 2R; all values are copied from the ready cluster-rep spec. | 4,107 | -99.35% / -92.40% | 0.541 / 0.690 | 99.36% / 92.70% | 0.0% | No — duplicate of `934503589fb9492a` |
| `22b65b03c9dadd2f` | 投机实验室 | SPY / 1d / both | Duplicate of `6d2989961b8af214`; same stored Brando video price-action rule: `trendline` (3-bar pivots, 2 touches, 2% tolerance, 20-bar lookback), `signal_bar_extreme` stop, `swing_level` target (lookback 20, pivot 3); all values are copied from the ready spec. | 869 | -70.21% / -52.22% | 0.647 / 0.761 | 70.21% / 55.09% | 21.5% | Yes — counted copy of the `6d2989961b8af214` pair (22b65b is lexicographically earlier; `6d298996` is now marked duplicate) |

Focused tests in `tests/test_backtest_unblocked_specs.py` (8 tests total, 5 new) validate each moved spec and assert its executable signature (`source_url`, asset, venue, timeframe, side, timing, entry/exit/stop/target and defaults) equals its ready twin. No engine code changed. All 5 are duplicate rule tests; the scorecard dedup rule counts one row per test set, so counted claims stay 84 and counted trades stay 71,534. Counted-copy swaps keep the same trade count in each pair (`709048` -> `58ab` for Quantified Strategies; `6d298996` -> `22b65b` for 投机实验室). The random-control percentiles are not evidence of an edge; all returns in this batch are negative at both cost levels except the 13-trade AAPL duplicate, which is below the 20-trade minimum and not counted.

### Per-channel change: done specs, trades, score and band at 5 bp / 2 bp

`Done specs` and `done trades` count every done spec row including duplicates and the below-20-trade spec; `counted` columns and `score`/`band` are the unchanged scorecard view.

| Channel | Done specs before -> after | Done trades before -> after | Counted claims before -> after | Counted trades before -> after | Score 5 bp before -> after | Band 5 bp before -> after | Score 2 bp before -> after | Band 2 bp before -> after |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Algomatic Trading Database | 5 -> 5 | 1,661 -> 1,661 | 4 -> 4 | 1,288 -> 1,288 | 12.39 -> 12.39 | black -> black | 20.44 -> 20.44 | black -> black |
| Financial Wisdom | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | — -> — | gray -> gray | — -> — | gray -> gray |
| HangukQuant Research | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | — -> — | gray -> gray | — -> — | gray -> gray |
| PyQuant News | 14 -> 16 | 4,693 -> 4,999 | 8 -> 8 | 3,510 -> 3,510 | 21.53 -> 16.39 | black -> black | 26.00 -> 20.85 | black -> black |
| Quantified Strategies | 45 -> 46 | 36,947 -> 39,307 | 37 -> 37 | 34,842 -> 34,842 | 0.00 -> 0.00 | black -> black | 0.00 -> 0.00 | black -> black |
| The Algorithmic Advantage | 2 -> 2 | 207 -> 207 | 1 -> 1 | 196 -> 196 | 58.13 -> 58.13 | gray -> gray | 60.56 -> 60.56 | gray -> gray |
| The Inner Circle Trader | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | — -> — | gray -> gray | — -> — | gray -> gray |
| The Rumers | 7 -> 7 | 2,333 -> 2,333 | 5 -> 5 | 1,486 -> 1,486 | 11.39 -> 11.39 | black -> black | 20.00 -> 20.00 | black -> black |
| Trade with Pat | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | — -> — | gray -> gray | — -> — | gray -> gray |
| 已泰 | 1 -> 1 | 454 -> 454 | 1 -> 1 | 454 -> 454 | 48.51 -> 48.51 | gray -> gray | 55.94 -> 55.94 | gray -> gray |
| 投机实验室 | 30 -> 32 | 27,447 -> 32,423 | 25 -> 25 | 27,405 -> 27,405 | 0.00 -> 0.00 | black -> black | 0.00 -> 0.00 | black -> black |
| 罗尼交易指南 | 4 -> 4 | 2,364 -> 2,364 | 3 -> 3 | 2,353 -> 2,353 | 6.95 -> 6.95 | black -> black | 9.17 -> 9.17 | black -> black |
| **Total** | **108 -> 113** | **76,106 -> 83,748** | **84 -> 84** | **71,534 -> 71,534** | | **6 black / 6 gray / 0 red -> 6 black / 6 gray / 0 red** | | **6 black / 6 gray / 0 red -> 6 black / 6 gray / 0 red** |

**No band or red/black label changed at 5 bp or 2 bp.** Bands stay **6 black / 6 gray / 0 red** at both cost levels. PyQuant News stayed black but its score fell 21.53 -> 16.39 at 5 bp and 26.00 -> 20.85 at 2 bp: multiple-testing attempts N rose 108 -> 113 (every done row counts) and its duplicate-rule penalty rose 15 -> 20 for the two added duplicate rows; tested claims and counted trades did not change. All other channel scores and bands are unchanged. The previous section's total counted trades `61,534` was an arithmetic typo (the channel rows summed to 71,534 before and after this pass); the per-channel rows above are the current values.

### Owner decisions needed (one line each)

- **Scan universe (8 specs: `1ba34fb5609c1898`, `1d95ad66bb2012ee`, `1f79f64c794c7db5`, `62fabcf407558fbb`, `7265874122edaca4`, `b998bd3bfdc8412c`, `e8c8f701091ab197`, `eabf8a3475c19c76`):** give a fixed stored universe/watchlist, a rank or filter, an integer `max_holdings` and a rebalance schedule (`daily`, `weekly`, `monthly` or `every_n_bars` with N); some also need the quoted entry/stop threshold made numeric.
- **Buy-and-hold AAPL (`55bcb5a8210b6a6d`):** give the exit convention — hold to end of data, close after a fixed N bars, or another stated exit; no stop or exit exists in the claim.
- **Trade with Pat EURAUD (`c1b5c8050ffccf71`):** give the chart timeframe, decide whether to add stored EURAUD daily bars and a fixed-limit-order entry block, or keep it blocked.
- **Unknown ticker/timeframe/direction (15 specs, group row above):** give the exact ticker, timeframe and direction; `381dc039380965f2` also needs TSM intraday bars and `b1277aff0ab481be` also needs the unnamed ETF plus 1m history before 2026.
- **Missing numeric rule values (30 specs, group row above):** supply the exact number per claim; examples: RSI period for `9d27f260b2d41899`, Bollinger period/width/middle/exit for `82b09a70151586df`, `aabf672662394194`, `d107a6244f95cd06`, `d66ee8fb44a53a92`, SMA periods/hold for `77c49dd516ddb9d9`, `9ff1a89390a267ad`, `1a738d761dc090f6`, VIX breakout threshold/lookback for `34886288fa24e0e4`, `3752d7c70de0ed63`, TLT IBS threshold/weekday/timing/lookback for `1964df721b64778a`, PEAD box/contraction/exit/partial/MA values for `34eea1e183ebc253`, and sell method/exact R/partial fraction for `248187a69d902636`.
- **Missing engine block or indicator definition (21 specs):** decide whether to fund/build new blocks or indicators (for example RSI-divergence/4-Stochastic divergence, sneaky pivot, trade box, pitchfork, leader pivot, IFVG, bull-flag/SMT, parabolic VWAP, Vegas-tunnel band pullback, percentage stop plus 5m entry, Fibonacci-retracement entry); the quotes do not supply all parameters.
- **Discretionary/no mechanical rule (23 specs):** decide whether to leave blocked or supply a concrete entry/stop/target rule; these excerpts are commentary, narrative, summaries or examples with no mechanical rule to parameterize.
- **Missing exchange bars (14 specs):** decide whether to add NQ 1h, NQ 5m, NQ 1d, ES 1h/15m, AAPL 15m, TSLA 5m, META 5m, GOLD 1h/15m and NVDA 4h stored series.
- **Order-flow/options/Level-2 data (7 specs):** decide whether to buy/license footprint/delta, value-area/POC, options GEX/Gamma (MenthorQ), Level-2/order-book or news/float data; no paid data was bought.
- **Nasdaq-100 additions (5 specs):** decide whether to license Norgate's per-row historical additions calendar plus added/delisted constituent daily bars.
- **Weekly/FX and mixed data blockers (`133d61d8098dad49`, `c1b5c8050ffccf71`, `12347f0f41fb8cd8`, `2b30fb9c7de0d80a`, `4188bc31ba3ce08a`, `7c516c7303459e38`):** decide whether to add BTC weekly, EURAUD daily, ES 1h, NQ 1m after 2025-07-25/30s and EURUSD 15m/30m data, and accept the linked rule/period needs.
- **Nightly pace and caps unchanged:** the non-credible 8-per-night cap and credible-creator policy stay as they are; 167 waiting clusters (all 投机实验室, about 21 nightly runs at 8 per night) remain. The owner can decide whether to change pace or fund rule/data work separately.

## Blocked-pile reduction (2026-12-30): 245 specs = 108 done, 2 no signal, 135 blocked; 3 specs moved out of blocked (historical; superseded by the second review above)

The 138 blocked specs were reviewed once and grouped by one primary reason each. **3 specs moved to ready and ran** (`5cf193d69d7f4b2e`, `5b8a2bbde9a8f985`, `2b23a9779cc6bb15`); **135 stay blocked**. No engine block or new default constant was needed: all 3 use existing engine blocks and rules already stated in the stored source. No data, cap, threshold, band rule, dedup rule or cost constant changed; no paid spend; `src/claims` and `docs/claims.md` were not touched. `data/backtest/summary.json`: **245 specs = 108 done, 2 no signal, 135 blocked, 0 not run**. Results index: **245 rows / 24,944 bytes** (zstd 17); multiple-testing attempts N = **108**.

### Specs moved out of blocked (5 bp / 2 bp per side)

| Spec | Channel | Asset / timeframe / side | Rule used | Trades | Return 5 bp / 2 bp | PF 5 bp / 2 bp | Random pctl | Counted? |
| --- | --- | --- | --- | ---: | --- | --- | ---: | --- |
| `5cf193d69d7f4b2e` | 投机实验室 | BTC-USD / 1d / both | Outside bar + body >= 2x prior + close beyond prior extreme; prior-bar low/high stop + 0.2 * ATR(14); FPO exit; both sides. Same stored video rule as `4848ec3bd05ff6d4` (XRP) applied to BTC daily. | 48 | +4.75% / +7.81% | 1.272 / 1.509 | 70.0% | yes, new counted claim |
| `5b8a2bbde9a8f985` | 投机实验室 | BTC-USD / 1d / short | Short outside bar + body >= 2x prior + close above prior high; stop above outside-bar high + 1 * ATR(14); exit first daily close in profit. Same video as buy-any-day control `df5415f05762e4e7`. | 68 | +6.51% / +7.54% | 1.468 / 1.551 | 91.0% | yes, new counted claim |
| `2b23a9779cc6bb15` | Quantified Strategies | SPY / 1d / long | SPY daily range band + IBS < 0.3 long at close; exit close above yesterday high; default signal-bar stop. Same stored article and rule as `a007832cdf55d720`; duplicate key swaps which copy is counted (same 723 trades and metrics); `2b23a9779cc6bb15` is counted and `a007832cdf55d720` is now marked duplicate. | 723 | +22.46% / +88.84% | 1.075 / 1.267 | 99.0% | yes, duplicate pair with a007832cdf55d720 |

Focused tests added in `tests/test_backtest_unblocked_specs.py` (3 tests) check that each spec validates with the expected blocks and quoted parameters. No new engine block was added, so no new engine block test was needed. Random-control percentiles are 70.0% for `5cf193d69d7f4b2e` and 91.0% for `5b8a2bbde9a8f985`; both returns are positive, but neither adjusted percentile survives the multiple-testing count N = 108. `2b23a9779cc6bb15` is the same rule as `a007832cdf55d720`; the duplicate policy counts one row, so Quantified Strategies keeps 37 counted claims and 34,842 counted trades.

### Remaining 135 blocked specs grouped by one primary reason

| Reason group | Specs | One-line reason |
| --- | ---: | --- |
| Missing intraday or futures series | 19 | Stored repo lacks the needed NQ/ES/AAPL/TSLA/TSM/META/GOLD/EURUSD intraday bars or NQ daily futures bars. |
| Order-flow, options, Level-2 or news/float data | 7 | Repo has no order-flow footprint/delta, options GEX/Gamma, Level-2/order-book or news/float data. |
| Missing threshold, period or numeric stop/target detail | 37 | Quote omits a numeric trigger, period, lookback, stop distance, target/fraction or indicator definition needed to parameterize a block. |
| No-action or non-executable rule | 32 | Quote is commentary, hypothetical, tutorial/summary or discretionary prose with no mechanical buy/sell action or complete rule. |
| Unknown ticker or missing asset/timeframe | 14 | No single stored tradeable ticker, or no stated asset/timeframe, can select a dataset without guessing. |
| Missing engine block or pattern model | 11 | Rule needs an unimplemented block or model (sneaky pivot, trade box, pitchfork, leader pivot, IFVG, bull-flag/SMT, parabolic VWAP, order-block target, etc.). |
| Missing historical Nasdaq-100 additions calendar and constituent bars | 5 | No stored per-row additions calendar with source or daily bars for added/delisted constituents (Norgate data). |
| Missing scan-universe policy fields (owner decision) | 8 | Rule names a filter or watchlist but omits fixed universe/rank, max_holdings and rebalance schedule. |
| Missing stored daily/weekly/FX series | 2 | Stored daily/weekly/FX series needed by the stated claim is absent (BTC weekly, EURAUD daily). |
| Missing VIX or FOMC calendar | 0 | VIX daily/VIX3M and the checked-in FOMC calendar are stored; the two VIX-breakout specs remain blocked only for a missing breakout threshold/lookback (listed under missing threshold/period). |
| Missing two-position engine | 0 | `pair_flip` with optional flat-between-legs and `sequential_legs` are built; no remaining blocked spec needs a two-position engine. |
| **Total** | **135** | |

#### Spec IDs in each group

- **Missing intraday or futures series (19):** `1d06f47299b8080d`, `f2eb96cd35bb62a1`, `12347f0f41fb8cd8`, `c3533c6ccf4afa5a`, `8939411ec25d22be`, `4a2d64586f793f45`, `6d2d37c2099ab0f1`, `0dade134e3b77712`, `3dac300833062768`, `4207323825924254`, `6526f7ad1e5b84ea`, `381dc039380965f2`, `4188bc31ba3ce08a`, `553e07db42ba7fb1`, `7c516c7303459e38`, `843aff8604e1485e`, `9de8c230f77bfd60`, `4d0bb112c0f237eb`, `06c9dd802ffd914c`
- **Order-flow, options, Level-2 or news/float data (7):** `69995e3a5f9e4241`, `16883c57d299fbed`, `1476abb0f1665be8`, `8477b0908b514df5`, `a64118e0dd753009`, `c81acb0abd8f34c9`, `daa6bc9c8d34da4d`
- **Missing threshold, period or numeric stop/target detail (37):** `6048d8676eb68e39`, `ea5f0ca4c3070e77`, `6bfc9527805424f0`, `3122c5dca91047d0`, `ab029c390a2674bd`, `e6f037e942fc87b0`, `f6f28751b9f7c62d`, `77c49dd516ddb9d9`, `82b09a70151586df`, `f7b257ac02d48bb2`, `aabf672662394194`, `d107a6244f95cd06`, `d66ee8fb44a53a92`, `9ff1a89390a267ad`, `10c6937ce7652fcf`, `368b44bc7323a92d`, `1a738d761dc090f6`, `34886288fa24e0e4`, `3752d7c70de0ed63`, `50d350904572417b`, `58ab545adf0dfe81`, `8079c398e6e3c308`, `b20b3bed1dd401f8`, `d984144ef4209d2f`, `f3a68dbb70375802`, `1964df721b64778a`, `9d27f260b2d41899`, `962a2382a8d74440`, `7c65c9220b6d7f42`, `66fbcf8c11e589a2`, `0d1e7f02ea4e3a74`, `7505c4d8eb0901e0`, `8b93d7c58e3d741d`, `f23b2e4713493d16`, `34eea1e183ebc253`, `b149452a848ff79c`, `22b65b03c9dadd2f`
- **No-action or non-executable rule (32):** `8fa4366805a035b1`, `4db51ce26cac1524`, `fb8c15a17904ee0f`, `55bcb5a8210b6a6d`, `da08cc56fd3b8ff1`, `87b1d8fd9b58ec79`, `f0d296ec90d2c781`, `0e1ebac63e564586`, `7c1be617e41ab824`, `580589a7dfcb1b44`, `775eef2485eeb021`, `4aead28691501412`, `e94db514f94d59e6`, `1685cf36fe43c450`, `248187a69d902636`, `29701cf3e07336d8`, `7f0e337371e892c5`, `ad8736b53615f2f4`, `daf9ffa034ac3465`, `977cced420f866c0`, `8e845fcbc489dd7e`, `71a036839ceda9d3`, `075f5b1c6a06b2ba`, `7fbcd28d7060e30e`, `8cc20ee4a5e2223e`, `b6c033757dba3b7f`, `15a0e1be6d4ee4e7`, `828481f65ad47b1b`, `d81a435260975a9d`, `0665fe0baeeda459`, `7dd7a2e59fa9c354`, `8bbb9c03af4f2f80`
- **Unknown ticker or missing asset/timeframe (14):** `aaa1f0e18e509eea`, `b1277aff0ab481be`, `6d22629753820372`, `faeed49f5ecc3643`, `0ad769c4e05ddc45`, `31c6b999cb9c567e`, `48ea91169b62dd9a`, `3f4910ea6fc35ff9`, `8df7d38883a68b5d`, `9cf3bd72ebe969ea`, `ba1d93ebe1fd19db`, `c7ea89b2802ed2b8`, `cc1846b029c1f5b3`, `d5bd66e125fa8865`
- **Missing engine block or pattern model (11):** `adb89b74dde7ac7e`, `fcbcf704904da589`, `39e71ecdd2371f00`, `4786d6ed9a74a9e4`, `6a22e371a10acab1`, `b6303b2784f99fa5`, `e7ae0bab3518585e`, `2b30fb9c7de0d80a`, `1f7d5f1e9df4a0ff`, `379ba5de8f0d8d81`, `6e4d703c654981c1`
- **Missing historical Nasdaq-100 additions calendar and constituent bars (5):** `4780868ba7dbd38f`, `5f20080ff1a1c2b7`, `87b46f83d5bd132c`, `981f993b53252bfe`, `9ba4ba09b0d19c74`
- **Missing scan-universe policy fields (owner decision) (8):** `7265874122edaca4`, `e8c8f701091ab197`, `1ba34fb5609c1898`, `1d95ad66bb2012ee`, `1f79f64c794c7db5`, `62fabcf407558fbb`, `b998bd3bfdc8412c`, `eabf8a3475c19c76`
- **Missing stored daily/weekly/FX series (2):** `c1b5c8050ffccf71`, `133d61d8098dad49`

### Per-channel change: specs done, trades and bands at 5 bp / 2 bp

`Done specs` and `done trades` count every done spec row including duplicates and the below-20-trade spec; `counted` columns and `score`/`band` are the unchanged scorecard view (duplicates and below-20-trade rows excluded).

| Channel | Done specs before -> after | Done trades before -> after | Counted claims before -> after | Counted trades before -> after | Score 5 bp before -> after | Band 5 bp before -> after | Score 2 bp before -> after | Band 2 bp before -> after |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Algomatic Trading Database | 5 -> 5 | 1,661 -> 1,661 | 4 -> 4 | 1,288 -> 1,288 | 12.39 -> 12.39 | black -> black | 20.44 -> 20.44 | black -> black |
| Financial Wisdom | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | — -> — | gray -> gray | — -> — | gray -> gray |
| HangukQuant Research | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | — -> — | gray -> gray | — -> — | gray -> gray |
| PyQuant News | 14 -> 14 | 4,693 -> 4,693 | 8 -> 8 | 3,510 -> 3,510 | 21.62 -> 21.53 | black -> black | 26.08 -> 26.00 | black -> black |
| Quantified Strategies | 44 -> 45 | 36,224 -> 36,947 | 37 -> 37 | 34,842 -> 34,842 | 0.00 -> 0.00 | black -> black | 0.00 -> 0.00 | black -> black |
| The Algorithmic Advantage | 2 -> 2 | 207 -> 207 | 1 -> 1 | 196 -> 196 | 58.13 -> 58.13 | gray -> gray | 60.56 -> 60.56 | gray -> gray |
| The Inner Circle Trader | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | — -> — | gray -> gray | — -> — | gray -> gray |
| The Rumers | 7 -> 7 | 2,333 -> 2,333 | 5 -> 5 | 1,486 -> 1,486 | 11.39 -> 11.39 | black -> black | 20.00 -> 20.00 | black -> black |
| Trade with Pat | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | — -> — | gray -> gray | — -> — | gray -> gray |
| 已泰 | 1 -> 1 | 454 -> 454 | 1 -> 1 | 454 -> 454 | 48.51 -> 48.51 | gray -> gray | 55.94 -> 55.94 | gray -> gray |
| 投机实验室 | 28 -> 30 | 27,331 -> 27,447 | 23 -> 25 | 27,289 -> 27,405 | 0.00 -> 0.00 | black -> black | 0.00 -> 0.00 | black -> black |
| 罗尼交易指南 | 4 -> 4 | 2,364 -> 2,364 | 3 -> 3 | 2,353 -> 2,353 | 6.95 -> 6.95 | black -> black | 9.17 -> 9.17 | black -> black |
| **Total** | **105 -> 108** | **75,267 -> 76,106** | **82 -> 84** | **61,418 -> 61,534** | | **6 black / 6 gray / 0 red -> 6 black / 6 gray / 0 red** | | **6 black / 6 gray / 0 red -> 6 black / 6 gray / 0 red** |

No band changed at 5 bp or 2 bp. `投机实验室` stayed black 0.00 / 0.00; counted claims 23 -> 25 and counted trades 27,289 -> 27,405 (all done trades 27,331 -> 27,447). PyQuant News stayed black, score 21.62 -> 21.53 at 5 bp and 26.08 -> 26.00 at 2 bp only because multiple-testing attempts N rose 105 -> 108; tested claims/trades unchanged. Quantified Strategies stayed black 0.00 / 0.00; counted claims 37/trades 34,842 unchanged because `2b23a9779cc6bb15` is the counted copy of the duplicate pair and `a007832cdf55d720` is now marked duplicate (all done specs 44 -> 45, all done trades 36,224 -> 36,947).

### Owner decisions

- **Scan-universe defaults (8 specs):** `1ba34fb5609c1898`, `1d95ad66bb2012ee`, `1f79f64c794c7db5`, `62fabcf407558fbb`, `7265874122edaca4`, `b998bd3bfdc8412c`, `e8c8f701091ab197`, `eabf8a3475c19c76` name filters or watchlists but omit fixed universe/rank, max holdings and rebalance schedule. The owner must decide these policy fields or leave the group blocked; no values were invented.
- **Buy-and-hold claim (`55bcb5a8210b6a6d`):** the PyQuant News AAPL `SetHoldings(..., 1.0)` example has no exit or stop. The owner should decide whether buy-and-hold claims get a fixed hold/end-of-data convention or stay blocked; no default was added.
- **Trade with Pat EURAUD alert (`c1b5c8050ffccf71`):** the alert gives exact limit, stop and target prices but no timeframe, no EURAUD daily series is stored and there is no fixed-limit-order entry block. The owner should decide whether to add EURAUD daily data and a limit-order block or keep it blocked.
- **Nightly pace and caps unchanged:** the 8-per-night non-credible cap and credible-creator policy stayed unchanged; 167 waiting clusters remain (all `投机实验室`), about 21 nightly runs at 8 per night. The owner can decide whether to change pace or fund rule/data work separately.

The previous incremental-runner section below is historical; its 105-done / 138-blocked counts are superseded here.


## Incremental batch runner (2026-12-30): 245 specs = 105 done, 2 no signal, 138 blocked; index 245 rows

Nightly workflow `.github/workflows/backtest-incremental.yml` (11:30 UTC, 25 min wall cap, shared `backtest-pipeline` lock) ran its first batch in Actions run `52790279791` (data commit `08ca2aae`): **8 clusters / 24 claims** picked from 175 waiting clusters, **8 specs created** (7 blocked rule, 1 ready), **1 spec run** (`03f9535c9f3f7d33`, QQQ 1d long, 776 trades, PF 0.9445 at 5 bp / 1.0281 at 2 bp). `data/backtest/summary.json`: **245 specs = 105 done, 2 no_signal, 138 blocked, 0 not_run**. State: 245 claims / 232 clusters; **167 waiting clusters remain** (all `投机实验室`). Results index `data/backtest/results_index.parquet`: **245 rows / 24,745 bytes**, zstd level 17, 21 columns (claim id, cluster id, spec path, run status, trades, PF and 5 bp / 2 bp metrics). Scorecard bands unchanged at both cost levels (6 black, 6 gray, 0 red before and after); `投机实验室` stayed black 0.00 / 0.00 with 22 -> 23 tested claims and 26,513 -> 27,289 trades; PyQuant News stayed black with 21.65 -> 21.62 at 5 bp / 26.11 -> 26.08 at 2 bp (N 104 -> 105). Details and limits are in `docs/backtest-incremental.md`; the sections below are historical.

## Surrounding-sentence context pass (2026-12-30): 217 specs = 102 done, 2 no signal, 113 blocked; site 138 pages

`data/backtest/summary.json`: **217 specs** = **102 done**, **2 no signal**, **113 blocked** (81 rule, 13 data, 10 indicator, 9 both), **0 not run**. Multiple-testing attempts N = **102**. The 124 written posts were re-extracted with the strict two-sentence-before/two-sentence-after lookup context (`context`, `context_fill_quotes`, `field_sources`, `field_source: context`): **322 claims**, **0 testable**, 127 partly_testable, 195 not_testable (was 22 / 155 / 145). The old 22 testable claims relied mostly on the former broad +/-1000-character context fill; their missing fields sit farther than two sentences away, so they are left missing rather than guessed. **101 claims / 125 field fills** came from same-trade context (`entry_condition` 44, `timeframe` 31, `stop` 26, `exit` 12, `asset` 8, `target` 4).

- **Specs:** `scripts/backtest/make_specs.py` selected/created **0 specs, 0 ready, 0 run** at 5 bp and 2 bp. The 10 blocked specs created in the previous written-source pass (`0ec1f05a43771b83`, `15c845217dff2ee2`, `3072ae430fb1c962`, `37ea56377f96bfda`, `47cd9c3fe1434001`, `b57653de6ad0f4c3`, `bea65cf62d7fb2e1`, `bf79b6784c139509`, `db7d3334a3ea1ee4`, `f404427bb63f1bae`) referenced claim IDs removed by this re-extraction; all 10 stale blocked specs were deleted, returning the summary to the pre-pass 217 specs and 113 blocked. No threshold, cap, band rule, dedup rule or cost constant changed; no paid spend, logins or X; `src/youtube`, `data/youtube`, `data/blog`, `src/forward`, `data/forward`, `src/marketdb`, `data/daily` and `data/intraday` were not edited.
- **Clusters:** `scripts/claims/match_blogs.py` found 7 pairs (0 both testable); `build_clusters.py --idea-window-days 14` gives **406 clusters on 816 testable claims** (was 424 on 838). The six new written creators have 0 testable claims and 0 clusters.
- **Scorecards at both cost levels (rules, caps and thresholds unchanged):**

| Channel | Tested claims before -> after | Trades before -> after | Score 5 bp before -> after | Band 5 bp | Score 2 bp before -> after | Band 2 bp |
| --- | --- | --- | --- | --- | --- | --- |
| The Algorithmic Advantage | 1 -> 1 | 196 -> 196 | 58.13 -> 58.13 | gray | 60.56 -> 60.56 | gray |
| PyQuant News | 8 -> 8 | 3,510 -> 3,510 | 21.71 -> 21.71 | black | 26.17 -> 26.17 | black |
| Algomatic Trading Database | 4 -> 4 | 1,288 -> 1,288 | 12.39 -> 12.39 | black | 20.44 -> 20.44 | black |
| The Rumers | 5 -> 5 | 1,486 -> 1,486 | 11.39 -> 11.39 | black | 20.00 -> 20.00 | black |
| 罗尼交易指南 | 3 -> 3 | 2,353 -> 2,353 | 6.95 -> 6.95 | black | 9.17 -> 9.17 | black |
| Quantified Strategies | 37 -> 37 | 34,842 -> 34,842 | 0.00 -> 0.00 | black | 0.00 -> 0.00 | black |
| 投机实验室 | 21 -> 21 | 25,867 -> 25,867 | 0.00 -> 0.00 | black | 0.00 -> 0.00 | black |
| The Inner Circle Trader | 0 -> 0 | 0 -> 0 | — | gray | — | gray |
| HangukQuant Research | 0 -> 0 | 0 -> 0 | — | gray | — | gray |

No channel changed band or score at 5 bp or 2 bp per side. Laofeng Trading and 美股大数据 had gray zero-sample rows only because their blocked specs existed; those rows were removed with the 10 stale specs. Financial Wisdom, Day Trading Geek, Data Trader and Trade with Pat remain gray channel pages with no scorecard row. Forward bands stayed at 11 channels with no band or row-value change (only `generated_at`). Site rebuilt: **138 pages, 30 channels, 79 tested claims, 69,542 trades, 102 tested-rule rows, 106 rule cards** (same counts).
- **Still blocked:** the 113 older blocked specs remain (81 rule, 13 data, 10 indicator, 9 both). The 322 re-extracted written-post claims give 0 testable and 127 partly_testable; they remain short of plain near-context statements for asset, timeframe, executable entry or stop/target/exit, so no new speculative spec or value was created. The 10 removed specs are no longer part of the summary or scorecards. The previous pass section below is historical; its 227-spec totals and 10 blocked specs are superseded here.

## Written-source claims pass (2026-12-30): 227 specs = 102 done, 2 no signal, 123 blocked; site 138 pages

`data/backtest/summary.json`: **227 specs** = **102 done**, **2 no signal**, **123 blocked** (88 rule, 16 data, 10 indicator, 9 both), **0 not run**. Multiple-testing attempts N = **102**. The 124 new written posts created 322 claims and 18 testable clusters for six creators; `scripts/backtest/make_specs.py` created **10 new specs, all blocked** (7 rule, 3 data; Laofeng Trading 9, 美股大数据 1). **0 new specs became ready and 0 were run**; the new creators stay gray with 0 tested claims. No threshold, cap, band rule, dedup rule or cost constant changed; no new price data, paid spend, logins or X; `src/youtube`, `data/youtube`, `data/blog`, `src/forward`, `data/forward`, `src/marketdb`, `data/daily` and `data/intraday` were not edited.

### New blocked specs (10)

| Spec | Channel | Asset / timeframe | Blocker | Missing item recorded in spec |
| --- | --- | --- | --- | --- |
| `db7d3334a3ea1ee4` | Laofeng Trading | GOLD / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `37ea56377f96bfda` | Laofeng Trading | PM / 1h | rule | Direction is missing and cannot be inferred from the entry rule. |
| `3072ae430fb1c962` | Laofeng Trading | PM / 5m | data | No stored '5m' data for PM; the engine has no intraday series for this asset. |
| `bea65cf62d7fb2e1` | Laofeng Trading | PM / 5m | data | No stored '5m' data for PM; the engine has no intraday series for this asset. |
| `b57653de6ad0f4c3` | Laofeng Trading | PM / 1h | data | No stored '1h' data for PM; the engine has no intraday series for this asset. |
| `bf79b6784c139509` | Laofeng Trading | EURUSD / 1d | rule | Direction is missing and cannot be inferred from the entry rule. |
| `47cd9c3fe1434001` | Laofeng Trading | GOLD / 1d | rule | Direction is missing and cannot be inferred from the entry rule. |
| `0ec1f05a43771b83` | Laofeng Trading | EURUSD / 1m | rule | Direction is missing and cannot be inferred from the entry rule. |
| `15c845217dff2ee2` | 美股大数据 | GOOGL / 1d | rule | Entry rule is only a generic mention with no executable condition. |
| `f404427bb63f1bae` | Laofeng Trading | CME / 1d | rule | Direction is missing and cannot be inferred from the entry rule. |

Eight further new clusters are incomplete and got no spec because the extracted rule has no target/exit: Financial Wisdom `ec55f6b3333ba724`, `cf461dcc67c71af3`, `0c4d17086333369a`; Laofeng Trading `56e1ad175eecad89`, `c3c0cf2d0e903439`, `f9a09c7af7ab89d5`, `4f54d6ae617af738`, `7a45881e132db95b`. Every new partly_testable claim records its missing parts in `testability_reason`; 28 one-field-short claims also carry `missing_field`/`short_reason` (asset 14, timeframe 9, entry condition 4, exit or stop 1). The blocked specs include false-positive ticker/rule extracts from the deterministic extractor (for example `PM` from “PM 低点”, `CME` from an FTMO promo, and the GOOGL analyst-target sentence); they stay blocked rather than being guessed into a rule.

### Scorecards at both cost levels (rules, caps and thresholds unchanged)

| Channel | Tested claims before -> after | Trades before -> after | Score 5 bp before -> after | Band 5 bp | Score 2 bp before -> after | Band 2 bp |
| --- | --- | --- | --- | --- | --- | --- |
| The Algorithmic Advantage | 1 -> 1 | 196 -> 196 | 58.13 -> 58.13 | gray | 60.56 -> 60.56 | gray |
| PyQuant News | 8 -> 8 | 3,510 -> 3,510 | 21.71 -> 21.71 | black | 26.17 -> 26.17 | black |
| Algomatic Trading Database | 4 -> 4 | 1,288 -> 1,288 | 12.39 -> 12.39 | black | 20.44 -> 20.44 | black |
| The Rumers | 5 -> 5 | 1,486 -> 1,486 | 11.39 -> 11.39 | black | 20.00 -> 20.00 | black |
| 罗尼交易指南 | 3 -> 3 | 2,353 -> 2,353 | 6.95 -> 6.95 | black | 9.17 -> 9.17 | black |
| Quantified Strategies | 37 -> 37 | 34,842 -> 34,842 | 0.00 -> 0.00 | black | 0.00 -> 0.00 | black |
| 投机实验室 | 21 -> 21 | 25,867 -> 25,867 | 0.00 -> 0.00 | black | 0.00 -> 0.00 | black |
| HangukQuant Research | 0 -> 0 | 0 -> 0 | — | gray | — | gray |
| The Inner Circle Trader | 0 -> 0 | 0 -> 0 | — | gray | — | gray |
| Laofeng Trading | 0 -> 0 | 0 -> 0 | — | gray | — | gray |
| 美股大数据 | 0 -> 0 | 0 -> 0 | — | gray | — | gray |

No channel changed band or score at either 5 bp or 2 bp per side. Laofeng Trading and 美股大数据 now have gray zero-sample scorecard rows because their blocked specs exist; Financial Wisdom, Day Trading Geek, Data Trader and Trade with Pat remain gray channel pages with no scorecard row. Forward bands stayed at 11 channels with no band or row-value change (only `generated_at`). Site rebuilt: **138 pages, 30 channels, 79 tested claims, 69,542 trades, 102 tested-rule rows, 106 rule cards** (same counts; two new gray rows in the channel list and the six new channel pages now show their blocked/spec state).

## Scan-universe and flat-pair pass (2026-12-30): 217 specs = 102 done, 2 no signal, 113 blocked; site 138 pages

`data/backtest/summary.json`: **217 specs** = **102 done**, **2 no signal**, **113 blocked** (81 rule, 13 data, 10 indicator, 9 both), **0 not run**. Multiple-testing attempts N = **102**. **2 specs moved from blocked to ready and ran** (`60ed419f58f29bf4`, `e7c0dd3354c26112`); **0 of the 8 scan-universe entry specs became ready**. No threshold, cap, band rule, dedup rule or cost constant changed; no new price data was added and no paid spend was used. `src/youtube`, `data/youtube`, `src/forward`, `data/forward`, `src/marketdb`, `data/daily`, `data/intraday` and `data/manifest` were not touched.

### Schema and engine additions

- `scan_universe` top-level spec option (`src/backtest/spec.py`, `src/backtest/engine.py`, `src/backtest/runner.py`): stored-data watchlist (`sp500`, `nasdaq100`, `stored_daily`, `stored_crypto_daily`, or explicit stored daily tickers), quoted filter or rank (`daily_return`, or `return`/`momentum` with explicit `rank_lookback`; `rank_order` desc/asc; optional `filter` list of existing entry blocks), fixed `max_holdings`, and fixed `rebalance` (`daily`, `weekly`, `monthly`, or `every_n_bars` with `rebalance_bars`). The engine aligns watchlist tickers on their common stored dates, ranks/filters causally, equal-weights selected names in slots of equity / `max_holdings`, keeps retained names, closes dropouts at the rebalance close, holds cash in empty slots, closes all at the final bar, and computes the equal-weight watchlist buy-and-hold benchmark, matched random-entry control, 70/30 split and yearly slices. Validation rejects a missing watchlist, missing rank/filter, missing `max_holdings` or missing rebalance schedule. Tests: `tests/test_backtest_scan_universe.py` (5 tests).
- `flat_between_legs` on `pair_flip` (`src/backtest/spec.py`, `src/backtest/engine.py`): `opening_day: nth_last_trading_day` + `opening_nth_last` with `flip_day: first_trading_day`; state is `-1` (cash, no exposure) between the first-trading-day close and the next month's opening close, exposure counts active bars only, and the continuous pair behavior for `3036b5f78d82e0a8` / `c0db376fafd2b387` is unchanged. Tests: `tests/test_backtest_resample_pair_fomc.py` (flat schedule, flat validation, existing pair tests).
- **Owner decision applied where the quote was silent:** the TLT/SPY article says “seven days before the end of each month” and “unwinding at the start of the new month”. The seven days are counted in **trading days**: open equal-dollar long TLT / short SPY at the close of the seventh-to-last trading day of each month, close both legs at the close of the first trading day of the new month, and **hold cash between the monthly legs with no exposure while flat**. Both `60ed419f58f29bf4` and `e7c0dd3354c26112` use this rule; recorded in `docs/backtest-methods.md`.

### Specs moved to ready and run (5 bp / 2 bp per side)

| Spec | Channel | Asset / timeframe | Trades | Win rate 5 bp / 2 bp | PF 5 bp / 2 bp | Return 5 bp / 2 bp | Max DD 5 bp / 2 bp | Random pctl | IS / OOS 5 bp | Counted? |
| --- | --- | --- | ---: | --- | --- | --- | --- | ---: | --- | --- |
| `60ed419f58f29bf4` | PyQuant News | TLT/SPY / 1d | 293 | 40.96% / 41.30% | 0.676 / 0.737 | -54.27% / -45.48% | 58.10% / 50.32% | 53.0% | -36.13% / -28.60% | yes, one counted claim |
| `e7c0dd3354c26112` | PyQuant News | TLT/SPY / 1d | 293 | 40.96% / 41.30% | 0.676 / 0.737 | -54.27% / -45.48% | 58.10% / 50.32% | 53.0% | -36.13% / -28.60% | no, duplicate of `60ed419f58f29bf4` (same article and executable rule) |

Both specs use the same source article and the same executable rule, so the scorecard's unchanged duplicate policy counts one and marks the other duplicate; exposure is 38.14% of bars (cash between legs). The result is negative at both cost levels and is not evidence for the strategy.

### Scan-universe specs reviewed (0 unblocked; 8 stay blocked)

Each of the 8 specs received `field_source: quote` and an exact stored sentence in the spec, claim JSON and claim index metadata; none was given values the quote does not state.

| Spec | Channel | What the quote states | Missing that keeps it blocked |
| --- | --- | --- | --- |
| `7265874122edaca4` | The Rumers | 15-minute flag entry confirmation sentence; no market named | Asset, fixed stored watchlist/universe, rank, `max_holdings`, rebalance |
| `e8c8f701091ab197` | The Rumers | Box rule on the daily chart; only “futures market” generically | Asset, fixed stored watchlist/universe, rank, `max_holdings`, rebalance |
| `1ba34fb5609c1898` | 投机实验室 | Crypto daily gainers and stock no-news 30-50% short watchlist; 3+ big-up-day first bearish-day short | Fixed `max_holdings`, rebalance, numeric threshold for “big rise”, exact “holds above” stop |
| `1d95ad66bb2012ee` | 投机实验室 | Stock filter of 30-100% gain over 1-3 months then 2 weeks-2 months consolidation; extracted quote is exit/risk prose | Fixed stored watchlist/universe, rank, `max_holdings`, rebalance, complete entry/asset |
| `1f79f64c794c7db5` | 投机实验室 | PEOPLE example in a ten-trader crypto compilation | Fixed stored watchlist/universe, rank, `max_holdings`, rebalance, single asset |
| `62fabcf407558fbb` | 投机实验室 | Crypto daily gainers and stock no-news 30-50% short watchlist; 3+ big-up-day first bearish-day short | Fixed `max_holdings`, rebalance, numeric threshold for “big rise”, exact “holds above” stop |
| `b998bd3bfdc8412c` | 投机实验室 | Discretionary “hottest liquid sectors” (quantum computing/AI examples) and a volume-spike + consolidation watchlist | Fixed stored watchlist/universe, rank, `max_holdings`, rebalance |
| `eabf8a3475c19c76` | 投机实验室 | Daily outside-bar long/short rule with three stop/target options | Asset, fixed stored watchlist/universe, rank, `max_holdings`, rebalance |

### Scorecards at both cost levels (rules, caps and thresholds unchanged)

| Channel | Tested claims before -> after | Trades before -> after | Score 5 bp before -> after | Band 5 bp | Score 2 bp before -> after | Band 2 bp |
| --- | --- | --- | --- | --- | --- | --- |
| The Algorithmic Advantage | 1 -> 1 | 196 -> 196 | 58.13 -> 58.13 | gray | 60.56 -> 60.56 | gray |
| PyQuant News | 7 -> 8 | 3,217 -> 3,510 | 29.05 -> 21.71 | black | 33.72 -> 26.17 | black |
| Algomatic Trading Database | 4 -> 4 | 1,288 -> 1,288 | 12.39 -> 12.39 | black | 20.44 -> 20.44 | black |
| The Rumers | 5 -> 5 | 1,486 -> 1,486 | 11.39 -> 11.39 | black | 20.00 -> 20.00 | black |
| 罗尼交易指南 | 3 -> 3 | 2,353 -> 2,353 | 6.95 -> 6.95 | black | 9.17 -> 9.17 | black |
| Quantified Strategies | 37 -> 37 | 34,842 -> 34,842 | 0.00 -> 0.00 | black | 0.00 -> 0.00 | black |
| 投机实验室 | 21 -> 21 | 25,867 -> 25,867 | 0.00 -> 0.00 | black | 0.00 -> 0.00 | black |
| HangukQuant Research | 0 -> 0 | 0 -> 0 | — | gray | — | gray |
| The Inner Circle Trader | 0 -> 0 | 0 -> 0 | — | gray | — | gray |

No channel changed band. PyQuant's score fell because the new counted pair claim lost money and the duplicate penalty rose from 10 to 15; all other channel rows are unchanged. Forward bands were rebuilt with no band or row-value change (only timestamps). Site rebuilt: **138 pages, 30 channels, 79 tested claims, 69,542 trades, 102 tested-rule rows, 106 rule cards** (was 136 pages, 30 channels, 78 tested claims, 69,249 trades, 100 rows, 104 cards).

## Entry-block and indicator pass (2026-12-30): 217 specs = 100 done, 2 no signal, 115 blocked; site 136 pages

`data/backtest/summary.json`: **217 specs** = **100 done**, **2 no signal**, **115 blocked** (83 rule, 13 data, 10 indicator, 9 both), **0 not run**. Multiple-testing attempts N = **100**. The prior review grouped **71 specs that needed an entry block** and **9 that needed an indicator** (the 71-row table covers all 130 specs blocked at the start of that review, so 7 of those 71 were already unblocked in that review; the current pass starts from 95 done / 120 blocked). **5 specs moved from blocked to ready and ran**; **0 indicator specs were unblocked**. No threshold, cap, band rule, dedup rule or cost constant changed; no new price data was added and no paid spend was used. `src/youtube`, `data/youtube`, `src/forward`, `data/forward`, `src/marketdb`, `data/daily`, `data/intraday` and `data/manifest` were not touched.

### Blocks and indicators requested by the 71 + 9 specs (ordered by count, then implementability)

The 71 entry-block rows and 9 indicator rows are each assigned once, so the counts sum to 71 + 9 = 80. `Specs` is how many specs in those tables ask for the block or fail for that reason; `Unblocked now` is how many moved to ready and ran in this pass.

| Group | Requested block or indicator / reason | Specs | Unblocked now | Outcome and remaining blocker |
| --- | --- | ---: | ---: | --- |
| Entry (71) | No implementable block named: missing numeric trigger/stop/target, discretionary support/resistance, trendline or Fibonacci commentary, or retrospective text | 22 | 0 | Stays blocked; the stored quote gives no reproducible entry condition. Includes `0e1ebac63e564586`, `50d350904572417b`, `7c1be617e41ab824`, `f0d296ec90d2c781`, `f3a68dbb70375802`, `55bcb5a8210b6a6d`, `48ea91169b62dd9a`, `4aead28691501412`, `e94db514f94d59e6`, `580589a7dfcb1b44`, `775eef2485eeb021`, `0665fe0baeeda459`, `15a0e1be6d4ee4e7`, `71a036839ceda9d3`, `7fbcd28d7060e30e`, `828481f65ad47b1b`, `8cc20ee4a5e2223e`, `8e845fcbc489dd7e`, `b6c033757dba3b7f`, `d81a435260975a9d`, `29701cf3e07336d8`, `daf9ffa034ac3465`. |
| Entry (71) | Missing price data (NQ 1h, ES 1h/15m, AAPL 15m/5m, TSM intraday, TSLA 5m) | 9 | 0 | Stays blocked on data; stored repo has only NQ 1m, ES daily, AAPL daily, no TSM intraday and TSLA daily. Also `12347f0f41fb8cd8` lacks an RSI period. |
| Entry (71) | No asset, ticker or scan universe named | 8 | 0 | Stays blocked; no market series can be selected without guessing (`7265874122edaca4`, `e8c8f701091ab197`, `1ba34fb5609c1898`, `1d95ad66bb2012ee`, `1f79f64c794c7db5`, `62fabcf407558fbb`, `b998bd3bfdc8412c`, `eabf8a3475c19c76`). |
| Entry (71) | Already unblocked in the prior quote review (existing engine blocks) | 7 | 0 | `12dbe5d5ce9a591c`, `4285d4e62ac719ae`, `992699b95352972a`, `9fd477726b3fa164`, `e64e69f71fef67a9`, `2d7fd8dac1e3bcf9`, `c46f294ab4230d8a` were already ready before this pass. |
| Indicator (9) | ProRealCode RSI Divergence (settings [3, 40, 70, 20]; plot/pivot lookback and code absent) | 5 | 0 | Stays blocked; the stored post gives settings, MA filters, ±1 exit and 5%/2.5% stops but not the ProRealCode indicator’s plot/pivot definition or code. Two of the five are FTSE specs: no FTSE daily data is stored and the specs are mapped to QQQ. |
| Entry (71) | IFVG / ICT FVG / liquidity-sweep entry | 3 | 0 | Stays blocked; exact trigger, level or Forex pair is not fixed, and one spec (`2b30fb9c7de0d80a`) also needs 2026 NQ 1m bars (stored NQ 1m ends 2025-07-25). |
| Entry (71) | Order-flow footprint / delta absorption entry | 2 | 0 | Stays blocked; order-flow footprint/delta data and an engine block are not stored (also needs value-area signals). |
| Entry (71) | Paired TLT/SPY month-end swap (flat two-leg, open end of month and unwind start of new month) | 2 | 0 | Stays blocked; the existing `pair_flip` block holds a leg at all times and cannot model flat between unwind and the next month-end, and the stored article says “seven days before the end of each month” without saying whether that offset is calendar days or trading days; no offset was guessed. |
| Entry (71) | Level-2 order-book / news / float screening data | 2 | 0 | Stays blocked; `9cf3bd72ebe969ea` and `cc1846b029c1f5b3` need screening/Level-2 data and name no single tradeable ticker. |
| Entry (71) | Fair-value gap entry block (three-candle midpoint, 12-bar wait, next-open entry) | 1 | 1 | **Implemented and run** (`5964ba0d8dcba120`, SPY 5m). `fair_value_gap` uses wicks, midpoint at candle-three close, first midpoint touch within 12 bars, next-open entry, ignore new formations through exit/expiry; `time_exit bars: 5` gives close of sixth bar (`bars_held = 6`). |
| Entry (71) | Range band + IBS (10-day high − 2.5 × 25-day average High−Low range; IBS < 0.3) | 1 | 1 | **Implemented and run** (`a007832cdf55d720`, SPY daily). `range_band_ibs` enters long at the close; `prev_high_exit` exits when close is above yesterday’s high. |
| Entry (71) | OPEX week / expiration-day calendar (Monday open to third-Friday close, holiday Thursday rule) | 1 | 2 | **Implemented and run**: `41af7ed9e8b73882` from this entry-block table, plus `d2d9bf1272112636` from the stop/target table (same OPEX calendar block; single OPEX-day close-to-close variant with 50-day SMA filter). `opex_week_entry` signals the prior close for next-open entry; `opex_day_entry` signals the prior close for close entry; `opex_day_exit` exits at the expiration close, moved to preceding Thursday when the third Friday is a holiday. |
| Entry (71) | Month-start / month-end calendar schedule (short day 1, cover after five days; long seven days before month end, exit last day) | 1 | 1 | **Implemented and run** (`3bd74b2975beb647`, TLT daily). `month_flow_schedule` + `month_flow_exit` use side-specific masks; short enters trading day 1 close and covers at close five bars later, long enters seventh-to-last trading day close and exits last trading day close. |
| Entry (71) | Sneaky-pivot sequence (three bars holding pivot, close above prior high) | 1 | 0 | Stays blocked; YM 5m bars are stored, but the quote does not fix the daily-range/swing level, buyer-strength definition, stop under the “big buyer” or target range high/seller. |
| Entry (71) | Trade-box entry and midpoint/opposite-side target (QQQ 5m) | 1 | 0 | Stays blocked; QQQ 5m bars are stored, but entry is “as prices get towards top/bottom”, stop “slightly above high of day” and target “middle or lower part / 2:1 to 3:1” have no exact threshold. |
| Entry (71) | Pitchfork / Andrews entry trigger and stop | 1 | 0 | Stays blocked; the quote does not fix pitchfork anchors, the stored context describes hourly horizontal liquidity zones, and the spec is QQQ 1h while context names ENQ futures 5m. |
| Entry (71) | Power-of-tower / John Wick 5m entry and numeric target | 1 | 0 | Stays blocked; no stored META 5m bars (only 15m), ATR period is unstated, the entry setup is not mechanical, and the target is 50–100% of range rather than one number. |
| Entry (71) | Prior-candle break short with VWAP / 2:1 alternatives (META 5m) | 1 | 0 | Stays blocked; no stored META 5m bars (only 15m), ATR period is unstated, and stop/target mix VWAP and 2:1 alternatives. |
| Entry (71) | Linear-regression hook summary | 1 | 0 | Stays blocked; the summary post gives no numeric period, exit level or stop; the detailed rule is already tested by `72f7f1619a73a26d`. |
| Entry (71) | RSI-divergence summary (FTSE) | 1 | 0 | Stays blocked; the summary gives no numeric entry, exit or stop rules and no FTSE daily data is stored. |
| Entry (71) | Order-flow / low-volume-node confirmation (New York session) | 1 | 0 | Stays blocked; no chart timeframe is stated and live order-flow / low-volume-node data is not stored. |
| Entry (71) | Value-area / POC volume-profile box (PBD) | 1 | 0 | Stays blocked; no single asset is named and volume-profile/value-area data and block are absent. |
| Entry (71) | OTE / Fibonacci entry with swing anchors, displacement confirmation and Fib stop/target | 1 | 0 | Stays blocked; needs a new OTE/Fib block and stored EURUSD 15m/30m bars (not stored). |
| Entry (71) | Leader-pivot long momentum entry | 1 | 0 | Stays blocked; the general long-only leader-pivot rule is not mechanical in the stored text and the spec currently uses a single SOL example on BTC. |
| Entry (71) | 5m pivot hold entry (low, three bars hold, bullish close above prior high) | 1 | 0 | Stays blocked; the entry sequence is described, but stop below pivot with 0.5–1% novice buffer and multi-target higher-timeframe resistance/partial exit are discretionary, so no exact engine exit/target exists. |
| Indicator (9) | EMA separator entry (9 EMA period stated; no numeric extension threshold or timeframe) | 1 | 0 | Stays blocked; the transcript states the 9 EMA, target reconnection and low/9-EMA stop, but never states a numeric extension/separation threshold or chart timeframe. |
| Indicator (9) | Vegas tunnel (EMA144/169 tunnel, EMA576/676 direction, EMA12 filter) | 1 | 0 | Stays blocked; near-tunnel entry distance, the volume-average period for ≥3× average, the 24-hour wait timeframe and the dynamic EMA676 close-stop/partial 1R exit are not fully stated; no parameters guessed. |
| Indicator (9) | Bull/bear flag + four-index SMT divergence + supported key-level block | 1 | 0 | Stays blocked; the transcript does not turn this into a clean single-asset numeric trigger, and four-index 5m data is not stored. |
| Indicator (9) | Intraday VWAP + 10/20-day MA parabolic short | 1 | 0 | Stays blocked; no engine VWAP block and the spec is mapped to daily QQQ while the quote is intraday US stocks. |
| **Total** | **71 entry-block + 9 indicator specs** | **80** | **5** | **4 from the 71 entry-block table + `d2d9bf1272112636` from stop/target; 0 of the 9 indicators.** |

Implementation: `src/backtest/spec.py` allowlists/validates the new blocks; `src/backtest/engine.py` adds the masks, calendar helpers and side-specific exit masks; `tests/test_backtest_entry_blocks.py` has 7 focused tests. Every implemented spec records quoted parameters in `basis:` plus a `Context review 2026-12-30: field_source quote — ...` note; claim JSON/index metadata for all 5 has `field_source: quote` and exact stored sentence, with `missing_field`/`short_reason` cleared. No new named default constant was added; the only default used is the documented `signal_bar_extreme` stop where the quote gives no stop, marked `interpretation: default`.

### Newly run specs (5 bp / 2 bp per side; all 5 counted, none duplicate)

| Spec | Channel | Asset / timeframe | Trades | Win rate 5 bp / 2 bp | PF 5 bp / 2 bp | Return 5 bp / 2 bp | Max DD 5 bp / 2 bp | Random pctl | IS / OOS 5 bp |
| --- | --- | --- | ---: | --- | --- | --- | --- | ---: | --- |
| `3bd74b2975beb647` | PyQuant News | TLT / 1d | 578 | 28.37% / 28.72% | 1.087 / 1.237 | +24.80% / +74.98% | 21.30% / 18.05% | 100.0% | +14.81% / +8.70% |
| `a007832cdf55d720` | Quantified Strategies | SPY / 1d | 723 | 22.54% / 22.54% | 1.075 / 1.267 | +22.46% / +88.84% | 35.57% / 25.94% | 99.0% | -0.80% / +23.45% |
| `41af7ed9e8b73882` | Quantified Strategies | SPY / 1d | 351 | 32.48% / 33.62% | 0.910 / 1.024 | -14.02% / +3.76% | 25.06% / 17.79% | 42.0% | +1.12% / -14.98% |
| `d2d9bf1272112636` | Quantified Strategies | SPY / 1d | 279 | 29.39% / 31.54% | 0.335 / 0.424 | -51.27% / -42.75% | 51.27% / 42.75% | 0.0% | -37.08% / -22.55% |
| `5964ba0d8dcba120` | Quantified Strategies | SPY / 5m | 9,997 | 10.45% / 15.03% | 0.120 / 0.311 | -99.998% / -99.13% | 99.998% / 99.13% | 14.0% | -99.95% / -95.59% |

### Scorecards at both cost levels (rules, caps and thresholds unchanged)

| Channel | Tested claims before -> after | Trades before -> after | Score 5 bp before -> after | Band 5 bp | Score 2 bp before -> after | Band 2 bp |
| --- | --- | --- | --- | --- | --- | --- |
| The Algorithmic Advantage | 1 -> 1 | 196 -> 196 | 58.13 -> 58.13 | gray | 60.56 -> 60.56 | gray |
| PyQuant News | 6 -> 7 | 2,639 -> 3,217 | 22.26 -> 29.05 | black | 25.83 -> 33.72 | black |
| Algomatic Trading Database | 4 -> 4 | 1,288 -> 1,288 | 12.39 -> 12.39 | black | 20.44 -> 20.44 | black |
| The Rumers | 5 -> 5 | 1,486 -> 1,486 | 11.39 -> 11.39 | black | 20.00 -> 20.00 | black |
| 罗尼交易指南 | 3 -> 3 | 2,353 -> 2,353 | 6.95 -> 6.95 | black | 9.17 -> 9.17 | black |
| Quantified Strategies | 33 -> 37 | 23,492 -> 34,842 | 0.00 -> 0.00 | black | 5.14 -> 0.00 | black |
| 投机实验室 | 21 -> 21 | 25,867 -> 25,867 | 0.00 -> 0.00 | black | 0.00 -> 0.00 | black |
| HangukQuant Research | 0 -> 0 | 0 -> 0 | — | gray | — | gray |
| The Inner Circle Trader | 0 -> 0 | 0 -> 0 | — | gray | — | gray |

No channel changed band. Forward bands were rebuilt with no band or score change (only `generated_at` changed). Site rebuilt: **136 pages, 30 channels, 78 tested claims, 69,249 trades, 100 tested-rule rows, 104 rule cards** (was 131 pages, 30 channels, 73 tested claims, 57,321 trades, 95 rows, 99 cards).

## Blocked-spec context review (2026-12-30): 217 specs = 95 done, 2 no signal, 120 blocked; site 131 pages

`data/backtest/summary.json`: **217 specs** = **95 done**, **2 no signal**, **120 blocked** (88 rule, 13 data, 10 indicator, 9 both), **0 not run**. Multiple-testing attempts N = **95**. The 130 previously blocked specs were re-read only from stored transcripts, blog posts and Telegram text within about 4,000 characters either side of each quote; no downloads, no new sources and no paid spend. **10 specs became ready** (all `field_source: quote`, 0 `post_header`), **32 more blocked claims/specs received partial quote fills but stay blocked**, and **88 stay blocked with unchanged fields**. No threshold, cap, band rule, dedup rule or cost changed. `src/marketdb`, `data/daily`, `data/intraday`, `data/manifest`, `src/youtube`, `data/youtube`, `src/forward` and `data/forward` were not touched.

### Unblocked specs and the field they came from

| Spec | Channel | Original group | Filled from creator text | `field_source` |
| --- | --- | --- | --- | --- |
| `070a4f933a35ffed` | Quantified Strategies | period_or_threshold | RSI(2) period, entry below 9, direction long, 200-day MA filter, next-open timing, exit RSI(2) above 70 | quote |
| `99f40652e5f09068` | PyQuant News | period_or_threshold | long SMA period 200 and long direction (short period 50 was already quoted) | quote |
| `c46f294ab4230d8a` | 投机实验室 | entry_block | direction long, full triple-divergence entry, stop and 1.1R exit; MACD 12/26/9 is a marked default interpretation | quote |
| `12dbe5d5ce9a591c` | Quantified Strategies | entry_block | full QQQ RSI(3)/EMA100/10-day VWAP entry and RSI(3)>55 exit; duplicate of 1d4909dc59397bb2 | quote |
| `9fd477726b3fa164` | Quantified Strategies | entry_block | full QQQ RSI(3)/EMA100/10-day VWAP entry and RSI(3)>55 exit; duplicate of 1d4909dc59397bb2 | quote |
| `e64e69f71fef67a9` | Quantified Strategies | entry_block | SPY DeMarker(5)<10 entry and close-above-yesterday-high exit; duplicate of bc70096a4b6f2493 | quote |
| `992699b95352972a` | Quantified Strategies | entry_block | QQQ Cutler RSI 3-day <10 entry and close-above-prior-close exit; legacy spec, duplicate of 3e5764b3d4ffed5d | quote |
| `4285d4e62ac719ae` | Quantified Strategies | entry_block | asset USO (was CL), short before WTI expiration then long first trading day after; duplicate of ccef35102b853e9f | quote |
| `4bf8aad438234c1b` | Algomatic Trading Database | stop_or_target | direction long, 3-period linreg hook entry, close-above-5-SMA exit; duplicate of 72f7f1619a73a26d | quote |
| `2d7fd8dac1e3bcf9` | PyQuant News | entry_block | SMA 50/200 periods, 1h timeframe, long-only direction and crossover entry/exit; duplicate of 7be39b3ee9ba48ff | quote |

All 10 became ready from **`quote`** (0 from `post_header`). Every recorded `field_source_sentence` is an exact substring of the stored source text after whitespace normalisation. Seven of the ten are duplicate rule tests of already-tested rules; the scorecard counts one row per duplicate key and applies the unchanged duplicate-rule penalty. `c46f294ab4230d8a` counts as a new 投机实验室 test; `070a4f933a35ffed` counts as a new Quantified Strategies test; `99f40652e5f09068` has 13 trades and is below the 20-trade count minimum. `4285d4e62ac719ae` changed from CL to USO because the creator explicitly names USO; `2d7fd8dac1e3bcf9` is long-only because the stored code buys on the fast-above-slow cross and sells to close, with no short entry. `992699b95352972a` has no claim JSON/index row, so `field_source: quote` and the sentence are recorded in its spec.

### Newly run spec results (5 bp / 2 bp per side)

| Spec | Channel | Asset / timeframe | Trades | Return 5 bp | Profit factor 5 bp | Counted? |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `070a4f933a35ffed` | Quantified Strategies | SPY / 1d | 306 | -9.45% | 0.92 | yes, new counted claim |
| `99f40652e5f09068` | PyQuant News | AAPL / 1d | 13 | 466.04% | 16.39 | no, below 20 trades |
| `c46f294ab4230d8a` | 投机实验室 | BTC-USD / 4h | 129 | 33.47% | 1.58 | yes, new counted claim |
| `12dbe5d5ce9a591c` | Quantified Strategies | QQQ / 1d | 323 | -19.08% | 0.85 | no, duplicate of 1d4909dc59397bb2 |
| `9fd477726b3fa164` | Quantified Strategies | QQQ / 1d | 323 | -19.08% | 0.85 | no, duplicate of 1d4909dc59397bb2 |
| `e64e69f71fef67a9` | Quantified Strategies | SPY / 1d | 17 | -1.33% | 0.77 | no, duplicate; also below 20 trades |
| `992699b95352972a` | Quantified Strategies | QQQ / 1d | 177 | -10.01% | 0.86 | no, duplicate of 3e5764b3d4ffed5d |
| `4285d4e62ac719ae` | Quantified Strategies | USO / 1d | 498 | 17.20% | 1.03 | no, duplicate of ccef35102b853e9f |
| `4bf8aad438234c1b` | Algomatic Trading Database | QQQ / 1d | 373 | -35.73% | 0.71 | no, duplicate of 72f7f1619a73a26d |
| `2d7fd8dac1e3bcf9` | PyQuant News | BTC-USD / 1h | 269 | 319.74% | 1.97 | no, duplicate of 7be39b3ee9ba48ff |

### Scorecards at both cost levels (rules, caps and thresholds unchanged)

| Channel | Tested claims | Trades | Score 5 bp | Band 5 bp | Score 2 bp | Band 2 bp | Change |
| --- | ---: | ---: | ---: | --- | ---: | --- | --- |
| The Algorithmic Advantage | 1 | 196 | 58.13 | gray | 60.56 | gray | unchanged; 1 claim, 196 trades |
| PyQuant News | 6 | 2639 | 22.26 | black | 25.83 | black | was 27.65/31.22 black, 6 claims, 2,639 trades; duplicate penalty 5 -> 10 |
| Algomatic Trading Database | 4 | 1288 | 12.39 | black | 20.44 | black | was 17.39/25.44 black, 4 claims, 1,288 trades; duplicate penalty 5 -> 10 |
| The Rumers | 5 | 1486 | 11.39 | black | 20.00 | black | unchanged scores and bands; 5 claims, 1,486 trades |
| 罗尼交易指南 | 3 | 2353 | 6.95 | black | 9.17 | black | unchanged scores and bands; 3 claims, 2,353 trades |
| Quantified Strategies | 33 | 23492 | 0.00 | black | 5.14 | black | was 2.11/9.90 black, 32 claims, 23,186 trades; duplicate penalty stays at the 20 cap |
| 投机实验室 | 21 | 25867 | 0.00 | black | 0.00 | black | was 0.00/0.00 black, 20 claims, 25,738 trades; duplicate penalty stays at the 20 cap |
| The Inner Circle Trader | 0 | 0 | — | gray | — | gray | unchanged; 0 tested claims |
| HangukQuant Research | 0 | 0 | — | gray | — | gray | unchanged; 0 tested claims |

**Band changes: none at either 5 bp or 2 bp per side.** Scores changed where multiple-testing N rose from 85 to 95 and where duplicate-rule penalties rose; every channel keeps its prior band. Forward bands rebuilt with no band or row-value change. Site rebuilt: 131 pages, 30 channels, 73 tested claims, 57,321 trades, 95 tested-rule rows, 99 rule cards.

### Blocked specs grouped by reason (all 130 reviewed)

Group counts: **needs exact period or threshold 23**, **needs stop or target 11**, **needs an entry block 71**, **needs an indicator 9**, **needs data 16**. After the quote fills: 10 ready and 120 still blocked. Each blocked reason below is the one-sentence exact missing item; an unblocked row keeps its original missing field for the grouping record.

#### Needs exact period or threshold (23)

| Spec | Channel | Missing field | Outcome after quote review |
| --- | --- | --- | --- |
| `070a4f933a35ffed` | Quantified Strategies | RSI entry threshold/lookback, direction and RSI(2) exit threshold | Unblocked (field_source: quote) |
| `10c6937ce7652fcf` | Quantified Strategies | numeric opening gap-down threshold (and NQ vs QQQ asset/timeframe) | The text does not state a numeric gap-down threshold, and it names NQ rather than QQQ daily. |
| `1964df721b64778a` | Quantified Strategies | eligible weekday, IBS threshold, entry timing and previous-high lookback | The text names a weak-Monday low-IBS TLT pullback with a previous-high exit but gives no numeric IBS threshold, eligible weekday, entry timing or previous-high lookback. |
| `1a738d761dc090f6` | Quantified Strategies | SMA periods, fixed holding period, direction for the 20-day EMA study and which study applies | The stored text describes a SPY 20-day EMA study and downward/upward SMA crosses with a fixed hold but states no SMA periods, holding length, EMA-study direction or which study the rule uses. |
| `34886288fa24e0e4` | Quantified Strategies | VIX breakout threshold and lookback window | The VIX-breakout section says only that a breakout can flag a change in conditions and gives no breakout threshold or lookback window. |
| `368b44bc7323a92d` | Quantified Strategies | 52-week-high entry threshold, holding period, exit and rebalance rules | The article defines distance from the 52-week high but gives no entry threshold, holding period, exit rule or rebalance rule for the study. |
| `3752d7c70de0ed63` | Quantified Strategies | VIX breakout threshold and lookback window for the short signal | The VIX-breakout section gives no breakout threshold or lookback window for the SPY short entry. |
| `8079c398e6e3c308` | Quantified Strategies | new-high/pullback lookback, entry threshold and exit rule | The SPY new-high-then-pullback entry describes only the sequence and gives no numeric new-high or pullback trigger, N-day lookback or exit rule. |
| `82b09a70151586df` | Quantified Strategies | Bollinger band period and width/multiplier, middle-average period and exit rule/threshold | The post calls the trigger a move above Bitcoin's upper Bollinger band around a moving average but states no band period, width/multiplier, middle-average period or exit rule. |
| `9ff1a89390a267ad` | Quantified Strategies | SMA period(s) and fixed holding-period length | The post describes buying either an SMA downward cross or upward cross and exiting after a fixed holding period, but states neither the SMA period nor the holding-period length. |
| `aabf672662394194` | Quantified Strategies | Bollinger band period/width, middle-average period and exit threshold | The post describes only a Bitcoin upper-band breakout with a central-average exit reference and gives no band period/width, middle-average period or exit threshold. |
| `b20b3bed1dd401f8` | Quantified Strategies | RSI period and oversold entry threshold | The post names an RSI-pullback setup that buys weakness and exits above the previous session's high, but states neither the RSI lookback nor the oversold threshold. |
| `d107a6244f95cd06` | Quantified Strategies | Bollinger band period/width and middle-average exit threshold (long and short are separate tests) | The post describes only qualitative upper-band long and lower-band short Bitcoin breakouts and states no band period/width or recovery exit threshold. |
| `d66ee8fb44a53a92` | Quantified Strategies | Bollinger band period/width and recovery exit threshold for the lower-band short | The post only says the lower-band short sells after a downside break and buys back as price recovers, without a band period/width or recovery exit threshold. |
| `d984144ef4209d2f` | Quantified Strategies | 3-day RSI oversold threshold and close-based recovery exit threshold | The post states the 3-day RSI, next-open entry and close-based recovery exit, but gives neither the oversold threshold nor the recovery exit level. |
| `f7b257ac02d48bb2` | Quantified Strategies | breakout lookback period and exit rule (200-day trend filter is stated) | The quote states the 200-day trend filter and says price must be above the long average before a breakout, but gives no breakout lookback and no exit rule. |
| `77c49dd516ddb9d9` | PyQuant News | short-term and long-term SMA periods | The stored article gives a short/long SMA crossover rule with reverse-cross exit but states neither SMA period in the text or code. |
| `99f40652e5f09068` | PyQuant News | long-term SMA period | Unblocked (field_source: quote) |
| `0d1e7f02ea4e3a74` | The Rumers | Numeric VWAP-extension threshold and entry timing (20% of daily ATR; next candle breaks prior candle high/low) | The ATR period for the 20%-of-daily-ATR VWAP extension is not stated and the YM stop/target are ambiguous between examples. |
| `9d27f260b2d41899` | The Rumers | RSI period (no numeric period stated; only 'standard settings') | The transcript never states a numeric RSI period (only 'standard settings'), so the RSI entry block cannot be parameterized; the rest of the rule is explicit. |
| `6bfc9527805424f0` | Algomatic Trading Database | MACD fast/slow/signal periods, histogram pullback length and Hull MA period | The post states the MACD-above-zero/histogram-hook/Hull MA entry and 3-day-or-10-day exits, but gives no MACD fast/slow/signal periods, histogram pullback length or Hull MA period, and the code block is absent. |
| `f6f28751b9f7c62d` | Algomatic Trading Database | exit high lookback X (days) | The post leaves the exit high lookback as placeholder X with no numeric value, while the stated 10-day period applies only to the momentum entry. |
| `f23b2e4713493d16` | 投机实验室 | ADX numeric threshold | The ADX threshold is 50, but the claim quote points at the preceding Vegas section and the custom community-ADX line plus the chart stop line are undefined. |

#### Needs stop or target (11)

| Spec | Channel | Missing field | Outcome after quote review |
| --- | --- | --- | --- |
| `58ab545adf0dfe81` | Quantified Strategies | ATR stop lookback/multiplier and bullish/bearish opening-range definition | The article gives a 5-minute opening-range bracket, relative-volume > 100%, top-20 stocks-in-play filter and end-of-day exit, but an ATR-based stop has no ATR lookback or multiplier (and no single-stock SPY rule). |
| `d2d9bf1272112636` | Quantified Strategies | executable calendar entry at the open of options expiration week and exit at the close of expiration day | The rule needs an options-expiration-week calendar block (open Monday of OPEX week, exit Friday/third-Friday holiday rule), and no matching engine block exists. |
| `69995e3a5f9e4241` | PyQuant News | exit/target block (hold position until the next support/resistance signal flips it) | The support/resistance levels come from unstored MenthorQ Gamma data, so the entry levels cannot be rebuilt from stored OHLCV. |
| `66fbcf8c11e589a2` | The Rumers | Executable target/exit block for 'target back to the high' (high of day/range high; no lookback stated) | The target “back to the high” has no stated lookback, and the quote example is on 5m while the spec is set to 1d. |
| `962a2382a8d74440` | The Rumers | Executable target/exit block (only a previously marked support zone is stated; no numeric level or lookback) | The text gives only a discretionary previously marked support zone as the take-profit target (no numeric level or lookback), so no reproducible target block exists. |
| `4bf8aad438234c1b` | Algomatic Trading Database | exit/target rule (close above 5-period moving average or typical price) | Unblocked (field_source: quote) |
| `075f5b1c6a06b2ba` | 罗尼交易指南 | entry-anchored exit/target and executable entry trigger/stop | The crude-oil commentary only points to a Fibonacci 50%/61.8% pullback watch area and gives no reproducible entry-anchored target, entry trigger or stop. |
| `7dd7a2e59fa9c354` | 罗尼交易指南 | entry-anchored target/exit rule and matching asset | The quoted passage discusses a different product around its price levels and gives a 1:1/1:2 short target without an entry-anchored target or executable entry/stop for GOLD. |
| `8bbb9c03af4f2f80` | 罗尼交易指南 | entry-anchored target/exit rule for GOLD | The quote actually discusses a different market (SOL) and gives extension targets (100%/161.8%) without an entry price, stop or reproducible exit rule for GOLD. |
| `22b65b03c9dadd2f` | 投机实验室 | fixed/engine-mappable target or exit rule (take-profit at next hand-drawn support/resistance line) | The target is only the next manually drawn support/resistance line, so no fixed price or engine-mappable exit condition is stated. |
| `379ba5de8f0d8d81` | 投机实验室 | engine-mappable target/exit rule for partial take-profit at previous breakout high/key resistance | Target/exit is explicit, but the engine still lacks the partial swing-level exit and bull-flag/SMT entry block needed to run it. |

#### Needs an entry block (71)

| Spec | Channel | Missing field | Outcome after quote review |
| --- | --- | --- | --- |
| `0e1ebac63e564586` | Quantified Strategies | ES gap-down reversal entry trigger, stop and exit rules | Section 1 gives only trade counts and results for the ES intraday gap-down reversal; the stored text does not state the qualifying gap, entry time, stop or exit. |
| `12dbe5d5ce9a591c` | Quantified Strategies | executable QQQ strategy entry and exit rules | Unblocked (field_source: quote) |
| `41af7ed9e8b73882` | Quantified Strategies | executable OPEX-week entry and exit timing | The rule needs an options-expiration-week calendar block (open Monday of OPEX week, exit Friday/third-Friday holiday rule), and no matching engine block exists. |
| `4285d4e62ac719ae` | Quantified Strategies | short/long entry and exit actions | Unblocked (field_source: quote) |
| `50d350904572417b` | Quantified Strategies | specific SPY moving-average period, direction and exit rule | The excerpt contrasts traders buying above and below an average but gives no specific average period, direction or exit rule tied to the claim. |
| `5964ba0d8dcba120` | Quantified Strategies | executable fair-value-gap entry block | The entry needs a fair-value-gap block that marks the three-candle midpoint, waits up to 12 bars and enters on the next open, and no matching engine block exists. |
| `7c1be617e41ab824` | Quantified Strategies | SPY afternoon-momentum entry trigger, distance-to-average filter parameters and exit | The text moves from the SPY afternoon-momentum study title straight to Bitcoin and states no entry trigger, distance threshold, average period or exit rule for SPY. |
| `992699b95352972a` | Quantified Strategies | one executable entry/exit rule (quote only lists three QQQ study summaries) | Unblocked (field_source: quote) |
| `9fd477726b3fa164` | Quantified Strategies | executable entry and exit rule (quote is only the article's summary list) | Unblocked (field_source: quote) |
| `a007832cdf55d720` | Quantified Strategies | band formula: 25-day average high-low range, 10-day high and 2.5x multiplier | Entry needs a composite block: 10-day high minus 2.5 times the 25-day average range with IBS below 0.3, and no matching engine block exists. |
| `e64e69f71fef67a9` | Quantified Strategies | individual executable entry and exit rules behind the five-strategy portfolio summary | Unblocked (field_source: quote) |
| `f0d296ec90d2c781` | Quantified Strategies | strategy entry, exit and band/level rules (quote is a data-timing illustration) | The quote is only an example about Bitcoin daily close timing around a hypothetical $70,000 level, and the stored text provides no strategy entry, exit or band parameters. |
| `f3a68dbb70375802` | Quantified Strategies | confirmation trigger after RSI drops below 30 (and a fixed trend moving-average period; context only says 'like the 200-day') | The post gives the 5-day RSI, an RSI below 30 pullback and an RSI 50 exit, but does not define the confirmation trigger required to enter or fix the trend moving-average period. |
| `2d7fd8dac1e3bcf9` | PyQuant News | executable MA crossover entry rule (SMA periods 50/200 and crossover direction) | Unblocked (field_source: quote) |
| `3bd74b2975beb647` | PyQuant News | executable calendar entry and exit schedule (month-start short and seven-days-before-month-end long) | The month-start short/cover-after-five-days and seven-days-before-month-end long calendar schedule is not expressible with the existing calendar blocks, and the exact trading-day offsets are required. |
| `55bcb5a8210b6a6d` | PyQuant News | executable entry rule (buy Apple daily and hold) | The example is buy-and-hold with no stated exit or stop, so it cannot be sized as a fixed-risk trade without inventing one. |
| `60ed419f58f29bf4` | PyQuant News | executable month-end TLT/SPY entry and exit schedule | The TLT/SPY month-end swap needs a paired two-asset calendar block, and the exact offset for the seven-days-before-month-end leg is not stated. |
| `e7c0dd3354c26112` | PyQuant News | executable month-end TLT/SPY entry and exit schedule | The TLT/SPY month-end swap needs a paired two-asset calendar block, and the exact offset for the seven-days-before-month-end leg is not stated. |
| `0dade134e3b77712` | The Rumers | Timeframe (1h) | No stored NQ 1h bars exist (only NQ 1m), so the spec remains data-blocked. |
| `12347f0f41fb8cd8` | The Rumers | Timeframe (1h) and RSI period | The RSI period is not stated (only “standard settings”) and no stored ES 1h or 15m bars exist, so the spec remains blocked. |
| `1d06f47299b8080d` | The Rumers | Asset (AAPL) | No stored AAPL 15m or 5m bars exist (only daily AAPL), so the spec remains data-blocked. |
| `381dc039380965f2` | The Rumers | Asset is TSM (not AMD) and timeframe is not stated | The TSM example never states a chart timeframe, and the stored data has no TSM intraday bars. |
| `39e71ecdd2371f00` | The Rumers | Asset (YM) | The entry needs a sneaky-pivot sequence block (three bars holding the pivot then a close above the prior high), and no matching engine block exists. |
| `3dac300833062768` | The Rumers | Asset (NQ) | No stored NQ 1h bars exist (only NQ 1m), so the spec remains data-blocked. |
| `4207323825924254` | The Rumers | Timeframe (5m) | No stored TSLA 5m intraday bars exist (only daily TSLA), so the spec remains data-blocked. |
| `48ea91169b62dd9a` | The Rumers | Timeframe (5m) | The chart timeframe is not stated inside the ±4,000-character context window, so the spec cannot select a dataset. |
| `4a2d64586f793f45` | The Rumers | 5-minute power-of-tower/John Wick entry setup and single numeric target (text gives 50–100% of range) | The engine still lacks an exact power-of-tower/John Wick 5-minute entry block, no stored META 5m bars exist (only 15m), the ATR period is not stated, and the target is a 50–100% range rather than one number. |
| `4aead28691501412` | The Rumers | Timeframe and executable entry (quote is retrospective TSM commentary, not a rule) | The quoted passage is retrospective TSM commentary ('short selling is the dumbest possible thing') and the ±4000 window never states TSM's chart timeframe or a fresh entry trigger for this quote. |
| `6526f7ad1e5b84ea` | The Rumers | Timeframe (5m) | No stored TSLA 5m intraday bars exist (only daily TSLA), so the spec remains data-blocked. |
| `6d2d37c2099ab0f1` | The Rumers | Asset, direction, entry trigger and timeframe (Meta short, 5m, next candle breaks prior red low) | No stored META 5m bars exist (only 15m), the ATR period is not stated, and the stop/target include VWAP/2:1 alternatives. |
| `7265874122edaca4` | The Rumers | Asset | No asset or ticker is named anywhere in the stored video transcript, so no market data can be selected. |
| `adb89b74dde7ac7e` | The Rumers | Timeframe (5m) and executable box entry/target | The QQQ 5m trade-box rule needs a box top/bottom entry block and a midpoint/opposite-side target block, and neither exists. |
| `c3533c6ccf4afa5a` | The Rumers | Timeframe (1h bias with 15m entry confirmation) | No stored ES intraday bars exist and the rule additionally requires 15m confirmation data, so the spec remains data-blocked. |
| `e8c8f701091ab197` | The Rumers | Asset | No asset or ticker is named anywhere in the stored transcript; it only refers generically to the futures market. |
| `e94db514f94d59e6` | The Rumers | Executable entry, exit and timeframe for the quoted breakout remark | The quoted passage only recalls buying breakouts early in the speaker's career and gives no executable entry, exit or timeframe for that remark; the later RSI strategy does not define this old quote (and still omits a numeric RSI period). |
| `f2eb96cd35bb62a1` | The Rumers | Asset (AAPL) | No stored AAPL 15m or 5m bars exist, and this setup duplicates 1d06f47299b8080d. |
| `fcbcf704904da589` | The Rumers | Executable pitchfork entry trigger and stop (three-to-five red candles + green candle break) | The entry is a chart-pattern sequence (pitchfork) not yet represented by an existing entry block, and context names ENQ futures with a 5-minute entry rather than QQQ 1h. |
| `580589a7dfcb1b44` | The Inner Circle Trader | chart timeframe and repeatable entry trigger | The stored context around the quote is discretionary trade-review commentary and states neither the chart timeframe nor a repeatable entry trigger. |
| `775eef2485eeb021` | The Inner Circle Trader | chart timeframe and repeatable entry trigger | The quote is hypothetical retrospective commentary with no stated chart timeframe or repeatable entry rule, and the title names NQ futures while the claim stores QQQ. |
| `4db51ce26cac1524` | Algomatic Trading Database | numeric entry, exit and stop rules (post is only a strategy summary) | The post is only a bullet summary of the FTSE RSI-divergence strategy and states no numeric entry, exit or stop rules. |
| `8fa4366805a035b1` | Algomatic Trading Database | executable linear-regression hook period, exit and stop levels | The post only summarizes the linear-regression hook strategy and gives no numeric period, exit level or stop; the detailed rule is already carried by tested spec 72f7f1619a73a26d. |
| `0665fe0baeeda459` | 罗尼交易指南 | executable entry trigger, stop and target | The gold commentary only names a resistance/trendline short area and gives no executable entry trigger, stop distance or target. |
| `15a0e1be6d4ee4e7` | 罗尼交易指南 | asset-consistent executable entry trigger, stop and exit | The quote is Bitcoin commentary and the nearby ETH remarks only describe a discretionary trendline/Fibonacci pullback with no executable entry trigger, stop or exit on 4h. |
| `71a036839ceda9d3` | 罗尼交易指南 | executable entry trigger, stop and target | The 4-hour passage describes a trendline breakdown/retest and range top without a numeric entry trigger, stop or target, and part of the quoted window refers to another product rather than BTC. |
| `7fbcd28d7060e30e` | 罗尼交易指南 | executable entry trigger, stop and target | The crude-oil commentary only says to watch a support/resistance flip and retest and gives no executable entry trigger, stop distance or target. |
| `828481f65ad47b1b` | 罗尼交易指南 | direction and executable weekly entry/exit rule | The excerpt mixes long and short ETH remarks on small intraday timeframes and states no weekly direction or executable entry, stop or exit for ETH. |
| `8cc20ee4a5e2223e` | 罗尼交易指南 | executable entry trigger, stop and target | The crude-oil section only says to wait for a Fibonacci 50%/61.8% pullback and gives no executable entry trigger, stop distance or target. |
| `8e845fcbc489dd7e` | 罗尼交易指南 | direction and executable 4h entry/stop/exit rule | The quote mixes bullish small-timeframe retest remarks with 4-hour range-top short comments and gives no single direction, numeric entry trigger, stop or target. |
| `b6c033757dba3b7f` | 罗尼交易指南 | timeframe (weekly not stated) and executable entry/stop/target | The crude-oil excerpt refers to a small-timeframe Fibonacci pullback, does not state a weekly chart, and gives no numeric entry trigger, stop or target. |
| `d81a435260975a9d` | 罗尼交易指南 | numeric entry trigger, stop and target | The gold commentary is discretionary: it says to short a shallow high breakout/triple pressure but gives no numeric entry trigger, stop distance or target. |
| `16883c57d299fbed` | 投机实验室 | chart timeframe and executable order-flow/value-profile confirmation | The transcript names EURUSD/USDJPY and the New York session but no chart timeframe, and its entry needs live order-flow/low-volume-node confirmation the engine cannot evaluate. |
| `1ba34fb5609c1898` | 投机实验室 | asset or scan universe (no single ticker; video uses crypto daily gainers and stocks) | No single asset is named; the creator says to scan crypto daily gainers or stocks, so a market series cannot be selected without guessing. |
| `1d95ad66bb2012ee` | 投机实验室 | asset/ticker and correct executable entry block (direction long is explicit in context) | No specific stock ticker is named and the extracted entry block is an exit sentence, so the spec still has no asset or executable entry. |
| `1f79f64c794c7db5` | 投机实验室 | asset/scan universe and executable entry trigger (PEOPLE is only an example) | This is a ten-trader crypto compilation; PEOPLE appears only as one example and the quote gives no single asset or numeric entry trigger. |
| `29701cf3e07336d8` | 投机实验室 | executable entry condition (subjective 'good price'/Vegas-channel discretion) | The video gives bear-market commentary and says to wait for a subjectively good price or resistance zone; it has no fixed entry trigger, stop or target. |
| `2b30fb9c7de0d80a` | 投机实验室 | asset (Nasdaq futures NQ; timeframe 1m already quoted) | Asset NQ and timeframe 1m are explicit, but the claim rules still capture only one example trade and the engine lacks an IFVG/liquidity-sweep block; stored NQ 1m data also ends 2025-07-25. |
| `3f4910ea6fc35ff9` | 投机实验室 | asset (examples WTI and DAX only) and volume-profile/value-area box entry block | No single asset is named (examples are WTI crude and DAX futures), and the PBD value-area/box logic needs a volume-profile block the engine lacks. |
| `4188bc31ba3ce08a` | 投机实验室 | OTE/Fibonacci entry block with swing anchors, displacement confirmation, and Fib stop/target | The swing anchors, confirmation trigger and Fib levels are explicit, but a new OTE/Fib entry block and stored EURUSD 15m/30m data are still needed. |
| `62fabcf407558fbb` | 投机实验室 | asset or scan universe (no single ticker; crypto and stock examples) | The rule is a generic short scan across crypto daily gainers or stocks and names no single asset, so no market series can be selected. |
| `6a22e371a10acab1` | 投机实验室 | direction (long-only momentum) | Direction is explicit, but the current spec uses a single SOL example rule on BTC and the general long-only leader-pivot entry block is not implemented. |
| `7f0e337371e892c5` | 投机实验室 | executable ICT POI/sweep entry trigger | The ICT POI/liquidity-sweep entry trigger is not explicit enough to code; context shows both long and short examples but no mechanical entry rule. |
| `8477b0908b514df5` | 投机实验室 | order-flow footprint/delta imbalance entry trigger | The entry requires order-flow footprint/delta imbalance and value-area signals that the engine and stored data do not provide. |
| `9cf3bd72ebe969ea` | 投机实验室 | tradeable asset ticker | No single tradeable ticker is named (only discretionary small-cap examples) and the rule requires news, float and order-book screening data. |
| `a64118e0dd753009` | 投机实验室 | order-flow footprint/absorption entry trigger | The entry requires order-flow footprint/delta absorption and value-area signals that are not stored and have no engine block. |
| `b6303b2784f99fa5` | 投机实验室 | direction | Direction is explicit, but the 5m pivot entry (low followed by three bars that hold it, then a bullish close above the prior high) has no matching engine block. |
| `b998bd3bfdc8412c` | 投机实验室 | tradeable asset ticker | No specific tradeable ticker is named; the rule screens a discretionary hot-sector stock universe with EMA/AVWAP and multi-timeframe conditions. |
| `ba1d93ebe1fd19db` | 投机实验室 | tradeable Forex pair and executable FVG trigger | No specific Forex pair is named and the ICT FVG/liquidity-sweep entry is described only as a general model. |
| `c46f294ab4230d8a` | 投机实验室 | direction | Unblocked (field_source: quote) |
| `cc1846b029c1f5b3` | 投机实验室 | tradeable asset ticker and executable open/entry rule | No single tradeable ticker or executable entry rule is given; the clip is discretionary scalping on hot Korean stocks and needs Level-2 order-book/tick data. |
| `daf9ffa034ac3465` | 投机实验室 | executable entry and exit rule | The quoted passage is a trader story about a discretionary bull-flag bet with no explicit entry trigger, stop or exit. |
| `eabf8a3475c19c76` | 投机实验室 | asset ticker | No tradeable asset ticker is named for the otherwise explicit daily outside-bar rules. |

#### Needs an indicator (9)

| Spec | Channel | Missing field | Outcome after quote review |
| --- | --- | --- | --- |
| `7c65c9220b6d7f42` | The Rumers | EMA separator entry block (9 EMA period is stated; no numeric extension threshold or timeframe) | The transcript states the 9 EMA, target reconnection and low/9-EMA stop, but never states a numeric extension/separation threshold or timeframe, so the separator entry cannot be parameterized. |
| `3122c5dca91047d0` | Algomatic Trading Database | ProRealCode RSI Divergence plot/pivot lookback definition | The stored post gives RSI Divergence settings [3, 40, 70, 20] and the +/-1 exit meaning but not the ProRealCode indicator's plot/pivot lookback definition or code, so the indicator cannot be configured. |
| `6048d8676eb68e39` | Algomatic Trading Database | ProRealCode RSI Divergence plot/pivot lookback definition | The post gives the 10/40-day MA filters, RSI Divergence settings [3, 40, 70, 20] and 5%/2.5% stops, but not the ProRealCode indicator's plot/pivot lookback definition or code, so the indicator cannot be configured. |
| `ab029c390a2674bd` | Algomatic Trading Database | ProRealCode RSI Divergence plot/pivot lookback definition | The stored post gives the MA filters, RSI Divergence settings [3, 40, 70, 20], +/-1 exit and 5%/2.5% stops, but not the ProRealCode indicator's plot/pivot lookback definition or code, so the indicator cannot be configured (and the article is about FTSE 100, not QQQ). |
| `e6f037e942fc87b0` | Algomatic Trading Database | ProRealCode RSI Divergence plot/pivot lookback definition | The stored post gives the MA filters, RSI Divergence settings [3, 40, 70, 20], +/-1 exit and 5%/2.5% stops, but not the ProRealCode indicator's plot/pivot lookback definition or code, so the indicator cannot be configured (and the article is about FTSE 100, not QQQ). |
| `ea5f0ca4c3070e77` | Algomatic Trading Database | ProRealCode RSI Divergence plot/pivot lookback definition | The stored post gives the MA filters, RSI Divergence settings [3, 40, 70, 20], +/-1 exit and 5%/2.5% stops, but not the ProRealCode indicator's plot/pivot lookback definition or code, so the indicator cannot be configured. |
| `1f7d5f1e9df4a0ff` | 投机实验室 | supported LEVEL/key-level breakout block with bull/bear-flag and four-index SMT divergence filter | The rule needs a bull/bear-flag and four-index SMT divergence model plus a supported LEVEL block, which the engine lacks and the transcript does not turn into a clean single-asset trigger. |
| `6e4d703c654981c1` | 投机实验室 | VWAP intraday indicator block (and QQQ intraday data for parabolic short) | The parabolic short needs intraday VWAP and 10/20-day MA exits, but the engine has no VWAP block and the claim is mapped to daily QQQ. |
| `7505c4d8eb0901e0` | 投机实验室 | supported Vegas-tunnel entry block (EMA144/169 tunnel, EMA576/676 direction, EMA12 filter) | Periods and rules are explicit, but the engine still lacks a dynamic EMA676 close-stop and partial 1R exit block, and the current spec maps to an unsupported LEVEL block. |

#### Needs data (16)

| Spec | Channel | Missing field | Outcome after quote review |
| --- | --- | --- | --- |
| `4780868ba7dbd38f` | Quantified Strategies | historical Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituents | The article tests entry points from 1 to 21 trading days before inclusion using Norgate historical constituents, but the repo has no per-row additions calendar or daily bars for added/delisted constituents. |
| `5f20080ff1a1c2b7` | Quantified Strategies | historical Nasdaq-100 additions calendar with source and daily bars for added/delisted constituents | The article tests pre-inclusion entries 1 to 21 days before inclusion using Norgate historical constituents, but the repo stores no per-row additions calendar or added/delisted constituent daily bars. |
| `87b46f83d5bd132c` | Quantified Strategies | historical Nasdaq-100 additions calendar and daily bars for added/delisted constituents; fixed holding period N | The post gives the post-inclusion entry rules and tests 1-21 day holds (with a 5-day illustration), but the required historical Nasdaq-100 additions calendar and added/delisted constituent bars are not stored. |
| `981f993b53252bfe` | Quantified Strategies | historical Nasdaq-100 additions calendar and daily bars for added/delisted constituents; fixed holding period N | The post says to buy an added stock at the next open and sell at the close of day N, testing 1-21 days, but no historical Nasdaq-100 additions calendar or added/delisted constituent bars are stored. |
| `9ba4ba09b0d19c74` | Quantified Strategies | historical Nasdaq-100 additions calendar and daily bars for added/delisted constituents (N=5 is stated in the quote/context) | The quote states a 5-day hold after inclusion and the context gives the entry rules, but the required historical Nasdaq-100 additions calendar and added/delisted constituent bars are not stored. |
| `b1277aff0ab481be` | Quantified Strategies | exact US equity ETF ticker and July 1998-September 2026 1-minute history | The post does not name the liquid US equity ETF behind the 2-period RSI <10 entry / >80 exit rule and stored 1-minute history covers only 2026, not the stated July 1998-September 2026 sample. |
| `8939411ec25d22be` | The Rumers | Stored 1h GOLD/GLD bars | No stored 1h gold series exists (stored GLD is daily only), so the rule cannot be run without new data. |
| `06c9dd802ffd914c` | 罗尼交易指南 | stored GLD 15m data | No stored GLD 15m price series exists, and the discretionary 15-minute gold commentary also gives no executable entry trigger, stop or target. |
| `133d61d8098dad49` | 投机实验室 | weekly BTC data (stored Binance BTC series has no weekly bars); exact large/small timeframe pair too | No stored weekly BTC series exists, and the transcript only lists example timeframes (weekly/daily/4h with 1h/15m/5m) rather than one executable pair. |
| `1476abb0f1665be8` | 投机实验室 | QQQ 1m bars for missing sessions 2026-02-02 and 2026-02-03, order-flow/options data, and value-area/POC block | The two missing QQQ 1m sessions, order-flow/options data and a value-area/POC engine block are unavailable, and the transcript cannot fill them. |
| `4d0bb112c0f237eb` | 投机实验室 | NVDA 4h price data (stored NVDA is daily only) | No NVDA 4h series is stored, so the explicit Supertrend/AI long rule cannot run without new data. |
| `7c516c7303459e38` | 投机实验室 | NQ 30-second and 2026 1m bars; divergence pivot lookback | Needs 30-second and 2026 NQ 1-minute bars plus an explicit pivot/divergence lookback and Fibonacci entry/target block. |
| `843aff8604e1485e` | 投机实验室 | stored NQ 5m bars | No stored NQ 5-minute price series exists. |
| `9de8c230f77bfd60` | 投机实验室 | stored NQ daily bars | No stored NQ daily price series exists. |
| `c81acb0abd8f34c9` | 投机实验室 | MNQ 5m volume and order-flow/options GEX data | Needs Micro E-mini Nasdaq-100 5m volume plus order-flow footprint/delta, value-area/POC and options GEX data. |
| `daa6bc9c8d34da4d` | 投机实验室 | order-flow footprint/delta, volume-profile and options GEX data | Needs order-flow footprint/delta, volume-profile and options GEX data (and an order-flow block) before the stated absorption setup is executable. |

### What is still blocked and what the owner can unblock (after this pass: 115 blocked)

- **Stored data needed (13 data + parts of 9 both):** NQ 1h bars; ES 1h and 15m bars; AAPL 15m/5m bars; TSLA 5m bars; META 5m bars; TSM intraday bars; EURUSD 15m/30m bars; NQ 1m bars covering the creator’s current test period after 2025-07-25; FTSE daily bars for the two Algomatic FTSE specs; and SPY support/resistance levels from the MenthorQ Gamma chart (not OHLCV). Order-flow footprint/delta, volume-profile/value-area/POC, Level-2/order-book and options GEX data are not stored.
- **Engine blocks still needed:** flat two-leg TLT/SPY month-end swap (with an exact calendar-vs-trading-day offset); trade-box entry and midpoint/opposite-side target; pitchfork/Andrews with fixed anchors; sneaky-pivot sequence; OTE/Fibonacci entry; IFVG/liquidity-sweep; leader-pivot long momentum; 5m pivot hold entry; power-of-tower/John Wick 5m; prior-candle break short; order-flow value-area/POC blocks; dynamic EMA676 close-stop with partial 1R exit; partial swing-level exit with bull-flag/SMT entry; intraday VWAP block. Implemented new blocks: `fair_value_gap`, `range_band_ibs`, `opex_week_entry`, `opex_day_entry`, `month_flow_schedule`, exits `opex_day_exit`, `month_flow_exit`.
- **Rule detail still unstated:** ProRealCode RSI Divergence plot/pivot lookback and code (5 specs); EMA separator extension threshold/timeframe; Vegas-tunnel near-entry threshold, volume-average period, 24-hour wait timeframe and dynamic EMA676 stop/partial 1R exit; bull/bear flag + four-index SMT divergence key-level rule; pitchfork anchors; sneaky-pivot level/stop/target; trade-box entry/stop/target thresholds; power-of-tower ATR period and 50–100% range target; prior-candle-break ATR period and VWAP/2:1 stop/target choice; seven-day-before-month-end calendar-vs-trading-day offset in the TLT/SPY rule; ATR period for the 20%-of-daily-ATR VWAP extension; RSI period for ES (“standard settings” only); TSM timeframe; YM stop/target choice between examples; “back to the high” target lookback; ADX community-indicator and stop-line definitions; and the discretionary 罗尼/Inner Circle posts with no executable entry, stop or target.
- **Owner review:** confirm the documented plain MACD 12/26/9 default for the 半神 MACD test `c46f294ab4230d8a`, the documented `signal_bar_extreme` default stop used by the 5 new specs where the quote gives no stop (all marked `interpretation: default`), and decide whether the repo should fund or skip the missing intraday datasets above. Duplicate specs are run as separate result rows and excluded from counted means by the unchanged scorecard dedup rule.


## Owner decisions and rerun pass (2026-12-30): 217 specs = 85 done, 2 no signal, 130 blocked; site 116 pages

`data/backtest/summary.json`: **217 specs** = **85 done**, **2 no signal**, **130 blocked** (112 rule, 9 indicator, 3 both, 6 data), **0 not run**. Multiple-testing attempts N = **85**. All five owner decisions are applied (details in `docs/data-quality.md`, `docs/data-gaps.md`, `docs/data.md`): (1) 838 remaining intraday equity bars / 1,070 minutes accepted as a limit (manifest `accepted_limits`, not an open flag); (2) close-only skip enforced in OHLC backtest blocks via `DEFAULT_OHLC_START = "2000-01-01"` with tests; (3) HUBB/NVR pre-split periods excluded in backtests via manifest per-symbol `start_date`/`split_date` (data kept); (4) daily BTC-USD rebuilt from Binance BTCUSDT 1d UTC from 2017-08-17 with Yahoo only before 2017-08-17 (overlap 0/3,421 days >1%, max 0.51%); (5) 19 specs rerun with `meta.rerun_reason`. No threshold, cap, cost or band rule changed; no paid spend.

### Rerun results (19 specs; 5 bp / 2 bp per side)

| Spec id | Channel | Asset / timeframe | Window change | Trades before -> after | Return 5 bp before -> after | Return 2 bp before -> after | Rerun reason (short) |
| --- | --- | --- | --- | ---: | --- | --- | --- |
| `066299cf3dc5d91d` | Quantified Strategies | MLM / 1d | close-only skip; start 2000-01-03 | 1,560 -> 1,232 | -89.89% -> -79.93% | -80.18% -> -66.16% | Close-only OHLC skip |
| `1f8dcaf0f4b7d1c0` | PyQuant News | AAPL / 1d | close-only skip; start 2000-01-03 | 1,527 -> 819 | -100.00% -> -91.98% | -100.00% -> -89.35% | Close-only OHLC skip |
| `35f79339ad39c787` | PyQuant News | AAPL / 1d | close-only skip; start 2000-01-03 | 395 -> 242 | -61.36% -> +67.51% | -57.74% -> +80.74% | Close-only OHLC skip |
| `3ace55e26575b86a` | PyQuant News | AAPL / 1d | close-only skip; start 2000-01-03 | 28 -> 13 | +441.11% -> +466.04% | +445.07% -> +469.21% | Close-only OHLC skip; now <20 trades, not counted |
| `acac1e17008be39c` | Algomatic Trading Database | ES / 1d | close-only skip; start 2000-01-03 | 488 -> 362 | -72.17% -> -46.15% | -63.66% -> -34.21% | Close-only OHLC skip |
| `06844373f85010dc` | Quantified Strategies | SPY / 5m | 60 -> 2,762 sessions | 25 -> 1,225 | -2.87% -> -65.87% | -1.40% -> -29.01% | 5m SPY history filled 2016-2026 |
| `59e8a56be6858dfd` | Algomatic Trading Database | SPY / 1d (from 5m) | 60 -> 2,762 sessions | 2 -> 119 | -0.31% -> -6.62% | -0.24% -> -1.11% | 5m SPY history; now counted |
| `709048237771f867` | Quantified Strategies | SPY / 5m | 60 -> 2,762 sessions | 47 -> 2,360 | +2.08% -> -90.79% | +4.99% -> -62.26% | 5m SPY history filled |
| `b7a254a0e673c208` | The Algorithmic Advantage | SPY / 5m | 60 -> 2,762 sessions; was no_signal | 0 -> 11 | — -> +3.95% | — -> +4.63% | 5m SPY history; set ready, <20 trades |
| `36b0616e442cdbe1` | 投机实验室 | QQQ / 1d (from 5m) | source rows filled; was no_signal | 0 -> 2 | — -> +1.23% | — -> +1.35% | 5m QQQ history; set ready, <20 trades |
| `a705487a122f33fb` | 投机实验室 | QQQ / 1d (from 5m) | source rows filled; was no_signal | 0 -> 3 | — -> +0.37% | — -> +0.55% | 5m QQQ history; set ready, <20 trades |
| `c00eaa4cf140ac2b` | The Rumers | QQQ / 15m | early-close bars removed | 362 -> 361 | -43.30% -> -42.89% | -29.63% -> -29.16% | 2 off-grid 18:00Z bars removed |
| `cab3112311184766` | 投机实验室 | QQQ / 5m | early-close bars removed | 603 -> 602 | -49.14% -> -48.63% | -27.04% -> -26.35% | 2 off-grid 18:00Z bars removed |
| `f5f88f2fee09ca7b` | The Rumers | QQQ / 1h | 2 early-close bars removed | 131 -> 131 | -15.88% -> -15.89% | -9.13% -> -9.14% | Source rows/bars changed |
| `09596bba17a1f4d2` | The Rumers | IWM / 1h | fill + refresh | 470 -> 470 | -32.14% -> -33.00% | -11.05% -> -12.17% | IWM 1h bars changed |
| `76c09414158d2a6f` | The Rumers | IWM / 1h | fill + refresh | 377 -> 377 | -36.67% -> -36.37% | -20.88% -> -20.51% | IWM 1h bars changed |
| `c6efdd89a6679b01` | The Rumers | IWM / 1h | fill + refresh | 377 -> 377 | -36.67% -> -36.37% | -20.88% -> -20.51% | IWM 1h bars changed (duplicate) |
| `ce2bc9c136c8978f` | The Rumers | IWM / 1h | fill + refresh | 145 -> 147 | -13.74% -> -15.17% | -6.27% -> -7.71% | IWM 1h bars changed |
| `d214beb0af74c2c3` | The Rumers | IWM / 1h | fill + refresh | 470 -> 470 | -32.14% -> -33.00% | -11.05% -> -12.17% | IWM 1h bars changed (duplicate) |

### Scorecards at both cost levels (rules and thresholds unchanged)

| Channel | Tested claims | Trades | Score 5 bp | Band 5 bp | Score 2 bp | Band 2 bp | Change |
| --- | ---: | ---: | ---: | --- | ---: | --- | --- |
| Quantified Strategies | 32 | 23,186 | 2.11 | black | 9.90 | black | was 3.35/10.71, 20,001 trades |
| PyQuant News | 6 | 2,639 | 27.65 | black | 31.22 | black | was 31.23/33.69, 7 claims, 3,528 trades |
| Algomatic Trading Database | 4 | 1,288 | 17.39 | black | 25.44 | black | was 13.31/19.78, 3 claims, 1,295 trades |
| The Algorithmic Advantage | 1 | 196 | 58.13 | gray | 60.56 | gray | unchanged |
| The Rumers | 5 | 1,486 | 11.39 | black | 20.00 | black | was 11.50/20.11 |
| 罗尼交易指南 | 3 | 2,353 | 6.95 | black | 9.17 | black | unchanged |
| 投机实验室 | 20 | 25,738 | 0.00 | black | 0.00 | black | was 2.21/5.07; duplicate penalty 10 -> 20 cap |
| HangukQuant Research | 0 | 0 | — | gray | — | gray | unchanged |
| The Inner Circle Trader | 0 | 0 | — | gray | — | gray | unchanged |

Scorecards and site rebuilt (116 pages, 25 channels, 71 tested claims, 56,886 trades, 85 tested-rule rows, 89 rule cards); forward bands rebuilt byte-identical (unchanged). The 3 newly ready specs are below 20 trades, so counted-claim totals change only via `59e8a56be6858dfd` entering and `3ace55e26575b86a` leaving; multiple-testing N rises 82 -> 85. The two newly done duplicate extras (`36b0616e442cdbe1`, `a705487a122f33fb`) put 投机实验室 at the 20-point duplicate penalty cap. Deep validation: 0 hard failures, 628 warnings; full pytest and `scripts/validate.py --samples` passed.

## Discovery five promotion pass (2026-12-30): five channels promoted, 0 complete clusters, 0 new specs

Five discovery picks were added to tracking: 已泰, Laofeng Trading, Financial Wisdom, Data Trader and 交易倫 - AT. The free first pass stored 3 whisper transcripts and produced 26 claims (0 testable), so these five channels have **0 complete clusters and 0 new specs**; existing spec results were not rerun. Summary on merged main **217 specs = 85 done, 2 no signal, 130 blocked, 0 not run** and 395 clusters. Forward scoring rebuilt 1,398 calls across 11 channels (Laofeng 1 call); site rebuilt 30 channels / 121 pages / 71 tested claims / 56,886 trades / 85 tested-rule rows / 89 rule cards; all five new channels show as gray with no tested rule yet.

## Credible queue finish and blocked-spec pass (2026-12-30): 4 blocked specs unblocked, 2 QS waiting clusters built; 188 specs = 82 done, 5 no signal, 101 blocked

`data/backtest/summary.json`: **188 specs** = **82 done**, **5 no signal**, **101 blocked**, **0 not run**. Multiple-testing attempts N = **82** (scorecards compute N from done specs with a random-control percentile; `68d47ced40806c08` is a duplicate of `02ed90d7d29b6c2f` and is **not counted** in QS tested claims). Blocked totals: **89 rule**, **8 indicator**, **3 both**, **1 data-only**. No scoring threshold, band rule, 8-rule black-channel cap, cost assumption or dedup window changed; no claim schema change, so no re-extract or re-cluster was needed (clusters remain **394** on **811 testable claims**). No paid/API spend; `data/youtube`, `data/blog`, `src/youtube`, `src/blog` untouched.

### Small blocks and honest unblocks

- Added exit block **`next_open_exit`** (sell at the next bar open) and exit block **`same_bar_close_exit`** (sell at the entry session close), plus calendar entry rule **`day_before_nth_weekday`** (signal on the prior trading bar so a next-open entry lands on the stated weekday open). Named timing constants in `src/backtest/defaults.py`: `NEXT_OPEN_EXIT_DELAY_BARS = 1`, `SAME_BAR_EXIT_OFFSET_BARS = 0`, `CALENDAR_SIGNAL_ONE_BAR_BEFORE = 1`, `PLAIN_MOVING_AVERAGE_TYPE = "sma"`. Documented in `docs/backtest-methods.md`; unit tests in `tests/test_backtest_extra_blocks.py` (passed).

- **35303c03c0d6376b** (QS SPY daily): reused existing `price_vs_ma` entry and `ema_exit` with the stated 200-day moving average (plain moving average -> documented SMA default), no guessed threshold. Unblocked because the quote states price above/below the 200-day MA.

- **a3b91fc14c0c9bbe** (QS GOLD daily -> stored GLD): `always` close entry + new `next_open_exit`; creator states buy the close and sell the next open; GOLD maps to the stored GLD daily series as in existing convention.

- **930afb32a1e0d7f1** (QS GLD daily): `always` open entry + new `same_bar_close_exit`; creator states buy the open and sell the close.

- **d0fecb79ec7e47f5** (QS QQQ daily): new `day_before_nth_weekday` signal (third Friday, month any) + entry at next open + `same_bar_close_exit`; quote names QQQ and the third-Friday open-to-close short. Effective asset now QQQ (was wrongly TLT from list context).

- **68d47ced40806c08** (QS IWM daily, last waiting cluster): calendar parser extended for “first trading day after June 23” and exit “first trading day in July”; generated and ran; it is the same test as `02ed90d7d29b6c2f` and is flagged duplicate (not counted).

- **9ba4ba09b0d19c74** (QS QQQ daily, last waiting cluster): built and stays **blocked** because it needs licensed Nasdaq-100 index-inclusion data (additions calendar with source per row and added/delisted constituent daily bars; article uses Norgate; QQQ is not the added stock).


### New ready specs and results at 5 bp / 2 bp per side

| Spec id | Channel | Asset / timeframe | Side | Rule | Trades | Win 5 bp | PF 5 bp | Return 5 bp | DD 5 bp | Random pctl | IS / OOS 5 bp | Return 2 bp | PF 2 bp |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| `35303c03c0d6376b` | Quantified Strategies | SPY / 1d | long | Buy above 200-day MA; exit below 200-day MA | 142 | 17.61% | 2.613 | +292.16% | 22.41% | 45.5% | +141.52% / +74.78% | +318.78% | 2.811 |
| `a3b91fc14c0c9bbe` | Quantified Strategies | GLD / 1d | long | Buy close; sell next open (overnight) | 5,531 | 45.45% | 0.759 | -98.56% | 98.56% | 48.5% | -96.48% / -59.11% | -65.00% | 0.928 |
| `930afb32a1e0d7f1` | Quantified Strategies | GLD / 1d | long | Buy open; sell close (intraday) | 4,350 | 35.75% | 0.663 | -98.23% | 98.26% | 87.0% | -94.69% / -66.53% | -82.32% | 0.821 |
| `d0fecb79ec7e47f5` | Quantified Strategies | QQQ / 1d | short | Third-Friday open-to-close short | 251 | 45.02% | 1.300 | +20.32% | 6.87% | 99.5% | +2.53% / +17.35% | +35.42% | 1.555 |
| `68d47ced40806c08` | Quantified Strategies | IWM / 1d | long | Buy close first trading day after Jun 23; sell close first trading day in Jul (DUPLICATE of 02ed90d7d29b6c2f, not counted) | 27 | 14.81% | 0.687 | -5.40% | 7.53% | 33.0% | -3.40% / -2.07% | -3.96% | 0.755 |

`68d47ced40806c08` is flagged duplicate of `02ed90d7d29b6c2f` and excluded from tested claims; QS tested claims rose 28 -> **32** (4 new counted rules). Ready cards are in `docs/strategies/`.

### Scorecards at both cost levels (thresholds and band rules unchanged)

| Channel | Tested claims | Trades | Score 5 bp | Band 5 bp | Score 2 bp | Band 2 bp |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| Quantified Strategies | 32 | 20,001 | 3.35 | black | 10.71 | black |
| PyQuant News | 7 | 3,528 | 31.23 | black | 33.69 | black |
| Algomatic Trading Database | 3 | 1,295 | 13.31 | black | 19.78 | black |
| The Algorithmic Advantage | 1 | 196 | 58.13 | gray | 60.56 | gray |
| The Rumers | 5 | 1,485 | 11.50 | black | 20.11 | black |
| HangukQuant Research | 0 | 0 | — | gray | — | gray |
| The Inner Circle Trader | 0 | 0 | — | gray | — | gray |
| 罗尼交易指南 | 3 | 2,353 | 6.95 | black | 9.17 | black |
| 投机实验室 | 20 | 25,739 | 2.21 | black | 5.07 | black |

QS score fell from 15.88/22.71 to 3.35/10.71 because the four new counted rules include two large negative rule sets; QS stays black at both cost levels. Site rebuilt: **116 pages**, 25 channels, **71 tested claims**, **54,597 trades**, 82 tested-rule rows, 89 rule cards. Forward bands rebuilt (9 channels); thresholds unchanged. Queue (`docs/test-priority.md`): **394 clusters**, 388 eligible, **209 waiting**, 176 covered, 3 black-band repeats held back, 6 incomplete. **Credible waiting = 0 for every credible channel** (Algomatic 0, Algorithmic Advantage 0, Inner Circle 0, PyQuant 0, Quantified Strategies 0, Rumers 0, Hanguk 0). Non-credible waiting: 罗尼交易指南 5, 投机实验室 204 (209 total).

### Blocked specs grouped by exact unmet need (101 specs)

| Group | Count |
| --- | ---: |
| Missing numeric threshold, period, stop, target or lookback | 29 |
| Missing executable entry, exit or setup rule | 24 |
| Missing asset, timeframe or direction | 21 |
| Licensed or complex data (index-inclusion, order-flow, GEX, value-area, missing history) | 10 |
| Indicator definition or context incomplete | 8 |
| Missing executable exit or target definition | 6 |
| Complex setup block or owner detail | 2 |
| Missing stored data series | 1 |

Per-spec exact missing item:

| Channel | Spec id | Asset / timeframe | Blocker | Exact missing item |
| --- | --- | --- | --- | --- |
| Algomatic Trading Database | `f6f28751b9f7c62d` | QQQ / 1d | rule | Exit says today’s close exceeds the high X days ago; X is a placeholder, not a number. |
| PyQuant News | `77c49dd516ddb9d9` | MSFT / 1d | rule | Article names a simple moving average crossover with reverse-cross exit, but does not state the short or long SMA periods in the text or code; choosing periods would guess. |
| PyQuant News | `99f40652e5f09068` | AAPL / 1d | rule | Long-term SMA period is not stated; the extracted quote stops at short_period 50. |
| Quantified Strategies | `070a4f933a35ffed` | SPY / 1d | rule | Quote says “RSI 9 is simply the best level” without stating the entry threshold or direction, or the lookback for the RSI(2) exit above 70. |
| Quantified Strategies | `0e1ebac63e564586` | ES / 1d | rule | Quote is a general discussion of gap fade/continuation data timing and begins “1. ES intraday gap-down reversal” without giving the entry, stop or exit rules. |
| Quantified Strategies | `12dbe5d5ce9a591c` | QQQ / 1d | rule | Quote summarizes four QQQ strategies without giving the entry, exit or calendar rules for any of them. |
| Quantified Strategies | `1964df721b64778a` | TLT / 1d | rule | Quote names a weak-Monday low-IBS weekday pullback and previous-high exit but gives no eligible weekday, IBS threshold, entry timing, or previous-high lookback. |
| Quantified Strategies | `1a738d761dc090f6` | SPY / 1d | rule | Quote names a SPY 20-day EMA study and then an SMA downward-cross study without SMA periods, direction of the SPY study, or which study the claim refers to. |
| Quantified Strategies | `34886288fa24e0e4` | SPY / 1d | rule | Rule uses a VIX breakout as a SPY signal and exits at 11:30; VIX daily and SPY intraday data are now stored, but the quote does not state the breakout threshold or window, so the entry is not executable. |
| Quantified Strategies | `368b44bc7323a92d` | QQQ / weekly | rule | Quote describes ranking stocks by distance to the 52-week high but gives no entry threshold, holding period, exit rule, or rebalance rule. |
| Quantified Strategies | `3752d7c70de0ed63` | SPY / 1d | rule | VIX breakout as a SPY short signal; the quote gives no breakout window or threshold, so the entry is not executable. VIX daily and SPY intraday data are now stored, but the stated 11:30 exit does not define the entry. |
| Quantified Strategies | `58ab545adf0dfe81` | SPY / 5m | rule | Quote only states that a 5-minute opening range defines the range and that scalp holds can be one minute; it gives no short entry, stop, target or exit rule. |
| Quantified Strategies | `7c1be617e41ab824` | SPY / 1d | rule | Quote names “SPY afternoon momentum with a distance-to-average filter” but the text moves straight to a different Bitcoin study and gives no entry, filter or exit rule for SPY. |
| Quantified Strategies | `8079c398e6e3c308` | SPY / 1d | rule | Excerpt only describes a SPY pullback after a new high in a list of price-action studies; it gives no numeric entry trigger, exit or N-day lookback. |
| Quantified Strategies | `82b09a70151586df` | BTC / 1d | rule | Bitcoin upper-band breakout excerpt gives no band period/width, no middle-average period and no exit rule; thresholds would be guessed. |
| Quantified Strategies | `992699b95352972a` | QQQ / 1d | rule | Quote lists three different QQQ short studies (RSI pullback with trend and volume filters, a Cutler RSI reversal, and a third-Friday calendar short) but gives no numeric RSI thresholds, trend/volume filter definitions, or calendar exit. The excerpt does not define one executable rule. |
| Quantified Strategies | `9ff1a89390a267ad` | GOLD / 1d | rule | Extracted sentence mixes two separate studies (buy an SMA cross downward and buy an SMA cross upward) with a fixed holding period but gives no SMA periods or holding-period length. |
| Quantified Strategies | `a007832cdf55d720` | SPY / 1d | rule | Entry needs a band defined earlier in the article ('that band you calculated'); the claim does not state the band formula or value. |
| Quantified Strategies | `aabf672662394194` | BTC-USD / 1d | rule | Quote names a Bitcoin upper-band breakout with middle-average exit but gives no band period/width, no middle-average period and no exit threshold; the excerpt does not define a complete rule for either side. |
| Quantified Strategies | `b20b3bed1dd401f8` | SPY / 1d | rule | Entry says 'buys weakness' with no numeric RSI threshold or executable entry condition. |
| Quantified Strategies | `d107a6244f95cd06` | BTC-USD / 1d | rule | Quote says the Bitcoin breakout buys strength near an upper price band but gives no band period, standard-deviation width, exit rule, or short-entry rule for the extracted both direction. |
| Quantified Strategies | `d66ee8fb44a53a92` | BTC-USD / 1d | rule | Quote describes the same Bitcoin breakout with no band parameters or short-entry rule; the extracted short direction has no executable sell trigger in the quote. |
| Quantified Strategies | `d984144ef4209d2f` | SPY / 1d | rule | Quote names a three-period RSI with next-open entry and a close-based recovery exit, but gives no oversold threshold and no recovery exit level. |
| Quantified Strategies | `f7b257ac02d48bb2` | BTC / 1d | rule | Modified Turtle study excerpt gives no breakout lookback, no long-average period and no exit rule; the cited figures are not rules. |
| The Rumers | `0d1e7f02ea4e3a74` | YM / 5m | rule | Quote describes a five-minute YM VWAP-extension trade with stop above the day's high and target at VWAP or 2:1, but gives no numeric VWAP-extension entry trigger and no entry timing; YM 5m data is now stored, so only the rule gap remains. |
| The Rumers | `6d2d37c2099ab0f1` | — / — | rule | Quote only gives a VWAP or 2:1 target and stop above the day’s high; it gives no asset, direction, entry trigger or timeframe. |
| The Rumers | `9d27f260b2d41899` | ES / — | rule | Quote gives RSI overbought at 70 near previous-high resistance but no RSI period, no numeric entry trigger, no stop distance and no timeframe; the short target is only “previous low”. |
| 投机实验室 | `f23b2e4713493d16` | BTC / 4h | rule | ADX entry condition has no numeric threshold in the claim. |
| 罗尼交易指南 | `b6c033757dba3b7f` | CL / weekly | rule | Stored CL daily bars can be resampled to weekly, but the claim does not state a weekly chart: the video title and quote talk about a small-timeframe pullback, and the same video's CL break-retest cluster is already tested at daily as 45e03c54e4d4f62c. Resampling to weekly would guess the timeframe; the quote also gives no numeric stop or target. |
| Algomatic Trading Database | `4db51ce26cac1524` | QQQ / 1d | rule | Extracted text is a bullet summary with no numeric entry, exit, stop or timeframe. |
| Algomatic Trading Database | `6bfc9527805424f0` | GOLD / 1d | rule | Engine now has Hull MA and MACD histogram-hook blocks, but the full stored post does not state the HMA period, the MACD fast/slow/signal values or the histogram pullback length; it only says to 'consider optimizing the MACD and Hull MA periods' and omits the code block. Choosing values would guess, so the spec stays blocked. |
| Algomatic Trading Database | `8fa4366805a035b1` | GOLD / 1d | rule | Quote is a high-level summary of the linear-regression hook strategy with no numeric period, exit level or stop; the detailed Strategy #4 spec (72f7f1619a73a26d) carries the numeric rule. |
| PyQuant News | `2d7fd8dac1e3bcf9` | BTC / 1h | rule | Entry rule is only a generic mention with no executable condition. |
| PyQuant News | `3bd74b2975beb647` | TLT / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| PyQuant News | `55bcb5a8210b6a6d` | AAPL / 1d | rule | Entry rule is only a generic mention with no executable condition. |
| PyQuant News | `60ed419f58f29bf4` | TLT / 1d | rule | Entry rule is only a generic mention with no executable condition. |
| PyQuant News | `e7c0dd3354c26112` | TLT / 1d | rule | Extracted text is code-template prose with no entry price, signal or exit rule. |
| Quantified Strategies | `41af7ed9e8b73882` | SPY / weekly | rule | Entry rule is only a generic mention with no executable condition. |
| Quantified Strategies | `4285d4e62ac719ae` | CL / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| Quantified Strategies | `50d350904572417b` | SPY / 1d | rule | Entry rule is only a generic mention with no executable condition. |
| Quantified Strategies | `5964ba0d8dcba120` | SPY / 5m | rule | Entry rule is only a generic mention with no executable condition. |
| Quantified Strategies | `9ba4ba09b0d19c74` | QQQ / 1d | rule | Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituent stocks are not stored (source uses Norgate); QQQ is not the added stock; article uses holding N 1..21 (quote says 5 days after inclusion). |
| Quantified Strategies | `9fd477726b3fa164` | QQQ / 1d | rule | Entry rule is only a generic mention with no executable condition. |
| Quantified Strategies | `e64e69f71fef67a9` | SPY / 1d | rule | Quote is a portfolio-combination summary (“all five strategies share the same sell signal”); the individual strategies' entry and exit rules are not in this excerpt. |
| Quantified Strategies | `f0d296ec90d2c781` | BTC-USD / 1d | rule | Quote is an example about Bitcoin daily close cutoffs and a hypothetical buy order above an undefined level; it gives no strategy entry, exit or level definition. |
| The Rumers | `e94db514f94d59e6` | IWM / 1h | rule | Quote only recalls buying a breakout at previous-high resistance early in the speaker's career; it gives no executable entry trigger, exit or timeframe, so stored IWM 1h data does not make this rule testable. |
| The Rumers | `fcbcf704904da589` | QQQ / 1h | rule | Entry rule is only a generic mention with no executable condition. |
| 投机实验室 | `4188bc31ba3ce08a` | EURUSD / 1d | rule | Entry uses a discretionary OTE/Fibonacci retracement model (0.2 and 0.5 ratio references) without the swing anchors, confirmation trigger or numeric stop/target definition; a 20-bar breakout and 2R target would guess the rule. |
| 投机实验室 | `daf9ffa034ac3465` | BTC / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| 罗尼交易指南 | `0665fe0baeeda459` | GOLD / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| 罗尼交易指南 | `15a0e1be6d4ee4e7` | ETH / 4h | rule | ETH 4h bars are now stored (2017-08-17..2026-12-29), but the quote only says to watch a support/resistance flip and a 61.8% Fibonacci pullback on a small timeframe; it gives no executable entry trigger, stop distance or exit. |
| 罗尼交易指南 | `71a036839ceda9d3` | BTC-USD / 4h | rule | Quote is commentary on a 4-hour descending trendline breakdown and retest; it gives no numeric entry trigger, stop or target, and the auto-generated long 20-bar low breakout contradicts the quoted breakdown context. |
| 罗尼交易指南 | `7fbcd28d7060e30e` | CL / 1h | rule | CL 1h bars are now stored (Yahoo CL=F 730-day window, 2024-08-07..2026-12-29), but the quote is discretionary commentary: watch a support/resistance flip near 3570 and look for a long if price retests it; it gives no executable entry trigger, stop distance or target. |
| 罗尼交易指南 | `d81a435260975a9d` | GLD / 1d | rule | Quote is discretionary commentary on shorting a shallow high breakout; it gives no numeric entry trigger, stop or target, so a 20-bar breakout and 2R target would guess the rule. |
| Quantified Strategies | `10c6937ce7652fcf` | QQQ / 1d | rule | Direction is missing and cannot be inferred from the entry rule. |
| The Inner Circle Trader | `580589a7dfcb1b44` | NQ / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Inner Circle Trader | `775eef2485eeb021` | QQQ / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `0dade134e3b77712` | NQ / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `12347f0f41fb8cd8` | ES / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `1d06f47299b8080d` | — / 15m | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `381dc039380965f2` | AMD / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `39e71ecdd2371f00` | — / 15m | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `3dac300833062768` | — / 1h | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `4207323825924254` | TSLA / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `48ea91169b62dd9a` | QQQ / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `4aead28691501412` | AMD / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `6526f7ad1e5b84ea` | TSLA / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `7265874122edaca4` | — / 15m | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `adb89b74dde7ac7e` | QQQ / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `c3533c6ccf4afa5a` | ES / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `e8c8f701091ab197` | — / 1d | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `f2eb96cd35bb62a1` | — / 15m | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| 投机实验室 | `1ba34fb5609c1898` | — / 1d | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| 投机实验室 | `1d95ad66bb2012ee` | — / 1d | rule | Direction is missing and cannot be inferred from the entry rule. |
| 罗尼交易指南 | `8e845fcbc489dd7e` | BTC / 4h | rule | Direction is missing and cannot be inferred from the entry rule. |
| Quantified Strategies | `4780868ba7dbd38f` | QQQ / 1d | rule | Quote describes buying the constituent stock at the open and selling at the close on the last trading day before Nasdaq-100 inclusion (one-day test) or buying at the close N trading days before inclusion (N tested 1..21); the extracted asset is QQQ, which is not the stock being added. A historical additions calendar with a source per row and daily bars for added/delisted constituents are not stored; the source article uses Norgate historical constituents, so the spec stays blocked. |
| Quantified Strategies | `5f20080ff1a1c2b7` | QQQ / 1d | rule | Quote is the pre-inclusion strategy on constituent/delisted stocks (buy N days before inclusion) and does not state a single N (the article tests 1..21 days); a historical Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituents are not stored (the article uses Norgate data), so the spec stays blocked. |
| Quantified Strategies | `87b46f83d5bd132c` | QQQ / 1d | rule | Quote is the post-inclusion strategy on constituent stocks (buy when included and sell after N days) and does not state N (the article tests holding periods 1..21 days); a historical Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituents are not stored (the article uses Norgate data), so the spec stays blocked. |
| Quantified Strategies | `981f993b53252bfe` | QQQ / 1d | rule | Quote is the post-inclusion strategy on constituent stocks (buy when included and sell after N days) and does not state N (the article tests holding periods 1..21 days); a historical Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituents are not stored (the article uses Norgate data), so the spec stays blocked. |
| 投机实验室 | `1476abb0f1665be8` | QQQ / 1m | both | Stored QQQ 1m still covers only 2026-01-12..2026-12-28 with sessions 2026-02-02 and 2026-02-03 missing; an HF syncster QQQ 1m series covers those dates but its license is 'other' so raw 1m bars cannot be copied into the repo. Order-flow/options data is absent, and the plain-price IVB version still needs a value-area/POC volume-profile block and exact opening-range/value-area rules that the engine lacks. |
| 投机实验室 | `7c516c7303459e38` | NQ / 1m | both | NQ 1m bars are stored for 2015-01-01..2025-07-25 (HF mdelcristo, MIT), but 2026 and 30s NQ bars are missing; the transcript gives MACD 12/26/9 and RSI 14 with 70/30 levels, but does not state a pivot/divergence lookback, and the rule also needs Fibonacci 23.6% entry / 38.2% target blocks; the generic rsi_divergence block requires an explicit lookback and does not make the spec runnable. |
| 投机实验室 | `8477b0908b514df5` | QQQ / 5m | rule | Entry needs order-flow imbalance/IVB signals; the engine has no order-flow block, and a generic pullback block would guess. |
| 投机实验室 | `c81acb0abd8f34c9` | QQQ / 5m | both | QQQ 5m gap is now filled: stored QQQ 5m covers all 293 sessions 2025-10-28..2026-12-28 after filling 2026-01-26..2026-10-01 from derived syncster QQQ 1m bars. The spec still stays blocked: the 20k-contract volume filter needs Micro E-mini Nasdaq-100 (MNQ) 5m volume, which is not stored and was not found free (only NQ, not MNQ, exists on syncster), and the rule needs order-flow footprint/delta absorption, value-area/POC and options GEX levels that the engine lacks. |
| 投机实验室 | `daa6bc9c8d34da4d` | QQQ / 5m | rule | Entry needs order-flow/value-area signals (discount zone, low-volume gap, absorption and seller-failure low); the engine has no order-flow block and a price-action plus 20-bar breakout would guess the rule. |
| Algomatic Trading Database | `3122c5dca91047d0` | QQQ / 1d | indicator | Rule uses ProRealCode's RSI Divergence indicator with settings [3, 40, 70, 20]; the stored article and quote do not define the divergence plot, pivot lookback or +/-1 exit signal (the code block is absent), so the generic rsi_divergence block (which needs an explicit lookback and RSI period) cannot be configured honestly. |
| Algomatic Trading Database | `6048d8676eb68e39` | FTSE / 1d | indicator | ProRealCode RSI Divergence definition absent: divergence plot, pivot lookback and +1/-1 exit signal not stated; code block missing. Cannot configure the indicator. |
| Algomatic Trading Database | `ab029c390a2674bd` | QQQ / 1d | indicator | Rule uses ProRealCode's RSI Divergence indicator with settings [3, 40, 70, 20]; the stored article and quote do not define the divergence plot, pivot lookback or +/-1 exit signal (the code block is absent), so the generic rsi_divergence block (which needs an explicit lookback and RSI period) cannot be configured honestly. |
| Algomatic Trading Database | `e6f037e942fc87b0` | QQQ / 1d | indicator | Rule uses ProRealCode's RSI Divergence indicator with settings [3, 40, 70, 20]; the stored article and quote do not define the divergence plot, pivot lookback or +/-1 exit signal (the code block is absent), so the generic rsi_divergence block (which needs an explicit lookback and RSI period) cannot be configured honestly. |
| Algomatic Trading Database | `ea5f0ca4c3070e77` | FTSE / 1d | indicator | ProRealCode RSI Divergence definition absent: divergence plot, pivot lookback and +1/-1 exit signal not stated; code block missing. Cannot configure the indicator. |
| Quantified Strategies | `b1277aff0ab481be` | BTC / 1m | indicator | Exact ETF asset is not named ("liquid US equity ETF"; claim stores BTC), and stored 1m history is only 2026 vs the stated 1998-2026 test; the RSI 2-period <10 entry / >80 exit is explicit. |
| Quantified Strategies | `f3a68dbb70375802` | SPY / 1d | indicator | Entry confirmation trigger is undefined (article steps skip 2 to 4; no threshold or confirmation definition); 5-day RSI exit at 50 is stated. |
| The Rumers | `7c65c9220b6d7f42` | RKLB / — | indicator | Entry setup ("when you get that extension") and timeframe are not defined for the 9 EMA rule; target/stop need the setup trigger. |
| Algomatic Trading Database | `4bf8aad438234c1b` | QQQ / 1d | rule | No existing backtest exit condition matches the claim target rule (no indicator). |
| PyQuant News | `69995e3a5f9e4241` | SPY / 1d | rule | No existing backtest exit condition matches the claim target rule (price). |
| Quantified Strategies | `d2d9bf1272112636` | SPY / 1d | rule | No existing backtest exit condition matches the claim target rule (close). |
| The Rumers | `66fbcf8c11e589a2` | TSLA / 1d | rule | No existing backtest exit condition matches the claim target rule (price). |
| The Rumers | `962a2382a8d74440` | QQQ / 1h | rule | No existing backtest exit condition matches the claim target rule (price). |
| 罗尼交易指南 | `075f5b1c6a06b2ba` | CL / 1d | rule | No existing backtest exit condition matches the claim target rule (no indicator). |
| The Rumers | `4a2d64586f793f45` | META / 15m | rule | Needs exact power-of-tower/John Wick candle definitions on 5-minute sub-timeframe, first-15-minute opening range >=20% daily ATR(14), following-candle break entry and target 50-100% of range (range, not one number); not a small clean block. |
| 投机实验室 | `1f7d5f1e9df4a0ff` | QQQ / 5m | rule | Breakout key-level/SMT rules need exact level definition, pullback/engulfing key-candle rules, stop buffer and target RR; non-credible channel, not a small clean block. |
| The Rumers | `8939411ec25d22be` | GOLD / 1h | data | No stored 1h gold series (claim GOLD maps to GLD daily; video uses Gold futures 1h), and the "magic line"/liquidity-zone lookback, 3-5 red-candle setup and exit/trailing rule need owner detail. |

No blocked spec requires a two-position engine; none was added. The order-flow/GEX/value-area, Nasdaq-100 index-inclusion and missing intraday-history groups need licensed data or owner detail, so no new block was added for them. The META 15m candle setup, NQ 1m divergence/Fibonacci setup and LEVEL/SMT breakout setup are not small clean blocks and stay blocked pending owner detail.


## Credible one-field-short context pass (2026-12-29): 47 reviewed quote fills, 40 new specs, 5 ready specs run

`data/backtest/summary.json`: **186 specs** = **77 done**, **5 no signal**, **104 blocked**, **0 not run**. Multiple-testing count: **77**. Blocked totals: **92 rule**, **8 indicator**, **3 both**, **1 data-only** (was 62 / 4 / 3 / 0). No scoring threshold, band, 8-rule black-channel cap, rule-text match or dedup window changed; no new price data and no paid/API calls.

We read all **343** credible-channel one-field-short claims with about 4000 characters before and after the quote (stored post text or transcript). **47** claims received an explicit missing field from the creator's own sentence and now carry `field_source: quote` plus `field_source_sentence`: Quantified Strategies 20, The Rumers 17, Algomatic Trading Database 8, PyQuant News 2. Five reviewed rules were already testable after the full re-extract, one reviewed fill was a duplicate rule already represented, and 9 current one-field-short claims are new quote windows from the re-extract. Current stored credible one-field-short claims: **300** (QS 141: exit/stop 69, timeframe 40, asset 22, entry 10; PyQuant 62: asset 27, exit/stop 23, timeframe 11, entry 1; Algomatic 20: exit/stop 11, entry 6, timeframe 2, asset 1; Algorithmic Advantage 10: exit/stop 10; Rumers 65: target/exit 42, stop/invalidation 22, entry 1; Hanguk 2: exit/stop 2). Each keeps `missing_field` and a written `short_reason`; nothing was inferred. Full per-claim tables are in `docs/claims.md`.

Re-extracted all sources (`scripts/claims/extract.py --source all --force --export-parquet`) and re-clustered with the 14-day idea window (`data/claims/clusters.json`: **394 clusters** on **811 testable claims**; 388 complete). Built **40 new specs** from complete credible clusters: **5 ready**, **35 blocked** (30 rule, 4 indicator, 1 data). No new engine block or named constant was needed: the 5 ready specs use existing entry/exit blocks and documented defaults, and the 35 blocked rules do not state every parameter they would need.

### New ready specs and results

| Spec id | Channel | Asset / timeframe | Side | Trades | Win rate | PF 5 bp | Return 5 bp | Max DD | Random pctl | IS / OOS | Return 2 bp | PF 2 bp |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| `066299cf3dc5d91d` | Quantified Strategies | MLM / 1d | short | 1,560 | 34.36% | 0.602 | -89.89% | 90.23% | 71.5% | -82.21% / -42.57% | -80.18% | 0.698 |
| `09596bba17a1f4d2` | The Rumers | IWM / 1h | short | 470 | 36.81% | 0.825 | -32.14% | 39.62% | 87.0% | -19.19% / -20.25% | -11.05% | 0.942 |
| `d214beb0af74c2c3` | The Rumers | IWM / 1h | short | 470 | 36.81% | 0.825 | -32.14% | 39.62% | 87.0% | -19.19% / -20.25% | -11.05% | 0.942 |
| `ce2bc9c136c8978f` | The Rumers | IWM / 1h | long | 145 | 31.03% | 0.814 | -13.74% | 18.64% | 29.0% | -8.25% / -5.99% | -6.27% | 0.912 |
| `acac1e17008be39c` | Algomatic Trading Database | ES / 1d | long | 488 | 25.82% | 0.471 | -72.17% | 72.17% | 2.5% | -57.71% / -34.20% | -63.66% | 0.543 |

`d214beb0af74c2c3` is the inferred-direction duplicate of `09596bba17a1f4d2` and is flagged duplicate by the scorecard (not counted). The other 4 are counted (>=20 trades); all 5 ran literal/mixed with `rule_source: mixed` and the documented signal-bar extreme stop where the blog or video gives no exact stop. Ready cards are in `docs/strategies/`; the 35 new blocked spec files state their exact missing rule, indicator or data reason.

### Scorecards at both cost levels (thresholds unchanged)

| Channel | Tested claims | Trades | Return 5 bp | Score 5 bp | Band 5 bp | Return 2 bp | Score 2 bp | Band 2 bp |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- |
| Quantified Strategies | 28 | 9,727 | +14.71% | 15.88 | black | +30.46% | 22.71 | black |
| PyQuant News | 7 | 3,528 | +76.79% | 31.23 | black | +95.09% | 33.69 | black |
| Algomatic Trading Database | 3 | 1,295 | -44.62% | 13.31 | black | -32.11% | 19.78 | black |
| The Algorithmic Advantage | 1 | 196 | +43.94% | 58.13 | gray | +50.26% | 60.56 | gray |
| The Rumers | 5 | 1,485 | -28.35% | 11.50 | black | -15.39% | 20.11 | black |
| HangukQuant Research | 0 | 0 | — | — | gray | — | — | gray |
| 罗尼交易指南 | 3 | 2,353 | -66.76% | 6.95 | black | -62.38% | 9.17 | black |
| 投机实验室 | 20 | 25,739 | -25.25% | 2.21 | black | -15.51% | 5.07 | black |
| The Inner Circle Trader | 0 | 0 | — | — | gray | — | — | gray |

Before this pass the credible channels stood at: QS black 19.17 / 26.73 (27 tested, 8,167 trades), Algomatic gray 24.39 / 33.43 (2, 807), Algorithmic Advantage gray 58.13 / 60.56 (1, 196), PyQuant black 31.23 / 33.69 (7, 3,528), Rumers black 14.53 / 23.43 (3, 870), Hanguk gray (0, 0). Algomatic moves gray to black now that it has 3 tested claims and enough trades, but stays credible through its red forward band. All six requested credible channels remain credible; multiple-testing N is **77**.

Site rebuilt: **111 pages**, 25 channels, **67 tested claims**, **44,323 trades**, 77 tested-rule rows, 84 rule cards. Forward bands rebuilt and unchanged (9 channels). Queue (`docs/test-priority.md`): 394 clusters = 388 eligible, 211 waiting, 174 already covered, 3 black-band repeats held back, 6 incomplete. Credible waiting: Quantified Strategies **2** complete clusters (the 40-spec batch cap was reached); all other credible channels 0. Non-credible waiting: 罗尼交易指南 5, 投机实验室 204. `tests/claims/test_context_fill.py` added (6 tests); full pytest and `scripts/validate.py --samples` passed.


## Two cost levels pass (2026-12-29): 72 specs run at 5 bp and 2 bp per side

Every completed spec now carries two cost assumptions side by side. **Headline** = **5 bp commission/fee per side** + **1 tick ($0.01) adverse slippage per fill** (the existing number, unchanged). **Optimistic** = **2 bp commission/fee per side** + the same 1 tick adverse slippage per fill; the round-trip fee is 4 bp. The multiple-testing count is unchanged at **72**. No matching, dedup, minimum trade count, forward band or queue rule changed; no new specs were added.

All **72** completed specs ran at both levels with **0 failures** (plus the same 5 no-signal and 69 blocked specs; summary 146 specs = 72 done, 5 no signal, 69 blocked, 0 not run). Every old top-level result (metrics, benchmark, random control, walk-forward, yearly, trades) is byte-for-byte unchanged at 5 bp. Each result JSON now has `cost_bps_side` and `cost_scenarios` keyed `"5"` and `"2"`, each with `cost_bps_side` 5 or 2. Result cards, the trades table, summary, scorecards and site show both levels. The 2 bp view is optimistic and the 5 bp headline stays the published number; a rule that only works at 2 bp is not a good rule. No channel changes band at 2 bp. Six individual rules flip from negative to positive total return (Quantified Strategies `740e62e5d7ea3d59`, `5e4f11c7bcf7390a`, `c495056adf96b2e5`, `bb98d46fa212b651`; 罗尼交易指南 `90d132fdb617a4eb`; 投机实验室 `67fe9990807db390`).

Channel return below is the equal-weight average total return of counted tested rules; score and band are the channel scorecard values.

| Channel | Tested claims | Trades | Return 5 bp | Score 5 bp | Band 5 bp | Return 2 bp | Score 2 bp | Band 2 bp |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- |
| Quantified Strategies | 27 | 8,167 | +18.59% | 19.17 | black | +34.56% | 26.73 | black |
| Algomatic Trading Database | 2 | 807 | -30.84% | 24.39 | gray | -16.34% | 33.43 | gray |
| The Algorithmic Advantage | 1 | 196 | +43.94% | 58.13 | gray | +50.26% | 60.56 | gray |
| PyQuant News | 7 | 3,528 | +76.79% | 31.23 | black | +95.09% | 33.69 | black |
| The Rumers | 3 | 870 | -31.95% | 14.53 | black | -19.88% | 23.43 | black |
| 罗尼交易指南 | 3 | 2,353 | -66.76% | 6.95 | black | -62.38% | 9.17 | black |
| 投机实验室 | 20 | 25,739 | -25.25% | 2.21 | black | -15.51% | 5.07 | black |
| HangukQuant Research | 0 | 0 | — | — | gray | — | — | gray |

Site rebuilt: **106 pages**, 25 channels, **63 tested claims**, **41,660 trades**, 72 tested-rule rows, 79 rule cards. Forward bands and queue are unchanged (only generated timestamps were kept from earlier build). Full `pytest -q` and `scripts/validate.py --samples` passed.

## One-field-short prose pass (2026-12-29): 9 new testable claims, 7 new specs, 3 ready specs run

`data/backtest/summary.json`: **146 specs** = **72 done**, **5 no signal**, **69 blocked**, **0 not run**. Multiple-testing count: **72**. Re-extracted the five `web-*` channels with the widened prose patterns, re-clustered with the unchanged 14-day dedup (673 -> **676 testable claims**, 319 -> **325 clusters**), built specs for the **7 new complete untested clusters** from these channels (3 ready, 4 blocked), and reran all 72 ready specs through `scripts/backtest/run_all.py` (exit 0). Blocked totals: **62 rule**, **4 indicator**, **3 both**, **0 data-only** (was 59/3/3/0). No scoring threshold, band, per-channel cap, rule-text matching or dedup threshold changed; no new price data or paid/API calls. Five-channel testable claims: 162 -> **169** (+9 new testable records, 2 old performance-summary records reclassified `not_testable`; QS 112 -> 115, Algomatic 22 -> 26, PyQuant 26, Algorithmic Advantage 2, Hanguk 0).

### New engine block and tests

- `prev_close_exit` in `src/backtest/engine.py` with named constant `PREV_CLOSE_LOOKBACK = 1` in `src/backtest/defaults.py` and spec validation in `src/backtest/spec.py`: exits at the next bar's open when the previous bar's close is above the preceding close (Cutler rule). Tests: `tests/test_backtest_extra_blocks.py` (prev_close exit), `tests/test_backtest_event_blocks.py` (calendar month-end), and 5 new prose tests in `tests/claims/test_blog_prose.py`.

### New specs and results

| Spec id | Channel | Asset / timeframe | Trades | Win rate | Profit factor | Return | Max DD | Random pctl | IS / OOS |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `3e5764b3d4ffed5d` | Quantified Strategies | QQQ / 1d | 177 | 37.85% | 0.856 | -10.01% | 23.67% | 60.5% | -11.72% / +1.94% |
| `d80724427ae8b260` | Quantified Strategies | SPY / 1d | 544 | 22.79% | 1.001 | +0.15% | 34.35% | 88.0% | -11.39% / +13.02% |
| `5ee894fef00f3bb8` | Quantified Strategies | SPY / 1d | 397 | 31.99% | 0.603 | -41.13% | 42.85% | 10.0% | -32.05% / -13.36% |

All three ready specs are counted (>= 20 trades) and use the documented default signal-bar extreme stop. New blocked specs: `ea5f0ca4c3070e77` (Algomatic FTSE, indicator RSI divergence unsupported), `41af7ed9e8b73882` (QS OPEX, generic calendar-week rule has no exact executable entry), `60ed419f58f29bf4` (PyQuant template prose, generic rule only), `9fd477726b3fa164` (QS QQQ, generic entry mention). The Algomatic linear-regression claims (`c075675a2ccc8c49`, `4563b15bebdf10db`) merged into the already-tested cluster `cl_09ec45767055` (existing spec `72f7f1619a73a26d`), so no duplicate spec was built. `2386e01ae331dfd9`/`d8208a17211fa391` performance summaries are `not_testable`; old summary spec `992699b95352972a` stays as a blocked file.

### Scorecards, site and queue

Scorecards rebuilt: Quantified Strategies black **19.17** (27 tested claims, 8,167 trades; was 19.15 / 24 / 7,049); others unchanged (Algorithmic Advantage gray 58.13 1/196, PyQuant black 31.23 7/3,528, Algomatic gray 24.39 2/807, Rumers black 14.53 3/870, 罗尼 black 6.95 3/2,353, 投机 black 2.21 20/25,739, Hanguk gray 0/0). Forward bands rebuilt and unchanged (9 channels). Site rebuilt: **106 pages**, 25 channels, **63 tested claims**, **41,660 trades**, 72 tested-rule rows, 79 rule cards. Queue (`docs/test-priority.md`): 325 clusters = 320 eligible, 179 waiting (176 投机实验室 + 3 罗尼交易指南), 138 covered, 3 held back black-band repeats, 5 incomplete; credible written channels have 0 waiting.

## Free written-archive mining pass (2026-12-29): 65 free posts fetched, 111 new claims, 1 new Keltner spec tested

`data/backtest/summary.json`: **139 specs** = **69 done**, **5 no signal**, **65 blocked**, **0 not run**. Multiple-testing count: **69**. This pass mined the free archives of the five `web-*` written channels, fetched 65 missing free posts, re-ran the committed claim extractor, clustering and 14-day dedup, added the Keltner entry and typical-price exit blocks with tests, and ran all 69 ready specs through `scripts/backtest/run_all.py` (exit 0). No scoring threshold, band, per-channel cap or rule-text matching changed. Blocked totals remain **59 rule**, **3 indicator**, **3 both**, **0 data-only**. No new price series or paid data was added.

### Free archive discovery and fetch

Discovery used the existing polite fetcher (`youtube-credibility-blog/1.0 (+repo)`, robots.txt allowed for all tested endpoints, cache in `data/blog/_cache`). For Substack channels the public archive API (`/api/v1/archive?sort=new&limit=25`, paginated with `cursor`) was checked against `sitemap.xml` and the RSS feed; the archive API `audience` field identified free (`everyone`) versus paid (`only_paid`, `only_subscribers`, `founding`) posts. The blog runner now uses that archive listing for Substack hosts, marks paid posts, skips them before fetching and records them in the existing `skipped_paid` manifest counter; RSS/sitemap fallback remains for non-Substack sites and offline fixtures. PyQuant News was checked with its sitemap (439 locations, 407 post-like URLs: 173 newsletter + 234 free-python-resources) plus the existing GitHub README source. The Quantified Strategies main site returns HTTP 403 to cloud fetchers (unchanged known block); its Substack archive was reachable. No other cloud-IP block was observed and no payment or login was used.

| Channel | Total posts found | Free posts | Paid/members-only skipped | Stored before | Added | Stored after | Route |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Quantified Strategies | 694 | 133 | 561 | 78 | 55 | 133 | Substack archive API + sitemap cross-check |
| PyQuant News | 407 post URLs | 407 | 0 known | 407 + 1 GitHub README = 408 | 0 | 408 | sitemap (173 newsletter + 234 free-python-resources) |
| Algomatic Trading Database | 87 | 64 | 23 | 64 | 0 | 64 | Substack archive API + sitemap cross-check |
| The Algorithmic Advantage | 90 | 90 | 0 | 80 | 10 | 90 | Substack archive API + sitemap cross-check |
| HangukQuant Research | 312 | 153 | 159 | 153 | 0 | 153 | Substack archive API + sitemap cross-check |

Fetch summary: 65 new free posts stored (55 Quantified Strategies, 10 The Algorithmic Advantage), 743 paid/members-only posts skipped and counted (561 Quantified, 23 Algomatic, 159 HangukQuant), 0 fetch errors. `data/blog/parquet/blog.parquet` now has 890 rows. No paid post content was stored.

### Claims, clusters and new spec

Claim extractor with the committed prose patterns processed the 65 new posts (40 with claims): **111 new claims** (101 Quantified Strategies, 10 The Algorithmic Advantage), 23 duplicates; 2 testable, 42 partly_testable, 67 not_testable. Clustering with the unchanged 14-day dedup gave 669 testable claims and 319 clusters (up from 303; 16 older unclustered testable claims in non-credible channels became clustered on the rebuild). From the five credible written channels the only new complete untested cluster was Quantified Strategies `cl_018ace2d1abf` (representative `740e62e5d7ea3d59`), the Keltner Channel strategy. The credible written-channel queue is now **0 waiting**; 132 clusters covered. The 16 extra clusters are outside these channels (投机实验室 12, 罗尼交易指南 3, Quantified Strategies 1).

New engine blocks (with named constant `KELTNER_ATR_METHOD = "sma"` in `defaults.py`): `keltner_breakout` entry (EMA(period) +/- atr_mult * ATR(period), explicit period/atr_mult/relation/atr_method) and `typical_price_exit` (close above/below `(high+low+close)/3`). Tests: `tests/test_backtest_keltner.py` (3 passed; also `tests/blog/test_blog.py` 20 passed including archive paid-skip test). The new spec `specs/740e62e5d7ea3d59.yaml` uses SPY daily, long, close-of-bar entry when close is below the lower Keltner band with period 6 and 1.3 ATR (the post's reported backtest settings), and exit at close when close is above typical price; the post gives no explicit stop so the documented blog default signal-bar-extreme stop is used (`rule_source: mixed`, `interpretation: default`, direction inferred long; the extracted claim's short direction was a keyword artifact).

| Spec id | Channel | Asset / timeframe | Trades | Win rate | Profit factor | Return | Max DD | Random pctl | IS / OOS | Counted? |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `740e62e5d7ea3d59` | Quantified Strategies | SPY / 1d | 149 | 30.20% | 0.947 | -3.50% | 20.09% | 72.5% | -18.34% / +18.17% | yes (149 >= 20), default stop |

- Quote states: close below lower band -> enter at close; close above typical price -> exit at close; reported backtest uses six days and a 1.3 ATR. Keltner ATR lookback is the stated band period (standard Keltner formula); ATR method simple average is the repo convention because the post does not name Wilder vs simple. Stop default is documented, not an invented threshold.
- Signals: 174 long, 1 skipped position open, 24 skipped invalid stop; final equity $9,649.69; average hold 1.13 bars; exposure 3.41%. Walk-forward IS 100 trades -18.34% PF 0.61; OOS 49 trades +18.17% PF 1.80.

### Rules that stay blocked / unclustered from the new text

No new spec file remains blocked: the Keltner cluster was the only complete untested cluster from these five channels and is now ready and tested. The other 109 new claims did not form complete executable clusters under the committed extractor; 42 are partly_testable and 67 not_testable. Examples with exact extractor missing fields (not loosened in this pass): Quantified Strategies Williams %R (`5ebaada0e9796209`) missing `entry condition` (the post's entry sentence was not parsed by the committed prose patterns); OPEX Seasonality (`62a4ba431ffe30ee`) missing `timeframe`; Moving Average Crossover (`8d831f03fb284338`) missing `asset, entry condition, exit or stop`; Gold Strategy (`7654086afec9ac7f`) missing `timeframe, entry condition, exit or stop`; The Algorithmic Advantage `f195420fda59d8e3` missing `asset, entry condition, exit or stop`. All previously blocked specs keep their existing exact reasons below.

### Bands, queue and site after the pass

| Channel | Band | Score | Tested claims | Trades | Change |
| --- | --- | ---: | ---: | ---: | --- |
| The Algorithmic Advantage | gray | 58.13 | 1 | 196 | unchanged |
| PyQuant News | black | 31.23 | 7 | 3,528 | unchanged |
| Algomatic Trading Database | gray | 24.39 | 2 | 807 | unchanged |
| Quantified Strategies | black | 19.15 | 24 | 7,049 | was 18.91, 23 tested, 6,900; new Keltner spec counted |
| The Rumers | black | 14.53 | 3 | 870 | unchanged |
| 罗尼交易指南 | black | 6.95 | 3 | 2,353 | unchanged |
| 投机实验室 | black | 2.21 | 20 | 25,739 | unchanged |
| HangukQuant Research | gray | — | 0 | 0 | unchanged |

Thresholds unchanged. Forward bands rebuilt and unchanged. Site rebuilt: **103 pages**, 25 published channels, **60 tested claims**, **40,542 trades**, 69 tested-rule rows, 76 rule cards. Queue: **319 clusters** = 314 eligible, 132 covered, 3 black-band repeats held back, 5 incomplete, 179 waiting (176 投机实验室 + 3 罗尼交易指南); credible written-channel waiting = **0**. Previously waiting was 164 all 投机实验室; the 16 newly surfaced clusters are older unclustered non-credible claims.

## Specialist-blocks pass (2026-12-29): monthly last-N calendar and two-leg sequential run; HMA/MACD, RSI divergence and Nasdaq stay blocked (2026-12-29): monthly last-N calendar and two-leg sequential run; HMA/MACD, RSI divergence and Nasdaq stay blocked

`data/backtest/summary.json`: **138 specs** = **68 done**, **5 no signal**, **65 blocked**, **0 not run**. Multiple-testing count: **68**. This pass built the specialist engine blocks, added unit tests, reran all 68 ready specs through `scripts/backtest/run_all.py` (exit 0), rescored and rebuilt the site. No scoring threshold or rule-text matching was changed. Blocked totals: **59 rule**, **3 indicator**, **3 both**, **0 data-only**. No new price series was added.

### Blocks built with constants

- Monthly last-N calendar: `calendar_entry`/`calendar_exit` support `rule: nth_last_trading_day` and `month: any` (only for `nth_trading_day`/`nth_last_trading_day`), matched from stored daily trading bars. `MONTH_TRADING_DAY_MAX = 23`; N comes from the claim (`9c5f8d684510157a` states fifth-last and third-next-month).
- Two-leg sequential position: `sequential_legs`/`sequential_legs_exit` with stop `sequence_none`; `SEQUENTIAL_LEG_COUNT = 2`, `SEQUENTIAL_TIME_EXIT_MAX_BARS = 250`. Nested entries: `futures_expiration_entry`, `calendar_entry`, `after_previous_exit`; nested exits: `futures_expiration_exit`, `calendar_exit`, `time_exit`. Each leg is a separate all-in 1x close-fill position with fees/slippage, per-leg trade records/summary and a random-date control matched to leg sides and holds.
- Hull moving average: `hma_trend`/`hma_exit` use `WMA(2*WMA(period/2)-WMA(period), round(sqrt(period)))`; `HMA_MIN_PERIOD = 2`, `HMA_HALF_DIVISOR = 2`, `HMA_SQRT_ROUNDING = "nearest"`; `period` and relation are explicit.
- MACD histogram hook: `macd_hist_hook`/`macd_hist_hook_exit`; `MACD_HOOK_MIN_PULLBACK_BARS = 1`; `fast`, `slow`, `signal` and `pullback_bars` are explicit required fields, with optional direction and line side. No settings are defaulted.
- RSI divergence: `rsi_divergence`/`rsi_divergence_exit`; `RSI_DIVERGENCE_MIN_LOOKBACK = 2`; `rsi_period` and `lookback` are explicit; swing pivots over `lookback`; bullish = lower price low + higher RSI low, bearish = higher price high + lower RSI high; signal confirmed on `pivot + lookback` (causal).

Tests: `tests/test_backtest_specialist_blocks.py` (7 passed). Full `pytest -q` and `scripts/validate.py --samples` passed.

### Specs moved from blocked to run (2)

| Spec id | Channel | Asset / timeframe | Trades | Win rate | Profit factor | Return | Max DD | Random pctl | IS / OOS | Counted? |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `9c5f8d684510157a` | Quantified Strategies | SPY / 1d | 403 | 21.84% | 0.854 | -25.53% | 33.92% | 22.5% | -20.83% / -5.41% | yes (403 >= 20), default stop |
| `ccef35102b853e9f` | Quantified Strategies | USO / 1d | 498 | 51.41% | 1.031 | +17.20% | 35.98% | 92.5% | +12.82% / +3.88% | yes (498 >= 20), literal |

- `9c5f8d684510157a`: fifth-last trading day entry (`nth: 5`), third trading day of next month exit (`nth: 3`); 407 signals, 4 rejected; claim gives no stop so documented default signal-bar extreme stop is used (`rule_source: mixed`, `interpretation: default`).
- `ccef35102b853e9f`: leg 1 short USO at close before WTI expiration (`offset: -1`), cover at close first trading day after expiration (`offset: +1`); leg 2 long at that same close, exit at next close (`time_exit bars: 1`). Per leg: **leg1** 249 trades, 122 wins, 49.00% win rate, PF 1.0135, compounded +11.40%, total PnL +$451.33; **leg2** 249 trades, 134 wins, 53.82% win rate, PF 1.0572, compounded +5.21%, total PnL +$1,268.57.
- All other 66 previously done specs had unchanged result numbers; only their generated timestamps changed.

### Other small-block count study

No other small honest block unblocks 3 or more blocked specs: Bollinger band rules appear in 4 blocked specs but the claim omits band period/width, middle period or exit; SMA-filter rules appear in 7 but SMA periods are not stated; ADX appears in 1 spec with no numeric threshold; named-price breakout appears in 1 spec with no numeric level. Order-flow, options/GEX, value-area/POC and MNQ-volume specs stay blocked without proxy data.

### Blocked specs that stay blocked and exact reasons (65)

Cause totals: **59 rule**, **3 indicator**, **3 both**, **0 data-only**. No data-only blocked spec remains.

| Spec id | Channel | Asset / timeframe | Blocker | Exact reason |
| --- | --- | --- | --- | --- |
| `1476abb0f1665be8` | 投机实验室 | QQQ / 1m | both | Stored QQQ 1m still covers only 2026-01-12..2026-12-28 with sessions 2026-02-02 and 2026-02-03 missing; an HF syncster QQQ 1m series covers those dates but its license is 'other' so raw 1m bars cannot be copied into the repo. Order-flow/options data is absent, and the plain-price IVB version still needs a value-area/POC volume-profile block and exact opening-range/value-area rules that the engine lacks. |
| `7c516c7303459e38` | 投机实验室 | NQ / 1m | both | NQ 1m bars are stored for 2015-01-01..2025-07-25 (HF mdelcristo, MIT), but 2026 and 30s NQ bars are missing; the transcript gives MACD 12/26/9 and RSI 14 with 70/30 levels, but does not state a pivot/divergence lookback, and the rule also needs Fibonacci 23.6% entry / 38.2% target blocks; the generic rsi_divergence block requires an explicit lookback and does not make the spec runnable. |
| `c81acb0abd8f34c9` | 投机实验室 | QQQ / 5m | both | QQQ 5m gap is now filled: stored QQQ 5m covers all 293 sessions 2025-10-28..2026-12-28 after filling 2026-01-26..2026-10-01 from derived syncster QQQ 1m bars. The spec still stays blocked: the 20k-contract volume filter needs Micro E-mini Nasdaq-100 (MNQ) 5m volume, which is not stored and was not found free (only NQ, not MNQ, exists on syncster), and the rule needs order-flow footprint/delta absorption, value-area/POC and options GEX levels that the engine lacks. |
| `3122c5dca91047d0` | Algomatic Trading Database | QQQ / 1d | indicator | Rule uses ProRealCode's RSI Divergence indicator with settings [3, 40, 70, 20]; the stored article and quote do not define the divergence plot, pivot lookback or +/-1 exit signal (the code block is absent), so the generic rsi_divergence block (which needs an explicit lookback and RSI period) cannot be configured honestly. |
| `ab029c390a2674bd` | Algomatic Trading Database | QQQ / 1d | indicator | Rule uses ProRealCode's RSI Divergence indicator with settings [3, 40, 70, 20]; the stored article and quote do not define the divergence plot, pivot lookback or +/-1 exit signal (the code block is absent), so the generic rsi_divergence block (which needs an explicit lookback and RSI period) cannot be configured honestly. |
| `e6f037e942fc87b0` | Algomatic Trading Database | QQQ / 1d | indicator | Rule uses ProRealCode's RSI Divergence indicator with settings [3, 40, 70, 20]; the stored article and quote do not define the divergence plot, pivot lookback or +/-1 exit signal (the code block is absent), so the generic rsi_divergence block (which needs an explicit lookback and RSI period) cannot be configured honestly. |
| `4db51ce26cac1524` | Algomatic Trading Database | QQQ / 1d | rule | Extracted text is a bullet summary with no numeric entry, exit, stop or timeframe. |
| `6bfc9527805424f0` | Algomatic Trading Database | GOLD / 1d | rule | Engine now has Hull MA and MACD histogram-hook blocks, but the full stored post does not state the HMA period, the MACD fast/slow/signal values or the histogram pullback length; it only says to 'consider optimizing the MACD and Hull MA periods' and omits the code block. Choosing values would guess, so the spec stays blocked. |
| `8fa4366805a035b1` | Algomatic Trading Database | GOLD / 1d | rule | Quote is a high-level summary of the linear-regression hook strategy with no numeric period, exit level or stop; the detailed Strategy #4 spec (72f7f1619a73a26d) carries the numeric rule. |
| `f6f28751b9f7c62d` | Algomatic Trading Database | QQQ / 1d | rule | Exit says today’s close exceeds the high X days ago; X is a placeholder, not a number. |
| `2d7fd8dac1e3bcf9` | PyQuant News | BTC / 1h | rule | Entry rule is only a generic mention with no executable condition. |
| `55bcb5a8210b6a6d` | PyQuant News | AAPL / 1d | rule | Entry rule is only a generic mention with no executable condition. |
| `77c49dd516ddb9d9` | PyQuant News | MSFT / 1d | rule | Article names a simple moving average crossover with reverse-cross exit, but does not state the short or long SMA periods in the text or code; choosing periods would guess. |
| `99f40652e5f09068` | PyQuant News | AAPL / 1d | rule | Long-term SMA period is not stated; the extracted quote stops at short_period 50. |
| `e7c0dd3354c26112` | PyQuant News | TLT / 1d | rule | Extracted text is code-template prose with no entry price, signal or exit rule. |
| `070a4f933a35ffed` | Quantified Strategies | SPY / 1d | rule | Quote says “RSI 9 is simply the best level” without stating the entry threshold or direction, or the lookback for the RSI(2) exit above 70. |
| `0e1ebac63e564586` | Quantified Strategies | ES / 1d | rule | Quote is a general discussion of gap fade/continuation data timing and begins “1. ES intraday gap-down reversal” without giving the entry, stop or exit rules. |
| `12dbe5d5ce9a591c` | Quantified Strategies | QQQ / 1d | rule | Quote summarizes four QQQ strategies without giving the entry, exit or calendar rules for any of them. |
| `1964df721b64778a` | Quantified Strategies | TLT / 1d | rule | Quote names a weak-Monday low-IBS weekday pullback and previous-high exit but gives no eligible weekday, IBS threshold, entry timing, or previous-high lookback. |
| `1a738d761dc090f6` | Quantified Strategies | SPY / 1d | rule | Quote names a SPY 20-day EMA study and then an SMA downward-cross study without SMA periods, direction of the SPY study, or which study the claim refers to. |
| `34886288fa24e0e4` | Quantified Strategies | SPY / 1d | rule | Rule uses a VIX breakout as a SPY signal and exits at 11:30; VIX daily and SPY intraday data are now stored, but the quote does not state the breakout threshold or window, so the entry is not executable. |
| `368b44bc7323a92d` | Quantified Strategies | QQQ / weekly | rule | Quote describes ranking stocks by distance to the 52-week high but gives no entry threshold, holding period, exit rule, or rebalance rule. |
| `3752d7c70de0ed63` | Quantified Strategies | SPY / 1d | rule | VIX breakout as a SPY short signal; the quote gives no breakout window or threshold, so the entry is not executable. VIX daily and SPY intraday data are now stored, but the stated 11:30 exit does not define the entry. |
| `4285d4e62ac719ae` | Quantified Strategies | CL / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `4780868ba7dbd38f` | Quantified Strategies | QQQ / 1d | rule | Quote describes buying the constituent stock at the open and selling at the close on the last trading day before Nasdaq-100 inclusion (one-day test) or buying at the close N trading days before inclusion (N tested 1..21); the extracted asset is QQQ, which is not the stock being added. A historical additions calendar with a source per row and daily bars for added/delisted constituents are not stored; the source article uses Norgate historical constituents, so the spec stays blocked. |
| `58ab545adf0dfe81` | Quantified Strategies | SPY / 5m | rule | Quote only states that a 5-minute opening range defines the range and that scalp holds can be one minute; it gives no short entry, stop, target or exit rule. |
| `5f20080ff1a1c2b7` | Quantified Strategies | QQQ / 1d | rule | Quote is the pre-inclusion strategy on constituent/delisted stocks (buy N days before inclusion) and does not state a single N (the article tests 1..21 days); a historical Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituents are not stored (the article uses Norgate data), so the spec stays blocked. |
| `7c1be617e41ab824` | Quantified Strategies | SPY / 1d | rule | Quote names “SPY afternoon momentum with a distance-to-average filter” but the text moves straight to a different Bitcoin study and gives no entry, filter or exit rule for SPY. |
| `8079c398e6e3c308` | Quantified Strategies | SPY / 1d | rule | Excerpt only describes a SPY pullback after a new high in a list of price-action studies; it gives no numeric entry trigger, exit or N-day lookback. |
| `82b09a70151586df` | Quantified Strategies | BTC / 1d | rule | Bitcoin upper-band breakout excerpt gives no band period/width, no middle-average period and no exit rule; thresholds would be guessed. |
| `87b46f83d5bd132c` | Quantified Strategies | QQQ / 1d | rule | Quote is the post-inclusion strategy on constituent stocks (buy when included and sell after N days) and does not state N (the article tests holding periods 1..21 days); a historical Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituents are not stored (the article uses Norgate data), so the spec stays blocked. |
| `981f993b53252bfe` | Quantified Strategies | QQQ / 1d | rule | Quote is the post-inclusion strategy on constituent stocks (buy when included and sell after N days) and does not state N (the article tests holding periods 1..21 days); a historical Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituents are not stored (the article uses Norgate data), so the spec stays blocked. |
| `992699b95352972a` | Quantified Strategies | QQQ / 1d | rule | Quote lists three different QQQ short studies (RSI pullback with trend and volume filters, a Cutler RSI reversal, and a third-Friday calendar short) but gives no numeric RSI thresholds, trend/volume filter definitions, or calendar exit. The excerpt does not define one executable rule. |
| `9ff1a89390a267ad` | Quantified Strategies | GOLD / 1d | rule | Extracted sentence mixes two separate studies (buy an SMA cross downward and buy an SMA cross upward) with a fixed holding period but gives no SMA periods or holding-period length. |
| `a007832cdf55d720` | Quantified Strategies | SPY / 1d | rule | Entry needs a band defined earlier in the article ('that band you calculated'); the claim does not state the band formula or value. |
| `aabf672662394194` | Quantified Strategies | BTC-USD / 1d | rule | Quote names a Bitcoin upper-band breakout with middle-average exit but gives no band period/width, no middle-average period and no exit threshold; the excerpt does not define a complete rule for either side. |
| `b20b3bed1dd401f8` | Quantified Strategies | SPY / 1d | rule | Entry says 'buys weakness' with no numeric RSI threshold or executable entry condition. |
| `d0fecb79ec7e47f5` | Quantified Strategies | TLT / 1d | rule | Quote mentions a QQQ third-Friday open-to-close short as one item in a 146-strategy list; daily bars cannot enter at the third-Friday open and exit at that session's close, and the extracted asset is TLT while the quote describes QQQ. |
| `d107a6244f95cd06` | Quantified Strategies | BTC-USD / 1d | rule | Quote says the Bitcoin breakout buys strength near an upper price band but gives no band period, standard-deviation width, exit rule, or short-entry rule for the extracted both direction. |
| `d66ee8fb44a53a92` | Quantified Strategies | BTC-USD / 1d | rule | Quote describes the same Bitcoin breakout with no band parameters or short-entry rule; the extracted short direction has no executable sell trigger in the quote. |
| `d984144ef4209d2f` | Quantified Strategies | SPY / 1d | rule | Quote names a three-period RSI with next-open entry and a close-based recovery exit, but gives no oversold threshold and no recovery exit level. |
| `e64e69f71fef67a9` | Quantified Strategies | SPY / 1d | rule | Quote is a portfolio-combination summary (“all five strategies share the same sell signal”); the individual strategies' entry and exit rules are not in this excerpt. |
| `f0d296ec90d2c781` | Quantified Strategies | BTC-USD / 1d | rule | Quote is an example about Bitcoin daily close cutoffs and a hypothetical buy order above an undefined level; it gives no strategy entry, exit or level definition. |
| `f7b257ac02d48bb2` | Quantified Strategies | BTC / 1d | rule | Modified Turtle study excerpt gives no breakout lookback, no long-average period and no exit rule; the cited figures are not rules. |
| `0d1e7f02ea4e3a74` | The Rumers | YM / 5m | rule | Quote describes a five-minute YM VWAP-extension trade with stop above the day's high and target at VWAP or 2:1, but gives no numeric VWAP-extension entry trigger and no entry timing; YM 5m data is now stored, so only the rule gap remains. |
| `4a2d64586f793f45` | The Rumers | META / 15m | rule | META 15m regular-session bars are now stored (2016-01-04..2026-10-23), but the rule still needs exact candle and setup definitions the engine lacks: a power-of-tower (engulfing) or John Wick (hammer/inverted hammer) candle on a 5-minute sub-timeframe, a first-15-minute opening range >= 20% of daily ATR(14), entry on a following candle breaking the candle extreme, and a target of 50-100% of the range (a range, not one number). |
| `6d2d37c2099ab0f1` | The Rumers |  /  | rule | Quote only gives a VWAP or 2:1 target and stop above the day’s high; it gives no asset, direction, entry trigger or timeframe. |
| `9d27f260b2d41899` | The Rumers | ES /  | rule | Quote gives RSI overbought at 70 near previous-high resistance but no RSI period, no numeric entry trigger, no stop distance and no timeframe; the short target is only “previous low”. |
| `e94db514f94d59e6` | The Rumers | IWM / 1h | rule | Quote only recalls buying a breakout at previous-high resistance early in the speaker's career; it gives no executable entry trigger, exit or timeframe, so stored IWM 1h data does not make this rule testable. |
| `1ba34fb5609c1898` | 投机实验室 |  / 1d | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| `1d95ad66bb2012ee` | 投机实验室 |  / 1d | rule | Direction is missing and cannot be inferred from the entry rule. |
| `1f7d5f1e9df4a0ff` | 投机实验室 | QQQ / 5m | rule | Unsupported breakout indicator: LEVEL. |
| `4188bc31ba3ce08a` | 投机实验室 | EURUSD / 1d | rule | Entry uses a discretionary OTE/Fibonacci retracement model (0.2 and 0.5 ratio references) without the swing anchors, confirmation trigger or numeric stop/target definition; a 20-bar breakout and 2R target would guess the rule. |
| `8477b0908b514df5` | 投机实验室 | QQQ / 5m | rule | Entry needs order-flow imbalance/IVB signals; the engine has no order-flow block, and a generic pullback block would guess. |
| `daa6bc9c8d34da4d` | 投机实验室 | QQQ / 5m | rule | Entry needs order-flow/value-area signals (discount zone, low-volume gap, absorption and seller-failure low); the engine has no order-flow block and a price-action plus 20-bar breakout would guess the rule. |
| `daf9ffa034ac3465` | 投机实验室 | BTC / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `f23b2e4713493d16` | 投机实验室 | BTC / 4h | rule | ADX entry condition has no numeric threshold in the claim. |
| `0665fe0baeeda459` | 罗尼交易指南 | GOLD / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `075f5b1c6a06b2ba` | 罗尼交易指南 | CL / 1d | rule | No existing backtest exit condition matches the claim target rule (no indicator). |
| `15a0e1be6d4ee4e7` | 罗尼交易指南 | ETH / 4h | rule | ETH 4h bars are now stored (2017-08-17..2026-12-29), but the quote only says to watch a support/resistance flip and a 61.8% Fibonacci pullback on a small timeframe; it gives no executable entry trigger, stop distance or exit. |
| `71a036839ceda9d3` | 罗尼交易指南 | BTC-USD / 4h | rule | Quote is commentary on a 4-hour descending trendline breakdown and retest; it gives no numeric entry trigger, stop or target, and the auto-generated long 20-bar low breakout contradicts the quoted breakdown context. |
| `7fbcd28d7060e30e` | 罗尼交易指南 | CL / 1h | rule | CL 1h bars are now stored (Yahoo CL=F 730-day window, 2024-08-07..2026-12-29), but the quote is discretionary commentary: watch a support/resistance flip near 3570 and look for a long if price retests it; it gives no executable entry trigger, stop distance or target. |
| `8e845fcbc489dd7e` | 罗尼交易指南 | BTC / 4h | rule | Direction is missing and cannot be inferred from the entry rule. |
| `b6c033757dba3b7f` | 罗尼交易指南 | CL / weekly | rule | Stored CL daily bars can be resampled to weekly, but the claim does not state a weekly chart: the video title and quote talk about a small-timeframe pullback, and the same video's CL break-retest cluster is already tested at daily as 45e03c54e4d4f62c. Resampling to weekly would guess the timeframe; the quote also gives no numeric stop or target. |
| `d81a435260975a9d` | 罗尼交易指南 | GLD / 1d | rule | Quote is discretionary commentary on shorting a shallow high breakout; it gives no numeric entry trigger, stop or target, so a 20-bar breakout and 2R target would guess the rule. |

### Bands, queue and site after the pass

| Channel | Band | Score | Tested claims | Trades | Change |
| --- | --- | ---: | ---: | ---: | --- |
| The Algorithmic Advantage | gray | 58.13 | 1 | 196 | unchanged |
| PyQuant News | black | 31.23 | 7 | 3,528 | unchanged |
| Algomatic Trading Database | gray | 24.39 | 2 | 807 | unchanged |
| Quantified Strategies | black | 18.91 | 23 | 6,900 | was 18.22, 21 tested, 5,999; two new specs counted |
| The Rumers | black | 14.53 | 3 | 870 | unchanged |
| 罗尼交易指南 | black | 6.95 | 3 | 2,353 | unchanged |
| 投机实验室 | black | 2.21 | 20 | 25,739 | unchanged |
| HangukQuant Research | gray | — | 0 | 0 | unchanged |

Thresholds unchanged. Forward bands rebuilt and unchanged. Site rebuilt: **102 pages**, 25 published channels, **59 tested claims**, **40,393 trades**, 68 tested-rule rows, 75 rule cards. Queue unchanged: **0 credible clusters waiting**; 303 clusters = 298 eligible, 131 covered, 3 black-band repeats held back, 5 incomplete, 164 waiting (all 投机实验室).



## Price-data pass (2026-12-29): missing series added, one spec unblocked and run

`data/backtest/summary.json`: **138 specs** = **66 done**, **5 no signal**, **67 blocked**, **0 not run**. Multiple-testing count: **66**. This pass added the missing free price series, reran every ready spec through `scripts/backtest/run_all.py`, and rescored. No scoring threshold or rule-text matching was loosened.

### Data added (sources, licenses, rows, dates)

Build script: `scripts/data/build_price_data_pass.py`; manifest key `price_data_pass_2026_12_29`; Parquet zstd 17. Details and sanity checks are in `docs/data.md`.

| Series | Path | Source and license | Rows | Date range |
| --- | --- | --- | ---: | --- |
| XRP daily | `data/daily/ticker=XRP/part.parquet` | Yahoo Finance via yfinance `XRP-USD`; Yahoo public data (unofficial, free) | 3,338 | 2017-11-09 .. 2026-12-29 |
| ETH-USD 4h | `data/intraday/interval=4h/symbol=ETH-USD/part.parquet` | Binance public klines `ETHUSDT` interval 4h via data-api.binance.vision; Binance public market data (free, no key) | 20,513 | 2017-08-17 04:00Z .. 2026-12-29 12:00Z |
| NQ 1m | `data/intraday/interval=1m/symbol=NQ/part.parquet` | Hugging Face `mdelcristo/NQ-F_1min_OHLCV_Parquet` (2015-2025 files); MIT | 3,666,547 | 2015-01-01 23:00Z .. 2025-07-25 02:14Z |
| CL 1h | `data/intraday/interval=1h/symbol=CL/part.parquet` | Yahoo Finance via yfinance `CL=F`, interval=1h, 730 days; Yahoo public data (unofficial, free) | 13,501 | 2024-08-07 04:00Z .. 2026-12-29 18:00Z |
| META 15m | `data/intraday/interval=15m/symbol=META/part.parquet` | HF `syncster-data/historical-market-data` META 1m resampled to regular-session 15m bars; license **other** (derived bars only) | 70,646 | 2016-01-04 14:30Z .. 2026-10-23 19:45Z |
| QQQ 5m gap fill | `data/intraday/interval=5m/symbol=QQQ/part.parquet` | existing rows kept + missing sessions derived from HF syncster QQQ 1m (license **other**, derived bars only) | 22,712 total (+13,499) | 2025-10-28 13:30Z .. 2026-12-28 20:55Z |

QQQ 5m now covers all **293 sessions** 2025-10-28..2026-12-28 (289 full 78-bar days, 4 early closes); existing rows win on overlap. Validation: `scripts/validate.py --samples` OK (samples 620 rows; daily 537 files / 4,550,446 rows; intraday 12 files / 5,397,189 rows; 0 problems). New files: no OHLC violations, no duplicate timestamps, zero-volume bars recorded (ETH 1, CL 501, QQQ 129 from existing rows, NQ 0, META 0, XRP 0). Full data: 549 files, 185.8 MB; largest file NQ 1m 39.1 MB, so no GitHub Release is needed.

### Spec unblocked and run: `4848ec3bd05ff6d4` (XRP daily, Larry Williams outside bar)

Built a ready rule card from the full stored transcript (not only the short quote): outside bar + body >= 2x prior body + close below prior low (long) or above prior high (short), next-open entry; stop at the prior bar low/high plus 0.2 * ATR(14) buffer (the reported backtest sets the buffer parameter to 1 and its default is 0.2 ATR); FPO exit at the first profitable next-day open, or the first daily close in profit if not stopped; no fixed target. `rule_source: mixed` (buffer/FPO reading stated in `basis:` and notes). Added two small engine blocks with tests (`tests/test_backtest_xrp_fpo.py`, 2 passed): stop `prev_bar_extreme_atr` and exit `fpo_exit`.

| Spec id | Channel | Trades | Win rate | Profit factor | Return | Max DD | Random pctl | IS / OOS | Counted? |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `4848ec3bd05ff6d4` | 投机实验室 | 45 | 4.44% | 0.089 | -48.05% | 49.53% | 87.0% | -47.45% / -1.14% | yes (>=20 trades) |

Run window: stored XRP daily 2017-11-09..2026-12-29. Full rerun of all 66 ready specs via `scripts/backtest/run_all.py` exited 0; all results were unchanged except the new spec and the three QQQ intraday specs that now use the filled QQQ 5m file:

| Spec id | Channel | Asset / timeframe | Before | After |
| --- | --- | --- | --- | --- |
| `cab3112311184766` | 投机实验室 | QQQ / 5m | 241 trades, -22.80%, pctl 49.5% | 603 trades, -49.14%, pctl 32.0%, max DD 49.69% |
| `f5f88f2fee09ca7b` | The Rumers | QQQ / 1h | 50 trades, -3.72%, pctl 53.0% | 131 trades, -15.88%, pctl 32.0%, max DD 20.03% |
| `c00eaa4cf140ac2b` | The Rumers | QQQ / 15m | 138 trades, -6.92%, pctl 67.0% | 362 trades, -43.30%, pctl 3.5%, max DD 43.87% |

### Specs that stay blocked and exact reasons

`IWM 1h` was rechecked: stored IWM 1h exists and both specs (`76c09414158d2a6f` ready/done 377 trades -36.67% pctl 53.0%; `c6efdd89a6679b01` duplicate) are unchanged; `e94db514f94d59e6` is still rule-blocked (no executable entry). No data-only blocked spec remains after this pass.

| Spec id | Channel | Asset / timeframe | Blocker | Exact reason |
| --- | --- | --- | --- | --- |
| `4a2d64586f793f45` | The Rumers | META / 15m | rule | META 15m now stored, but the rule needs a 5-minute sub-timeframe pattern (power-of-tower engulfing or John Wick hammer), first-15-minute range >= 20% of daily ATR(14), entry break and a 50-100% range target; the candle definitions and target range are not numeric and no META 5m file is stored. |
| `15a0e1be6d4ee4e7` | 罗尼交易指南 | ETH / 4h | rule | ETH 4h now stored, but the quote only says support/resistance flip + 61.8% Fibonacci pullback on a small timeframe; no entry trigger, stop distance or exit. |
| `7fbcd28d7060e30e` | 罗尼交易指南 | CL / 1h | rule | CL 1h now stored (Yahoo 730-day window 2024-08-07..2026-12-29), but the quote is discretionary commentary around a ~3570 support retest; no numeric trigger, stop or target. |
| `b6c033757dba3b7f` | 罗尼交易指南 | CL / weekly | rule | Stored CL daily can be resampled to weekly, but the claim is not weekly (video talks about small-timeframe pullback; same video's CL break-retest is tested at daily as `45e03c54e4d4f62c`); weekly resampling would guess the timeframe, and the quote gives no numeric stop/target. |
| `7c516c7303459e38` | 投机实验室 | NQ / 1m | both | NQ 1m stored for 2015-01-01..2025-07-25 from HF (MIT), but 2026 and 30s NQ bars are still missing; the rule also needs Fibonacci 23.6% entry / 38.2% target plus MACD fast-line + RSI + volume divergence blocks that the engine lacks. |
| `1476abb0f1665be8` | 投机实验室 | QQQ / 1m | both | QQQ 1m still covers only 2026-01-12..2026-12-28 with 2026-02-02 and 2026-02-03 missing; HF syncster QQQ 1m covers them but its license "other" forbids copying raw 1m bars; order-flow/options data is absent and the plain IVB version needs a value-area/POC volume-profile block. |
| `c81acb0abd8f34c9` | 投机实验室 | QQQ / 5m | both | QQQ 5m gap is now filled (293 sessions), but the 20k-contract filter needs Micro E-mini Nasdaq-100 (MNQ) 5m volume, which is not stored and no free source was found (syncster has NQ, not MNQ; NQ volume is not MNQ volume); the rule also needs order-flow footprint/delta absorption, value-area/POC and options GEX levels the engine lacks. |

### Bands and queue after the pass

| Channel | Band | Score | Tested claims | Trades | Change |
| --- | --- | ---: | ---: | ---: | --- |
| The Algorithmic Advantage | gray | 58.13 | 1 | 196 | unchanged |
| PyQuant News | black | 31.23 | 7 | 3,528 | unchanged |
| Algomatic Trading Database | gray | 24.39 | 2 | 807 | unchanged |
| Quantified Strategies | black | 18.22 | 21 | 5,999 | unchanged |
| The Rumers | black | 14.53 | 3 | 870 | was black 20.55, 3 tested, 565 trades; QQQ 1h/15m rerun on filled QQQ 5m |
| 罗尼交易指南 | black | 6.95 | 3 | 2,353 | unchanged |
| 投机实验室 | black | 2.21 | 20 | 25,739 | was black 2.38, 19 tested, 25,332 trades; new XRP result counted |
| HangukQuant Research | gray | — | 0 | 0 | unchanged |

Thresholds unchanged. Forward bands rebuilt and unchanged. Site rebuilt: **100 pages**, 25 published channels, 57 tested claims, 39,492 trades, 66 tested-rule rows, 73 rule cards. Queue unchanged: 0 credible clusters waiting; 303 clusters = 298 eligible, 131 covered, 3 black-band repeats held back, 5 incomplete, 164 waiting (all 投机实验室). Blocked totals: **60 rule, 4 indicator, 3 both, 0 data**.


## Unblocking pass (2026-12-29): repeated engine blocks, data gaps, FOMC calendar

`data/backtest/summary.json`: **138 specs** = **65 done**, **5 no signal**, **68 blocked**, **0 not run**. Multiple-testing count: **65**. This pass added the repeated engine blocks, five data series, an FOMC decision-date calendar, reran all 8 old blocked specs that became ready, and built **27 new specs** (2 ready, 25 blocked) covering the remaining credible clusters. No scoring threshold or rule-text matching was loosened.

### Engine and data additions

- Monthly and weekly resampling (10-month MA and weekly RSI(2) rules), with partial buckets kept and counted; `pair_flip` two-position block (long SPY / short TLT, stated opening leg, one position per leg, costs and random control); `vix_term_entry`/`vix_term_exit` (VIX vs VIX3M term structure with SPY RSI and VIXY short legs); `fomc_entry` with `time_of_day_exit` at 13:00 ET; `linreg_hook` (3-period linear-regression slope of typical price, red candle, exit above 5-period SMA). Tests: `tests/test_backtest_resample_pair_fomc.py` (10 passed).
- Data added (Parquet zstd 17): VIX daily 9,343 rows 1990-01-02..2026-12-22 (Hugging Face `thillsss/SPX-MES-VIX-data/VIX_daily.txt`); VIXY daily 4,020 rows 2011-01-04..2026-12-29; VIX3M daily 5,146 rows 2006-07-17..2026-12-29; IWM 1h 5,047 rows 2024-02-01..2026-12-29; YM 5m 13,305 rows 2026-10-19..2026-12-29 (last four via Yahoo/yfinance). Build script: `scripts/data/build_added_series.py`; manifest has `added_series_2026_12_29`.
- FOMC calendar: `config/fomc_decision_dates.json`, 48 decision dates 2021-2026. Source: Federal Reserve Board, FOMC meeting calendars, https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm (retrieved 2026-12-29). Decision date is the second (final) day of each scheduled meeting; no dates were guessed.
- Defaults added: `MULTI_DAY_LOW_LOOKBACK = 5`, `FOMC_EXIT_TIME_ET = "13:00"`; documented in `docs/backtest-methods.md`.

### Reruns of old blocked specs that became ready (8) and newly ready credible specs (2)

| Spec id | Channel | Asset / timeframe | Trades | Return | Random pctl | Counted? |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `6402cb3dff051450` | Quantified Strategies | SPY / monthly | 24 | +85.46% | 83.5% | yes (default) |
| `fd12780896a2a9cc` | Quantified Strategies | SPY / weekly | 75 | +18.08% | 63.0% | yes (default) |
| `3036b5f78d82e0a8` | PyQuant News | SPY/TLT / 1d pair | 586 | -39.43% | 15.0% | yes (literal) |
| `c0db376fafd2b387` | PyQuant News | SPY/TLT / 1d pair | 586 | -39.43% | 15.0% | no, duplicate of `3036b5f78d82e0a8` |
| `76c09414158d2a6f` | The Rumers | IWM / 1h | 377 | -36.67% | 53.0% | yes (default) |
| `c6efdd89a6679b01` | The Rumers | IWM / 1h | 377 | -36.67% | 53.0% | no, duplicate of `76c09414158d2a6f` |
| `7388f86b6412614c` | The Algorithmic Advantage | VIXY / 1d | 196 | +43.94% | 92.5% | yes (default) |
| `b7a254a0e673c208` | The Algorithmic Advantage | SPY / 5m | 0 | — | — | no signal (`status: no_signal`, `signal_count: 0`) |
| `02ed90d7d29b6c2f` | Quantified Strategies | IWM / 1d | 27 | -5.40% | 33.0% | yes (default) |
| `72f7f1619a73a26d` | Algomatic Trading Database | QQQ / 1d | 373 | -35.73% | 51.5% | yes (default) |

`b7a254a0e673c208` (FOMC SPY 5m) had 0 trades in the stored 60-session SPY 5m window: the prior close on Oct 27 (769.72) was not at the 5-day closing low and Dec 8 (724.35) was not at the 5-day closing low, so no entry signal fired. It is recorded as no-signal, not blocked. The pair and IWM duplicates stay in the files but the scorecard counts one test each.

### Bands and queue after the pass

| Channel | Band | Score | Tested claims | Trades | Change |
| --- | --- | ---: | ---: | ---: | --- |
| The Algorithmic Advantage | gray | 58.13 | 1 | 196 | first tested claim (was gray, 0) |
| PyQuant News | black | 31.23 | 7 | 3,528 | was black 38.08, 6 tested, 2,942 |
| Algomatic Trading Database | gray | 24.39 | 2 | 807 | was gray 27.46, 1 tested, 434 |
| The Rumers | black | 20.55 | 3 | 565 | was gray 36.17, 2 tested, 188; now 3 claims, still credible through red forward band |
| Quantified Strategies | black | 18.22 | 21 | 5,999 | was black 17.71, 18 tested, 5,873 |
| 罗尼交易指南 | black | 6.95 | 3 | 2,353 | unchanged |
| 投机实验室 | black | 2.38 | 19 | 25,332 | unchanged |
| HangukQuant Research | gray | — | 0 | 0 | unchanged |

Thresholds unchanged. Forward bands rebuilt and unchanged. Site rebuilt: 99 pages, 25 published channels (includes the 9 promoted channels from the parallel promotion pass), 56 tested claims, 38,780 trades, 65 tested-rule rows, 72 rule cards. Multiple-testing count 65; scorecard tested claims 56 after duplicates and <20-trade exclusions.

Credible queue after the run: **0 complete clusters waiting** (Algomatic 0, Algorithmic Advantage 0, PyQuant 0, Quantified 0, The Rumers 0, Hanguk 0). Queue totals: 303 clusters = 298 eligible; 131 already covered by a spec; 3 black-band repeats held back; 5 incomplete; 164 waiting, all 投机实验室 (non-credible, 8-rule cap). The 68 blocked specs below are not results.

### Blocked specs after the pass (68)

The 8 old blocked specs above were unblocked and run; 4 old specs had their data gap resolved but stay rule-blocked (`0d1e7f02ea4e3a74`, `34886288fa24e0e4`, `3752d7c70de0ed63`, `e94db514f94d59e6`). The remaining 43 old blocked specs are the tables below minus those 8. New blocked specs: **25** (2 data, 23 rule).

New blocked specs from this pass:

| Spec id | Channel | Asset / timeframe | Why it stays blocked |
| --- | --- | --- | --- |
| `075f5b1c6a06b2ba` | Quantified Strategies | CL / 1d | No existing exit block matches the claim target rule. |
| `15a0e1be6d4ee4e7` | The Rumers | ETH / 4h | No stored ETH 4h bars. |
| `1ba34fb5609c1898` | Quantified Strategies | none / 1d | Asset or timeframe missing from the rule. |
| `1d95ad66bb2012ee` | Quantified Strategies | none / 1d | Direction missing and cannot be inferred. |
| `1f7d5f1e9df4a0ff` | Quantified Strategies | QQQ / 5m | Unsupported breakout indicator LEVEL. |
| `2d7fd8dac1e3bcf9` | Quantified Strategies | BTC / 1h | Entry is a generic mention with no executable condition. |
| `4188bc31ba3ce08a` | PyQuant News | EURUSD / 1d | Discretionary OTE/Fibonacci entry without swing anchors, trigger or numeric stop/target. |
| `4848ec3bd05ff6d4` | Quantified Strategies | XRP / 1d | No stored daily XRP data. |
| `55bcb5a8210b6a6d` | Quantified Strategies | AAPL / 1d | Entry is a generic mention with no executable condition. |
| `5f20080ff1a1c2b7` | Quantified Strategies | QQQ / 1d | Nasdaq-100 inclusion needs an additions calendar and constituent data; N is not stated. |
| `71a036839ceda9d3` | Quantified Strategies | BTC-USD / 4h | Trendline breakdown/retest commentary has no numeric trigger, stop or target. |
| `77c49dd516ddb9d9` | PyQuant News | MSFT / 1d | SMA crossover periods are not stated in the article or code. |
| `8079c398e6e3c308` | Quantified Strategies | SPY / 1d | Pullback-after-high description has no numeric trigger, exit or lookback. |
| `82b09a70151586df` | Quantified Strategies | BTC / 1d | Upper-band breakout has no band period/width, middle period or exit. |
| `87b46f83d5bd132c` | Quantified Strategies | QQQ / 1d | Nasdaq-100 inclusion needs an additions calendar and constituent data; N is not stated. |
| `8e845fcbc489dd7e` | Quantified Strategies | none / 1d | Direction missing and cannot be inferred. |
| `8fa4366805a035b1` | Algomatic Trading Database | GOLD / 1d | Summary of linear-regression hook has no numeric period, exit or stop; the detailed spec is `72f7f1619a73a26d`. |
| `981f993b53252bfe` | Quantified Strategies | QQQ / 1d | Nasdaq-100 inclusion needs an additions calendar and constituent data; N is not stated. |
| `9c5f8d684510157a` | Quantified Strategies | SPY / 1d | Numeric fifth-last/third-next-month rule needs a monthly last-N/next-month calendar block that the engine lacks. |
| `d0fecb79ec7e47f5` | Quantified Strategies | TLT / 1d | QQQ third-Friday open-to-close short is one item in a list; daily bars cannot model that session timing, and extracted asset is TLT. |
| `d81a435260975a9d` | Quantified Strategies | GLD / 1d | Discretionary shallow high breakout short has no numeric trigger, stop or target. |
| `daa6bc9c8d34da4d` | Quantified Strategies | QQQ / 5m | Needs order-flow/value-area signals not in the engine. |
| `daf9ffa034ac3465` | Quantified Strategies | BTC / 1d | Entry describes market behavior but no executable action. |
| `e64e69f71fef67a9` | Quantified Strategies | SPY / 1d | Portfolio-combination summary; individual entry/exit rules are not in the excerpt. |
| `f23b2e4713493d16` | Quantified Strategies | BTC / 4h | ADX entry condition has no numeric threshold. |

Blocked totals: **56 rule, 4 indicator, 8 data**. Full old tables (51 blocked before this pass) are kept below; their 43 still-blocked specs remain accurate except for the 4 wording updates noted above.

## Owner-policy pass (2026-12-29, credible creators uncapped, batch cap 40)

`data/backtest/summary.json`: **111 specs** = **56 done**, **4 no signal**, **51 blocked**, **0 not run**. Multiple-testing count: **56** (was 41). This pass added **40 new spec files** (15 ready + 25 blocked) from credible creators, front of the queue first, within the new batch cap of 40. No scoring threshold, forward rule or rule-text match changed.

Policy now in `src/backtest/priority.py`, `src/claims/cluster.py` and `scripts/backtest/make_specs.py`: credible creators (forward band red at any horizon, or gray/red backtest band) have no per-channel cap; non-credible creators (black backtest band and no red forward band) keep the 8-rule cap, new ideas only, and black-band repeats held back; batch cap **40**; a black creator can earn more tests if its forward band turns red. Owner rule: "If a youtuber is credible, do test them all. If a YouTuber is non-credible, you can just ignore some claims and only test a few you feel useful."

Bands after this pass (thresholds unchanged): Quantified Strategies stays **black**, score 17.71 (was 22.12), tested claims **18** (was 7), trades **5,873**; PyQuant News moves **gray to black**, score 38.08 (was 41.87), tested claims **6** (was 3), trades **2,942**; Algomatic Trading Database stays **gray**, now first score 27.46 with **1** tested claim (434 trades); The Rumers stays **gray** 36.17 (2 tested, 188 trades); The Algorithmic Advantage and HangukQuant Research stay **gray** with 0 tested claims; 罗尼交易指南 stays **black** 6.95 (3 tested, 2,353 trades); 投机实验室 stays **black** 2.38 (19 tested, 25,332 trades). Forward bands were rebuilt and are unchanged.

Credible creators after the run: Algomatic Trading Database (gray, forward red), PyQuant News (black, forward red), Quantified Strategies (black, forward red), The Algorithmic Advantage (gray, forward red), The Rumers (gray, forward red), HangukQuant Research (gray, no forward red). Non-credible: 罗尼交易指南 (black), 投机实验室 (black). PyQuant and Quantified stay credible through their red forward bands even though their backtest band is black.

### New ready specs run (all 15 use the documented default path and show the badge)

| Spec id | Channel | Asset / timeframe | Trades | Return | Random pctl | Counted? |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `709048237771f867` | Quantified Strategies | SPY / 5m | 47 | +2.08% | 86.0% | yes |
| `cbc040232b8f111b` | Quantified Strategies | QQQ / 1d | 524 | -45.90% | 39.0% | yes |
| `26d5c0d8ef27f1b8` | Quantified Strategies | GLD / 1d | 419 | -33.44% | 30.0% | yes |
| `02c4ae01b95ce445` | Quantified Strategies | QQQ / 1d | 542 | +53.59% | 93.5% | yes |
| `7d2de03051f4a2d0` | Quantified Strategies | SPY / 1d | 77 | +222.61% | 46.5% | yes |
| `fd06d3e616e2bb2a` | Quantified Strategies | SPY / 1d | 439 | -28.96% | 31.0% | yes |
| `3ace55e26575b86a` | PyQuant News | AAPL / 1d | 28 | +441.11% | 92.0% | yes |
| `06844373f85010dc` | Quantified Strategies | SPY / 5m | 25 | -2.87% | 58.5% | yes |
| `bb98d46fa212b651` | Quantified Strategies | SPY / 1d | 484 | -17.97% | 49.5% | yes |
| `7be39b3ee9ba48ff` | PyQuant News | BTC-USD / 1h | 269 | +319.74% | 97.5% | yes |
| `9b3a1574f91f43b8` | PyQuant News | SPY / 1d | 634 | -52.18% | 11.0% | yes |
| `9d140ae408cb2c8f` | Algomatic Trading Database | QQQ / 1d | 434 | -25.96% | 57.0% | yes |
| `84c78c47223708f7` | Quantified Strategies | GLD / 1d | 51 | +161.27% | 77.5% | yes |
| `5e4f11c7bcf7390a` | Quantified Strategies | GLD / 1d | 289 | -11.79% | 62.5% | yes |
| `8779212a84a2c555` | Quantified Strategies | SPY / 1d | 142 | +292.16% | 45.5% | yes |

All 15 have at least 20 trades, so all 15 count. The two SPY 5m opening-range specs use stored SPY 5m bars (60 sessions, 2026-10-02..2026-12-28); the GLD specs use Yahoo GLD as the stored gold daily proxy; the BTC 1h spec uses stored Binance BTC bars. The rest use stored daily SPY, QQQ or AAPL bars.

### New blocked specs (25)

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `992699b95352972a` | Quantified Strategies | QQQ / 1d | rule | Quote lists three different QQQ short studies without numeric RSI thresholds, trend/volume filters or calendar exit. |
| `6402cb3dff051450` | Quantified Strategies | SPY / 1d | rule | Rule uses monthly closes and a 10-month MA; engine has no monthly resampling, daily bars would change the rule. |
| `d984144ef4209d2f` | Quantified Strategies | SPY / 1d | rule | Three-period RSI next-open study gives no oversold threshold and no recovery exit level. |
| `0e1ebac63e564586` | Quantified Strategies | ES / 1d | rule | Gap-fade discussion names an ES gap-down reversal but gives no entry, stop or exit. |
| `1964df721b64778a` | Quantified Strategies | TLT / 1d | rule | Weak-Monday low-IBS pullback gives no eligible weekday, IBS threshold, timing or lookback. |
| `9d27f260b2d41899` | The Rumers | ES / none | rule | RSI 70 near resistance gives no RSI period, entry trigger, stop distance or timeframe. |
| `368b44bc7323a92d` | Quantified Strategies | QQQ / weekly | rule | Ranking by 52-week-high distance gives no entry threshold, holding period, exit or rebalance rule. |
| `58ab545adf0dfe81` | Quantified Strategies | SPY / 5m | rule | 5-minute opening-range description gives no short entry, stop, target or exit. |
| `070a4f933a35ffed` | Quantified Strategies | SPY / 1d | rule | “RSI 9 is simply the best level” gives no entry threshold or direction; RSI(2) exit lookback missing. |
| `6d2d37c2099ab0f1` | The Rumers | none / none | rule | Only a VWAP/2:1 target and stop above the day’s high; no asset, direction, entry or timeframe. |
| `d107a6244f95cd06` | Quantified Strategies | BTC-USD / 1d | rule | Bitcoin upper-band breakout gives no band period/width, exit rule or short-entry rule. |
| `d66ee8fb44a53a92` | Quantified Strategies | BTC-USD / 1d | rule | Same Bitcoin breakout with no band parameters or executable short trigger. |
| `aabf672662394194` | Quantified Strategies | BTC-USD / 1d | rule | Bitcoin upper-band breakout with middle-average exit gives no band/MA periods or exit threshold. |
| `7c1be617e41ab824` | Quantified Strategies | SPY / 1d | rule | Names SPY afternoon momentum with distance-to-average filter, then text switches to Bitcoin with no SPY rule. |
| `12dbe5d5ce9a591c` | Quantified Strategies | QQQ / 1d | rule | Summarizes four QQQ strategies without entry, exit or calendar rules. |
| `1a738d761dc090f6` | Quantified Strategies | SPY / 1d | rule | Mixes a 20-day EMA study and an SMA downward-cross study with no SMA periods or clear choice. |
| `3036b5f78d82e0a8` | PyQuant News | SPY / 1d | rule | Monthly long-SPY/short-TLT flip needs two simultaneous positions and a defined opening leg. |
| `f0d296ec90d2c781` | Quantified Strategies | BTC-USD / 1d | rule | Bitcoin daily-cutoff example gives no strategy entry, exit or level definition. |
| `ab029c390a2674bd` | Algomatic Trading Database | QQQ / 1d | indicator | ProRealCode RSI Divergence [3,40,70,20] plot and ±1 exit are not defined in the quote. |
| `e94db514f94d59e6` | The Rumers | IWM / 1h | data | No stored 1h data for IWM. |
| `7388f86b6412614c` | The Algorithmic Advantage | VIX ETF / 1d | data | Needs VIX term-structure series and short VIX ETF bars, neither stored. |
| `3752d7c70de0ed63` | Quantified Strategies | SPY / 1d | both | VIX breakout has no window/threshold; no VIX series; 11:30 exit needs SPY intraday bars. |
| `0d1e7f02ea4e3a74` | The Rumers | YM / 5m | both | YM 5m VWAP-extension trade has no numeric entry trigger; YM 5m data not stored. |
| `fd12780896a2a9cc` | Quantified Strategies | SPY / weekly | both | Weekly RSI study gives no RSI threshold or price-exit rule; no weekly yahoo bars. |
| `b7a254a0e673c208` | The Algorithmic Advantage | SPY / 1d | both | Fed-day trade needs FOMC dates and next-day intraday SPY bars; “multi-day low” unstated. |

Blocked new specs by blocker: **18 rule**, **1 indicator**, **2 data**, **4 both**.

### Queue after the pass

`docs/test-priority.md`: **303** clusters total, **298** complete, **191** waiting, **104** already covered by an existing spec, **3** black-band repeats held back (all 投机实验室), **5** incomplete. Waiting per creator: Algomatic Trading Database **2**, The Algorithmic Advantage **0**, PyQuant News **3**, Quantified Strategies **9**, The Rumers **0**, HangukQuant Research **0**, 罗尼交易指南 **5**, 投机实验室 **172**. Incomplete per creator: Algomatic **2**, PyQuant **1**, Quantified Strategies **2**, others **0**. The 191 waiting includes non-credible channels; credible creators have **14** complete clusters left waiting (Algomatic 2, PyQuant 3, Quantified 9) because the 40-spec batch cap was reached this run. The next run can build those 14 without a per-channel cap; non-credible creators keep their 8-rule cap and new-ideas-only holdback.

Site rebuilt: **80 pages**, **16 channels**, **49 tested claims**, **37,122 trades**, **56 tested-rule rows**, **62 rule cards**. No new data source was added and no look-ahead was used. Fees and slippage stay on. Engine blocks added: `williams_r`, `bollinger_breakout`, `zscore`, `momentum_cross`, `weekday_pullback`, `opening_range_breakout`, `williams_r_exit`, `bollinger_exit`, `zscore_exit`, `session_end_exit`, plus `prev_high_exit.lookback`; tests in `tests/test_backtest_extra_blocks.py`. Full pytest and `scripts/validate.py --samples` passed.

## Priority-queue pass (2026-12-29, after cross-video idea dedup)

`data/backtest/summary.json`: **71 specs** = **41 done**, **4 no signal**, **26 blocked**, **0 not run**. Multiple-testing count: **41** (was 34). This pass added **20 new spec files** (7 ready + 13 blocked) from the front creators, within the unchanged caps (8 per channel, 20 total). No scoring threshold, cap, or forward rule changed.

Bands after this pass (thresholds unchanged): **no channel changed band**. Quantified Strategies stays **black**, score 22.12 (was 18.35), tested claims 7 (was 5), trades 2,834. PyQuant News stays **gray**, now with 3 tested claims and score 41.87 (was 0 tested claims, no score; 41.87 is between the 40 black and 65 red thresholds). The Rumers stays gray with 2 tested claims; Algomatic Trading Database, The Algorithmic Advantage and HangukQuant Research stay gray with 0 tested claims. Forward bands were rebuilt and are unchanged.

Front creators that moved: Quantified Strategies (5 to 7 tested claims, score 18.35 to 22.12, still black) and PyQuant News (0 to 3 tested claims, first real score 41.87, still gray). Algomatic Trading Database, The Algorithmic Advantage and The Rumers added no new tested claim this pass.

### New ready specs run (all 7 use the documented default path and show the badge)

| Spec id | Channel | Asset / timeframe | Trades | Return | Random pctl | Counted? |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `1d4909dc59397bb2` | Quantified Strategies | QQQ / 1d | 323 | -19.08% | 63.5% | yes |
| `c495056adf96b2e5` | Quantified Strategies | SPY / 1d | 682 | -24.60% | 53.0% | yes |
| `bc70096a4b6f2493` | Quantified Strategies | SPY / 1d | 17 | -1.33% | 47.0% | no (<20 trades) |
| `35f79339ad39c787` | PyQuant News | AAPL / 1d | 395 | -61.36% | 1.0% | yes |
| `1f8dcaf0f4b7d1c0` | PyQuant News | AAPL / 1d | 1,527 | -100.00% | 1.0% | yes |
| `318537e983c70a24` | PyQuant News | BTC-USD / 1d | 9 | -9.06% | 9.5% | no (<20 trades) |
| `2e947d69150d8010` | PyQuant News | SPY / 1d | 89 | +29.64% | 33.0% | yes |

Small engine blocks added with tests for real rules: entry `ema_vs_past`, `rolling_vwap_discount`, `demarker`, `close_lowest`; exit `rsi_exit`, `macd_cross_exit`, `ma_cross_exit`, `prev_high_exit`. Also fixed walk-forward split time rounding for daily files stored as `datetime64[s]`. No default value was added to change a stated rule; defaults cover only unstated stop, entry timing, missing exit (5-bar hold) or example MA/MACD settings and are listed in each spec's `defaults:` map.

### New blocked specs (13, not tested)

| Spec id | Channel | Blocker | Reason |
| --- | --- | --- | --- |
| `a007832cdf55d720` | Quantified Strategies | rule | Entry needs a band defined earlier in the article; the band formula/value is not in the claim. |
| `b20b3bed1dd401f8` | Quantified Strategies | rule | Entry says "buys weakness" with no numeric RSI threshold or executable entry. |
| `f7b257ac02d48bb2` | Quantified Strategies | rule | Modified Turtle excerpt gives no breakout lookback, long-average period or exit. |
| `34886288fa24e0e4` | Quantified Strategies | data | VIX breakout threshold is not stated and VIX data is not stored; exit is 11:30 on entry day. |
| `9ff1a89390a267ad` | Quantified Strategies | rule | Mixes two opposite SMA-cross studies with unstated SMA periods and holding-period length. |
| `e7c0dd3354c26112` | PyQuant News | rule | Extracted text is code-template prose with no entry price, signal or exit. |
| `99f40652e5f09068` | PyQuant News | rule | Long-term SMA period is not stated; extracted quote stops at short_period 50. |
| `c0db376fafd2b387` | PyQuant News | rule | Trades long TLT and short SPY at the same time; engine supports one position per spec. |
| `3122c5dca91047d0` | Algomatic Trading Database | indicator | Custom ProRealCode RSI Divergence indicator [3, 40, 70, 20]; no such block. |
| `4db51ce26cac1524` | Algomatic Trading Database | rule | Bullet summary only; no numeric entry, exit, stop or timeframe. |
| `6bfc9527805424f0` | Algomatic Trading Database | indicator | Needs MACD histogram hook and Hull Moving Average; engine has neither. |
| `e6f037e942fc87b0` | Algomatic Trading Database | indicator | Custom ProRealCode RSI Divergence indicator [3, 40, 70, 20]; no such block. |
| `f6f28751b9f7c62d` | Algomatic Trading Database | rule | Exit says high "X days ago"; X is a placeholder, not a number. |

### Clusters still waiting per channel (after this pass)

- Algomatic Trading Database: 4 waiting (plus 2 incomplete, 6 already covered by specs including blocked ones)
- The Algorithmic Advantage: 2 waiting
- PyQuant News: 7 waiting (plus 1 incomplete)
- Quantified Strategies: 37 waiting (plus 16 black-band repeats held back, 2 incomplete)
- The Rumers: 4 waiting
- HangukQuant Research: 0 waiting
- 罗尼交易指南: 5 waiting (plus 7 black-band repeats held back)
- 投机实验室: 172 waiting (plus 26 black-band repeats held back)

Total waiting: **231**; already tested clusters: **18**; black-band repeats held back: **49**; incomplete: **5**.

---


## Status after the default-interpretation pass (previous run)

`data/backtest/summary.json`: **51 specs** = **34 done**, **4 no signal**, **13 blocked**, **0 not run**. Multiple-testing count: **34** (was 23).

Tested claims by channel (from `data/scorecards/index.json`, counted claims only): Quantified Strategies 5, 投机实验室 19 (8 used defaults), 罗尼交易指南 3 (0 counted defaults; `38c841fa9b3a680e` has 11 trades and is not counted), The Rumers 2 (both used defaults), The Algorithmic Advantage 0, Algomatic Trading Database 0, HangukQuant Research 0, PyQuant News 0. Total tested claims: **29** (was 19). Total counted trades: **29,702** (was 10,196).

Bands after this pass (thresholds unchanged): Quantified Strategies black 18.35; 投机实验室 black 2.38 (was 13.52; 8 default claims counted); 罗尼交易指南 black 6.95 (unchanged, 38c default claim had fewer than 20 trades); The Rumers gray 36.17 with 2 tested claims (needs at least 3). The other four zero-claim channels stay gray because this repo has no blocked specs of these two causes for them.

## Default-interpretation batch: 11 specs unblocked and run

All 11 used `interpretation: default` with a visible `defaults:` map. The 9 rule-ambiguity specs kept their extracted asset/timeframe. The 2 missing-asset The Rumers specs used QQQ (the channel's usual asset: 62 stored claims) with the spec timeframe (15m and 1h, resampled from stored QQQ 5m); the 3 missing-asset 投机实验室 stock/price-action specs defaulted to SPY daily and say so in the spec and rule card. Costs/stops stay on: 0.05% fee per side, 1 tick slippage, 1% risk, 1x cap, 200 random runs.

| Spec id | Channel | Asset / timeframe | Trades | Return | Random pctl | Counted? | Band effect |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| `095734a56b55dcf5` | 投机实验室 | BTC-USD / 1d | 166 | -29.66% | 13.0% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `38c841fa9b3a680e` | 罗尼交易指南 | BTC-USD / 4h | 11 | +1371.50% | 53.5% | no (<20 trades) | stays black; score 6.95; this claim not counted (<20 trades) |
| `46fa43b22ad6b20d` | 投机实验室 | BTC-USD / 1h | 88 | -13.44% | 20.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `609b561528766b13` | 投机实验室 | BTC-USD / 15m | 12360 | -100.00% | 0.0% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `6d2989961b8af214` | 投机实验室 | SPY / 1d | 869 | -70.21% | 21.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `934503589fb9492a` | 投机实验室 | BTC-USD / 5m | 4107 | -99.35% | 0.0% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `67fe9990807db390` | 投机实验室 | SPY / 1d | 450 | -8.15% | 8.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `ac6a588f1f217c38` | 投机实验室 | SPY / 1d | 375 | -32.68% | 6.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `c00eaa4cf140ac2b` | The Rumers | QQQ / 15m | 138 | -6.92% | 67.0% | yes | stays gray; score 36.17, 2 tested claims (<3), 2 default |
| `c89b981149f808b9` | 投机实验室 | SPY / 1d | 903 | -88.20% | 11.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `f5f88f2fee09ca7b` | The Rumers | QQQ / 1h | 50 | -3.72% | 53.0% | yes | stays gray; score 36.17, 2 tested claims (<3), 2 default |

## Full spec table (51 specs)

| Spec id | Channel | Asset / timeframe | Status | Trades | Return | Random pctl | Interpretation | One-line result or reason |
| --- | --- | --- | --- | ---: | ---: | ---: | --- | --- |
| `93f4fb89a10d5b58` | 投机实验室 | BTC-USD / 1d | done | 137 | +14.89% | 96.0% | literal | 137 trades, return +14.89%, random percentile 96.0% |
| `90d132fdb617a4eb` | 罗尼交易指南 | BTC-USD / 4h | done | 391 | -8.46% | 95.0% | literal | 391 trades, return -8.46%, random percentile 95.0% |
| `c2b4d90956af2376` | 投机实验室 | BTC-USD / 1d | done | 64 | +4.76% | 93.0% | literal | 64 trades, return +4.76%, random percentile 93.0% |
| `943188fcdb64b070` | Quantified Strategies | USO / 1d | done | 247 | +16.07% | 92.5% | literal | 247 trades, return +16.07%, random percentile 92.5% |
| `44180427e6edbc57` | 投机实验室 | BTC-USD / 4h | done | 1 | +1.54% | 82.5% | literal | 1 trades, return +1.54%, random percentile 82.5% |
| `6c1d84ff8f2ff1fb` | 投机实验室 | BTC-USD / 4h | done | 1 | +1.54% | 82.5% | literal | 1 trades, return +1.54%, random percentile 82.5% |
| `16de0bd7621a1d1e` | 投机实验室 | BTC-USD / 4h | done | 507 | +84.04% | 78.0% | literal | 507 trades, return +84.04%, random percentile 78.0% |
| `526f7564a50744c0` | Quantified Strategies | GLD / 1d | done | 23 | +17.34% | 78.0% | literal | 23 trades, return +17.34%, random percentile 78.0% |
| `242f92a1d357b3f2` | 投机实验室 | TSLA / 1d | done | 35 | +28.31% | 75.5% | literal | 35 trades, return +28.31%, random percentile 75.5% |
| `447493867ff60685` | 投机实验室 | TSLA / 1d | done | 35 | +28.31% | 75.5% | literal | 35 trades, return +28.31%, random percentile 75.5% |
| `0ab8021fcb04eb4d` | 罗尼交易指南 | CL / 1d | done | 1199 | -98.64% | 73.5% | literal | 1199 trades, return -98.64%, random percentile 73.5% |
| `1b3648078f29bd3e` | Quantified Strategies | SPY / 1d | done | 33 | +8.45% | 67.0% | literal | 33 trades, return +8.45%, random percentile 67.0% |
| `c00eaa4cf140ac2b` | The Rumers | QQQ / 15m | done | 138 | -6.92% | 67.0% | default | 138 trades, return -6.92%, random percentile 67.0% |
| `a5db66a995619ea6` | 投机实验室 | BTC-USD / 4h | done | 271 | -13.50% | 66.5% | literal | 271 trades, return -13.50%, random percentile 66.5% |
| `f4e64b9a6d77dce8` | 投机实验室 | BTC-USD / 1d | done | 51 | +0.98% | 65.0% | literal | 51 trades, return +0.98%, random percentile 65.0% |
| `38c841fa9b3a680e` | 罗尼交易指南 | BTC-USD / 4h | done | 11 | +1371.50% | 53.5% | default | 11 trades, return +1371.50%, random percentile 53.5% |
| `f5f88f2fee09ca7b` | The Rumers | QQQ / 1h | done | 50 | -3.72% | 53.0% | default | 50 trades, return -3.72%, random percentile 53.0% |
| `cab3112311184766` | 投机实验室 | QQQ / 5m | done | 241 | -22.80% | 49.5% | literal | 241 trades, return -22.80%, random percentile 49.5% |
| `1162491b1c5cf85a` | Quantified Strategies | SPY / 1d | done | 1126 | -73.67% | 45.0% | literal | 1126 trades, return -73.67%, random percentile 45.0% |
| `0ea51420353dde27` | 投机实验室 | BTC-USD / 15m | done | 3272 | -96.56% | 44.0% | literal | 3272 trades, return -96.56%, random percentile 44.0% |
| `df5415f05762e4e7` | 投机实验室 | BTC-USD / 1d | done | 1260 | +34.28% | 41.5% | literal | 1260 trades, return +34.28%, random percentile 41.5% |
| `2aa9e63198d017e3` | 投机实验室 | BTC-USD / 1h | done | 131 | -13.93% | 36.5% | literal | 131 trades, return -13.93%, random percentile 36.5% |
| `59e8a56be6858dfd` | Algomatic Trading Database | SPY / 1d | done | 2 | -0.31% | 34.0% | literal | 2 trades, return -0.31%, random percentile 34.0% |
| `6d2989961b8af214` | 投机实验室 | SPY / 1d | done | 869 | -70.21% | 21.5% | default | 869 trades, return -70.21%, random percentile 21.5% |
| `46fa43b22ad6b20d` | 投机实验室 | BTC-USD / 1h | done | 88 | -13.44% | 20.5% | default | 88 trades, return -13.44%, random percentile 20.5% |
| `e51a061daccde2a2` | 投机实验室 | QQQ / 1d | done | 45 | -9.38% | 20.0% | literal | 45 trades, return -9.38%, random percentile 20.0% |
| `45e03c54e4d4f62c` | 罗尼交易指南 | CL / 1d | done | 763 | -93.18% | 18.0% | literal | 763 trades, return -93.18%, random percentile 18.0% |
| `095734a56b55dcf5` | 投机实验室 | BTC-USD / 1d | done | 166 | -29.66% | 13.0% | default | 166 trades, return -29.66%, random percentile 13.0% |
| `c89b981149f808b9` | 投机实验室 | SPY / 1d | done | 903 | -88.20% | 11.5% | default | 903 trades, return -88.20%, random percentile 11.5% |
| `67fe9990807db390` | 投机实验室 | SPY / 1d | done | 450 | -8.15% | 8.5% | default | 450 trades, return -8.15%, random percentile 8.5% |
| `ac6a588f1f217c38` | 投机实验室 | SPY / 1d | done | 375 | -32.68% | 6.5% | default | 375 trades, return -32.68%, random percentile 6.5% |
| `f96f6f1403e3a74a` | Quantified Strategies | SPY / 1d | done | 400 | -48.74% | 3.5% | literal | 400 trades, return -48.74%, random percentile 3.5% |
| `609b561528766b13` | 投机实验室 | BTC-USD / 15m | done | 12360 | -100.00% | 0.0% | default | 12360 trades, return -100.00%, random percentile 0.0% |
| `934503589fb9492a` | 投机实验室 | BTC-USD / 5m | done | 4107 | -99.35% | 0.0% | default | 4107 trades, return -99.35%, random percentile 0.0% |
| `36b0616e442cdbe1` | 投机实验室 | QQQ / 1d | no_signal | 0 | — | — | literal | 0 signals, 0 trades |
| `458bc40e7e2b9c42` | 投机实验室 | BTC-USD / 4h | no_signal | 0 | — | — | literal | 0 signals, 0 trades |
| `a705487a122f33fb` | 投机实验室 | QQQ / 1d | no_signal | 0 | — | — | literal | 0 signals, 0 trades |
| `ce4a8e2b24fb74be` | 投机实验室 | BTC-USD / 1d | no_signal | 0 | — | — | literal | 0 signals, 0 trades |
| `0665fe0baeeda459` | 罗尼交易指南 | GOLD / 1d | blocked | — | — | — | literal | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `1476abb0f1665be8` | 投机实验室 | QQQ / 1m | blocked | — | — | — | literal | Missing stored data: QQQ 1m covers only 2026 (two 2026 sessions missing) and there is no NQ 1m, order-flow or options data; the value-area window and open/initial-balance definition also need exact fixing. |
| `4285d4e62ac719ae` | Quantified Strategies | CL / 1d | blocked | — | — | — | literal | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `4780868ba7dbd38f` | Quantified Strategies | QQQ / 1d | blocked | — | — | — | literal | Exit is tied to a Nasdaq-100 index-inclusion event; no historical additions calendar or constituent stock data is stored, and QQQ is not the stock being added. |
| `4a2d64586f793f45` | The Rumers | META / 15m | blocked | — | — | — | literal | No stored '15m' data for META; the engine has no intraday series for this asset. |
| `76c09414158d2a6f` | The Rumers | IWM / 1h | blocked | — | — | — | literal | No stored '1h' data for IWM; the engine has no intraday series for this asset. |
| `7c516c7303459e38` | 投机实验室 | NQ / 1m | blocked | — | — | — | literal | Missing stored data: CME NQ futures 1m and 30s bars for 2026 are not in the repo; QQQ is not an allowed proxy. |
| `7fbcd28d7060e30e` | 罗尼交易指南 | CL / 1h | blocked | — | — | — | literal | No stored '1h' data for CL; the engine has no intraday series for this asset. |
| `8477b0908b514df5` | 投机实验室 | QQQ / 5m | blocked | — | — | — | literal | Entry needs order-flow imbalance/IVB signals; the engine has no order-flow block, and a generic pullback block would guess. |
| `b6c033757dba3b7f` | 罗尼交易指南 | CL / weekly | blocked | — | — | — | literal | No stored 'weekly' data for CL; the engine has no intraday series for this asset. |
| `c6efdd89a6679b01` | The Rumers | IWM / 1h | blocked | — | — | — | literal | No stored '1h' data for IWM; the engine has no intraday series for this asset. |
| `c81acb0abd8f34c9` | 投机实验室 | QQQ / 5m | blocked | — | — | — | literal | Missing stored data: 173 of 293 QQQ 5m sessions in 2025-10-28..2026-12-28 are absent (gap 2026-01-26..2026-10-01) and the 20k-contract filter needs Micro E-mini Nasdaq-100 (MNQ) futures volume, not QQQ shares. |
| `ccef35102b853e9f` | Quantified Strategies | USO / 1d | blocked | — | — | — | literal | Rule has two sequential legs (short then long) with different entry and exit times; the engine supports one position and one exit rule per spec. |

## What stayed blocked (13) and why

### Order-flow or options data — 2

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `1476abb0f1665be8` | 投机实验室 | QQQ / 1m | data | Missing stored data: QQQ 1m covers only 2026 (two 2026 sessions missing) and there is no NQ 1m, order-flow or options data; the value-area window and open/initial-balance definition also need exact fixing. |
| `8477b0908b514df5` | 投机实验室 | QQQ / 5m | rule | Entry needs order-flow imbalance/IVB signals; the engine has no order-flow block, and a generic pullback block would guess. |

### Index-inclusion calendar — 1

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `4780868ba7dbd38f` | Quantified Strategies | QQQ / 1d | rule | Exit is tied to a Nasdaq-100 index-inclusion event; no historical additions calendar or constituent stock data is stored, and QQQ is not the stock being added. |

### Two sequential positions — 1

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `ccef35102b853e9f` | Quantified Strategies | USO / 1d | rule | Rule has two sequential legs (short then long) with different entry and exit times; the engine supports one position and one exit rule per spec. |

### No stored price data — 7

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `4a2d64586f793f45` | The Rumers | META / 15m | data | No stored '15m' data for META; the engine has no intraday series for this asset. |
| `76c09414158d2a6f` | The Rumers | IWM / 1h | data | No stored '1h' data for IWM; the engine has no intraday series for this asset. |
| `7c516c7303459e38` | 投机实验室 | NQ / 1m | data | Missing stored data: CME NQ futures 1m and 30s bars for 2026 are not in the repo; QQQ is not an allowed proxy. |
| `7fbcd28d7060e30e` | 罗尼交易指南 | CL / 1h | data | No stored '1h' data for CL; the engine has no intraday series for this asset. |
| `b6c033757dba3b7f` | 罗尼交易指南 | CL / weekly | data | No stored 'weekly' data for CL; the engine has no intraday series for this asset. |
| `c6efdd89a6679b01` | The Rumers | IWM / 1h | data | No stored '1h' data for IWM; the engine has no intraday series for this asset. |
| `c81acb0abd8f34c9` | 投机实验室 | QQQ / 5m | data | Missing stored data: 173 of 293 QQQ 5m sessions in 2025-10-28..2026-12-28 are absent (gap 2026-01-26..2026-10-01) and the 20k-contract filter needs Micro E-mini Nasdaq-100 (MNQ) futures volume, not QQQ shares. |

### No executable entry action — 2

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `0665fe0baeeda459` | 罗尼交易指南 | GOLD / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `4285d4e62ac719ae` | Quantified Strategies | CL / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |

## Honest limits

- Default interpretations judge our documented reading as much as the creator's claim. Every default is a named constant in `src/backtest/defaults.py`, listed with its reason in `docs/backtest-methods.md`, and shown in each spec and rule card.
- The 8 counted 投机实验室 default claims lowered that channel score (13.52 to 2.38) and kept it black; the band logic and thresholds did not change. `38c841fa9b3a680e` (11 trades) is excluded by the existing fewer-than-20-trades rule, so 罗尼交易指南 is unchanged.
- The Rumers moved from 0 to 2 tested claims (188 trades) but stays gray because the threshold needs 3 tested claims; the per-channel 8-spec cap was not touched and no new cluster was promoted.
- The Algorithmic Advantage, Algomatic Trading Database, PyQuant News and HangukQuant Research stay gray with 0 tested claims; no blocked specs in this repo belong to those channels.
- No new data source was added and no look-ahead was used. Fees and slippage stay on.
