# Third-party YouTube download sources: web sites, bots and keyless APIs

Tested 2026-12-29 from the Buffy cloud VM (egress IP 15.204.96.25, Hillsboro, Oregon, US, OVH datacenter; same US cloud situation as GitHub Actions). Tools: `curl` and Python `urllib` with a desktop Chrome User-Agent, one request per second, at most 3 test tries per site. No whole video was downloaded; every call stopped at the metadata/response step.

Test videos:

- `946sFU0XHCc` — XTrader猫姐美股, 13 min, Chinese, no captions (`TranscriptsDisabled`).
- `xbTzxeaZhlw` — ARK Invest, 29:54, English, has captions ("The Real Reason Tesla Announced The Roadster | The Brainstorm 154").

## Verdict summary

1. **Confirmed working route (no key, no cost):** yt-dlp through a free HTTP proxy (owner live test, 2026-12-29): `yt-dlp --proxy http://102.244.78.61:8086 --js-runtimes node -f "bestaudio[ext=m4a]/bestaudio" https://www.youtube.com/watch?v=946sFU0XHCc` returned a valid 2.6 MB m4a in 4 seconds from this cloud IP. Free proxies are unreliable: the owner saw 150 probed, 11 reach YouTube, 1 download work. This is the **fallback** audio option: the savenow API (`src/youtube/webdl.py`) is tried first when `--webdl-max-requests` > 0; the shared proxy pool (`src/youtube/proxy_pool.py`, `data/youtube/proxy_pool.json`) is used when savenow fails or is off.
2. **Primary keyed option (free key):** `loader.to` / `y2down.cc` share the `p.savenow.to` API. With a free API key from `video-download-api.com`, plain HTTP requests work from a US cloud IP with no browser (owner live test, 2026-12-29): `GET https://p.savenow.to/api/v2/download?format=mp3&url=<encoded watch URL>&apikey=$VIDEODOWNLOADAPI_KEY` returns a download URL (or a `progress_url` that reaches `progress` 1000 and `download_url`). The 13-minute captions-off video `946sFU0XHCc` returned an MP3 at once (`progress` 1000, `text` "Finished").
3. **Budget and limits (savenow):** the free key has **25 requests** on the account; after that the service is pay-as-you-go with crypto only. Only `mp3` (audio) and `360` (360p video) are used here. Tested with a 13-minute video; longer videos were not requested.
4. **Everything else** is dead in the US, requires JavaScript/Cloudflare, needs a paid plan, or needs a human with a Discord/Telegram account. No free keyless web downloader or keyless subtitle API worked from the cloud IP.
5. **Implementation:** `src/youtube/webdl.py` holds the savenow API behind `--webdl-max-requests` (first audio route when > 0; default 0 = off; ledger `data/youtube/webdl_usage.json`, monthly cap `--webdl-monthly-cap`, workflow input default 500). `src/youtube/proxy_pool.py` holds the shared free proxy pool (fallback when savenow fails or is off; health record per proxy, 200-entry cap, scheduled re-probe; CLI `scripts/youtube/proxy_pool.py`) and re-exports the old proxy names for compatibility. If both are off, whisper uses direct yt-dlp. Secret `VIDEODOWNLOADAPI_KEY` (never printed). A savenow budget stop is a planned stop (exit 0).

## Web downloaders

| Name | URL | What it returns | Exact request and result | Cost | Runs from GitHub Actions (US IP, no browser)? | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| ssyoutube.com | https://ssyoutube.com | HTML "Discontinuation of Service in the United States" page. `https://ssyoutube.com/` 302 -> `/blocked` | `GET https://ssyoutube.com/` -> 200 at `/blocked`, 3.3 KB notice dated 2022 | free | no (geo-blocked in US) | not usable |
| savefrom.net | https://savefrom.net | HTML "Discontinuation of Service in the United States" page (April 2020). `https://savefrom.net/` -> `https://us.savefrom.net/` | `GET https://savefrom.net/` -> 200, 2.7 KB notice | free | no (geo-blocked in US) | not usable |
| y2mate.com | https://y2mate.com | No response (connection failure) | `GET https://y2mate.com` -> curl status 000 | n/a | no | not usable (dead) |
| ytmp3.la | https://ytmp3.la | Redirects to `https://ytmp3s.sc/` (same page as y2-mate.sc). HTML form, JS builds `X-Init-Token` from `var token={...}` in page and calls `gamma.gammacloud.net/api/v1/init`, then a Cloudflare Worker `floral-haze-c337.holy-breeze-fec5.workers.dev/?m=i&v=<id>&f=mp3` | `GET https://ytmp3s.sc/` -> 200 token; `GET https://gamma.gammacloud.net/api/v1/init` with token -> **HTTP 403 nginx**; worker fallback with token -> **HTTP 403 `{"error":10}`** | free, ads | no | not usable |
| y2mate.nu | https://y2mate.nu | Redirects to `https://y2-mate.sc/`, same JS app and worker flow as ytmp3.la | `GET https://y2mate.nu/` -> 200 at `y2-mate.sc` (6.5 KB, `y2mate.js`) | free, ads | no | not usable |
| y2down.cc | https://y2down.cc | Angular page (191 KB) using the same `p.savenow.to` API through `savenow-api.js` (PoW challenge `/api/pow/challenge` + `/api/pow/verify`, then `/api/v2/download`, relay `/api/download-relay/...`). Without a key the relay returns 403 `api_key_required` | `POST https://y2down.cc/api/download-relay/v2/download?url=...watch%3Fv%3D946sFU0XHCc&format=mp3&apikey=dfcb6d76f2f6a9894gjkege8a4ab232222` -> **HTTP 403 `api_key_required`** (header `x-download-relay: 1`); with `VIDEODOWNLOADAPI_KEY` use the loader.to/p.savenow.to request above directly | free key: 25 requests, then pay-as-you-go | yes, with the free API key (no browser) | usable (same backend as loader.to) |
| 9xbuddy.com | https://9xbuddy.com | HTML form `GET /process?url=...` returns a 26 KB JS app shell with Cloudflare challenge script (`/cdn-cgi/challenge-platform/scripts/jsd/main.js`) and config `apiBase: https://ab.9xbud.com`; no media URL in HTML | `GET https://9xbuddy.com/process?url=https://www.youtube.com/watch?v=946sFU0XHCc` -> 200 text/html, 25,910 bytes, no download links | free, ads | no (needs browser/Cloudflare JS) | not usable |
| 10downloader.com | https://10downloader.com | No response (connection failure) | `GET https://10downloader.com` -> curl status 000 | n/a | no | not usable (dead) |
| loader.to | https://loader.to | Homepage 302 -> `https://en.loader.to/4/`. `/api/health` = `{"status":"ok"}`. With a free key: `GET https://p.savenow.to/api/v2/download?format=mp3&url=<encoded watch URL>&apikey=$VIDEODOWNLOADAPI_KEY` returns JSON `success`, `id`, `progress_url`, `title`, `info.image` (and `download_url` when ready); `GET <progress_url>` returns `progress` (0..1000), `success`, `text`, and `download_url` at the end. Without a key the public frontend key returns 403 `api_key_required` and points to `https://video-download-api.com/register` | No-key probe: `GET https://p.savenow.to/api/v2/download?...&apikey=dfcb6d76f2f6a9894gjkege8a4ab232222` -> **403 `api_key_required`**. Owner live test with own free key (cloud IP, no browser): `946sFU0XHCc` -> MP3 ready immediately (`progress` 1000, `text` "Finished") | free key: 25 requests on the account, then pay-as-you-go (crypto only) | yes, with `VIDEODOWNLOADAPI_KEY` (no browser, US cloud IP works) | usable |
| notube.cc | https://notube.cc | 301 to locale page (`/de/youtube-app-488`), 102 KB HTML, search/URL box; download flow uses `/download?token=...` and `/downloads?token=...` built by page JS (`cdn.notube.cc/templates/notube/js/main.js`); no plain HTTP endpoint found | `GET https://notube.cc/` (with -L) -> 200 HTML; no script API in HTML/JS | free, ads | no (browser JS) | not usable |
| flvto.biz | https://flvto.biz | No response (connection failure) | `GET https://flvto.biz` -> curl status 000 | n/a | no | not usable (dead) |
| cobalt.tools (official) | https://cobalt.tools / https://api.cobalt.tools | Official API root (v11.7.1) lists 20 services and **no YouTube** (bilibili, bluesky, dailymotion, facebook, instagram, loom, ok, pinterest, newgrounds, reddit, rutube, snapchat, soundcloud, streamable, tiktok, tumblr, twitch clips, twitter, vimeo, vk). YouTube is disabled on the main instance. Requires JWT/turnstile | `GET https://api.cobalt.tools/` -> 200 JSON, no youtube; `POST https://api.cobalt.tools/` `{"url":"https://www.youtube.com/watch?v=946sFU0XHCc","downloadMode":"audio","audioFormat":"mp3"}` -> **HTTP 400 `error.api.auth.jwt.missing`** | free (no YouTube) | no | not usable |
| cobalt public instances | https://cobalt.directory/ | Community instances list supports YouTube but each requires instance auth/turnstile. Tried 3: `cobalt-omega.canine.tools`, `download.cloudwaddie.com`, `nuko-c.meowing.de` | same POST to each -> all **HTTP 400 `error.api.auth.jwt.missing`** | free / instance key | no (needs instance JWT + turnstile) | not usable |
| yt1s.com | https://yt1s.com | Homepage is an unrelated/IFPI notice page (4.3 KB). Old API is gone | `GET https://yt1s.com/` -> 200 parked page; `POST https://yt1s.com/api/ajaxSearch/index` `q=https://www.youtube.com/watch?v=946sFU0XHCc` -> **HTTP 404** | n/a | no | not usable (dead) |
| y2meta.com | https://y2meta.com | No response (connection failure) | `GET https://y2meta.com` -> curl status 000 | n/a | no | not usable (dead) |
| audiofetcher.com (found by search) | https://audiofetcher.com | YouTube to MP3/MP4, free single videos up to 60 min. `/api/detect` works without auth and returns video id; job creation requires Cloudflare Turnstile | `POST https://audiofetcher.com/api/detect` `{"url":"https://www.youtube.com/watch?v=946sFU0XHCc"}` -> **200** `{"kind":"video","video_id":"946sFU0XHCc",...}`; `POST https://audiofetcher.com/api/jobs` `{"url":...,"format":"mp3"}` -> **HTTP 403 `verification_required`** | free up to 60 min; Supporter Pass $5 one-time 30 days | no (Turnstile needs browser) | needs a human / browser |
| vevioz API (found by search) | https://api.vevioz.com | Cloudflare "Just a moment..." challenge page | `GET https://api.vevioz.com/api/button/mp3/946sFU0XHCc` -> 200 HTML challenge (Cloudflare) | free | no | not usable |
| yt5s.io | https://yt5s.io | Search API answers that YouTube support was discontinued on 2024-12-01 | `POST https://yt5s.io/api/ajaxSearch` `q=https://www.youtube.com/watch?v=946sFU0XHCc&vt=mp3` -> 200 `{"status":"ok","mess":"Starting from December 1, 2024, YT5s has discontinued support for downloading videos from Youtube."}` | free | no | not usable |
| ssvid.net | https://ssvid.net | Search API asks for a cookie/session | `POST https://ssvid.net/api/ajax/search` `query=https://www.youtube.com/watch?v=946sFU0XHCc&vt=mp3` -> 200 `{"status":"cookie_required"}` | free | no | not usable |
| 9convert.com | https://9convert.com | Server error | `GET https://9convert.com/en` -> **HTTP 500** | n/a | no | not usable |

## Keyless transcript / subtitle APIs

| Name | URL | What it returns | Exact request and result | Cost | Runs from GitHub Actions? | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| transcribeyoutube.com | https://transcribeyoutube.com/api-docs | Documented free keyless transcript API: `POST /api/transcript` JSON `{url, lang}`, 5/min 30/h 100/day per IP | `POST https://transcribeyoutube.com/api/transcript` `{"url":"https://www.youtube.com/watch?v=xbTzxeaZhlw","lang":"en"}` — 3 tries -> **HTTP 429 `RATE_LIMITED`** each time (retryAfter 48, 46, 5). First call already 429, so the shared cloud IP bucket is used up | free | not reliable (429 from this cloud IP; another IP may work) | not usable from cloud IP |
| youtubetranscript.com | https://youtubetranscript.com | Cloudflare "Just a moment..." page | `GET https://youtubetranscript.com/?server_vid2=xbTzxeaZhlw` -> 200 Cloudflare challenge | free | no | not usable |
| youtubetotranscript.com | https://youtubetotranscript.com | Cloudflare "Just a moment..." page | `GET https://youtubetotranscript.com/transcript?v=xbTzxeaZhlw` -> 200 Cloudflare challenge | free | no | not usable |
| kome.ai | https://api.kome.ai | SSL handshake failure | `POST https://api.kome.ai/api/tools/youtube-transcripts` `{"video_id":"xbTzxeaZhlw","format":true}` -> **HTTP 525** (also 525 for 946sFU0XHCc) | free | no | not usable (dead) |
| Piped instances | pipedapi.kavin.rocks, pipedapi.adminforge.de, pipedapi.ducks.party, pipedapi.leptons.xyz, pipedapi.reallyaweso.me | `/streams/<id>` returns subtitles URLs when working | kavin.rocks 521; adminforge 410 Gone; ducks.party 500 `SignInConfirmNotBotException`; leptons.xyz 403 Cloudflare; reallyaweso.me 200 HTML anti-bot page | free | no | not usable |
| Invidious instances | yewtu.be, inv.nadeko.net, invidious.nerdvpn.de | `/api/v1/captions/<id>` when working | yewtu.be -> "Verifying your browser..." page; inv.nadeko.net -> 403 `This endpoint isn't available.`; invidious.nerdvpn.de -> connection failed | free | no | not usable |

## Discord bot

| Name | URL / id | What it does | Access it needs | Limits / notes | Verdict |
| --- | --- | --- | --- | --- | --- |
| YTMP3 Bot (verified) | https://discord.bots.gg/bots/759308042105389076 ; API `GET https://discord.bots.gg/api/v1/bots/759308042105389076` | Replies to a **direct message** containing a YouTube link with a link to download the audio (MP3). `discord.js`, prefix "Direct Messages", help: "Send a dm to download videos". Support server https://discord.gg/AY7WHt4Nrw, site socuul.dev. Invite: `https://discord.com/api/oauth2/authorize?client_id=759308042105389076&permissions=414464723008&scope=bot+applications.commands` | A Discord account (to DM the bot). No bot token, no login = no use. Automating DMs with a user token (self-bot) breaks Discord's terms. | **Videos must be under 10 minutes.** Both test videos (13 min and 29:54) are too long. No public HTTP API; output is a chat message. | needs a human; not usable for our long videos |

## Telegram bots

All five pages were checked with `GET https://t.me/<bot>` (HTTP 200). No HTTP API exists for scripts without a Telegram account: the bot only sends files inside a Telegram chat.

| Bot | URL | What its page says | Cost | Verdict |
| --- | --- | --- | --- | --- |
| DownGrab | https://t.me/DownGrabBot | YouTube up to 1080p + MP3, no sign-up, groups; hourly/daily limits; VIP via Telegram Stars or invites | free with limits | needs a human (Telegram account) |
| Download IT | https://t.me/download_it_bot | YouTube video/audio/subtitle formats, free to start, paid plans for larger caps and edits; public non-age-restricted videos only | free to start + paid plans | needs a human |
| Video Download Bot | https://t.me/VideoDownloadBot | Open source (MIT, Borodutch), built on yt-dlp, files up to 2 GB, no paid plan | free | needs a human |
| YTsavebot (YouTube Save - Downloader) | https://t.me/YTsavebot | MP4 up to 1080p and MP3, free to start, limits | free with limits | needs a human |
| TapVideoBot | https://t.me/TapVideoBot | YouTube/TikTok/Instagram/etc., 360p-1080p or audio only, free | free with limits | needs a human |

No public Telegram channel was found that serves YouTube video or transcript files without an account or bot.

## Confirmed working request: loader.to / p.savenow.to + mp3 + whisper

Exact request (key from secret `VIDEODOWNLOADAPI_KEY`, never printed):

```
GET https://p.savenow.to/api/v2/download?format=mp3&url=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3D946sFU0XHCc&apikey=$VIDEODOWNLOADAPI_KEY
```

Start response JSON fields: `success`, `id` (e.g. `v2_stream_1cbb01bcdbd06e5ff026`), `progress_url`, `title`, `info.image`; `download_url` may be present at once.

When it is not ready, poll `GET <progress_url>`: fields `progress` (0..1000), `success`, `text`, and `download_url` when finished. Example for `946sFU0XHCc`: MP3 ready on the first answer (`progress` 1000, `text` "Finished").

Limits: free key = **25 requests on the account** (one-time $0.005 test credit), then pay-as-you-go with crypto only. Price list on video-download-api.com (2026-12-29): MP3 and other audio = **$0.0002 per request** ($0.20 per 1,000), MP4 360p = $0.0002, MP4 1080p = $0.0002, 4K = $0.00035. A failed job that never produced a file is free; a new request is charged again if the 1-hour download link expires. Only `mp3` (audio) and `360` (360p video) are used by `webdl.py`. The 13-minute video `946sFU0XHCc` worked; the 30-minute ARK video was not requested with the key.

Code path (`src/youtube/webdl.py`, `src/youtube/runner.py`):

- `--webdl-max-requests N` (default 0 = off) and `--webdl-monthly-cap` (default 25), ledger `data/youtube/webdl_usage.json` (`calls[]`: timestamp, video_id, format, title, success).
- Order for a captions-off video: Apify captions first, then Supadata generate, then webdl MP3 + whisper (`transcript_source: whisper`, `transcript_reason: generated_from_audio`).
- `fetch_audio` polls `progress_url` every 2 s with a 180 s timeout; 401/402/429/5xx and `success: false` raise clean errors; a budget stop is a planned stop (exit 0).

## Free HTTP proxy pool + yt-dlp (fallback audio option, no key, no cost)

Confirmed request (owner live test from this cloud IP, 2026-12-29):

```
yt-dlp --proxy http://102.244.78.61:8086 --js-runtimes node -f "bestaudio[ext=m4a]/bestaudio" \
  https://www.youtube.com/watch?v=946sFU0XHCc
```

Result: a valid 2.6 MB m4a in 4 seconds. Numbers the owner saw with the same list: **150 proxies probed, 11 reached YouTube, 1 downloaded**. A second proxy (`102.244.78.61:8083`) got metadata but broke TLS on googlevideo with a self-signed certificate, so it was dropped.

Design (`src/youtube/proxy_pool.py`, pool file `data/youtube/proxy_pool.json`):

- Lists, in probe order (each list is already sorted fastest first, re-checked hourly by its owner):
  1. monosans http: `https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt` (bare `ip:port` lines).
  2. monosans socks5: `https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt` (bare `ip:port` lines, used as `socks5://`; yt-dlp needs PySocks).
  3. proxifly http: `https://cdn.jsdelivr.net/gh/proxifly/free-proxy-list@main/proxies/protocols/http/data.txt`.
  4. proxyscrape http (last): `https://api.proxyscrape.com/v4/free-proxy-list/get?request=display_proxies&protocol=http&proxy_format=protocolipport&format=text&timeout=5000`.
- Honest bot User-Agent for list fetch and probes: `youtube-credibility-bot/1.0 (+https://github.com/halloall/youtube-trading-credibility)` (`PROXY_USER_AGENT`). No browser spoofing. yt-dlp keeps its own User-Agent.
- Probe: only the first N entries from each source (`--proxy-pool-size`, default 120), since the lists are sorted by speed. Short `GET https://www.youtube.com/watch?v=946sFU0XHCc` through each proxy (curl, so socks5 works), 7 s timeout, 30 in parallel, HTTP 200 only. TLS errors (self-signed certificates), timeouts and other errors drop the proxy without crashing the run. A source fetch failure falls through to the next source. A live A/B test on monosans first 60: honest UA got 3/60 reach YouTube, the old Chrome-suffix UA got 1/60.
- Health record per proxy in `proxies[]`: `source`, `last_ok`, `last_checked`, `last_download`, `last_failed`, `successes`, `downloads`, `failures`, `consecutive_failures`, `last_error`. Entries are never anonymous: the pool can be audited after every run.
- Selection and drop rules: usable = `last_ok` younger than 1 h (`PROXY_FRESH_SECONDS`), not benched for 1 h after a failed download (`PROXY_BENCH_SECONDS`), and the last probe is not newer than `last_ok` (a failed re-probe removes freshness). A proxy is dead after 3 consecutive failures or when unchecked for more than 7 days; dead entries are dropped on refresh. The pool keeps at most 200 entries (`PROXY_POOL_MAX_ENTRIES`), sorted by health (fresh first, then recent download/ok, then few failures).
- Refresh schedule: the pool is stale after 4 h (`PROXY_POOL_RECHECK_SECONDS`). A whisper run with the pool active refreshes it automatically when stale, and also re-probes existing pool entries that are not in the first 120 of any list (so old health is re-checked, not trusted forever). Manual CLI: `python scripts/youtube/proxy_pool.py --refresh --probe-limit 120 --max-entries 200`; `--status` prints the saved health summary. The workflow uses the same code; no separate workflow was added.
- Download: try yt-dlp through fresh usable proxies one by one, up to `--proxy-max-tries` (default 8) per video: `yt-dlp --proxy <proxy> --js-runtimes node -f "bestaudio[ext=m4a]/bestaudio" --socket-timeout 30 --extractor-retries 0 --retries 3 --fragment-retries 2`, outer timeout 180 s per proxy. A proxy that fails a download is benched and the next one is tried. If no fresh proxy is usable, the pool refreshes once; if that fails, the caption-less row stays queued (`pending/no_captions` or `unavailable/no_captions`).
- Verify every file before whisper: exists, size above 100 KB, `ftyp` header in the first bytes, duration within max(30 s, 15 %) of the catalog duration. A bad file rejects that proxy.
- Order for a captions-off video: Apify captions -> Supadata generate -> **savenow API first** (only if `--webdl-max-requests` > 0) -> **proxy pool + yt-dlp fallback** (when savenow fails or is off) -> whisper on whichever audio arrived (`transcript_source: whisper`, `transcript_reason: generated_from_audio`). If both savenow and proxy pool are off, direct yt-dlp audio is the last option. The savenow API key is never sent through a proxy.

Measured numbers before and after (2026-12-29, this cloud IP, US OVH datacenter):

| Measure | Earlier (pool module as fallback behind savenow) | Pool-led test (webdl off; route now changed back to fallback) |
| --- | --- | --- |
| Pool file | 822 entries; 19 ever `last_ok`; 3 ever `last_download`; source counters monosans-http 233, proxyscrape 219, monosans-socks5 212, proxifly 158 | 200 entries (cap), 13 usable fresh; `last_refresh` kept 200/200, dropped dead 1, over cap 449 |
| Probe round | owner test 150 probed / 11 reached YouTube / 1 downloaded; our test 290-378 probed / 16-19 reached YouTube; pre-change refresh 680 tested / 4 worked / 4 usable | clean refresh 16:08:03Z: **650 tested / 13 worked / 13 usable** (monosans-http 6/120, monosans-socks5 1/120, proxifly-http 0/120, proxyscrape-http 3/120, pool-recheck 3/170); earlier rounds in the same day varied 4/500-648, so yield is stochastic |
| Whisper rate | four 90-min batches: 57 videos, 353.1 audio min, 75.9 wall min = **4.65 audio min per wall min**; realtime 0.215x (run 1 used webdl 18 + proxy 6; runs 2-4 proxy only) | one 20-min budget batch (16:01-16:09Z, webdl off): 2 videos, 8.7 audio min, 7.2 wall min = **1.2 audio min per wall min**; realtime 0.83x; 2,945 chars; tried 7 downloads, 2 downloads worked (both via `http://5.83.158.235:8443`: 191 s + 331 s); 2 videos got no audio (`419ZdXdpnCs`, `g65HQKVmLcQ`) |

The pool-led rate (1.2 audio min per wall min) is lower than the earlier savenow-led rate (4.65): the wall time includes proxy probing (one mid-run refresh tested 534 proxies) and two failed videos, and most free proxies fail. The sample is one batch, not a long-run average. Because of this, the route order is now **savenow first, proxy pool fallback** again. A separate end-to-end test earlier the same day downloaded `4a_80du_GCg` (34 s, 548,362 bytes, about 120 s wall) through the saved pool and produced a 196-character `zh-Hans` transcript. Free proxies are slow and stochastic, so expect many retries when savenow has no balance and the pool carries the run.

**Warning: free proxies can read and change all traffic through them. Use free proxies only for public video fetch. Never send logins, API keys, cookies or payment data through them.** The proxy pool only sends the public watch URL and yt-dlp's public video requests; the savenow API key is never sent through a proxy.

## What actually works from a cloud IP (ranked)

1. **loader.to / p.savenow.to with the free `VIDEODOWNLOADAPI_KEY`** — confirmed working from a US cloud IP, no browser, no login: MP3 download URL for a 13-minute captions-off video. This is the **first** audio option when `--webdl-max-requests` > 0 (default 0 = off), because the account has only 25 free requests.
2. **yt-dlp through a free HTTP proxy** — confirmed working from this cloud IP, no browser, no login, no key, no cost: 2.6 MB m4a in 4 seconds for `946sFU0XHCc`, and a 548,362-byte m4a plus whisper transcript (196 chars, zh-Hans) for `4a_80du_GCg` end to end. Low yield: 150 probed -> 11 reached YouTube -> 1 downloaded (owner test); clean pool refresh 650 probed -> 13 reached YouTube; one pool-led 20-min whisper batch got 2 videos (8.7 audio min) in 7.2 wall min through one proxy. This is the fallback audio option when savenow fails or is off.
3. **Nothing else free + keyless + no browser works** for YouTube audio, video or captions from a US cloud IP. The cloud-IP block on YouTube is the root cause; the free front ends either mirror that block, require JavaScript/Cloudflare, or demand an API key.
4. **Needs a human or a browser, not Actions:**
   - audiofetcher.com in a browser (Turnstile, free to 60 min, then $5 one-time Supporter Pass for more).
   - Discord YTMP3 Bot (DM, <10 min only) — too short for our videos.
   - Telegram bots @VideoDownloadBot / @DownGrabBot / @download_it_bot / @YTsavebot / @TapVideoBot (manual use with a Telegram account; no API for Actions).
   - transcribeyoutube.com may work from a residential IP or after the per-IP window resets; it is unsuitable for unattended Actions runs.
5. **Not usable:** ssyoutube.com, savefrom.net, y2mate.com, ytmp3.la, y2mate.nu, 9xbuddy.com, 10downloader.com, flvto.biz, notube.cc, cobalt.tools and the 3 community instances, yt1s.com, y2meta.com, vevioz, yt5s.io, ssvid.net, 9convert.com, kome.ai, Piped and Invidious mirrors.

## Recommendation

- Keep Apify for captions and Supadata generate for caption-less videos as the first two steps.
- For caption-less videos when Supadata is capped or out of budget, try savenow first when `--webdl-max-requests` > 0, then the free proxy pool (`src/youtube/proxy_pool.py`; `--proxy-max-tries` 8, `--proxy-pool-size` 120, pool file capped at 200 entries, automatic refresh when older than 4 h) as fallback, and direct yt-dlp only when both are off. Keep the pool capped at 200 and keep its health records; no paid budget is needed for the pool.
- The dedup whisper queue is 439 videos (355 `route: whisper` pending + 84 `unavailable/no_captions`, 156 h of audio). Cost maths for 439 savenow MP3 requests: 25 free + 414 x $0.0002 = **$0.0828**. The account has 25 free requests, then pay-as-you-go with crypto only; the workflow default `webdl_monthly_cap` is 500 and the ledger (`data/youtube/webdl_usage.json`) is the hard guard.
- Run whisper on GitHub Actions (model `small`, CPU int8, cached in Actions). Download requests are cheap; CPU transcription is the bottleneck: measured about 0.5x realtime on this VM (34 s audio -> 16 s; a 392 s video took about 3-4 min), so 156 h of queue audio needs roughly 300 h of CPU time and individual videos run 0.5-4 h. A batch cannot both cover many queue videos and finish well under 5 minutes on CPU. Options: accept long Actions runs for a few videos at a time, use a GPU/faster model, or lower the audio scope (for example shorter videos first).


## Creator discovery (YouTube, blogs/Substacks, X list; 2026-12-29)

Script: `scripts/youtube/discover.py` (parsers/ranking in `src/youtube/discovery.py`; tests in `tests/youtube/test_discovery.py` with saved fixtures in `tests/youtube/fixtures/discovery/`). Outputs: `data/youtube/discovery.json`, `data/youtube/x_accounts.yaml`, and optional merge into `data/youtube/candidates.yaml` with a `source` field (candidate only; nothing is promoted into `channels.yaml`).

- YouTube: channel search (9 trading-strategy terms in English and Chinese plus all 11 tracked channel names) and video search (8 terms); related channels from `gridChannelRenderer` blocks on tracked channel home pages (3 related from 投机实验室, 1 from 美股投资网; YouTube has no `/channels` tab now). Enrichment reads channel pages and RSS feeds: name, link, language, rough upload count, last upload date, captions (`true`/`false`/`null`), cheap rule signal (entry phrase in a recent title or description: backtest, breakout, entry, 抄底, 突破, 做多, 买入, 均线, 金叉, 入场, ...).
- Blogs/Substacks: bio links from enriched channels go through the existing polite feed fetcher (`PoliteFetcher`, honest UA, robots.txt, 1 req/s/host); feeds that parse as RSS/Atom are recorded as free `written_sources` (3 Substack feeds found for the top channels).
- X: only a list of accounts from tracked bios, `sources.yaml`, and channel-bio/X links in fetched pages. No X page is fetched. `data/youtube/x_accounts.yaml` has 19 accounts; the owner checks them in their browser.
- Live run 2026-12-29 (16:02-16:04 UTC, cache dir `/tmp/discovery_cache`): 186 unique new channels collected, 36 enriched (32 from channel search, 4 from related channels), 0 fetch errors; ranked 36 candidates; **17 new** candidates written into `candidates.yaml` (16 existing + 17 = 33; the top 20 held 17 new rows and 3 names already in `candidates.yaml`; written-only creators already tracked in `sources.yaml` were skipped). 7 weak rows were listed under `skipped` with reasons (4 inactive channels, personal finance, India market, broker education). Top 10: Swing Trading and Coffee (`https://www.youtube.com/channel/UC8RPLwZ7_EgF4kR0KlBQEOQ`), Quantified Strategies (`UCBP0QGCn6bKRHJRsEmh7Q5A`), Simple Swing Trading (`UCE07m5dviDYGkJsnvXJNvBg`), 美股大数据 (`UCZrzu9pvaTEvxITTATBq2fQ`), Day Trading Geek (`UC0kZJEdb71gpMuJ9q04WyYg`), 罗尼的图表 (`UCxrzgR-F4jG2ISilVvAZZkA`), AI賦能:量化交易策略Lab (`UCQ_ur3qOQhzPLpX5zNk9lWQ`), Trade with Pat (`UC04-HvUvHG4hpMnQx07ObYQ`), 布欧的量化日记 (`UCph2WI_i_AVpsxsDfSZ3w6w`), 美投讲美股 (`UCBUH38E0ngqvmTqdchWunwQ`). Full links and scores are in `discovery.json`.
- Captions check: live watch pages returned `LOGIN_REQUIRED` from this cloud IP, so `captions` stays `null` (unknown) for new channels; known tracked channels keep their catalog state. Do not guess captions. When the cloud IP gets the login check, leave captions `null` and let the existing Apify captions path (or the whisper path after Apify marks a video captions-off) handle the video later.
- Politeness: honest UA `youtube-credibility-bot/1.0 (+repo)` and 1.2 s spacing between YouTube requests. YouTube robots.txt disallows `/results`, `/feeds/videos.xml` and `/youtubei/`; discovery uses plain HTML and RSS anyway, with low volume and no login or bypass. The script reads these public pages without browser cookies; use it sparingly.
- Budgets touched: Apify 699/1800 runs, Supadata 98/100 credits, TubeAlfred 0/50, savenow webdl 83/500 requests. Spent in discovery and pool work: **0**. No Apify runs and no Supadata credits were used for discovery.

## Whisper throughput update (2026-12-29)
- The 438-video whisper queue is now processed shortest first (155.72 h raw / 134.03 h effective audio after clipping >90 min videos to 45 min).
- Defaults for the whisper path: `vad_filter=True`, `beam_size=1`, `condition_on_previous_text=False`, `compute_type=int8`, `cpu_threads=os.cpu_count()`, `no_speech_threshold=0.5`. The next run's `whisper_batch` summary reports real wall minutes, audio minutes and realtime factor; replace the old ~0.5x placeholder with the measured value after the first workflow run.

### Measured whisper batch runs (90-minute audio batch, model `small`, `int8`)

Every run below is one 90-minute audio batch from `youtube-backfill.yml` (shortest-first queue, 45-minute clip for videos >90 min):

| Run | Workflow run | UTC window | Videos done | Audio min | Wall min | Realtime | Chars | Queue left | Route used | Monthly ledger | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 52463695667 | 06:22-06:50 | 24 | 89.9 | 25.8 | 0.287x | 28,727 | 414 | webdl 18 + proxy 6 | 34/500 | 6 silent/no-caption rows stayed pending; `resume=False` (CLI wiring bug) |
| 2 | 52467953639 | 06:53-07:09 | 12 | 87.4 | 13.9 | 0.159x | 26,349 | 402 | proxy 12 | 50/500 | savenow `Not enough balance` on 13 of 16 requests; proxy fallback carried the run; `resume=False` |
| 3 | 52472061721 | 07:22-07:45 | 11 | 87.8 | 21.3 | 0.242x | 24,931 | 391 | proxy 11 | 65/500 | after CLI fix (`resume=True`); 15 savenow requests, 3 successes, 12 errors |
| 4 | 52475965171 | 07:49-08:05 | 10 | 88.0 | 14.9 | 0.170x | 24,837 | 381 | proxy 10 | 79/500 | `resume=True`; 14 savenow requests, all `Not enough balance`; all audio via proxy |

Totals after four runs: 57 videos, 353.1 audio min, 75.9 wall min, average realtime 0.215x, 104,844 chars, queue 438 -> 381, ledger 79/500 (421 requests left this month). Faster decode gives ~0.16-0.29x realtime (about 2-3x faster than the old ~0.5x), so 90 min audio takes 14-26 min wall on a 4-thread Actions runner.

### Scheduled self-drain (every 4 hours)

- **Schedule:** `youtube-backfill.yml` has `schedule: - cron: "17 */4 * * *"` (06:17, 10:17, 14:17, 18:17, 22:17, 02:17 UTC, i.e. every 4 hours at minute 17). The scheduled run uses `--source whisper --whisper --resume --whisper-max 0 --whisper-max-audio-minutes 90`, `--webdl-max-requests 439 --webdl-monthly-cap 500`, `--proxy-max-tries 8 --proxy-pool-size 120`, takes one 90-minute audio batch and exits (it does not wait for the queue to empty). Manual `workflow_dispatch` inputs are unchanged.
- **Concurrency:** shared `group: youtube-pipeline` with `cancel-in-progress: false` (same group as manual backfill and daily monitor), so a new run waits for the old one and never overlaps. The workflow still has one job.
- **Skip guard (quiet):** at the start of each whisper batch the runner plans the next batch (rows not in the transcript index and inside the selected channels). If the queue is empty or nothing is pending, it logs one skip line, returns exit 0 without writing the queue, status file, catalog or manifest, so the scheduled job makes no commit and does not fail.
- **Ledger guard:** `WEBDL_MONTHLY_SAFETY_MARGIN = 20`. If the webdl ledger is enabled and `month_spent + planned_batch_videos + 20 > monthly_cap`, the run is skipped before any download with reason `monthly_cap_margin: spent X + next batch Y + margin 20 > cap Z`, written to `data/youtube/whisper_status.json`; the ledger is not touched. Paid savenow failures still fall back to the free proxy pool as before.
- **Whole-batch route failure:** if the paid route has no balance/fails and the proxy fallback also yields no audio, the run stops after 3 consecutive videos with no audio (no retry loop), marks the run skipped with reason `audio_routes_failed: N videos without audio (webdl errors X, proxy failures Y)`, writes that to the status file, keeps the rows pending and exits 0.
- **Status file:** after each non-empty run `data/youtube/whisper_status.json` holds compact JSON: `queue_size`, `videos_done`, `audio_minutes`, `realtime_factor`, `route_used` (`webdl`, `proxy`, `webdl+proxy`, `direct` or `none`), `run_id` (GitHub run id), `status`, `skip_reason`, `updated_at`, `wall_minutes`, `chars_written`, `partial_transcripts`, `max_audio_minutes`, `remaining_effective_minutes`.
