# Free written sources status (round 2, 2026-12-30)

Round 2 checked the 16 tracked channels that had no free written source after the first written-sources pass (`f92ff16e`). Only free, public sources were used: plain HTTP with the honest bot User-Agent, robots.txt checks, no logins, no cookies, no paywall bypass, no paid API calls, no video/audio downloads.

**Result: 5 channels got a new free source (6 fetchable sources), 112 new posts stored, 11 channels stay blocked.**

- New posts: Swing Trading and Coffee 26 (RSS 2 + blog sitemap 24), Simple Swing Trading 3 (Substack), 罗尼的图表 3 (Telegram), 美投讲美股 40 (sitemap), 已泰 40 (sitemap).
- Stored data: `data/blog/index.jsonl` grew from 1,033 to 1,145 rows; `data/blog/parquet/blog.parquet` has 1,145 rows, 2,092,398 bytes, zstd:17. 0 fetch errors, 0 paywalled posts stored.
- New sources are in `config/blog_sources.yaml` under `channels:` and `survey:`. Per-source `language` override was added for 已泰 (English ChartMini posts on a `zh-Hant` channel); `src/blog/extract.py` now reads 美投's Slate transcript container.

Reproduce the fetch with one command (from the repo root):

```bash
PYTHONPATH=src .venv/bin/python scripts/blog/fetch_blog.py --source blog --channel swing-trading-and-coffee,simple-swing-trading,luoni-charts,meitou,yitalks --blog-max-items 40 --months 12 --export-parquet
```

## Channel status (all 16 channels)

| Channel | URLs tried | Result | Why failed / notes |
| --- | --- | --- | --- |
| XTrader猫姐美股 | `https://www.xtradermaojie.com/` (and `pages-sitemap.xml`, `/blog`, `/feed`); `https://x.com/maojietrading`; Weibo | Blocked | Wix site has only the paid club landing page (sitemap has 1 URL; `/blog` and `/feed` 404). X and Weibo need login. One third-party laohu8 interview is not a feed. |
| ARK Invest | `https://ark-invest.com/feed`; `https://ark-invest.com/articles/`; `https://ark-invest.com/sitemap.xml`; `/big-ideas-2026`; Substack guesses | Blocked | Sitewide RSS returns 200 but only short teasers (no `content:encoded`); article pages and sitemap return HTTP 403. |
| The Rumers | `https://therumers.com/`; `/feed`; `/sitemap.xml`; `https://therumers.substack.com/feed`; `https://the-rumers.substack.com/feed`; `https://x.com/TheRumersTrade` | Blocked | `therumers.com` is now a LeadConnector email-signup landing page for the free weekly Gains Guide; sitemap is empty and `/feed` 404. Substack guesses 404; X login. No public written posts. |
| StockTalkwithJay美股 | `https://stocktalkjay.com/`; `https://t.me/s/stocktalkjay`; `https://stocktalkjay.substack.com/feed`; `https://x.com/stocktalkjay` | Blocked | Channel about lists only YouTube, X and a WeChat member group. Domain DNS does not resolve; Telegram is a contact page; Substack 404; X login/robots. |
| 投机实验室 (Speculation Lab) | `https://t.me/SpeculationLab`; `https://haowenji.com/`; `https://speculationlab.substack.com/feed`; X/Twitter; Bilibili/Threads/Zhihu/Weibo | Blocked | Telegram is a user account, not a public channel. `haowenji.com` returns 403; X login; Bilibili/Threads/Zhihu/Weibo robots or login block; one Weibo article is not a feed. `speculationlab.substack.com` belongs to an unrelated Italian author. |
| The Inner Circle Trader | `https://theinnercircletrader.com/`; `https://innercircletrader.com/robots.txt`; `https://innercircletrader.net/`; `https://innercircletrader.substack.com/` | Blocked | Official channel link `theinnercircletrader.com` is one static home page with YouTube links, no feed or dated posts. `innercircletrader.net` is a third-party SEO site (Ayub Rana). `innercircletrader.substack.com` links `innercircletrader.de` and is not the official ICT site. |
| Money or Life 美股频道 | `https://ace-moneyorlife.com/` (and `/sitemap.xml`, `/feed`, `/blog`); `https://www.patreon.com/money_or_life`; `https://x.com/Money_or_Life_X`; linked Google Doc | Blocked | Landing page only (sitemap/feed/blog 404); Patreon notes are paid and the page returns 403; X login. Linked Google Doc is a Patreon/Discord join guide, not research. |
| 牛顿师兄 | `https://t.zsxq.com/5xsjS`; `https://t.zsxq.com/e5him`; YouTube members; channel about/links | Blocked | Paid 知识星球 group and YouTube members only; no external site, feed or free posts. |
| Swing Trading and Coffee | `https://swingtradingandcoffee.substack.com/feed`; `https://swingtradingandcoffee.com/sitemap.xml`; `https://swingtradingandcoffee.com/blog/...`; `https://stac.outseta.com/email/lists/wQXJGNWK/subscribe`; X; Discord | **New free source** | Substack RSS works: 2 public posts (2026-10-25, 2026-10-29). Own-site sitemap has 24 free `/blog/` posts (2026-10-29 to 2026-12-29; some posts end with a VIP room upsell). Both stored: 26 posts. The email-gated Free Weekly Newsletter was not used. |
| Simple Swing Trading | `https://simpleswingtrading.substack.com/feed`; `https://btfdbot.com/` (and `/blog`, `/feed`, `/sitemap.xml`); channel about/links | **New free source** | Substack RSS works: 3 public posts (2026-11-10 to 2026-12-03), all stored. `btfdbot.com` is a screener tool with no blog/feed/sitemap. |
| 罗尼的图表 | `https://t.me/s/Ronnie_Moments`; `https://t.me/s/LNJYZN`; `https://t.me/s/Ronnie_luoni`; Bilibili/TradingView/X/Zhihu | **New free source** | Public Telegram `Ronnie_Moments` (罗尼的朋友圈, linked as 个人电报频道) has 3 posts ≥40 chars (2026-11-12 to 2026-11-23), all stored; they are short updates/promos. Main 电报频道 `t.me/s/LNJYZN` is already stored under 罗尼交易指南. `Ronnie_luoni` is a contact account; other platforms need login or disallow robots. |
| AI賦能:量化交易策略Lab(原財富自由大師的頻道) | Channel about and video descriptions; Substack guesses | Blocked | No external links beyond YouTube; Substack guesses 404; no free blog or feed found. |
| 布欧的量化日记 | `https://t.me/+MhBoeysJ7cI2NmVl`; `https://x.com/huojichuanqi`; `https://github.com/huojichuanqi`; `https://huojichuanqi.github.io/`; `https://tvcbot.com/` (and `/blog`, `/robots.txt`, `/sitemap.xml`); `https://huojichuanqi.substack.com/feed` | Blocked | Telegram invite is private; X login; GitHub has 15 code repos only, no profile blog or Pages; `tvcbot.com` is a bot site with docs only (`/blog` 404); Substack 404. |
| 美投讲美股 | `https://www.jdbinvesting.com/sitemap.xml`; `https://www.jdbinvesting.com/tofu/...`; channel about/links | **New free source** | Sitemap lists 1,213 public `/tofu/` video transcript pages; full Chinese transcript text is in the page HTML. 40 newest (2026-12-03 to 2026-12-27) stored. Comments require the paid service and were not used; no login, robots allows `/tofu/`. Marked `same_content`. |
| 已泰 | `https://chartmini.com/sitemap.xml`; `https://chartmini.com/blog/...`; channel Links (`交易模拟`, TradingView with `share_your_love=ivenwang89`); `https://x.com/YiTalksx` | **New free source** | ChartMini free blog sitemap has 380 `/blog/` posts; 40 newest (2026-11-18 to 2026-12-30) stored. Posts are English (mostly trading calculators/tool guides), so source `language: en`. Attribution is inferred: channel Links labels the site 交易模拟, ChartMini About names founder Iven W. (LinkedIn `/in/ivenwg`), and the channel TradingView link uses `ivenwang89`. X is login only. |
| 交易倫 - AT | `https://www.skool.com/luntrading/about`; channel about/links; Substack guesses | Blocked | Skool about page is public but the community is paid ($698/year) and posts need login; no blog, newsletter or Telegram found; Substack 404. |

## Notes for the owner

- 已泰 / ChartMini: please confirm ChartMini is the creator's own site if that attribution matters for scoring or display.
- 美投讲美股: `/tofu/` transcripts are public but the site sells a paid service; only public text was fetched, with no login. Some pages end with "文字已达到上限，请观看视频以了解后续内容".
- 罗尼的图表: the free personal Telegram has only 3 short posts so far; it is a low-volume source.
- 已泰 ChartMini and 美投 `/tofu/` have more public posts than the 40-post cap; increase `--blog-max-items` if the owner wants more.
- No paid source was used or recommended. All 11 blocked channels still need a paid source, a creator signup, or no source at all.
