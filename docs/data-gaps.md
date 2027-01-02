# Data gaps ranked by blocked specs (2027-01-01; target-gap update 2027-01-02)

## 2027-01-02 target-gap update

Filled the free stored-data targets `GLD 5m` (**214,823 rows**, 2016-01-04T14:30Z..2026-12-31T20:55Z,
4,005,418 B; Yahoo 5m + derived syncster 1m older bars) and `PEOPLE` (**1,836 daily; 528,680 5m;
176,227 15m; 44,057 1h; 11,015 4h** from free Binance PEOPLEUSDT, 2021-12-23..2027-01-01;
six files total 976,638 rows / 15,321,744 B; details in [docs/data.md](data.md)).

**Still not free:** `QQQ 1m` still misses 801 bars (2026-02-02/03 full sessions + 21 scattered;
Yahoo 1m only ~8 recent days, syncster raw 1m license `other`); `XAUUSD 30m` has no keyless
direct spot 30m source and 30m is outside the engine/schema grid; `NQ 1m` stored ends 2025-07-25
and full 2026 syncster raw 1m is license `other`; `MNQ 1m` has only ~8 Yahoo days. No stored
bars were filled or invented.

**Specs:** 0 became runnable, so no backtest ran. Spec `6c61610bffd2121e` (GLD 5m, the only
data-only target spec) regenerated as **blocked rule** (generic entry, no executable condition;
owner blocker data -> rule). `d4c4f5cf5a775553` (GLD 4h, stale blocker) also regenerated as
**blocked rule** (no percentage-stop block). `6cfaa7badadffa98` (GLD 1m) and
`11f29203505ac6d7` (QQQ 1m) plus `8108a2bd8c1ae68f`, `72c0caf1eb91e68b`, `90fbaed092b7802b`,
`e442e7d861177b45` (NQ 1m) stay **blocked data** with updated not-free/engine-grid reasons.
Both-blocked specs `1476abb0f1665be8`, `2b30fb9c7de0d80a`, `7c516c7303459e38` stay blocked;
`4c0be4a928b9bb34` (XAUUSD 30m note) and PEOPLE rule specs `f355067c5b299187`,
`838a3f34c4da7379`, `923ce8301b7b791b` stay rule-blocked. Totals unchanged: **493 specs =
201 done / 2 no_signal / 290 blocked**; blockers now **257 rule / 15 indicator / 8 data / 10 both**
(was 255 / 15 / 10 / 10).

**Note on the 2027-01-01 snapshot below:** its statement that `d4c4f5cf5a775553` becomes fully
openable and its row-6 note that GLD 5m is not stored are superseded by this update; the table
is kept as the historical snapshot.

Snapshot at the start of this data pass: **414 specs = 191 done / 2 no_signal / 221
blocked / 0 not_run** in `data/backtest/summary.json`. The 2027-01-01 dated pass
covers **211** blocked specs (`blocked_reason` starts `2027-01-01:`); 10 newer blocked
specs did not have that date. Counts below are exact word/token matches in
`blocked_reason` + `needed_data` across the 211 dated specs (and in parentheses across
all 221 blocked specs at that snapshot). A spec can name more than one series, so
counts overlap.

A concurrent 美投 claims pass later pushed `main` to **422 specs = 193 done / 2
no_signal / 227 blocked / 0 not_run** (217 dated blocked specs): 6 new blocked specs,
5 rule/indicator-blocked and 1 data-blocked (`8108a2bd8c1ae68f`, NQ 1m, already covered
by the NQ row and still unavailable free because stored NQ 1m ends 2025-07-25). The
table keeps the 211-spec counts requested for this pass; adding that one spec changes
only NQ from 11/11 to 12/12 (217 dated / 227 total).

**Outcome for the 211 dated blocked specs: 0 become fully openable.** All 211 still
have a rule, engine-block, indicator-definition or paid/unavailable-data blocker.
**8 dated specs have their missing free bar input stored now** and remain blocked only
by their rule/engine side: `1d06f47299b8080d`, `f2eb96cd35bb62a1` (AAPL 15m),
`4207323825924254`, `6526f7ad1e5b84ea` (TSLA 5m), `6d2d37c2099ab0f1` (META 5m),
`c81acb0abd8f34c9` (MNQ 5m volume), `4d0bb112c0f237eb` (NVDA 4h) and
`0e1ebac63e564586` (ES=F daily; the spec asset is now `ES=F` after the 2027-01-01
symbol-label audit, so it still needs only its gap threshold/exit rule).
**1 newer spec becomes fully openable:** `d4c4f5cf5a775553` (GOLD 4h -> stored GLD 4h
bars). It is one of the 10 newer blocked specs, not one of the 211 dated specs.
No blocked spec was run by this pass.

## Ranked missing-series table

| Rank | Missing series / data | Blocked specs naming it (211 dated / all 221) | Status now | New files and source (rows) | Spec ids fully openable | Spec ids whose data gap is closed (still blocked) |
| ---: | --- | ---: | --- | --- | --- | --- |
| 1 | Order-flow / footprint / delta / options Gamma-GEX / value-area-POC | 15 / 15 | **Not stored - paid or unavailable free** | none | none | none |
| 2 | Nasdaq-100 additions calendar + added/delisted constituent bars | 13 / 13 | **Not stored - Norgate/licensed, not free** | none | none | none |
| 3 | NQ futures | 11 / 11 | 1d/1h/15m/5m stored; 1m stored only to 2025-07-25; **NQ 30s and full 2026 NQ 1m not free** | no new NQ files (existing NQ files unchanged) | none | none |
| 4 | QQQ | 10 / 10 | 1d/1h/5m/1m stored (1m still misses 2026-02-02 and 2026-02-03); **no QQQ 15m/4h added** | none | none | none |
| 5 | GOLD (uses stored GLD proxy) | 8 / 8 | GLD daily/15m/1h/1m plus new GLD 4h; new GC=F daily/1h/15m/5m added | `ticker=GC=F`, `1h/15m/5m GC=F` (Yahoo GC=F, free); GLD 4h derived | none | none |
| 6 | GLD (incl. GLD 4h) | 6 / 7 | daily/15m/1h/1m stored; **GLD 4h new** (6,454 rows, 171,217 B); 5m not stored (no spec asks) | `interval=4h/symbol=GLD` derived from stored GLD 15m (2016-01-04..2026-12-30) | `d4c4f5cf5a775553` (newer, not in the 211) | none among the 211 dated specs |
| 7 | BTC | 5 / 5 | 1d/4h/1h/15m/5m/1m stored | none needed | none | none |
| 8 | ES futures | 3 / 3 | **ES=F daily new** (6,636 rows, 2000-09-18..2026-12-30); ES=F 1h/15m/5m already stored; `ES` stock files unchanged; 6 ES-labelled specs re-pointed to `ES=F` by the 2027-01-01 symbol audit (1 done rerun, 5 rule-blocked) | `daily/ticker=ES=F` (Yahoo ES=F, free) | none | `0e1ebac63e564586` (daily and asset now ES=F; still rule) |
| 9 | FTSE 100 | 3 / 3 | **FTSE daily new** (10,862 rows, 1984-01-03..2026-12-31) | `daily/ticker=FTSE` (Yahoo ^FTSE, free) | none | none (specs are QQQ 1d and missing numeric rules) |
| 10 | META | 3 / 3 | 15m stored (2016-01-04..2026-10-23); **META 5m new** (4,608 rows, 2026-10-07..2026-12-31, free Yahoo 60d window) | `interval=5m/symbol=META` (Yahoo META) | none | `6d2d37c2099ab0f1` (5m stored; still ATR/VWAP/rule block) |
| 11 | VIX (daily and intraday) | 2 / 2 | daily stored (1990-01-02..2026-12-22) and 1h stored; **new 15m/5m/1m** | `15m/5m/1m VIX` (Yahoo ^VIX: 3,028 / 9,078 / 3,100 rows) | none | none (breakout threshold/lookback/stop still missing) |
| 12 | SPY | 2 / 2 | daily/5m/1h/1m stored | none needed | none | none (rule) |
| 13 | AAPL 15m | 2 / 2 | **new 15m** (1,536 rows, 2026-10-07..2026-12-31, free Yahoo 60d window; no older free 15m) | `interval=15m/symbol=AAPL` (Yahoo AAPL) | none | `1d06f47299b8080d`, `f2eb96cd35bb62a1` (still power-of-tower/ATR/target rule) |
| 14 | TSLA 5m | 2 / 2 | **new 5m** (4,608 rows, 2026-10-07..2026-12-31, free Yahoo 60d window) | `interval=5m/symbol=TSLA` (Yahoo TSLA) | none | `4207323825924254`, `6526f7ad1e5b84ea` (still rule) |
| 15 | EURUSD (incl. 30m) | 2 / 2 | daily/15m/1h/4h stored; **30m not stored - interval is not supported by the existing validator/engine grid** | none for 30m | none | none (`4188bc31ba3ce08a` still needs OTE block; `16883c57d299fbed` has no timeframe/order-flow) |
| 16 | ETH | 2 / 2 | 1d/4h/1h/15m/5m stored | none needed | none | none (rule) |
| 17 | Sector ETFs (generic "sector" mentions) | 2 / 2 | **11 SPDR sector ETFs daily new** (68,411 rows, 1,713,757 B) | `XLK XLE XLF XLV XLI XLY XLP XLU XLB XLRE XLC` daily (Yahoo, free) | none | none (no fixed sector universe/rank/entry rule) |
| 18 | Micros / MNQ 5m volume | 1 / 1 | **MNQ=F 5m new** (13,337 rows, 2026-10-21..2026-12-31); all 6 micros daily/1h/15m/5m new | 18 micro futures files + 6 daily micro files (Yahoo MES/MNQ/MGC/SIL/MYM/M2K=F, free) | none | `c81acb0abd8f34c9` (MNQ 5m volume stored; still order-flow/options + value-area/POC) |
| 19 | NVDA 4h | 1 / 1 | **new NVDA 4h** (1,169 rows, 2024-12-31..2026-12-30) derived from stored NVDA 1h | `interval=4h/symbol=NVDA` derived from stored 1h | none | `4d0bb112c0f237eb` (data stored; still Supertrend/AI block and exit/target) |
| 20 | CL futures | 0 / 0 | **CL=F daily/1h/15m/5m new**; existing CL stock daily (Colgate) and CL 1h/1m futures unchanged; 6 CL-labelled specs re-pointed to `CL=F` by the 2027-01-01 symbol audit (2 done rerun, 4 rule-blocked) | 4 files (Yahoo CL=F, free) | none | none |
| 21 | YM futures | 0 / 0 | **YM=F daily/1h/15m/5m new**; existing YM 5m unchanged; 2 YM-labelled specs re-pointed to `YM=F` by the 2027-01-01 symbol audit (both rule-blocked) | 4 files (Yahoo YM=F, free) | none | none |
| 22 | GC futures | 0 / 0 | **GC=F daily/1h/15m/5m new** (GOLD specs above use the GLD proxy) | 4 files (Yahoo GC=F, free) | none | none |
| 23 | SI futures | 0 / 0 | **SI=F daily/1h/15m/5m new** | 4 files (Yahoo SI=F, free) | none | none |
| 24 | DXY | 0 / 0 | daily/1h existing; **15m/5m/1m new** | 3 files (Yahoo DX-Y.NYB, free) | none | none |
| 25 | TNX (10-year Treasury yield) | 0 / 0 | **daily 16,238 rows (1962-01-02..2026-12-31), 5m 3,924, 1m 1,810 new**; 1h/15m not stored (Yahoo bars sit at :20 past the hour, off the fixed repo grid) | `daily/ticker=TNX`, `5m/1m TNX` (Yahoo ^TNX, free) | none | none |
| 26 | FOMC meeting-date calendar | 0 / 0 | **dated table new** (48 rows, 2021-01-27..2026-12-09) with decision date, 14:00 ET and UTC time | `data/daily/fomc_decision_dates.parquet`; loader `marketdb.calendars.load_fomc_calendar`; source Federal Reserve Board FOMC calendars, https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm | none | none |

## Plainly unavailable or not stored for free

| Data | Blocked specs (dated) | Exact specs | Why not stored |
| --- | ---: | --- | --- |
| NQ 30-second bars | 1 | `7c516c7303459e38` | No free 30s source; Yahoo/yfinance has no 30s bars. |
| NQ 1m for the 2026 test window | 2 | `2b30fb9c7de0d80a`, `7c516c7303459e38` | Stored NQ 1m ends 2025-07-25; free Yahoo 1m gives only the latest 7-8 days, not the 2026 window. |
| QQQ 1m missing sessions | 1 | `1476abb0f1665be8` | 2026-02-02 and 2026-02-03 full sessions remain missing; accepted limit, no free source. |
| MenthorQ Gamma / options GEX | 1 (Gamma named) | `69995e3a5f9e4241` | Paid MenthorQ data; no paid spend and no login in this pass. |
| Order-flow / footprint / delta / value-area-POC / options | 15 | `1476abb0f1665be8`, `16883c57d299fbed`, `2898e44b7bd296ec`, `2b30fb9c7de0d80a`, `3f4910ea6fc35ff9`, `69995e3a5f9e4241`, `8477b0908b514df5`, `860d1638fc9dc24e`, `a64118e0dd753009`, `b971e4fa09ce47ef`, `c81acb0abd8f34c9`, `c8d70d7a1b7bddb7`, `d30d097c57720926`, `daa6bc9c8d34da4d`, `f16903b942f2cf3a` | Not free public series in the repo; some are paid. |
| Nasdaq-100 historical additions calendar + added/delisted constituent bars | 13 | `4780868ba7dbd38f`, `5480611e380b8a47`, `5f20080ff1a1c2b7`, `87b46f83d5bd132c`, `981f993b53252bfe`, `9ba4ba09b0d19c74`, `9e94d679be19444a`, `a35d814ba5f974b0`, `c439e3fd426bb635`, `c92189cd56c7c913`, `c9603be479c5e50b`, `d8c56c6818576de2`, `e08e3495d4b7ad87` | Norgate historical constituents / delisted bars are licensed, not free. |
| EURUSD 30m | 1 | `4188bc31ba3ce08a` | Yahoo 30m is free, but 30m is not a stored/validated interval in the repo (existing grid is 1m/5m/15m/1h/4h); EURUSD 15m/1h/4h/daily are stored and the spec also needs the missing OTE block. |
| TNX 1h/15m | 0 | none | Free Yahoo ^TNX 1h/15m bars carry the Treasury cash-market :20 offset (switching to :30 on early-close days), off the repository's fixed grid; TNX daily/5m/1m are stored. |
| CL=F 1m | 0 | none | Yahoo CL=F 1m returned no rows in the free window; CL=F 1h/15m/5m are stored. |

## Free data notes and limits

- New price files: **71 files / +551,715 rows / +10,990,307 bytes** (28 daily files +
  197,361 rows / 4,871,184 bytes; 43 intraday files + 354,354 rows / 6,119,123 bytes).
  Plus the FOMC table: 1 file / 48 rows / 1,733 bytes. New total incl. calendar:
  **1,163 files / 16,027,849 rows / 310,630,236 bytes**; all well below 100 MiB, so
  `data/releases/index.json` remains `files: []`.
- Futures daily exclusions (no value changed or invented): every new futures daily file
  drops Yahoo's invalid 2026-12-31 row (open=low=0); CL=F also drops the two genuine
  negative-settlement WTI rows 2020-04-20 and 2020-04-21 because the daily schema
  requires positive prices.
- New futures roots use collision-free `=F` stored names (`ES=F`, `CL=F`, `GC=F`,
  `YM=F`, `SI=F`, `MES=F`, `MNQ=F`, `MGC=F`, `SIL=F`, `MYM=F`, `M2K=F`); existing
  `ES`/`CL` stock files and `NQ` futures files are unchanged.
- 2027-01-01 symbol-label audit: 14 specs with plain stock-ticker labels for futures roots
  were re-pointed to stored contracts (6 CL -> `CL=F`, 6 ES -> `ES=F`, 2 YM -> `YM=F`);
  no data file, manifest entry or fee/cost rule changed. Audit: `scripts/backtest/audit_symbol_labels.py`.
- GLD 4h and NVDA 4h are derived from stored GLD 15m / NVDA 1h bars in UTC-aligned 4h
  buckets (12:00, 16:00, 20:00 UTC for a US session); partial edge and early-close
  buckets are kept as reported (GLD: 2,740 full + 3,714 partial buckets; NVDA: 496
  full + 673 partial), no bar is invented.
- FOMC source: Federal Reserve Board, FOMC meeting calendars,
  https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm (retrieved
  2026-12-29 from `config/fomc_decision_dates.json`); decision date is the second
  (final) day of each meeting and the decision time is the standard 14:00 ET FOMC
  statement time (19:00 UTC in EST, 18:00 UTC in EDT). `config/fomc_decision_dates.json`
  is unchanged and remains the engine input.

---

## Appendix: Intraday equity history gaps (2026-12-30 accepted limit, unchanged)


Exact gap list for the stored equity intraday files, counted on the NYSE regular-session grid
(`exchange_calendars` XNYS, 09:30-16:00 ET, early close 13:00 ET, bar start labels; weekends and
holidays excluded). All timestamps are UTC. A missing bar means no stored row for that grid slot;
no bar was invented or interpolated.

Checked 2026-12-30 after the price-data quality pass (`scripts/data/fix_quality_flags.py`):

**Status: accepted limit (owner decision 2026-12-30).** The **838 remaining bars / 1,070 minutes**
are recorded as an accepted integration limit, not an open flag. No paid feed is authorized now.
Reason: no free source in the repo can fill these bars, and raw 1m copies from HF
`syncster-data/historical-market-data` (license other) must not be copied to this public repo.
The manifest records this in `accepted_limits.intraday_equity_gaps` (count, per-dataset split and
reason) and `owner_decisions_2026_12_30`, and each affected intraday dataset has
`accepted_limit` plus a note. No further fill is planned under this decision; the exact list below
is kept for traceability and for any future licensed feed.

| Dataset | Stored rows | Sessions covered | Expected bars | Missing bars | Missing minutes | Filled in this pass | Remaining |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| 5m SPY | 214,590 | 2,762 / 2,762 | 214,608 | 18 | 90 | +209,986 derived syncster 5m bars (2016-01-04..2026-10-01) | 18 |
| 5m QQQ | 22,710 | 293 / 293 | 22,710 | 0 | 0 | 0 (2 off-grid 18:00Z bars removed, not filled) | 0 |
| 1h IWM | 5,084 | 730 / 730 | 5,086 | 2 | 120 | +33 derived syncster 1h bars + 4 Yahoo bars for 2026-12-29 | 2 |
| 15m META | 70,413 | 2,718 / 2,718 | 70,416 | 3 | 45 | 0 (233 off-grid early-close bars removed) | 3 |
| 1m SPY | 2,536 | 7 / 7 | 2,550 | 14 | 14 | 0 | 14 |
| 1m QQQ | 93,219 | 240 / 242 | 94,020 | 801 | 801 | 0 | 801 |
| **Total rem. equity intraday** | | | | **838** | **1,070** | | **838 accepted limit** |

## Exact gap list (accepted limit)

### 5m SPY - 18 bars (90 minutes), 8 sessions

| Date | Missing bars (UTC) | Bars | Minutes |
| --- | --- | ---: | ---: |
| 2016-02-02 | 16:20 | 1 | 5 |
| 2019-08-12 | 19:35, 19:40, 19:45, 19:50, 19:55 | 5 | 25 |
| 2020-03-09 | 13:35, 13:40 | 2 | 10 |
| 2020-03-12 | 13:40, 13:45 | 2 | 10 |
| 2020-03-16 | 13:35, 13:40 | 2 | 10 |
| 2020-03-18 | 17:00, 17:05 | 2 | 10 |
| 2026-11-27 | 17:50, 17:55 | 2 | 10 |
| 2026-12-24 | 17:50, 17:55 | 2 | 10 |

The 14 bars on 2016-02-02..2020-03-18 are absent in the source (HF `syncster-data/historical-market-data`
SPY 1m); `scripts/data/fix_quality_flags.py` derives 5m bars from that 1m file only. The 4 bars on
2026-11-27 and 2026-12-24 are the last two 5m bars of the 13:00 ET early-close sessions: the stored
Yahoo 5m pull has 40 of 42 early-close bars, and syncster ends 2026-10-23 so it cannot fill them.

History starts 2026-10-02 in the old file; it now starts 2016-01-04 (syncster SPY 1m start). No
5m SPY exists in the repo before 2016-01-04.

### 5m QQQ - 0 missing bars

All 293 sessions 2025-10-28..2026-12-28 are covered (22,710 rows). Two off-grid bars stamped
18:00Z on the early-close days 2025-11-28 and 2025-12-24 were removed on 2026-12-30 because the
13:00 ET bell is the session close. History starts 2025-10-28 (fork snapshot start); earlier
history is not stored.

### 1h IWM - 2 bars (120 minutes), 2 sessions

| Date | Missing bar (UTC) | Bars | Minutes |
| --- | --- | ---: | ---: |
| 2026-11-27 | 17:30 | 1 | 60 |
| 2026-12-24 | 17:30 | 1 | 60 |

Both are the last 1h bar of the 13:00 ET early-close session. The Yahoo 1h pull (730 days,
refreshed 2026-12-30, 5,051 rows) gives only 3 of 4 early-close 1h bars, and syncster IWM 1m ends
2026-10-23. This pass filled 33 earlier missing bars (early closes 2024-07-03, 2024-11-29,
2024-12-24, 2025-07-03, 2025-11-28, 2025-12-24; 2026-01-30; 2026-02-02; 2026-07-10; full days
2026-07-13 and 2026-07-14) from syncster IWM 1m derived 1h bars, and refreshed 2026-12-29
(+4 bars). The stored window stays 2024-02-01..2026-12-29; no earlier history was added.

### 15m META - 3 bars (45 minutes), 2 sessions

| Date | Missing bars (UTC) | Bars | Minutes |
| --- | --- | ---: | ---: |
| 2016-02-22 | 15:30, 15:45 | 2 | 30 |
| 2026-06-17 | 19:45 | 1 | 15 |

These minutes are absent in HF `syncster-data/historical-market-data` META 1m. This pass removed
233 off-grid bars that were stamped at or after the 13:00 ET bell on 21 early-close days
(rows 70,646 -> 70,413). The file ends 2026-10-23 (syncster last date); 2026-10-26..2026-12-29
has no 15m META data.

### 1m SPY - 14 bars (14 minutes), 1 session

| Date | Missing bars (UTC) | Bars | Minutes |
| --- | --- | ---: | ---: |
| 2026-12-24 | 17:46..17:59 (14 bars) | 14 | 14 |

Yahoo 1m has only the last ~8 days (stored start 2026-12-17, 7 sessions); the fork has no SPY
file. The 1m history before 2026-12-17 is not stored.

### 1m QQQ - 801 bars (801 minutes), 10 sessions

| Date | Missing bars (UTC) | Bars | Minutes |
| --- | --- | ---: | ---: |
| 2026-01-28 | 15:34 | 1 | 1 |
| 2026-01-30 | 16:43, 17:17, 17:20, 17:50, 18:04, 18:35, 18:54, 19:21, 19:24, 19:32, 19:42, 20:32, 20:49 | 13 | 13 |
| 2026-02-02 | full session 14:30..20:59 | 390 | 390 |
| 2026-02-03 | full session 14:30..20:59 | 390 | 390 |
| 2026-03-11 | 14:40 | 1 | 1 |
| 2026-03-27 | 15:25, 15:26 | 2 | 2 |
| 2026-07-13 | 19:42 | 1 | 1 |
| 2026-07-24 | 14:19 | 1 | 1 |
| 2026-09-03 | 18:09 | 1 | 1 |
| 2026-10-07 | 16:42 | 1 | 1 |

1m QQQ starts 2026-01-12 (fork snapshot) and has no earlier history.

## What source would fix each gap (reference only)

No remaining gap has an honest free source inside this repo. The table lists the source type that
would fix it; paid/licensed feeds are examples, not recommendations to buy. Under the 2026-12-30
owner decision these gaps are accepted and no feed purchase is planned.

| Gap | Why the repo's free sources cannot fill it | Source that would fix it |
| --- | --- | --- |
| 5m SPY 14 bars on 2016-02-02..2020-03-18 | The HF syncster SPY 1m file itself lacks those minutes; Yahoo 5m only covers ~60 days | Licensed/exchange 5m or 1m SPY history (for example Databento, Polygon, IEX) or an upstream syncster repair |
| 5m SPY 4 bars on 2026-11-27 and 2026-12-24 | Yahoo 5m returns 40 of 42 early-close bars; syncster ends 2026-10-23 | Licensed 5m/1m SPY feed, or a corrected free Yahoo 5m pull |
| 5m SPY before 2016-01-04 | Syncster SPY 1m starts 2016-01-04; fork has no SPY | Licensed 5m/1m SPY history |
| 1h IWM 2 bars on 2026-11-27 and 2026-12-24 | Yahoo 1h gives 3 of 4 early-close bars; syncster IWM 1m ends 2026-10-23 | Licensed 1m/1h IWM feed, or a corrected Yahoo pull |
| 15m META 3 bars on 2016-02-22 and 2026-06-17 | Syncster META 1m lacks those minutes; Yahoo 15m only covers ~60 days | Licensed 1m META feed or a full free 1m source |
| 15m META after 2026-10-23 | Syncster META 1m ends 2026-10-23; Yahoo 15m (~60 days) would leave 2026-10-24..10-30 missing | Licensed 1m META feed or a refreshed download; a partial Yahoo 15m extension is an owner option |
| 1m SPY 14 bars on 2026-12-24 and history before 2026-12-17 | Yahoo 1m covers ~8 days; fork has no SPY; syncster SPY 1m has license "other" (raw 1m bars must not be copied to this public repo) | Licensed 1m SPY feed (or owner guidance on the syncster 1m license) |
| 1m QQQ 801 bars and history before 2026-01-12 | Yahoo 1m covers ~8 days; fork starts 2026-01-12; syncster QQQ 1m has license "other" (raw 1m bars must not be copied) | Licensed 1m QQQ feed (or owner guidance on the syncster 1m license) |
| 5m QQQ before 2025-10-28 | Fork starts 2025-10-28; not a flagged gap | Not part of the accepted 838-bar limit; could be extended later from derived syncster QQQ 1m 5m bars (free, same method as SPY), not requested |

## Other intraday gaps (not equity, for the quality report)

- 5m BTC-USD (Binance): 1,715 missing bars (0.17% of the 24/7 grid) in 34 runs; longest 402 bars
  (33.5 h from 2018-02-08 00:30Z).
- 4h ETH-USD (Binance): 16 missing bars in 8 runs; longest 7 bars.
- 1m BTC-USD (Binance): 0 missing bars (501,082/501,082).
- Futures (1m NQ, 1h CL, 5m YM): CME hours, so the NYSE session grid and gap checks are not
  applied (`n/a`).
