# Free sources for paid/login-only channels (2026-12-31)

Just's instruction: extract all free content before paying. This pass covered the five paid/login-only target channels first, then checked the three `scan:false` channels that already have free stored text. Only public pages were read: no paid API, no login, no owner cookies, no X requests from the runner, no full-video download. X profile URLs for the owner's browser are in [free-source-requests.md](free-source-requests.md).

## Result summary

- **466 new public web posts stored** for 美投讲美股: the public `/whisper/` market-move articles (2025-02-25..2026-12-23, 81..5,743 chars, 0 fetch errors, 0 paywalled pages) are now in the normal blog store `data/blog/meitou/`, `data/blog/index.jsonl`, `data/blog/manifest.json` and `data/blog/parquet/blog.parquet`. Blog index rows: 3,090 -> **3,556**; Parquet: 3,556 rows, 8,847,767 bytes, zstd:17.
- **0 new public web posts** for XTrader猫姐美股, Money or Life 美股频道, StockTalkwithJay美股 and 牛顿师兄: no fetchable free written source exists in the repo; their public sites are paid landing pages, blocked or absent.
- **945 public YouTube thumbnail URLs** indexed (no image files downloaded; the repo has no media location). Every stored video row for the eight covered channels has `video_id`, `video_url`, `thumbnail_url` (`https://i.ytimg.com/vi/<video_id>/hqdefault.jpg`) and `has_transcript`.
- **1,536 transcript cue lines** indexed with video id, timestamp, verbatim text, cue terms and exact transcript file/line. Target channels: all matching lines (XTrader 145, Money or Life 157, 美投 1, StockTalkwithJay 285, 牛顿 48). The three `scan:false` channels are capped at the newest 300 matching lines per channel (Brooks 8,430 matched, ARK 1,079, 美股投资网 331).
- **8 X profile requests** in the index (`x_post_to_fetch_in_browser`), including 4 for target channels. **美投讲美股 has no X handle in the repo** (`x_accounts.yaml`, `channels.yaml` or stored descriptions); no URL was guessed.
- **No Deepcrawl worker exists in the repo** (searched code, config and workflows). The existing free blog fetcher `scripts/blog/fetch_blog.py` was used.

One machine-readable file marks every item by `item_kind`: `data/youtube/free_source_index.jsonl` (2,955 rows), with counts in `data/youtube/free_source_index_summary.json`.

## Paid or login-only target channels

| Channel | Public links found in repo (source) | Free content stored (this pass and existing) | Still blocked / needs owner's browser or paid plan |
| --- | --- | --- | --- |
| XTrader猫姐美股 | X `@maojietrading` https://x.com/maojietrading (`x_accounts.yaml:7`; also `discovery.json:5572`, `apify_cache.jsonl:7`); site https://www.xtradermaojie.com/ (`sources.yaml:27`, `apify_cache.jsonl:7`); public homepage links to X, Weibo `https://weibo.com/1650025092` and Xiaohongshu | **0 new web posts.** Existing: 19 stored transcripts, 175 catalog videos -> 175 thumbnail URLs, 145 transcript cue lines | X posts: owner browser only. Club site is a paid landing page (sitemap = 1 URL; `/blog` and `/feed` 404); Weibo/Xiaohongshu not fetched (login/JS wall per `docs/blog-sources-status.md`). Club membership is paid. |
| Money or Life 美股频道 | X `@Money_or_Life_X` https://x.com/Money_or_Life_X (`x_accounts.yaml:47`, `apify_cache.jsonl:419`); site https://ace-moneyorlife.com/ (`sources.yaml:172`, `apify_cache.jsonl:14`); Patreon https://www.patreon.com/13295018/join and Bilibili https://space.bilibili.com/1512380028 (`apify_cache.jsonl:14`) | **0 new web posts.** Existing: 22 stored transcripts, 83 catalog videos -> 83 thumbnail URLs, 157 transcript cue lines | X posts: owner browser only. Patreon notes are paid/member-only; public Patreon post link returns HTTP 403 to the fetcher; Bilibili member charging and WeChat/Patreon/Discord groups are paid. Site is a landing/nav page only (`sitemap.xml` 404). |
| 美投讲美股 | Site https://www.jdbinvesting.com/ (`catalog.jsonl:319`, channel description `discovery.json:12163`); public sitemap `/tofu/` and `/whisper/`. **No X handle in repo; no guessed URL.** | **466 new public `/whisper/` articles** in `data/blog/meitou/` (`web_post_fetched` rows). Existing 1,213 public `/tofu/` transcript pages in the same store (`same_content`). 15 catalog videos -> 15 thumbnail URLs; 1 transcript cue line | 美投Pro subscription is paid: holdings/trades page says "订阅解锁持仓详情" with a 7-day trial; comments, paid courses and membership are not fetched. `/meitouquan/` has 115 sitemap URLs (community questions, trades, video series), not fetched as free posts. X handle unknown in repo. |
| StockTalkwithJay美股 | X `@stocktalkjay` https://x.com/stocktalkjay (`x_accounts.yaml:22`; also `discovery.json:10658`, `apify_cache.jsonl:186`); `stocktalkjay.com` does not resolve (`sources.yaml:115`); no blog/Substack/Telegram found | **0 new web posts.** Existing: 18 stored transcripts, 122 catalog videos -> 122 thumbnail URLs, 285 transcript cue lines | X posts: owner browser only. WeChat member group is paid/private. No free website or blog. |
| 牛顿师兄 | X `@fredzhang23` https://x.com/fredzhang23 from the `sources.yaml:200` note only (not in `x_accounts.yaml` or stored descriptions; verify); paid 知识星球 https://t.zsxq.com/5xsjS (`sources.yaml:196`, `apify_cache.jsonl:2`) and https://t.zsxq.com/e5him (`discovery.json:7057`); YouTube members join link in channel description (`apify_cache.jsonl:2`) | **0 new web posts.** Existing: 11 stored transcripts, 92 catalog videos -> 92 thumbnail URLs, 48 transcript cue lines | X posts: owner browser only. 知识星球 and YouTube members are paid. No website/blog/Substack/Telegram. WeChat, Xiaohongshu and Bilibili are named in the `sources.yaml:200` note without a direct URL in the repo; not fetched. |

## Three `scan:false` channels with free stored text (checked; scan switches unchanged)

| Channel | Public links / free source | Stored free text and index counts | Still blocked / note |
| --- | --- | --- | --- |
| Brooks Trading Course | X `@AlBrooksTrader` https://x.com/AlBrooksTrader (`x_accounts.yaml:17`); RSS https://www.brookstradingcourse.com/feed/ (`sources.yaml:57`) | 13 blog posts in `data/blog/brooks-trading-course/`; 143 stored transcripts; 155 catalog videos -> 155 thumbnail URLs; 300 newest of 8,430 matched transcript cue lines | `scan:false` daily market reports; not changed in `config/claims_sources.yaml`. X in owner browser. |
| ARK Invest | X `@ARKInvest` https://x.com/ARKInvest (`x_accounts.yaml:12`); RSS https://ark-invest.com/feed (`sources.yaml:45`) | 341 blog posts in `data/blog/ark-invest/`; 151 stored transcripts; 164 catalog videos -> 164 thumbnail URLs; 300 newest of 1,079 matched transcript cue lines | `scan:false` research/news; not changed. 18 ARK article URLs still error (no Wayback snapshot or transient archive failure per blog manifest). X in owner browser. |
| 美股投资网 | X `@StockWe_Com` https://x.com/StockWe_Com (`x_accounts.yaml:32`) and `@TradesMax` https://x.com/TradesMax (`x_accounts.yaml:37`); site https://www.tradesmax.com/ (`sources.yaml:141`) | 47 blog posts in `data/blog/tradesmax/`; 127 stored transcripts; 139 catalog videos -> 139 thumbnail URLs; 300 newest of 331 matched transcript cue lines | `scan:false` news/recap (`same_content` homepage articles); not changed. X in owner browser. |

## Method and files

- Added a second public source for 美投讲美股 in `config/blog_sources.yaml`: sitemap `https://www.jdbinvesting.com/sitemap.xml`, `link_pattern: '/whisper/[^/]+/[^/]+$'`, `max_items: 0`, `match: different_content`. The 2 category pages (`/whisper/ALL_T`, `/whisper/ALL_NO_T`) are excluded. `/tofu/` stays `same_content`.
- Fetch command (existing fetcher; robots allowed, one request/second/host, honest bot UA):
  ```sh
  PYTHONPATH=src .venv/bin/python scripts/blog/fetch_blog.py --source blog --channel meitou --blog-max-items 10
  PYTHONPATH=src .venv/bin/python scripts/blog/export_parquet.py
  ```
  Result: `/tofu/` 0 new / 1,213 existing; `/whisper/` **466 new / 0 existing / 0 errors**; 0 paywalled pages. The fetcher also re-read the paid landing entry for 美投讲美股 and recorded it as skipped (`paid source`).
- Public site checks (one request per page, no login): XTrader homepage 200 (title "欢迎加入XTrader猫姐美股Club"), `sitemap.xml` -> one `pages-sitemap.xml` URL with only the homepage; Money or Life homepage 200 (title "Money or Life · 美股频道"), `sitemap.xml` 404, robots.txt 200; jdbinvesting robots allows public pages and sitemap has 1,822 URLs: `/tofu/` 1,213, `/whisper/` 466 articles + 2 category pages, `/meitouquan/` 115, `/service/` 14, `/stock/` 6, other 6.
- Index builder: `scripts/youtube/build_free_source_index.py` (no network). Output `data/youtube/free_source_index.jsonl`; check with `--check`; tests `tests/youtube/test_free_source_index.py`.
  ```sh
  PYTHONPATH=src .venv/bin/python scripts/youtube/build_free_source_index.py
  PYTHONPATH=src .venv/bin/python scripts/youtube/build_free_source_index.py --check
  ```
- `item_kind` values in the index: `x_post_to_fetch_in_browser`, `web_post_fetched`, `thumbnail`, `transcript_line`. Transcript cue lines are verbatim stored segments that match chart/rule keywords; they are pointers only, not claims or numbers. No threshold, cost, cap or backtest rule changed; no claim extraction run; `src/marketdb/`, `data/daily/`, `data/intraday/` and `docs/data.md` untouched.
