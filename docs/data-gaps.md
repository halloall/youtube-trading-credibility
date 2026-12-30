# Intraday equity history gaps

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
