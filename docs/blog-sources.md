# Written/blog sources for tracked channels

Checked 2026-12-29 with live HTTP requests, one request per site. Registry: `data/youtube/sources.yaml`. Fetcher: `src/blog/`, CLI `scripts/blog/fetch_blog.py`, workflow `.github/workflows/blog-daily.yml` (daily 07:00 UTC, after the 06:00 UTC YouTube daily; one job, no secrets).

Owner rule: use the written text and skip the video transcript only when the blog or written post covers almost the same content as the video (`match: same_content`). Where there is no good written version, keep the current transcript path.

## Seed channels (11)

| Channel | Written source found | Free? | Same content as videos? | Fetchable? | URL pattern / note |
| --- | --- | --- | --- | --- | --- |
| XTrader猫姐美股 | Paid club page `xtradermaojie.com`, X `@maojietrading`, Weibo | Paid / login | No | No | No free written version. |
| ARK Invest | Sitewide RSS feed + articles at `ark-invest.com/articles` | Free | No (`different_content`) | No (pages 403) | `https://ark-invest.com/feed` (1,440 items: articles, white papers, videos; short teasers only). Article, `/articles`, and `/sitemap.xml` pages return HTTP 403 to plain fetchers. Separate research writing, not video text. |
| Brooks Trading Course | Course site RSS; Al Brooks daily commentary at `brookspriceaction.com` | Free | No (`different_content`) | Yes (`rss`) | `https://www.brookstradingcourse.com/feed/` (10 latest written posts/daily E-mini/Forex/Bitcoin reports). Articles live under `/analysis/<slug>/`. Separate daily text, not a video script. |
| 罗尼交易指南 | Public Telegram channel `t.me/LNJYZN` | Free | **Yes (`same_content`)** | Yes (`telegram`) | `https://t.me/s/LNJYZN`: web preview, last ~15 posts, long daily market notes on the same topics as the videos. Use this text and skip the transcript. |
| The Rumers | `therumers.com` (Gains Guide / watchlist), X `@TheRumersTrade`, YouTube posts | Free | No (`different_content`) | No | Site returns Cloudflare 403 to fetchers. Newsletter/watchlist, not video text. |
| StockTalkwithJay美股 | X `@stocktalkjay` only | Login | No | No | `stocktalkjay.com` does not resolve. |
| 投机实验室 (Speculation Lab) | X `@LabSpeculation`, third-party mirror `haowenji.com/authors/labspeculation` (17 posts) | Free, login for X | No (`different_content`) | No | X posts are long summaries/promos linking the video; mirror returns 403 to fetchers. Not the full video text. |
| 美股投资网 | Official site `tradesmax.com` | Free | **Yes (`same_content`)** | Yes (`html_index`) | `https://www.tradesmax.com/`, links `/component/k2/item/<id>-<slug>`. Homepage articles mirror the daily video headlines/topics. Sitemap is stale (lastmod 2014); use the homepage index. Also mirrored by third-party `cn.todayrss.com/column/Iv5qyIIxUr` (paid VIP). |
| The Inner Circle Trader | `innercircletrader.net` is a third-party guide; free mentorship PDF is one-off | Free (guide only) | No | No | No official ongoing ICT blog; keep transcripts. |
| Money or Life 美股频道 | `ace-moneyorlife.com` (landing page), Patreon `patreon.com/money_or_life`, X `@Money_or_Life_X` | Paid for Patreon; free landing | No | No | Landing page is a nav/membership page only. Patreon notes are paid/member-only. |
| 牛顿师兄 | Paid 知识星球 (`t.zsxq.com/5xsjS`), YouTube members; X `@fredzhang23`, WeChat, Xiaohongshu, Bilibili mirror videos | Paid | No | No | No free public written version. |

## Candidate channels (16, scanned only)

| Candidate | Written source found | Free? | Same content? | Fetchable? | Note |
| --- | --- | --- | --- | --- | --- |
| Algovibes | `lab.wisequant.app` | Paid | No | No | Research Lab membership only. |
| TheOneLanceB | `theonelanceb.com/blog` | Free | No | Yes (`html_index`) | Separate educational articles; site sometimes returns 429. |
| Louis Trading | Paid mentorship Discord; YouTube/X | Paid | No | No | No free blog found. |
| TradingLab | `tradinglab.ai` premium landing page | Paid | No | No | No free blog found. |
| LEI (TheMarketMemo) | `themarketmemo.com` Patreon (689 posts locked) | Paid | No | No | Member-only posts; X `@TheMarketMemo`. |
| Trade with Pat | `t.me/tradewithpatfree`; product site `tradewithpat.com` | Free (Telegram) | No | Yes (`telegram`) | Promo/signals channel, separate from videos. |
| 美投讲美股 | `jdbinvesting.com` 美投Pro subscription | Paid | No | No | Synced videos only; 7-day trial, no free blog. |
| 阳光财经 | None | — | No | No | Channel says YouTube is the only official channel; old Zhihu column inactive. |
| D的財富鏈 | `dclubinvest.com` 財富D空間 | Paid | No | No | Paid member school. |
| mio来了 | None | — | No | No | YouTube only. |
| DayDreamCapital | None | — | No | No | YouTube only. |
| 已泰 | X `@YiTalksx` | Login | No | No | No blog found. |
| Zac美股笔记 | None | — | No | No | YouTube only. |
| Raghee Horner | `ragheehorner.com/blog` | Free | No | Yes (`html_index`) | Separate trading articles, not transcripts. |
| Matthew Manuel | `matthewmanuel.co/trading` | Free | No | No | Searchable video library and courses, no written blog. |
| EllyDTrades | `letradingacademy.com` | Paid | No | No | Academy landing page + free Discord, no blog. |

## What the blog fetcher skips and why

Skipped sources are recorded in `data/blog/skipped.json` and `data/blog/manifest.json` (`skipped` list), with fields `channel_id`, `channel_name`, `type`, `base_url`, `free`, `match`, `reason`:

- `x` sources: login wall (X requires login). No X scraping.
- `patreon` sources: paid / members only.
- `type: none`: no written source.
- `free: paid` or `free: login`: not public free content.
- `fetchable: false` on a free source: anti-bot block (HTTP 403 from Cloudflare on therumers.com and haowenji.com), no article index, or a stale/one-off source (tradesmax sitemap, ICT guide, ICT PDF).
- A live fetch failure (robots disallow, HTTP error, timeout) skips that source for the run with reason `fetch failed: ...`; the run continues.

## What gets fetched

Only `free: free`, `fetchable: true` sources with type `rss`, `sitemap`, `html_index` or `telegram`:

| Channel | Type | Base URL | Match |
| --- | --- | --- | --- |
| Brooks Trading Course | rss | `https://www.brookstradingcourse.com/feed/` | different_content |
| 罗尼交易指南 | telegram | `https://t.me/s/LNJYZN` | same_content |
| 美股投资网 | html_index (`/component/k2/item/\d+`) | `https://www.tradesmax.com/` | same_content |

ARK Invest's RSS is free but its article pages return 403, so the fetcher skips ARK and records the reason (`fetchable: false`).
| TheOneLanceB (candidate) | html_index (`/blog/[a-z0-9-]+/?$`) | `https://theonelanceb.com/blog` | different_content |
| Trade with Pat (candidate) | telegram | `https://t.me/s/tradewithpatfree` | different_content |
| Raghee Horner (candidate) | html_index (`/blog/[a-z0-9-]+/?$`) | `https://www.ragheehorner.com/blog` | different_content |

Candidates are fetched only with `--include-candidates`; the daily workflow fetches tracked channels only by default.

## Politeness and storage

- robots.txt is checked per host before a live request (404 = allowed; 401/403 = disallowed).
- At most one request per second per host (`min_interval = 1.0`).
- On-disk response cache: `data/blog/_cache/<sha256>.json` with a 6-hour TTL. A repeat run within the TTL does not refetch listings or article pages.
- Items already in `data/blog/index.jsonl` are skipped without fetching their article page.
- Each item is stored as `data/blog/<channel_slug>/<item_id>.json` (same field conventions as transcript rows: `channel_id`, `channel_name`, `title`, `published_at`, `url`, `text`, `fetched_at`, plus `item_id`, `channel_slug`, `source_type`, `source_url`, `language`, `match`, `char_count`). `item_id` is the first 16 hex chars of sha1(url) for web items, or `<telegram_channel>_<message_id>` for Telegram posts.
- `data/blog/index.jsonl`: one light row per item (all fields except `text`).
- `data/blog/manifest.json`: totals, per-channel/source counts, skipped list, last run.
- Optional Parquet export: `data/blog/parquet/blog.parquet` (zstd level 17), via `--export-parquet` or `scripts/blog/export_parquet.py`.

## How to add a new channel

1. Check the creator's site(s) with one live request (homepage, `/blog`, `/feed`, `/sitemap.xml`, robots.txt) to find the listing type and URL pattern.
2. Add an entry to `data/youtube/sources.yaml`:
   ```yaml
   - name: Channel Name
     channel_id: UCxxxxxxxxxxxxxxxxxxxxxx
     slug: channel-name
     lang: zh-Hans        # en | zh-Hans | zh-Hant
     tracked: true        # false for candidate channels
     sources:
       - type: rss        # rss | sitemap | html_index | telegram | x | patreon | none
         base_url: https://example.com/feed
         free: free       # free | paid | login | none
         match: different_content   # same_content only if the post covers the video almost word for word
         fetchable: true
         link_pattern: '/blog/[a-z0-9-]+/?$'   # only for html_index / sitemap
         note: "One-line finding."
   ```
3. If the site needs a link pattern, save one real page as a fixture in `tests/blog/fixtures/` and add a parser test in `tests/blog/test_blog.py` (offline; never call the network in tests).
4. Run `uv run python scripts/blog/fetch_blog.py --channel "Channel Name" --source blog --blog-max-items 5 --export-parquet` and check `data/blog/manifest.json`.
5. If `match: same_content`, record it in this table so the classification step can prefer the blog text over a paid transcript for those videos.

## Commands

```sh
uv run python scripts/blog/fetch_blog.py --source blog --blog-max-items 10
uv run python scripts/blog/fetch_blog.py --channel 罗尼交易指南 --source blog --blog-max-items 5
uv run python scripts/blog/fetch_blog.py --source blog --blog-max-items 5 --include-candidates
uv run python scripts/blog/export_parquet.py
uv run pytest tests/blog
```

## Written-only creators added 2026-12-29

These five creators are tracked with `written_only: true` and non-YouTube ids (`web-*`); they are not in `data/youtube/channels.yaml` so YouTube jobs never try to fetch them. All are `lang: en`; blog claims are scanned under `config/claims_sources.yaml`.

| Creator | Channel id / slug | Source | Free public posts (2026-12-29) | Status |
| --- | --- | --- | --- | --- |
| Quantified Strategies | `web-quantifiedstrategies` / `quantified-strategies` | Substack RSS `https://quantifiedstrategies.substack.com/feed` + public Substack `/sitemap.xml` (`/p/<slug>`) | 78 stored, 84 paid skipped | Main site `https://www.quantifiedstrategies.com/` returns HTTP 403 and is recorded blocked in `data/blog/skipped.json`; the Substack feed and sitemap are used. |
| PyQuant News | `web-pyquantnews` / `pyquant-news` | Sitemap `https://www.pyquantnews.com/sitemap.xml` filtered to `/the-pyquant-newsletter/<slug>` and `/free-python-resources/<slug>` (extra source in `config/blog_extra_sources.yaml`); GitHub repo README `https://github.com/orgs/pyquantnews/repositories` → `PyQuant-Newsletter` | 408 stored (173 newsletter + 234 free Python resources + 1 repo README), 0 paid | `/feed` returns 404; both sitemap sections are free and public. |
| Algomatic Trading Database | `web-algomatictrading` / `algomatic-trading-database` | Substack RSS `https://algomatictrading.substack.com/feed` + public Substack `/sitemap.xml` (`/p/<slug>`) | 64 stored, 23 paid skipped | Free public posts only; paid posts skipped by paywall metadata. |
| The Algorithmic Advantage | `web-algoadvantage` / `algorithmic-advantage` | Substack RSS `https://algoadvantage.substack.com/feed` + public Substack `/sitemap.xml` (`/p/<slug>`) | 80 stored, 0 paid | Free public posts. |
| HangukQuant Research | `web-hangukquant` / `hangukquant-research` | Substack RSS `https://hangukquant.substack.com/feed` + public Substack `/sitemap.xml` (`/p/<slug>`, links resolve to `www.research.hangukquant.com`) | 153 stored, 159 paid skipped | Free public posts only; all 312 sitemap URLs checked, 13 transient HTTP 429 retries recovered later. |

Paid/subscriber-only Substack pages are detected by `is_paywalled` in `src/blog/extract.py` (`isAccessibleForFree: false` or `audience: only_paid`) and skipped without storing text; `skipped_paid` is reported in `data/blog/manifest.json`. New channels with no tested claims still appear on scorecards/site as gray via the `written_only` registry seed.

### More free written content fetched (2026-12-29)

- The RSS listing now also reads the host's public `/sitemap.xml` (`/p/<slug>`) when robots.txt allows it, so older Substack posts beyond the 20-item feed are included. `listing_sources` in `data/blog/manifest.json` records `['rss_feed', 'sitemap']`. Robots.txt was checked per host, the honest bot UA `youtube-credibility-blog/1.0 (+repo)` stayed, and the 1 request/second/host rule stayed.
- `config/blog_extra_sources.yaml` adds the free PyQuant `/free-python-resources/` sitemap section (234 posts) without editing `data/youtube/sources.yaml`. The runner merges it into the existing `web-pyquantnews` channel.
- Total stored posts in `data/blog/index.jsonl`: 824 (seed channels 41 + written-only creators 783). Paid skipped: 266. `data/blog/parquet/blog.parquet` rebuilt: 824 rows, 1,351,939 bytes zstd:17.
- New blog claims after re-extraction (from the 5,759-claim baseline): Quantified Strategies +1,004 (total 1,068), Algomatic Trading Database +251 (total 382), The Algorithmic Advantage +182 (total 310), PyQuant News +878 (total 931), HangukQuant Research +66 (total 71). Full data in `data/claims/manifest.json`.
- Post dates for these channels come from the RSS `pubDate` or sitemap `lastmod`, with the article page metadata date as the first choice; 0 dated posts are null for all five written-only channels (the remaining 27 null dates are 26 tradesmax articles and 1 PyQuant GitHub README, neither scanned for calls).


## Runner fetch check for the Substack feeds (2026-12-29)

The four Substack hosts (`quantifiedstrategies.substack.com`, `algomatictrading.substack.com`, `algoadvantage.substack.com`, `hangukquant.substack.com`) return HTTP 200 for `/robots.txt` to the cloud fetcher. Their real robots files allow `User-agent: *` to fetch `/feed` and `/p/...`; only `/feed/private`, `/subscribe`, `/embed` etc. are disallowed. The previous GitHub Actions failures (`robots.txt disallows ...`) were not caused by the requested `/feed` path and not by a real robots rule against our bot name. The client previously sent a spoofed browser User-Agent (`Mozilla/5.0 ... Chrome/126 ...`) and treated any robots HTTP 401/403 as disallow-all; GitHub's runner IP can receive a Cloudflare 403 for robots.txt and the old UA made that more likely.

Changes:
- `src/blog/http.py` now sends an honest bot User-Agent: `youtube-credibility-blog/1.0 (+https://github.com/halloall/youtube-trading-credibility)`.
- `src/blog/runner.py` keeps the no-retry-loop rule. If an RSS listing fetch fails, it tries the host's `sitemap.xml` **once**, only when the fetcher's robots check allows that sitemap URL; the Substack robots files explicitly declare `/sitemap.xml`. If robots.txt is 401/403 (disallow-all), no fallback bypasses it.
- Cloud fetch still works: `PYTHONPATH=src python3 scripts/blog/fetch_blog.py --source blog --blog-max-items 10` (or the channel-specific command in the previous section). If the GitHub runner is still blocked by a host-level 403, run the claim/substack fetch from the cloud path and let the normal `blog-daily.yml` workflow record the skipped reason.
