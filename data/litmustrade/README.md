# litmustrade.live snapshot

Fetched: 2026-12-31 (UTC) from the public free pages of https://litmustrade.live/c/ and https://litmustrade.live/c/<slug>/ (no login, no paid access).

Files:

- `channels.parquet` — one row per channel listed on `/c/`.
- `tests.parquet` — one row per test in the 'Every test we ran' table on each channel page.

Counts:

- Channels: **665** — Proof 30, Weak edge 100, Breakeven 171, Didn't hold up 359, Too few trades 5.
- Test rows: **1712**.
- Channels with a cached page: **665**; missing pages: 0.

Columns (`channels.parquet`): `channel_name`, `slug`, `handle`, `subscribers` (as shown, for example `2.2M`), `videos_read`, `overall_verdict`, `strategy_label`, `main_test_market`, `trades`, `claimed_win_rate` (percent, blank when the page gives no claim), `measured_win_rate` (percent), `after_costs` (as shown), `versions_profitable` (as shown, for example `72 / 72`), `shared_test_note`, `date_fetched`.

Columns (`tests.parquet`): `channel_slug`, `claim_quote`, `market`, `timeframe` (only when the page states it, for example `daily`; blank otherwise), `years` (period text as shown, for example `1993-2026`, `12 months`, `11 years, 2015-2026`), `trades`, `claimed_win_rate`, `measured_win_rate`, `verdict`, `strategy`, `after_costs`, `versions_profitable`, `market_raw` (the market cell text).

Rules: facts come from the page text only. A missing number stays blank (null); it is never guessed. Free pages show verdicts, trades, claimed vs measured win rate and versions profitable; the exact rules are behind their paid Pro plan (not accessed).

Rebuild: `.venv/bin/python scripts/litmustrade/crawl.py` (polite, cached raw HTML in `data/_cache/litmustrade/`, outside git) then `.venv/bin/python scripts/litmustrade/build_snapshot.py`.
