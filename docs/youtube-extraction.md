# YouTube information extraction: plan, limits, pipeline and status

Goal: keep a clean catalog of videos + transcripts for tracked trading creators, cheaply and without blocks.

## What we store per video

Catalog row (`data/youtube/catalog.jsonl`, one JSON object per known video, no transcript text):

- `video_id`, `channel_id`, `channel_name`, `title`, `published_at` (UTC ISO `YYYY-MM-DDTHH:MM:SSZ`), `duration` (seconds), `url`, `description` (short, <= 500 chars), `view_count`, `tags`, `was_live`, `language` (selected transcript language), `transcript_source` (`manual` / `auto` / `whisper`), `transcript_status` (`pending` / `ok` / `unavailable` / `failed`), `transcript_reason` (`no_captions` / `no_transcript_found` / `members_only` / `audio_unavailable` / ...), `transcript_error` (short last audio-download error for terminal `audio_unavailable` rows), `route` (`captions` / `supadata` / `whisper`; which pass picks a pending/failed row up next), `fetched_at`, `updated_at`. Apify fills title, description, duration, view count, tags, was_live and (when returned) the upload date, so yt-dlp is no longer needed for metadata.

Transcript row (`data/youtube/transcripts/<channel_id>/<YYYY-MM>.jsonl`, month = UTC month of `published_at`, falling back to `fetched_at`):

- all metadata fields above plus `transcript_reason` (`null` for captions/Apify/Supadata, `generated_from_audio` for whisper from webdl audio), `text` (clean plain text) and `segments` (`[{"start": 2.5, "end": 4.0, "text": "..."}, ...]`, start/end in seconds; VTT markup and rolling auto-caption duplicates removed).

Other files under `data/youtube/`:

- `channels.yaml`: tracked channel registry (25 channels after the 2026-12-30 discovery promotion batch; 20 after the 2026-12-29 first batch).
- `candidates.yaml`: candidate channels for later review (44 left after 5 were promoted on 2026-12-30, 24 left after 9 were promoted on 2026-12-29; not fetched by the pipeline).
- `uploads/<channel_id>.json`: cached flat-playlist listing of the channel's `/videos` tab (newest first: `video_id`, `title`, `duration`, `url`). Used as the backfill queue; upload dates are resolved from the catalog or yt-dlp metadata. 罗尼的图表 has one regular video on `/videos`; its 15 recent short clips come from the RSS seed row only.
- `manifest.json`: totals and per-channel counts (catalog rows, dated rows, transcripts by source, pending/unavailable/failed, uploads listed, date ranges) plus the last run summary (`last_run`).
- `apify_usage.json`: Apify run ledger (1 run = 1 successful transcript = $0.00276; runs, transcripts, no_captions, errors, requests, batch_calls, invocations per UTC month; last run). Keeps repeated runs under the monthly cap (default 1,800 runs).
- `apify_cache.jsonl`: cached Apify results (transcripts and no_captions rows, including permanent no_transcript_found) keyed by `video_id`. A repeat run reads the cache first and never pays twice; cached transcripts are pruned once the catalog row is `ok` (the text is in `transcripts/`).
- `supadata_usage.json`: Supadata credit ledger (credits spent per UTC month, transcripts, no_captions, errors, requests, invocations, last run). Keeps repeated runs under the monthly cap (default 100 credits).
- `tubealfred_usage.json`: TubeAlfred credit ledger (credits spent per UTC month, transcripts, no_captions, errors, requests, runs, last run). Keeps repeated runs under the monthly cap.
- `parquet/transcripts.parquet`: optional export (`scripts/youtube/export_parquet.py`), zstd level 17. JSONL stays in git while total data is under 100 MB; if it grows past 100 MB, move transcripts to a GitHub Release asset and keep the catalog in git.

Everything is keyed by `video_id`: catalog merge dedupes by `video_id`, transcript upsert replaces the row in its month file, and videos with `transcript_status` `ok` or `unavailable` are skipped on later runs (pass `--whisper` to retry `unavailable` videos with audio transcription).

## Pipeline code

Python 3.12, managed with uv (`pyproject.toml`, `uv.lock`); `requirements.txt` lists the same packages for pip/GitHub Actions.

| Path | Purpose |
| --- | --- |
| `src/youtube/channels.py` | Load `channels.yaml`; select by `all`, id, handle or name. |
| `src/youtube/rss.py` | Fetch and parse YouTube RSS (Atom) feeds: last 15 uploads per channel, free, no key. |
| `src/youtube/vtt.py` | WebVTT parser/cleaner: strips tags/entities, removes rolling auto-caption duplicates, returns plain text + timestamped segments. |
| `src/youtube/catalog.py` | `catalog.jsonl` load/save/merge/dedupe; plain metadata refreshes never downgrade existing transcripts. |
| `src/youtube/storage.py` | Per-channel monthly transcript JSONL, upsert by `video_id`, transcript index. |
| `src/youtube/ytdlp.py` | yt-dlp wrapper: flat channel listing, metadata, ONE subtitle language per video, audio download; error classification (blocked / rate_limited / unavailable / ...), retries with backoff, optional upgrade-on-fail. |
| `src/youtube/transcript.py` | Caption track choice: manual captions first, then auto captions; language priority = channel language, then `en`, `zh-Hans`, `zh-Hant`. Exactly one language key is requested per video. |
| `src/youtube/whisper.py` | Opt-in fallback: audio -> ffmpeg 16 kHz mono WAV -> faster-whisper `small` on CPU `int8`; source = `whisper`. |
| `src/youtube/proxy_pool.py` | Shared free HTTP/SOCKS5 proxy pool and yt-dlp audio path (fallback when savenow fails or is off): pulls 20 auto-tested lists (since 2026-12-31 incl. solproxy residential/mobile/datacenter and proxmint all), probes with honest bot UA, keeps a health record per proxy, drops dead/stale entries, cap 200 entries, re-probes when older than 4 h, saves `data/youtube/proxy_pool.json`; CLI `scripts/youtube/proxy_pool.py`. `webdl.py` re-exports the old proxy names. |
| `src/youtube/webdl.py` | loader.to / p.savenow.to audio download client (first audio route for whisper when `--webdl-max-requests` > 0; API key `VIDEODOWNLOADAPI_KEY`): `fetch_audio` polls `progress_url` (2 s, 180 s timeout), `fetch_audio_file` writes a temp mp3; request ledger `data/youtube/webdl_usage.json` and budget (`--webdl-max-requests`, `--webdl-monthly-cap`). |
| `src/youtube/discovery.py` | Creator discovery parsers and ranking: YouTube channel/video search HTML, channel pages (related channels, bio links, counts), RSS, watch caption probe, blog/Substack feed discovery, X account list from links, cheap rule signal, candidate YAML merge. |
| `src/youtube/apify.py` | Apify actor `johnvc/YoutubeTranscripts` source: up to 100 video ids per run, transcript + metadata mapping, result cache, run ledger and budget. |
| `src/youtube/supadata.py` | Supadata AI transcript generation (`mode=generate`) for `TranscriptsDisabled` ids: 200 direct / 202 job polling, CJK/acronym text cleanup, credit ledger and budget. |
| `src/youtube/captions_from_ytdlp.py` | Free captions route `captions_from_ytdlp`: yt-dlp metadata plus manual/auto VTT subtitles for the channel language plus English through the free proxy pool; rotates proxies, caps retries, uses the honest bot user agent, cleans VTT with `clean_vtt`, and stores catalog route `ytdlp_proxy`. Script `scripts/youtube/captions_from_ytdlp.py` backfills up to 120 newest uploads and queues no-caption videos as `route: whisper`. yt-dlp 2026.12.12 can expose `exp=xpe` tracks that need a PO token: install the free `bgutil-ytdlp-pot-provider` plugin and its local Node provider (`node server/build/main.js`) before the run, otherwise yt-dlp skips those caption tracks as missing. |
| `src/youtube/paid_captions.py`, `scripts/youtube/captions_paid.py` | Optional paid captions route (off by default, `config/youtube_paid_captions.yaml`): Apify actor `tubetext/youtube-transcript-fast` ($2.00 per 1,000 transcripts = $0.002 per video; input field `urls`), dry-run default, `--live` + monthly cap > 0 for a real call, per-run cap 100, monthly USD cap default $5.00, ledger `data/youtube/paid_captions_usage.json`, per-video status ok/no_transcript/error, stores transcripts with route `paid_captions` and merges run numbers into `whisper_status.json`. See `docs/youtube.md`. |
| `src/youtube/captions_proxy.py`, `scripts/youtube/captions_proxy.py` | Free captions-through-proxy route (`proxy_captions`) that runs before audio download and whisper: `youtube-transcript-api==1.2.6` with `GenericProxyConfig`, free HTTP proxy pool `data/youtube/captions_proxy_pool.json` fed by TheSpeedX/PROXY-List, monosans/proxy-list and proxifly/free-proxy-list (de-duped, alive-tested with `GET https://www.youtube.com/generate_204`, re-tested before each batch, dead proxies dropped, never kept after 3 failures), at most 8 live proxies per video with an 8 s per-proxy timeout. Success stores the transcript with `route: proxy_captions`, language and `transcript_source` auto/manual and removes the row from the whisper queue; `NoTranscriptFound` marks `unavailable/no_transcript_found`; blocked rows stay pending for the audio route. Counters `rows_tried`, `captions_found`, `proxies_tested`, `proxies_alive`, `avg_seconds_per_row` in `whisper_status.json` beside existing fields. Workflow `youtube-proxy-captions.yml`. See `docs/youtube-proxy-captions.md`. |
| `src/youtube/tubealfred.py` | TubeAlfred REST transcript source (extra option, off by default): transcript mapping, credit ledger and budget. |
| `src/youtube/manifest.py`, `exporter.py` | Manifest counts/date ranges; JSONL -> Parquet (zstd level 17). |
| `src/youtube/runner.py`, `cli.py` | Monitor / backfill / fetch / list-uploads / export / status logic and CLI. |
| `scripts/youtube/*.py` | Thin CLI wrappers: `channels.py`, `rss.py`, `monitor.py`, `list_uploads.py`, `fetch_transcripts.py`, `backfill.py`, `export_parquet.py`, `status.py`, `proxy_pool.py` (refresh/status), `discover.py` (live creator discovery). |
| `tests/youtube/` | 423 pytest tests in the repo (all files); YouTube tests include proxy pool health/cap/dead/stale/recheck/download tests, proxy fallback order, discovery fixture parsers/ranking/merge, VTT cleaning, RSS parsing, catalog dedupe, track selection, storage, TubeAlfred, Apify and Supadata budgets. |

## Sources and limits

| Source | Cost | Limit | Use for |
| --- | --- | --- | --- |
| YouTube RSS feed (`youtube.com/feeds/videos.xml?channel_id=...`) | free | last 15 uploads, no transcript | daily new-video check, seed metadata |
| yt-dlp (direct in scripts) | free | may be blocked on cloud IP; needs throttling | channel uploads list + transcripts in bulk |
| faster-whisper (local CPU) | free | slow; opt-in, capped per run | videos with no captions at all |
| Apify actor `johnvc/YoutubeTranscripts` (main transcript + metadata source) | $0.00276 per successful transcript (1 "run"); error rows such as TranscriptsDisabled are free; free plan ~1,800 transcripts/month | 100 URLs per actor run | transcripts + metadata (title, description, duration, view count, tags, was_live, upload date) from cloud IPs |
| Supadata transcript API (`mode=generate`) | 2 credits per minute of generated transcript; free plan 100 credits/month | one video per request (job polling) | AI-generated transcripts for videos Apify reports as `TranscriptsDisabled` only |
| loader.to / p.savenow.to API + whisper (`src/youtube/webdl.py`) | free key: 25 requests on the account, then pay-as-you-go (crypto only) | one request per audio (mp3) or 360p; monthly ledger cap default 25 | first audio route for captions-off videos when `--webdl-max-requests` > 0; free proxy pool is the fallback |
| TubeAlfred REST API (extra option, off by default) | 1 credit per available transcript, 0 for no captions; free plan 50/month, Creator $5/month = 3,500 | small budget | optional fallback (`--source tubealfred`), channel discovery search |
| Freebuff session on user's computer (hallo) | user's Freebuff hours | residential IP | fallback for transcripts if cloud IP is blocked |

TubeAlfred balance cannot be checked with the current key (no billing.read scope). Assume <= 50 credits/month. Spend at most ~10/month on discovery search and keep the rest for gaps. Do not use TubeAlfred in bulk.

Politeness and limits built into the scripts:

- yt-dlp calls are sequential (one at a time), sleep 2-5 s (default, `--sleep-min/--sleep-max`) between videos, and 1-2 s between the metadata call and the subtitle/audio call of the same video.
- One subtitle language per video: metadata (`yt-dlp -J`) lists available tracks, then one download call requests exactly one key via `--sub-langs`.
- Retries with exponential backoff (HTTP 429 waits 60 s, 120 s, 240 s ... max 300 s). Transient failures retry up to 3 times.
- Blocked detection: "Sign in to confirm you're not a bot" / `LOGIN_REQUIRED` stops the run after 3 consecutive blocked videos (exit code 3); the run still saves catalog/listing updates. 5 consecutive other failures also stop the run, but only when another video/batch is about to be fetched: a streak that ends the candidate list or batch leaves the run complete (exit 0).
- Cap of 150 transcript attempts per backfill run (`--max-transcripts`, default 150) and 50 per daily monitor run. `--whisper` is opt-in; workflow default `whisper_max` is 0 (source `whisper` batches by audio time instead).
- Discovery (`scripts/youtube/discover.py`) uses the honest bot UA and 1.2 s spacing between YouTube requests, plain HTML/RSS only, no Apify/Supadata/TubeAlfred/savenow spend; see `docs/youtube-download-sources.md`.
- Free written sources for tracked channels: round 2 found 5 new free sources (6 feed/sitemap/Telegram entries) and stored 112 posts; the 2026-12-30 follow-up stored 1,856 more posts (full ChartMini 380 and 美投 1,213 sets; new ARK Invest 308 via Wayback, 投机实验室 18 via haowenji, 罗尼的图表 TradingView 17) and 9 channels stay blocked. Full 25-channel table with URLs/routes tried and exact results is in `docs/blog-sources-status.md`.
- `--upgrade-ytdlp-on-fail`: when extraction fails and a standalone `yt-dlp` binary is used, tries `yt-dlp -U` once and retries. yt-dlp is pinned to `2026.12.12` in `pyproject.toml`, `requirements.txt`, `src/youtube/constants.py` and the workflow caches.

### yt-dlp test (2026-12-28, Buffy cloud)

Earlier test in the day: yt-dlp 2026.12.12 fetched auto subtitles for a test video successfully, then got HTTP 429 on the 4th subtitle track in the same call. Conclusion: one language per video, throttle.

### Cloud IP block observed during the first backfill (2026-12-28, evening UTC)

From the Buffy cloud VM (egress 147.135.105.33), RSS feeds and flat channel listings work, but every watch/player request returns `LOGIN_REQUIRED: Sign in to confirm you're not a bot` (all yt-dlp player clients, `youtube-transcript-api`, and the direct watch page). That blocks metadata, subtitles and audio for now. The scripts detect this, stop after 3 blocked attempts, save what worked (RSS + listings), and exit with code 3. TubeAlfred was not available in this VM (no CLI, no key), so it was not used.

### GitHub Actions runner also blocked (2026-12-29, 00:06 UTC)

First manual dispatch of `youtube-backfill.yml` (`channel=all`, `months=12`, `max_transcripts=150`, run `52413949864`, runner on Azure `eastus2`): RSS seed and cached listings were reused, then the first metadata probe on each of the first 3 channels (XTrader猫姐美股, ARK Invest, Brooks Trading Course; last error on `92eb5353mSQ`) returned the same `Sign in to confirm you're not a bot` block. The run stopped after 3 blocked errors (exit code 3, which the workflow turns into a warning): 0 transcript attempts, 0 transcripts. The workflow still committed catalog + manifest (`7aa0927`). GitHub-hosted runners cannot fetch YouTube transcripts either; use a residential IP (Freebuff on the user's computer) or authenticated cookies / a transcript API key.

## Hosted YouTube APIs evaluated (2026-12-28)

| Option | Free allowance | Cost per transcript | Verdict |
| --- | --- | --- | --- |
| TubeAlfred (installed) | 50 credits/month | 1 credit | keep as-is, discovery + gaps |
| Manifold MCP | 250 credits/month, resets monthly | from 1 credit | best free fallback; needs user signup + API key |
| TranscriptAPI | 100 starter credits (expire in 90 days); free video info + latest-videos RSS | 1 credit | good paid option ($5/mo = 1,000 credits); free tier one-time only |
| HasData | 1,000 credits/month = ~100 calls | 10 credits per call | costly per call; 100 calls/month OK for discovery/comments only |
| BulkTranscripts, TranscriptFetch | ChatGPT/Claude apps | n/a | not usable from Buffy scripts; skip |
| anaisbetts/mcp-youtube | MIT, local, stdio MCP | free via yt-dlp | thin wrapper over yt-dlp; we call yt-dlp directly, so not needed |

Decision: yt-dlp direct is primary (free); TubeAlfred is wired in as the credit-safe transcript fallback (see the next section). If more capacity is needed, add Manifold as a second fallback with a user-provided key, or run the scripts from a residential machine (GitHub-hosted runners were also blocked; see the status section).

## Apify + Supadata main transcript path (credit-safe)

Why: yt-dlp is blocked from datacenter IPs (Buffy cloud VM and GitHub Actions both get `Sign in to confirm you're not a bot`). Apify's `johnvc/YoutubeTranscripts` actor runs on Apify infrastructure, returns transcripts plus full video metadata from the same cloud IPs, and its free plan covers about 1,800 successful transcripts per month. Supadata fills the one gap Apify reports for free: videos with captions turned off (AI-generated transcripts).

### Source order (`--source`)

- `auto` (default): yt-dlp first (probed once on the first upload yt-dlp would actually attempt; transcribed and captions-off rows are skipped by the probe); when the IP is blocked or rate-limited, the rest of the run switches to Apify batches (the batch scan restarts the probed channel from the top and fills batches round-robin across channels). Apify handles up to 100 ids per actor run and stores the metadata in the catalog. Permanent non-caption errors from Apify (e.g. `NoTranscriptFound`, catalog reason `no_transcript_found`) are terminal and never sent to Supadata.
- **Captions-off order is explicit:** (1) Apify captions/transcript batch first; (2) Supadata generate for `TranscriptsDisabled` ids when `--supadata-max-credits > 0`; (3) **savenow API MP3 + whisper first** when `--webdl-max-requests > 0` (uses `VIDEODOWNLOADAPI_KEY`; off for `source=whisper`, which uses the free proxy pool only); (4) **yt-dlp audio via the free proxy pool fallback** + whisper when savenow fails or is off (no key, no cost; active when whisper is on, `--proxy-max-tries` default 8, `--proxy-pool-size` default 120; pool file `data/youtube/proxy_pool.json`, cap 200 entries, auto-refresh when stale after 4 h); (5) whisper on whichever audio arrived, stored with `transcript_source: whisper`, `transcript_reason: generated_from_audio`. When neither webdl nor proxy is enabled, direct yt-dlp audio is the last option. TubeAlfred is off in `auto` while Apify is enabled.
- `apify`: Apify batches only (no yt-dlp probe), with the same Supadata fallback for `TranscriptsDisabled` ids.
- `supadata`: Supadata only, one video per request (needs catalog dates for the month window; no yt-dlp calls).
- `tubealfred`: extra option, TubeAlfred only (`--tubealfred-max-credits`, default 0 = off).
- `ytdlp`, `whisper`: unchanged, yt-dlp / whisper only.

### Apify (`src/youtube/apify.py`)

- Call: `POST https://api.apify.com/v2/acts/johnvc~YoutubeTranscripts/run-sync-get-dataset-items?token=$APIFY_TOKEN` (header `Authorization: Bearer $APIFY_TOKEN` also sent), body `{"youtube_url": ["https://www.youtube.com/watch?v=<id>", ...], "languages": ["zh-Hans", "zh-Hant", "zh", "en"]}`. Up to 100 URLs per actor run; larger batches are split into chunks of 100.
- Cost: $0.00276 per successful transcript (one "run" in the ledger). Error rows (`error: true`, `success: false`, e.g. `error_type: "TranscriptsDisabled"`) are not charged.
- Mapping: `non_timestamped` -> `text`, `timestamped` -> `segments` (`start`/`duration` in seconds -> `{"start", "end", "text"}`), `language_code` normalized (`zh-Hans`, `zh-Hant`, `en`), `is_generated`/`source_type` -> `transcript_source` `auto` or `manual`; same `TRANSCRIPT_FIELDS` row as yt-dlp/TubeAlfred. Metadata `title`, `description`, `channel_id`, `channel_name`, `video_duration_seconds`/`total_seconds`, `view_count`, `tags`, `was_live`, `upload_date` -> catalog fields (`view_count`, `tags`, `was_live` are catalog fields now).
- Error rows: `TranscriptsDisabled` -> result `no_captions` with catalog `transcript_status: unavailable`, `transcript_reason: no_captions` (the only Supadata candidate); other permanent errors -> `unavailable` with the snake_case error type as reason (e.g. `no_transcript_found`); transient errors (`IpBlocked`, `RequestBlocked`, ...) are not cached, the row stays failed and is retried on a later run. Members-only errors (message says `members-only` / `join this channel to get access`) are terminal `unavailable/members_only` (`route: null`): never retried, never counted as failed, and they do not extend the consecutive-failure streak.
- Cache: `data/youtube/apify_cache.jsonl` stores transcripts and no_captions rows keyed by `video_id`; a repeat run (or a rerun after a crash) reads the cache first and never pays twice. Cached transcripts are pruned once the catalog row is `ok`. Cached captions-off rows are replayed for free on later runs to retry Supadata (see below), so they are not sent to the actor again.
- Batch selection: up to 100 ids per actor call, collected round-robin across the active channels, capped by the remaining run and monthly budget; only ids missing from the cache are sent to the actor.
- Budget: `--apify-max-runs N` (default 0 = Apify off; hard cap on successful transcripts in this run), `--apify-monthly-cap` (default 1800) against `data/youtube/apify_usage.json`. The batch size is capped by the remaining run and monthly budget, so spend can never exceed the cap. Ledger fields per UTC month: `runs`, `transcripts`, `no_captions`, `errors`, `requests`, `batch_calls`, `invocations`.

### Supadata (`src/youtube/supadata.py`)

- Call: `GET https://api.supadata.ai/v1/transcript?url=<encoded watch URL>&text=true&mode=generate`, header `x-api-key: $SUPADATA_API_KEY`. Used only for videos Apify reports as `TranscriptsDisabled` (or `--source supadata`).
- Answers: HTTP 200 with `content` (text) + `lang`; HTTP 202 with `{"jobId": ...}` polled at `GET https://api.supadata.ai/v1/transcript/<jobId>` (status `queued`/`active` -> keep polling, `completed` -> content, `failed` -> error) with a bounded loop (default 2 s interval, 120 s timeout, max 45 polls; clear timeout message). HTTP 206 = transcript unavailable (recorded `unavailable`, reason `transcript_unavailable`, 1 credit).
- Cost: 2 credits per minute of generated transcript. Credits are taken from the `x-billable-requests` response header when present, else estimated as `max(1, ceil(2 * duration / 60))` (unknown duration = 30 credits reserve). The estimate is reserved against the budget before the request and settled with the actual credits after.
- Budget: `--supadata-max-credits N` (default 0 = Supadata off), `--supadata-monthly-cap` (default 100) against `data/youtube/supadata_usage.json`. 401/402/403 and quota 429 (`Plan usage limit was exceeded.` / `upgradeUrl`) stop Supadata for the rest of the run (planned stops keep exit code 0); 5xx/network errors retry with backoff. The free plan allows 1 request/second, so the client keeps at least 1.25 s between HTTP requests and retries rate-limit 429s (`details` mentions `rate limit`, no `upgradeUrl`) with backoff (`Retry-After` or 5 s, up to 3 retries); a rate-limit 429 during job polling just polls again on the next tick.
- When Supadata stops mid-run (budget, 429 limit, auth) only Supadata turns off for the rest of the run: Apify batches keep going and captions-off rows stay `pending` with `transcript_reason: no_captions`, so a later run replays the cached (free) Apify result and tries Supadata again. A Supadata answer of 206 / empty content is terminal (`transcript_reason: transcript_unavailable` / `empty_content`), and a Supadata error (timeout, failed job) marks the row `failed` for a later retry. A Supadata stop never ends the workflow run by itself (`--source supadata` excepted). While Supadata is stopped, or when the credits left this run cannot cover a video's estimate (2 credits per minute from the catalog duration), `pending/no_captions` rows are skipped as candidates (they do not use attempts as cache replays); the attempt budget goes to fetchable videos and the captions-off rows stay queued for a run where Supadata can pay for them again.
- Text cleanup before storing: strips the spaces Supadata puts between CJK characters, joins split Latin acronyms (`M AC D` -> `MACD`, `A I` -> `AI`) in CJK text/acronym runs, keeps normal English spacing and phrases such as `I AM A`. Segments: one segment `[{"start": 0, "end": duration, "text": cleaned}]`; `transcript_source: auto`.
- Correction: video `946sFU0XHCc` is captions-off and its Supadata text was a test, not a stored transcript; do not cite the old ~1,100-character example as stored data.
- In `auto`/`apify` mode Supadata only runs while Apify is enabled (it is the fallback for Apify `TranscriptsDisabled` ids); `--source supadata` works without Apify.

### Keys and workflow (`youtube-backfill.yml`)

- Secrets: `APIFY_TOKEN`, `SUPADATA_API_KEY`, `TUBEALFRED_API_KEY`, `VIDEODOWNLOADAPI_KEY`. A missing key logs a warning (`APIFY_TOKEN is not set; Apify skipped` / `SUPADATA_API_KEY is not set; Supadata skipped` / `VIDEODOWNLOADAPI_KEY is not set; webdl skipped`), disables that source and keeps exit code 0. Never print key values.
- Exact workflow inputs: `channel` (default `all`), `months` (default `12`), `max_transcripts` (default `150`), `source` (choice `auto`/`ytdlp`/`apify`/`supadata`/`tubealfred`/`whisper`, default `auto`), `apify_max_runs` (default `1800`), `supadata_max_credits` (default `50`), `tubealfred_max_credits` (default `0`), `webdl_max_requests` (default `0` = webdl off), `proxy_max_tries` (default `8`; 0 = proxy pool off), `proxy_pool_size` (default `120`), `whisper` (default `false`), `whisper_max` (default `0`), `whisper_max_audio_minutes` (default `90`), `whisper_max_wall_minutes` (default `30`; `0` = audio cap only), `resume` (default `true`). The free proxy pool needs no secret. The 4-hourly scheduled run uses `source=whisper`, `--resume`, `--whisper-max-audio-minutes 90`, `--whisper-max-wall-minutes 30`, `--webdl-max-requests 0` (savenow stays off), `--proxy-max-tries 8`, `--proxy-pool-size 120`. Data commits use `scripts/youtube/push_data_changes.py` (`src/youtube/push_data.py`): on every attempt it stashes, fetches and rebases on `origin/main`, commits the proxy pool separately from catalog/transcripts/queue/status/manifest, then pushes with jittered backoff.
- Planned budget stops (`apify_credits`, `supadata_credits`, `supadata_auth/limit/...`, `webdl_requests`) keep exit code 0 and print the reason in the summary. Exit code 3 stays as before (YouTube block / rate limit / failure streak) and the workflow turns it into a warning.
- Local: `APIFY_TOKEN=... SUPADATA_API_KEY=... uv run python scripts/youtube/backfill.py --source auto --apify-max-runs 1800 --supadata-max-credits 50`.

### Free proxy pool + yt-dlp audio (`src/youtube/proxy_pool.py`, fallback audio option)

- Why: yt-dlp direct is blocked from datacenter IPs, but yt-dlp through a free public HTTP proxy works from the cloud (owner live test 2026-12-29: `yt-dlp --proxy http://102.244.78.61:8086 --js-runtimes node -f "bestaudio[ext=m4a]/bestaudio"` gave a 2.6 MB m4a in 4 s for `946sFU0XHCc`). No key, no cost.
- Lists (in probe order, updated 2026-12-30, 16 sources): monosans HTTP (MIT), ALIILAPRO HTTP (MIT), roosterkid HTTPS (no licence file), NEW Vann-Dev YouTube-tested HTTP and HTTPS (no licence file), NEW TheSpeedX HTTP (no licence file), NEW iplocate HTTP (MIT), NEW ProxyHatCom HTTP (MIT), NEW mzyui working HTTP (MIT), NEW didsoft HTTP (CC-BY-4.0), NEW elliottophellia HTTP (WTFPL), NEW maximilianfeix HTTP (MIT), NEW ErcinDedeoglu HTTP (MIT), monosans SOCKS5 (MIT), proxifly HTTP (GPL-3.0), proxyscrape HTTP last (free API, repo MIT); each list is re-checked by its owner's GitHub Actions workflow or hourly cron. Licence notes live in `PROXY_SOURCE_LICENSES`, in the pool file `last_refresh.by_source.<name>.license`, and in the full table in `docs/youtube-download-sources.md`. Probe only the first `--proxy-pool-size` entries (default 120) per source with `GET https://www.youtube.com/watch?v=946sFU0XHCc`, 7 s timeout, 30 in parallel, HTTP 200 only, honest bot UA `youtube-credibility-bot/1.0 (+repo)`. TLS errors drop the proxy without crashing. `scripts/youtube/proxy_pool.py --refresh --verify-audio` uses a wider probe limit for the wide test.
- Audio check (one real try per watch-alive proxy): with `--verify-audio` (always on for the runner's pool), every proxy that passed the watch probe gets **one yt-dlp audio download try** for the 34 s public video `4a_80du_GCg` (`PROXY_AUDIO_TEST_VIDEO_ID`), 90 s timeout, 8 workers. The file must exist, be > 100 KB, have `ftyp`, and (with a known duration) match the expected duration. The result per proxy is stored in `last_refresh.audio_results[proxy]` (`ok`, `seconds`, `bytes`, `error`), `by_source.<name>.audio_capable` counts audio-capable proxies, and **only proxies that actually delivered audio stay in the pool** (`audio_verified: true`, `audio_verified_at`, `dropped_not_audio`). Audio-capable entries carry `audio_ok`, `audio_checked`, `audio_test_seconds`, `audio_test_bytes`, `audio_error`.
- Health record per proxy: `source`, `last_ok`, `last_checked`, `last_download`, `last_failed`, `successes`, `downloads`, `failures`, `consecutive_failures`, `last_error` plus the audio fields above. Usable = `last_ok` within 1 h, not benched for 1 h after a failed download, and no failed probe newer than `last_ok`. Dead after 3 consecutive failures or unchecked for more than 7 days; dropped on refresh. Pool keeps at most 200 entries.
- Refresh: stale after 4 h; a whisper run with the pool active re-probes automatically when stale with `verify_audio=True` (including existing pool entries outside the first `--proxy-pool-size` of every list); manual `python scripts/youtube/proxy_pool.py --refresh [--verify-audio]`. Saves `data/youtube/proxy_pool.json` with a `last_refresh` summary (`tested`, `worked`, `usable`, `by_source` with `tested`, `worked`, `audio_capable` and `license`, `kept`, `dropped_dead`, and with `--verify-audio` also `verify_audio`, `audio_video_id`, `audio_tested`, `audio_capable`, `audio_results`, `dropped_not_audio`). `_candidates_for_source` stops at the first `probe_limit` unique proxies (the 264k-line ErcinDedeoglu list no longer stalls).
- Try up to `--proxy-max-tries` (default 8) fresh proxies one by one: `yt-dlp --proxy <proxy> --js-runtimes node -f "bestaudio[ext=m4a]/bestaudio" --socket-timeout 30 --extractor-retries 0 --retries 3 --fragment-retries 2`, outer timeout 180 s per proxy. Each proxy gets the download try plus **one retry** before it is benched (the health record counts one failure per proxy, not per try) and the next proxy is tried; if no fresh proxy is usable the pool refreshes once. In `source=whisper`, a row becomes terminal `unavailable/audio_unavailable` with `route: null` only after all `--proxy-max-tries` proxies failed both tries; the last proxy error is stored per row in `transcript_error`. The wall-time batch cap is described in the next bullets.
- Verify each file: exists, > 100 KB, `ftyp` in the first bytes, duration within max(30 s, 15 %) of catalog duration (ffprobe). Bad file => drop proxy.
- Measured 2026-12-30 source probe (watch-page HTTP 200, honest bot UA, 7 s): ALIILAPRO HTTP 16/885 alive (1.8%), roosterkid HTTPS 3/150 (2.0%), TheSpeedX 11/1000 (1.1%), iplocate 4/1000 (0.4%), existing monosans HTTP 8/300 (2.7%), proxifly 1/300, vakhov/clarketm/proxy4parsing/hookzof 0/300, zloi returned 0 lines, jetkai/sunny 0/100; roosterkid HTTP and gfpcom 404. ALIILAPRO and roosterkid are the two new sources in the pool order. The saved pool refresh with all six sources (probe limit 120 each, 10:57:26Z) tested **862, worked 18, usable 16, kept 200/200**: monosans-http 2/120, aliilapro-http 5/120, roosterkid-https 1/120, monosans-socks5 0/120, proxifly 0/120, proxyscrape 0/120, pool-recheck 10/142; dropped dead 15, over cap 647. Audio-capability tests (75 s timeout, one 18.9-min video) found 4 working free proxies: iplocate `102.244.78.61:8080` (36.4 s), ALIILAPRO `5.83.158.235:8443` (13-20 s) and `179.49.115.201:8080` (47.7 s), TheSpeedX `49.150.48.234:8080` (63.6 s); 0 of 30 other watch-alive proxies worked, including roosterkid 0/4 and monosans 0/8. Verified downloads added health records for these 4 proxies. The concurrent scheduled run refreshed the old-source pool at 11:51:37Z (667 tested, 35 worked, 35 usable, 200/200 kept: monosans-http 8/120, monosans-socks5 0/120, proxifly-http 13/120, proxyscrape-http 7/120, pool-recheck 7/187; dropped dead 2, over cap 465) and found a fifth audio-capable proxy `102.244.78.61:8081` (4 downloads). The merged pool commit keeps 200 entries with 37 fresh usable proxies (top: `102.244.78.61:8081`, `102.244.78.61:8080`, `5.83.158.235:8443`, `49.150.48.234:8080`, `179.49.115.201:8080`).
- Measured as-is batch before the source change (two 285 s chunks, webdl off, 18 candidates): **2 videos got audio** through the free proxy pool (`oZKiAfWfQso` 18.9 min in 231.64 s with 4 attempts/3 failed; `D24jFFyBJCE` 19.03 min in 68.88 s with 1 attempt), **1 row failed** (`5kL2vTdHqk0`, 3 proxy failures in the second chunk and still retrying when it ended), 15 rows not reached; saved audio cache 0, other route 0; 37.93 audio min / 9.5 wall min = **3.99 audio min per wall min**. The old TODO reference batch was 1.2 audio min per wall min.
- Post-fix audio prefetch through the verified pool proxies cached **12 of 15** queue audio files (227.1 audio min, 257 MB): `102.244.78.61:8080` 6 files (23.7-51.3 s each), `5.83.158.235:8443` 4 files (13.3-29.0 s), 2 baseline files; 3 rows failed audio (`VXpXVLStBX4`, `epGwfERnvx0`, `3qYVKTvvDjY`). `whisper_batch.route_used` now records `cache` when saved audio is used (also `webdl`, `proxy`, `direct`, or combinations such as `webdl+proxy`), with `cache_transcripts` in the summary totals.
- Measured saved-audio batches (one video per background command, back-to-back, webdl off): **3 transcripts added** (`oZKiAfWfQso` 18.89 audio min, 6.52 wall min, 0.345x, 6,516 chars; `D24jFFyBJCE` 19.03 min, 5.83 wall min, 0.306x, 6,145 chars; `Gaz0j4idCZo` 19.87 min, 9.27 wall min, 0.466x, 6,718 chars), all route `cache`; total **57.79 audio min, 21.62 wall min, aggregate realtime 0.374x, 19,379 chars, queue 15 -> 12** (232.6 effective min left). Catalog, queue, status and transcript are saved after each transcript; savenow ledger unchanged (webdl off). The scheduled Actions run **52743963038** ran at the same time on latest main and transcribed 4 whisper rows (`oZKiAfWfQso`, `D24jFFyBJCE`, `Gaz0j4idCZo`, `5kL2vTdHqk0`) via the free proxy pool: **77.54 audio min, 18.35 wall min, realtime 0.237x, 25,845 chars, route proxy**. The merged push keeps the scheduled run's 4 remote transcript rows (our 3 local transcripts overlap the same IDs; remote rows kept); final main has **4 whisper transcripts added vs base, 12 pending `route: whisper` queue rows (232.6 effective min), 2 terminal `unavailable/no_captions` rows excluded, caption queue 0 pending**, catalog 1,559 rows / 886 transcripts.
- Batch window fix (2026-12-30): `backfill --source whisper` now takes `--whisper-max-wall-minutes` (CLI default 5 min; `0` = audio cap only) and `--whisper-realtime-factor` (default 0 = use the measured `realtime_factor` from `data/youtube/whisper_status.json`, fallback 0.3). The batch planner converts the wall window to an audio-minute cap (`window_seconds / realtime_factor`), caps it by `--whisper-max-audio-minutes`, never starts a row that alone would exceed the window (skip reason `wall_window_too_small`), and the loop re-checks elapsed wall time before each next row; `--resume` keeps the queue/transcript state so the next batch continues. Summary and `whisper_status.json` record `max_wall_minutes`, `realtime_factor_used`, `planned_audio_minutes`, `predicted_wall_minutes`. Audio downloads retry once per proxy before the proxy is benched or the row becomes terminal, with `transcript_error` stored per row. New tests cover wall-window sizing/resume, too-small window skip, runtime wall guard, per-proxy retry/health, and workflow inputs.
- Other free audio routes tested and rejected (2026-12-30): direct yt-dlp 0/14 player clients (`Sign in to confirm you're not a bot`; `web_music` video unavailable); 16 Piped and 8 Invidious endpoint checks 0 usable (403/410/500/502/521/DNS/TLS errors); 5 cobalt endpoints 0 usable (2 require a JWT, 3 unreachable/400).
- Blocked-row drain (2026-12-30, 18:28-19:10 UTC, 0 spend): at start the whisper queue was empty (scheduled runs cleared the 15 route-whisper rows between 13:37 and 14:34 UTC; whisper_status.json had queue_size 0), and **142 pending/failed catalog rows** stayed on the captions route (103 failed, 39 pending). They were handed to the whisper queue (`route: whisper`, `transcript_reason: captions_blocked`; 131 missing durations and 100 empty titles filled from the cached uploads listings), giving 142 queue rows / 2,442.2 effective audio minutes. Five local batches of one video each (`--source whisper --whisper --resume --proxy-max-tries 8 --proxy-pool-size 200 --webdl-max-requests 0 --whisper-max-wall-minutes 4 --whisper-max-videos 1`, each with a 275 s shell timeout so it fits one 5-minute command window; GitHub Actions checked first, no backfill run active) transcribed 5 rows through the new audio-verified pool, all `route_used: proxy`, all via `http://102.244.78.61:8080`. A sixth batch (`4BasIIbW8PI`, 319 s) hit two proxy failures and a 180 s proxy timeout and was cut at 275 s; the row stays in the queue. `whisper_status.json` holds the last completed batch (18:50:47Z).

| Measure | Before drain | After drain |
| --- | --- | --- |
| Rows blocked (pending/failed, not transcribed) | 142 (103 failed + 39 pending, `route: captions`; whisper queue 0) | 139: 137 handed-off rows left in the queue (103 failed + 34 pending, `route: whisper`) + 2 new RSS rows pending on the captions route |
| Audio minutes left (effective) | 2,442.2 min (40.7 h; 131 of 142 rows with known duration) | 2,423.4 min (40.4 h; queue 137 rows, 126 with known duration; the 2 new RSS rows have no duration yet) |
| Rows drained this run | — | 5 transcribed (18.73 audio min, 8.45 wall min, 5,728 chars) |
| Realtime factor used | — | plan 0.780x then 0.482x / 0.572x / 0.363x / 0.476x from whisper_status; last batch `realtime_factor_used` 0.476x, measured `realtime_factor` 0.420x; aggregate 0.451x |
| Route used | — | proxy (free proxy pool + yt-dlp → whisper; webdl off, 0 paid) |

- Drained rows (all `transcript_source: whisper`, `transcript_reason: generated_from_audio`, `route: null`): `iZiivxaHI9Q` (160 s, 892 chars), `Jf03Cuq0aFc` (162 s, 788), `YdXCZJMk8e0` (250 s, 1,292), `F2cbB9GuiDE` (256 s, 1,346), `lGCB0y0Ey60` (298 s, 1,410; one retry after a failed download try). Catalog 1,561 rows / 901 transcripts (108 whisper); manifest updated. `4BasIIbW8PI` and the other 136 queue rows stay blocked by the same free-proxy audio bottleneck: only 1 fresh audio-capable proxy was usable at 19:10 UTC, and captions stay blocked from the cloud IP (Apify free-tier limit resets 2027-01-01; Supadata 98/100 credits; webdl off).

### Blocked-row drain pass 2 (2026-12-30, 19:28-21:08 UTC, 0 spend)

Start: **137 queue rows / 2,423.4 effective audio minutes** and 1 fresh audio-capable proxy (19:10 UTC). The scheduled run **52823541118** (`youtube-backfill.yml`, 19:28:09-19:57:25Z, `--source whisper --whisper --resume --whisper-max-wall-minutes 30 --webdl-max-requests 0 --proxy-pool-size 120`) refreshed the pool with `verify_audio=True` at 19:31:29Z (1,719 tested / 61 worked / 15 audio-capable) and transcribed **10 rows** shortest-first (`MpjdN87SXpA` 323 s, `pjuSHz0boCE` 346, `SQGyDzL0r98` 349, `NLsyI2cRtwA` 375, `vYlHf31AOZ0` 377, `U-DzjsMDFWk` 382, `0365xQuG4ms` 394, `nodBXXufY1U` 394, `HQv_AZTG5_I` 395, `FtT0JAxuMbk` 400): 62.15 audio min, 28.02 wall min, 0.451x, 20,032 chars, route proxy.

After the scheduled run finished (GitHub Actions checked first, no other backfill active), local one-video batches (`--source whisper --whisper --resume --proxy-max-tries 8 --proxy-pool-size 120 --webdl-max-requests 0 --whisper-max-wall-minutes 4.5 --whisper-max-videos 1`, each with a 275 s shell timeout, webdl off) transcribed 5 more rows shortest-first:

| Batch | Video | Audio min | Wall min | Realtime | Chars | Proxy |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 1 | `8_4VQ6kkJ2U` (450 s) | 7.48 | 4.18 | 0.559x | 2,161 | `102.244.78.61:8080` |
| 2 | `N_XKcoWZ65k` (465 s) | 7.74 | 1.69 | 0.219x | 2,614 | `102.244.78.61:8080` |
| 3 | `6WdWO1engvw` (481 s) | 8.01 | 2.40 | 0.299x | 2,347 | `102.244.78.61:8080` |
| 4 | `uHH22TYd5Ks` (481 s) | 8.01 | 1.91 | 0.239x | 2,398 | `102.244.78.61:8080` |
| 5 | `lJu7P5YiVBY` (496 s) | 8.26 | 2.34 | 0.284x | 2,434 | `5.83.158.235:8443` |
| Total | 5 transcripts | **39.50** | **12.52** | **0.317x** | **11,954** | proxy |

Wide pool refreshes with `--verify-audio --probe-limit 400 --audio-workers 16 --audio-timeout 90` were run whenever usable audio-aware proxies fell to 0: 20:00:34Z **4,139 tested / 24 worked / 1 audio-capable** (`102.244.78.61:8080`); 20:14:33Z **4,152 / 28 / 3** (`102.244.78.61:8080`, `122.179.153.215:8080`, `38.226.243.129:8080`); 20:38:16Z **4,072 / 24 / 2** (`165.16.58.124:8080`, `5.83.158.235:8443`); 20:49:26Z **4,250 / 37 / 3** (`165.16.58.124:8080`, `102.244.78.61:8080`, `111.125.242.34:80`). Same 16 auto-tested GitHub sources, no new source added.

Proxy lifetime: `102.244.78.61:8080` delivered batches 1-4, failed once on `lJu7P5YiVBY`, was benched 1 h, re-appeared in the 20:49:26Z refresh and delivered `doz72-I2LKM` audio; `122.179.153.215:8080` delivered `lJu7P5YiVBY` audio (cut at 275 s during transcription) and failed its next try; `5.83.158.235:8443` delivered `lJu7P5YiVBY` after the 20:38 refresh and failed `doz72-I2LKM`; `165.16.58.124:8080` failed `doz72-I2LKM` after passing the audio test. A proxy that already delivered a full audio file now gets one try per video: on failure it is recorded, benched and the next proxy is tried (batch 5 and the `doz72-I2LKM` download both switched proxy after one failed try). `doz72-I2LKM` (538 s, 8.97 audio min) has verified audio cached at the top of `data/youtube/audio_cache/` but whisper transcription did not finish inside 275 s (two cuts); its row stays queued and the cache was removed before commit.

Code changes this pass: usable proxies rank by successful audio downloads (`downloads`) first so working proxies are reused before untested ones; proven proxies get one try per video; the whisper queue sorts by clipped effective audio seconds; captions_blocked rows stay queued when the pool yields no audio or all tries fail (two rows wrongly marked terminal were restored); a verified proxy audio file is moved to the top of its audio_cache folder so an interrupted transcription resumes from cache. Tests: `tests/youtube/test_proxy_pool.py` (download ranking, proven proxy single try), `tests/youtube/test_report.py` (clipped effective order), `tests/youtube/test_proxy.py` (captions_blocked row stays queued).

| Measure | Before pass | After pass |
| --- | --- | --- |
| Rows blocked (pending/failed, not transcribed) | 137 queue rows (`route: whisper`, `captions_blocked`) | 121 queue rows (all `route: whisper`, `captions_blocked`) |
| Audio minutes left (effective) | 2,423.4 min | 2,316.3 min |
| Rows drained this pass | — | 15 (10 scheduled + 5 local; 101.65 audio min, 40.54 wall min, 31,986 chars) |
| Realtime factor used | — | 0.451x scheduled batch; local 0.559x / 0.219x / 0.299x / 0.239x / 0.284x; aggregate 0.399x; planned 0.42x, 0.30x, 0.284x, 0.219x |
| Route used | — | proxy (free proxy pool + yt-dlp → whisper; webdl off, 0 paid) |

- Catalog 1,562 rows / 916 transcripts (123 whisper); manifest and `data/youtube/whisper_status.json` current (updated_at 21:07:54Z, queue_size 121, remaining_effective_minutes 2,316.3). `data/youtube/proxy_pool.json` holds the 20:49:26Z audio-verified refresh: 3 audio-capable entries kept (`165.16.58.124:8080` benched by `doz72-I2LKM`, `102.244.78.61:8080` usable after delivering `doz72-I2LKM`, `111.125.242.34:80` usable and untested); 2 usable at the end. Remaining block: free-proxy yield (one proxy delivers 1-2 videos, then dies within minutes; only 20-37 watch-alive proxies per 4,000+ list entries and 1-3 audio-capable per wide refresh). Captions stay blocked from the cloud IP (Apify free-tier limit resets 2027-01-01; Supadata 98/100 credits; webdl off).
- Priority: used after savenow when `--webdl-max-requests > 0` and savenow fails, and used first when webdl is off (default 0). Enabling webdl also activates whisper; the pool is active whenever whisper is active on a whisper-capable source (`auto`, `apify`, `whisper`). The pool stays capped at 200 entries with its health records.
- Security: free proxies can read and change traffic. Use them only for public video fetch; never send logins, keys or payment data through them. The savenow API key is never sent through a proxy.
- Tests: `tests/youtube/test_proxy_pool.py` (health counters, 200 cap, dead/stale drop, bench and freshness, re-check existing, saved-pool reuse, scheduled re-probe, download health, list parsing) and `tests/youtube/test_proxy.py` (probe filter, SSL self-signed drop, size/ftyp/duration checks, max tries, savenow-first order with proxy fallback).

### Blocked-row drain pass 3 (2026-12-31, 03:03-04:25 UTC, 0 spend)

Start: **113 blocked rows / 2,240.5 effective audio minutes** (all `route: whisper`, `captions_blocked`), catalog 1,562 rows / 924 transcripts (131 whisper). No paid spend, no keys, webdl off, no Apify or Supadata calls.

New proxy sources (added first in `PROXY_SOURCES`, the existing 16 sources kept in place; details in `docs/youtube-download-sources.md`): `solproxy/sol-free-proxy-list` `mobile.txt` / `residential.txt` / `datacenter.txt` (mobile-carrier, home-ISP and hosting labels; README: each proxy passed a live HTTPS test on solproxy.net, list refreshed **every minute**, sorted fastest first; no licence file, public list, link only) and `proxmint/free-proxy-list` `proxies/all.txt` (http/https/socks4/socks5 with scheme; re-validated **every 30 minutes** by a real HTTP request through it to their own echo endpoint; CC-BY-4.0 with attribution). Every source has a note in `PROXY_SOURCE_LICENSES` (source and test frequency), also stored in the pool file `last_refresh.by_source.<name>.license`. The JSON mirrors (`proxies.json`, `all.json`) hold the same entries and are not fetched separately.

Wide `--verify-audio --probe-limit 400 --audio-workers 16 --audio-timeout 90` refreshes with all 20 sources, each run when usable audio-aware proxies fell to 0. Per-source values are tested / watch-alive / audio-capable:

| Refresh (UTC) | Tested | Watch-alive | Audio-capable | solproxy mobile | solproxy residential | proxmint all | solproxy datacenter | Old 16 sources | Kept proxies (source) |
| --- | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- |
| 03:11:11Z | 5,293 | 40 | 5 | 21 / 1 / 1 | 185 / 2 / 0 | 400 / 5 / 0 | 400 / 1 / 1 | 4,287 / 31 / 3 | `122.187.52.182:8080` (solproxy-mobile), `31.57.228.100:8080` (solproxy-datacenter), `179.49.115.201:8080` (monosans-http), `144.79.95.211:8080` (mzyui-working-http), `34.101.229.7:80` (proxyscrape-http) |
| 04:08:07Z | 5,315 | 59 | 5 | 21 / 2 / 0 | 152 / 1 / 1 | 400 / 5 / 0 | 400 / 0 / 0 | 4,340 / 50 / 3 (+ 1 pool-recheck audio: `31.57.228.100:8080`) | `31.57.228.100:8080` (solproxy-datacenter, recheck, downloads 4), `179.49.115.201:8080` (aliilapro-http), `202.57.2.19:443` (solproxy-residential), `102.0.36.148:8080` (monosans-http), `185.200.38.201:8080` (ercin-http) |

New-source totals: 03:11:11Z 1,006 tested / 9 watch-alive / 2 audio-capable; 04:08:07Z 973 / 8 / 1. Old-source numbers include the pool-recheck row in tested/watch-alive; its audio-capable proxy is the old solproxy-datacenter entry `31.57.228.100:8080`. Per-proxy audio try results are in the pool file `last_refresh.audio_results`.

freeapi.pro/transcribe (keyless; tested 03:04-03:10 UTC on 3 blocked queue rows `1QVRfxziw1I`, `a_YWF3hWDCg`, `1WT2BJgjU54`): YouTube-link route (`{"youtube": URL}`) returned **HTTP 502** `error code: 502` in 1.0 s / 2.08 s / 1.57 s on the cloud VM and 2.09 s / 1.43 s / 1.40 s on a GitHub Actions runner (run `52891662047`); audio data-URL route returned **HTTP 401** `{"error": "All backup keys were rejected."}` for the 9,195,112-byte m4a of `1QVRfxziw1I`, a 12 s mp3 clip and a 1 s WAV from the runner (1.9-8.0 s). The same failure appears from the cloud VM and the GitHub Actions runner, so the service is failing, not the IP. Not wired in (no code, no daily cap); `data/youtube/freeapi_probe.json` keeps the runner record. Full detail in `docs/youtube-download-sources.md`.

Drain: local one-video batches (`--source whisper --whisper --resume --proxy-max-tries 8 --proxy-pool-size 120 --webdl-max-requests 0 --whisper-max-wall-minutes 4.5 --whisper-max-videos 1`), each inside a 275 s shell timeout, GitHub Actions checked idle first (no backfill active), webdl off, no paid calls. From batch 9, each batch used `--channel <id>` of the shortest queued row to avoid RSS 503 retries of the other channels. 15 batches:

| Batch | Video | Duration | Result | Audio min | Wall min | Realtime | Chars | Audio proxy |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | --- |
| 1-2 | `1QVRfxziw1I` | 569 s | terminal `unavailable/no_speech` (whisper 0 chars, silent chart example; audio cached and reused) | 9.5 | 1.0 | — | 0 | `122.187.52.182:8080` |
| 3-4 | `a_YWF3hWDCg` | 614 s | transcript (Swing Trading and Coffee, en) | 10.2 | 1.0 | 0.094x | 8,801 | `122.187.52.182:8080` |
| 5-9 | `1WT2BJgjU54` | 619 s | transcript (投机实验室, zh-Hans) | 10.3 | 1.5 | 0.149x | 3,569 | `31.57.228.100:8080` |
| 10 | `bF2IR82aD9I` | 621 s | transcript (Data Trader, en) | 10.3 | 1.4 | 0.137x | 11,464 | `31.57.228.100:8080` |
| 11-12 | `wbhudlPUNy4` | 632 s | transcript (Data Trader, en) | 10.5 | 1.3 | 0.120x | 10,575 | `31.57.228.100:8080` |
| 13 | `EGrErRRVBgg` | 649 s | transcript (罗尼交易指南, zh-Hans) | 10.8 | 1.5 | 0.139x | 3,036 | `31.57.228.100:8080` |
| 14 | `AFv2XSw4bpk` | 658 s | transcript (Swing Trading and Coffee, en) | 10.9 | 1.4 | 0.129x | 9,108 | `31.57.228.100:8080` |
| 15 | `38-431ysWik` | 659 s | transcript (The Inner Circle Trader, en) | 11.0 | 1.2 | 0.111x | 8,808 | `31.57.228.100:8080` |
| Total | 7 transcripts + 1 silent row | — | 8 rows left the queue | **74.0** | **9.3** | **0.126x** | **55,361** | 6 solproxy-datacenter + 1 solproxy-mobile |

Proxy life: `122.187.52.182:8080` (solproxy-mobile) delivered `1QVRfxziw1I` and `a_YWF3hWDCg` audio, failed `1WT2BJgjU54` (180 s) and was benched; old-source `144.79.95.211:8080`, `179.49.115.201:8080` and `34.101.229.7:80` failed `1WT2BJgjU54` / `wbhudlPUNy4` after passing the audio test and were benched (0 transcripts this pass); `31.57.228.100:8080` (solproxy-datacenter) delivered 6 transcripts (`1WT2BJgjU54`, `bF2IR82aD9I`, `wbhudlPUNy4`, `EGrErRRVBgg`, `AFv2XSw4bpk`, `38-431ysWik`), failed once on `wbhudlPUNy4`, was re-tested at 04:08:07Z and kept delivering. `wbhudlPUNy4` first failed with no working proxy at batch 11 (pool 0 usable) and succeeded after the second refresh.

Code changes this pass: new proxy sources with licence/test-frequency notes and tests; whisper empty result after real audio now marks the row terminal `unavailable/no_speech`, removes the audio cache and lets it leave the queue (otherwise `1QVRfxziw1I` would stay at the queue head and be retried every batch). Tests: `tests/youtube/test_proxy.py` (new source URLs, licence and frequency notes) and `tests/youtube/test_proxy_pool.py`.

| Measure | Before pass | After pass |
| --- | --- | --- |
| Rows blocked (queue) | 113 queue rows (`route: whisper`, `captions_blocked`) | 105 queue rows (all `route: whisper`, `captions_blocked`) |
| Audio minutes left (effective) | 2,240.5 min | 2,156.8 min |
| Rows attempted | — | 8 distinct rows in 15 one-video batches |
| Rows drained | — | 7 transcripts + 1 terminal `no_speech` (8 rows left the queue; 74.0 audio min, 9.3 wall min, 0.126x, 55,361 chars) |
| Route used | — | proxy (free proxy pool + yt-dlp -> whisper; all 7 audio downloads via new-source proxies; webdl off, 0 paid) |

- Catalog 1,564 rows / 931 transcripts (138 whisper); manifest and `data/youtube/whisper_status.json` current (updated_at 04:25:01Z, queue_size 105, remaining_effective_minutes 2,156.8). `data/youtube/proxy_pool.json` holds the 04:08:07Z audio-verified refresh: 5 audio-capable entries, all fresh (`31.57.228.100:8080` downloads 4, `179.49.115.201:8080` downloads 2, three entries downloads 1). Two new RSS rows arrived during the run (1,562 -> 1,564 catalog rows).
- Proxy-type verdict: the residential/mobile label is **not** the main blocker. New lists gave 2 of 5 audio-capable at 03:11:11Z (mobile + datacenter) and 1 of 5 fresh plus 1 recheck (residential + datacenter) at 04:08:07Z; residential itself gave 0 then 1. All 7 transcripts used new-source proxies, so the new sources help, but every proxy still fails after a few videos and a wide refresh yields only ~5 audio-capable proxies per 5,000+ probes. The cap remains free-proxy lifetime and yield, not the proxy type label.
- Temp probe and push workflows removed; `data/youtube/freeapi_probe.json` is the only retained probe record.

### Proxy audio yield, scored pool and drain rerun (2026-12-31, 0 spend)

Baseline from the last five scheduled whisper drain runs (run logs and `whisper_status.json` in git history). Proxy tries = successful audio downloads (`[proxy] ok`) + failed proxy tries (`[proxy:failed]`); effective minutes gained = drop in `remaining_effective_minutes` across the run.

| Run (UTC) | Videos done | Audio min | Effective min gained | Proxy tries | Successes | Failures by reason |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 52765549151 (2026-12-30 14:11Z) | 3 | 74.7 | 74.7 | 3 | 3 | 0 |
| 52767283024 (14:34Z) | 1 | 27.0 | 27.0 | 34 | 1 | 30 masked player API, 3 interrupted download |
| 52823541118 (19:57Z) | 10 | 62.2 | 67.6 | 15 | 10 | 5 masked player API |
| 52875234685 (2026-12-31 01:29Z) | 8 | 85.2 | 75.8 | 9 | 9 | 0 (1 silent row, 9.5 min, stayed queued) |
| 52962963288 (12:48Z) | 6 | 70.3 | 70.4 | 16 | 6 | 10 masked player API |
| **Mean** | **5.6** | **63.9** | **63.1** | **15.4** | **5.8** | 48 failed tries; try success **29/77 = 37.7%** |

Old code kept the last stdout line, so the stored logs record **0 explicit 403, 0 age-restricted, 0 no audio stream and 0 slow download** failures; 45 failures were masked as `Downloading visionos/initial data player API JSON` (proxy dead or bot check, unknown) and 3 as `[download] Destination:` (download interrupted). The new `classify_error_reason` extracts the real stderr `ERROR:` line and labels `proxy_dead`, `bot_blocked`, `http_403`, `age_restricted`, `no_audio_stream`, `members_only`, `rate_limited`, `slow_download`, `video_unavailable` or `other`.

Scored pool and short check: 9 more auto-tested public lists were added to `PROXY_SOURCES` (29 total: stormsia, proxy-monster, hproxy, vmheaven, bond2bill, proxygenerator Stable/MostStable, thordata top-http, proxyscrape socks5; licence and test-frequency notes in `src/youtube/constants.py` and `docs/youtube-download-sources.md`). The committed refresh (2026-12-31T14:25:05Z, probe limit 120, 7 s watch probe, 25 s audio try on `4a_80du_GCg`, 16 workers) tested **2,979 proxies, 4 reached YouTube, 1 delivered audio**; audio failure reasons: **bot_blocked 2, slow_download 1**. Wide refreshes in the same hour gave 2,982/37/2 at 13:49:42Z, 7,913/16/1 at 13:58:59Z and 7,567/15/0 at 14:21:10Z: about **1 audio-capable proxy per 3,000 tested**. `scripts/youtube/check_proxy_pool.py` checks each saved pool proxy once at 25 s (8 workers default), keeps working proxies, drops failed ones unless `--keep-failed`, writes `last_check` and prints JSON; a successful check clears `last_failed` so the proxy leaves the one-hour bench. The saved pool keeps the working proxy `http://102.244.78.61:8080` (solproxy-mobile, score 84.98, 4 downloads; check 12.26 s at 15:32:40Z) and a backup entry `http://103.195.65.199:8080` (solproxy-residential, 5 downloads, failed 25 s check at 14:19:36Z, `audio_ok: false`, benched). Scores are 0-100 from reliability 40, proven downloads 25, audio speed 15 and recency 20, minus failure penalties; stored in `score`, sorted high to low and stamped with `scored_at`.

Drain code: every proxy gets one retry on a fresh connection/workdir before it is dropped; proxies rotate per video in score order; a row's download deadline comes from the batch wall cap so one slow proxy cannot eat the run (the 90 min audio and 30 min wall caps stay); terminal `members_only` and `age_restricted` errors mark captions_blocked rows `unavailable` with that reason; tests cover retry, rotation, wall guard, error text extraction, classification, scoring, check script and bench clearing.

Free fallbacks tried (none worked, none wired): 7 direct yt-dlp player clients (`tv_embedded`, `android_vr`, `ios`, `web_embedded`, `mweb`, `web_safari`, `tv_simply`) 0/7, all `Sign in to confirm you're not a bot`; 18 Piped/Invidious endpoints 0/18 usable (401/403/410/500/521/timeouts/bot check). Alternate-client checks on queue rows: `RbveGHH6h7s` members-only, `3qYVKTvvDjY` premieres in 17 hours, `epGwfERnvx0` timed out at 30 s through a proxy.

Drain rerun (local one-video batches, `--whisper-max-wall-minutes 8 --whisper-max-videos 1`, webdl off, 0 paid):

| Run (UTC) | Video | Result | Audio min | Effective min gained | Wall min | Realtime | Proxy |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 14:05 | `RbveGHH6h7s` | terminal `unavailable/members_only` | 0.0 | 11.6 (terminal row removed) | 0.2 | — | `103.195.65.199:8080` (video-level stop) |
| 14:05 | `tduXCtjLxMI` | transcript, 3,620 chars | 12.5 | 12.5 | 2.0 | 0.161x | `103.195.65.199:8080` |
| 14:07 | `T1FHIQjgGnU` | transcript, 3,902 chars | 12.5 | 12.6 | 2.5 | 0.196x | `103.195.65.199:8080` (HTTP 403, retry succeeded) |
| 14:10 | `edoxODS5ykc` | skipped, `audio_routes_failed` | 0.0 | 0.0 | 2.5 | — | `103.195.65.199:8080` (90 s timeout then 403; benched, row queued) |
| 15:34 | `edoxODS5ykc` | transcript, 3,656 chars | 12.6 | 12.6 | 1.7 | 0.136x | `102.244.78.61:8080` |

Before: last five scheduled runs averaged **5.6 videos**, **63.9 audio min**, **63.1 effective min gained** per run, with 37.7% proxy-try success. After: these local batches were capped at one video and 8 min wall, so totals per run are not directly comparable; they delivered 3 transcripts in 5 completed batches (0.6 videos and 7.5 audio min per batch, 3/5 rows transcribed = 60%), and proxy tries succeeded **3/7 (42.9%; 3/6 = 50% excluding the permanent members-only stop)**. The final one-video drain with `102.244.78.61:8080` did **1 video (`edoxODS5ykc`), 12.6 audio min and 12.6 effective min gained**, queue 96 -> 95 and remaining effective minutes 2,049.7 -> 2,037.1. One batch at 14:13 was cut while the runner started a full refresh because a successful check did not clear the bench mark; fixed in `check_pool` and `mark_ok` with a test.

### webdl + whisper (`src/youtube/webdl.py`, first audio option when enabled)

- Discovery (new): `scripts/youtube/discover.py` + `src/youtube/discovery.py` find trading creators from YouTube channel/video search, related channels, RSS/channel pages, blog/Substack feeds and bio X links. It writes `discovery.json`, `x_accounts.yaml` and merges top candidates into `candidates.yaml` with a `source` field (candidate only; no promotion into `channels.yaml`). One live run found 186 new channels, enriched 36, ranked 36, and added 17 candidates (33 total); X list 19 accounts; 0 budget spend (Apify 699/1800, Supadata 98/100, TubeAlfred 0/50, savenow 83/500 unchanged). Captions on live pages were `null` (bot check) and are reported as unknown. See `docs/youtube-download-sources.md`.

- Call: `GET https://p.savenow.to/api/v2/download?format=mp3&url=<encoded watch URL>&apikey=$VIDEODOWNLOADAPI_KEY` (loader.to / y2down.cc backend). Start JSON: `success`, `id`, `progress_url`, `title`, `info.image`, sometimes `download_url`. Not ready: `GET <progress_url>` returns `progress` (0..1000), `success`, `text`, `download_url` at the end. `fetch_audio` polls every 2 s with a 180 s timeout; `fetch_audio_file` writes the mp3 to a temp file. Only `mp3` and `360` are supported. Tested 2026-12-29 with `946sFU0XHCc` (captions off): MP3 ready at once.
- Cost/limits: free key = 25 requests on the account, then pay-as-you-go (crypto only). `--webdl-max-requests N` (default 0 = off), `--webdl-monthly-cap` (default 25), ledger `data/youtube/webdl_usage.json` with each call (`timestamp`, `video_id`, `format`, `title`, `success`). Clean errors: 401 auth, 402 credits, 429 limit, 5xx server, `success: false` failed. Auth/credits/limit stop the source for the run; reaching the run/monthly cap is a planned stop (`stop_kind: webdl_requests`, exit 0).
- Handoff: runs after Apify captions and Supadata generate could not produce a transcript (Supadata capped/out of budget/stopped/off). When `--webdl-max-requests > 0`, savenow is the first audio route; the free proxy pool + yt-dlp is the fallback when savenow fails. Audio is transcribed by `whisper.py`; the stored row gets `transcript_source: whisper`, `transcript_reason: generated_from_audio`. Enabling webdl also activates whisper (capped by `--whisper-max`). The tail handoff moved the 15 pending `route: whisper` rows into the whisper queue with `route` and `transcript_reason` (`no_captions`); the 3 terminal `unavailable/no_captions` rows stay out, so the caption queue has 0 pending rows.

## TubeAlfred transcript fallback (credit-safe)

Why: yt-dlp is blocked from datacenter IPs (the Buffy cloud VM and GitHub Actions both get `Sign in to confirm you're not a bot`), but TubeAlfred is a read-only YouTube REST API that returns transcripts from the same cloud IPs (tested 2026-12-29: video `XGprSA41GNA` came back with the full Chinese transcript on the first try).

- Endpoint: `GET https://api.tubealfred.com/v1/youtube/video/{video_id}/transcript/fast`, header `Authorization: Bearer $TUBEALFRED_API_KEY` (env var `TUBEALFRED_API_KEY`; in Actions from `secrets.TUBEALFRED_API_KEY`). Code: `src/youtube/tubealfred.py`.
- Cost: 1 credit per available transcript; unavailable transcripts (no captions) cost 0 credits. Free plan: 50 credits per month (starter credits expire after 14 days; the allowance resets on the signup anniversary). Creator plan: $5/month for 3,500 credits. Do not use it in bulk on the free plan.
- Mapping: segments become `{"start", "end", "text"}` in seconds, `transcript_only_text` becomes `text`, `language_code` is normalized (`zh-Hans`, `zh-Hant`, `en`); `is_auto_generated` sets `transcript_source` to `auto` or `manual`, so catalog, storage and the Parquet export need no changes. `availability.status: unavailable` with reason `no_captions` is recorded as `transcript_status: unavailable` + `transcript_reason: no_captions`: terminal, so no request is spent on that video again.
- Credit safety:
  - `--tubealfred-max-credits N` (default 0 = off): hard stop when the credits spent in this run reach N.
  - `--tubealfred-monthly-cap` (default 50): monthly cap read from the ledger `data/youtube/tubealfred_usage.json` (credits spent per UTC calendar month, updated after each run). Repeated workflow or local runs cannot overspend the monthly allowance.
  - A missing `TUBEALFRED_API_KEY` or N=0 skips the source with a clear warning; the job does not fail.
  - The run summary prints the exact credit numbers: spent this run / run cap, spent this month / monthly cap, remaining.
- Sources: `--source tubealfred` runs TubeAlfred only (no yt-dlp metadata/subtitle calls; uploads without a catalog date pause that channel's scan). `auto` uses Apify (plus Supadata for `TranscriptsDisabled`) as the fallback while Apify is enabled, so TubeAlfred in `auto` only applies when `--apify-max-runs` is 0. 401/403/402 disable TubeAlfred for the rest of the run; 429/5xx retry with backoff and then fail the request (failed requests are free).

Switch it on:

1. Save `TUBEALFRED_API_KEY` in GitHub: Settings → Secrets and variables → Actions → New repository secret.
2. GitHub UI: Actions → "YouTube backfill (manual)" → Run workflow with `source=tubealfred`, `tubealfred_max_credits=50` (other inputs default: `channel=all`, `months=12`, `max_transcripts=150`).
3. Local: `TUBEALFRED_API_KEY=... uv run python scripts/youtube/backfill.py --source tubealfred --tubealfred-max-credits 50`.
   One video: `TUBEALFRED_API_KEY=... uv run python scripts/youtube/fetch_transcripts.py --video-id XGprSA41GNA --channel <channel> --source tubealfred --tubealfred-max-credits 1`.

## How to run

Local (uv):

```sh
uv sync
uv run python scripts/youtube/channels.py                  # list tracked channels
uv run python scripts/youtube/rss.py --new-only            # latest uploads not in catalog (free)
uv run python scripts/youtube/monitor.py --fetch           # daily monitor: RSS + transcripts for new/pending videos
uv run python scripts/youtube/list_uploads.py --channel "ARK Invest" --months 12 --max-list 500
uv run python scripts/youtube/backfill.py --months 12 --max-transcripts 150 --max-list 500
uv run python scripts/youtube/backfill.py --channel "罗尼交易指南" --months 12 --max-transcripts 50
uv run python scripts/youtube/backfill.py --months 12 --whisper --whisper-max 5   # opt-in audio fallback
APIFY_TOKEN=... SUPADATA_API_KEY=... uv run python scripts/youtube/backfill.py --source auto --apify-max-runs 1800 --supadata-max-credits 50
APIFY_TOKEN=... uv run python scripts/youtube/fetch_transcripts.py --video-id <id> --channel <name> --source apify --apify-max-runs 10
SUPADATA_API_KEY=... uv run python scripts/youtube/fetch_transcripts.py --video-id <id> --channel <name> --source supadata --supadata-max-credits 30
uv run python scripts/youtube/backfill.py --source tubealfred --tubealfred-max-credits 50  # needs TUBEALFRED_API_KEY
uv run python scripts/youtube/fetch_transcripts.py --video-id <id> --channel all
uv run python scripts/youtube/status.py                    # counts per channel + last run
uv run python scripts/youtube/export_parquet.py            # data/youtube/parquet/transcripts.parquet (zstd 17)
uv run pytest                                              # all tests, no network
```

The same commands work through the installed CLI: `uv run youtube-extract <command> ...` (`channels`, `rss`, `list-uploads`, `monitor`, `fetch`, `backfill`, `export`, `status`, `check-ytdlp`). Transcript source flags on `fetch`/`backfill`/`monitor`: `--source auto|ytdlp|apify|supadata|tubealfred|whisper`, `--apify-max-runs` (default 0), `--apify-monthly-cap` (default 1800), `--supadata-max-credits` (default 0), `--supadata-monthly-cap` (default 100), `--tubealfred-max-credits` (default 0), `--tubealfred-monthly-cap` (default 50).

Pip/venv alternative: `pip install -r requirements.txt` and set `PYTHONPATH=src` (the wrapper scripts already add `src/`).

Exit codes: `0` = done (individual video failures are counted in the summary; planned budget stops such as Apify/Supadata/TubeAlfred caps also stay 0), `3` = stopped early by YouTube block / HTTP 429 / consecutive failures (data saved), `1` = fatal error.

### GitHub Actions

- `.github/workflows/youtube-daily.yml`: cron `0 6 * * *` (06:00 UTC) + `workflow_dispatch` (inputs `max_transcripts`, `whisper`, `whisper_max`). Runs `monitor.py --fetch`, uploads the log artifact, commits `data/youtube/` changes with `GITHUB_TOKEN`. Exit 3 from a YouTube block becomes a workflow warning.
- `.github/workflows/youtube-backfill.yml`: manual `workflow_dispatch` with inputs `channel` (default `all`), `months` (default `12`), `max_transcripts` (default `150`), `source` (`auto`/`ytdlp`/`apify`/`supadata`/`tubealfred`/`whisper`, default `auto`), `apify_max_runs` (default `1800`), `supadata_max_credits` (default `50`), `tubealfred_max_credits` (default `0` = TubeAlfred off), `webdl_max_requests` (default `0`), `webdl_monthly_cap` (default `500`), `proxy_max_tries` (default `8`), `proxy_pool_size` (default `120`), `whisper` (default `false`), `whisper_max` (default `0`), `whisper_max_audio_minutes` (default `90`), `whisper_max_wall_minutes` (default `30`), `resume` (default `true`). Runs `backfill.py --upgrade-ytdlp-on-fail --apify-max-runs ... --supadata-max-credits ...`; the 4-hourly schedule runs one 90-minute whisper audio batch with `--resume`, `--whisper-max-wall-minutes 30`, `--webdl-max-requests 0` and the free proxy pool. The commit step uses `scripts/youtube/push_data_changes.py` (fetch + rebase + separate proxy pool commit + jittered retry). Keys are read from `secrets.APIFY_TOKEN`, `secrets.SUPADATA_API_KEY`, `secrets.TUBEALFRED_API_KEY` and `secrets.VIDEODOWNLOADAPI_KEY`; if a secret is missing, that source is skipped with a clear warning and the job does not fail.
- Both workflows run 1 job, use `astral-sh/setup-uv` with uv-managed Python 3.12, `actions/cache` for the pinned yt-dlp binary (`~/.cache/yt-dlp/yt-dlp`, key `yt-dlp-<os>-2026.12.12`), the uv cache and (backfill) the whisper model cache. They share the concurrency group `youtube-pipeline` (`cancel-in-progress: false`), so the YouTube pipeline never runs in parallel with itself and total parallel jobs stay <= 8.

To continue a partially finished backfill: dispatch `youtube-backfill.yml` again (or rerun `backfill.py`). RSS + cached listings are reused; only `pending`/`failed` videos are attempted, up to `max_transcripts` per run. Catalog `pending`/`failed` rows that are not in the channel's uploads listing (for example RSS-only ids) are fetched first by video id through the same Apify batch call; `scripts/youtube/fetch_transcripts.py --from-file <ids> --source apify` does a one-off by-video-id fetch through the same call. To cover more uploads per channel than the latest 500, pass `--max-list 0` (all uploads; slower).

## Pipeline stages

1. **Channel registry** (`data/youtube/channels.yaml`): 11 seed channels with channel_id, handle, language, kind.
2. **Backfill (repeatable):** RSS seed -> flat playlist listing per channel (cached) -> round-robin metadata/date filter -> transcript fetch, 150 attempts per run. Saves JSONL + catalog + manifest. Optional Parquet export (zstd 17).
3. **Daily monitor (GitHub Actions cron, 06:00 UTC):** read RSS for every channel (free, fast), compare with catalog, fetch transcripts for new (and still pending) videos, commit new rows + manifest.
4. **Classification (Freebuff session, after each batch):** LLM sorts each video into strategy / pick / fundamentals / other and extracts picks (ticker, direction, date). Runs as a separate heavy-coding session, not inside Actions.

## Schedule

| When | What | Runs on |
| --- | --- | --- |
| Now (one-off, repeatable) | 12-month backfill in batches of <= 150 transcripts | Actions manual run / local session |
| Weekly, Mon 05:00 UTC | Channel discovery via yt-dlp search / TubeAlfred (<= 3 calls), review `candidates.yaml` | Actions manual or Buffy trigger |
| Daily, 06:00 UTC | RSS check + fetch new transcripts | `.github/workflows/youtube-daily.yml` |
| After each new batch | Classify new videos, update catalog | Freebuff session (effort ultra) |
| Daily 08:00 ET (later phase) | English brief of red-list non-EN/ZH videos | Buffy |

## Backfill status (as of 2026-12-29 06:00 UTC)

- Route per pending row (`route` field): `captions` = pending/failed row without a captions-off result, picked up by the normal captions path (yt-dlp probe, then Apify batch by video id, including catalog rows missing from the uploads listing); `supadata` = captions-off row queued for Supadata when this month's credits still cover the video estimate; `whisper` = captions-off row queued for the free audio path (yt-dlp through free proxies, then whisper), never sent to Supadata. `ok` and `unavailable` rows have `route: null`.

Runs 3, 5, 6, 7, 8, 9, 10, 11, 12, 13 of `youtube-backfill.yml` (`source=auto`, `apify_max_runs=1800`, `supadata_max_credits=50`, `channel=all`, `months=12`, `max_transcripts=150`; one job at a time), plus one temporary by-video-id run (`fetch_transcripts.py --from-file`, `source=apify`, 68 ids = 41 unlisted pending rows + 27 failed rows; no listing scan, no Supadata). yt-dlp is blocked on every runner, so every run goes Apify batches -> Supadata for `TranscriptsDisabled` only.

- Spend: Apify 631 / 1,800 runs used this month (631 successful transcripts, about $1.74 of the free-plan allowance at $0.00276 each; 1,240 ids requested in 20 actor calls; 449 `no_captions` rows and 160 transient item errors are free). Supadata 98 / 100 credits used this month (6 generated transcripts, 4 errors, 10 requests); the 2 remaining credits are below the ~33+ credits of the next captions-off video, so Supadata stays idle (`monthly_cap`) until 2027-01 and the cleanup run spent 0 credits.
- Runs 8-13 used the skip rule: while Supadata is stopped or cannot afford a queued captions-off row, `pending/no_captions` rows are not candidates, and the summed estimates of captions-off candidates in one batch cannot exceed the credits left this run. Runs 8, 9, 10, 11, 12, 13 added 69, 68, 61, 60, 61, 51 transcripts.
- By-video-id cleanup (`fetch_transcripts.py`, 68 ids in one Apify batch, 31 transcripts = $0.0856): of the 41 `pending` rows missing from the flat uploads listing, 25 got text and 16 came back `unavailable/no_captions`; of the 27 `failed` rows retried, 6 got text, 2 came back `unavailable/no_captions`, 19 were Apify `video is unplayable` errors (members-only videos: 投机实验室 12, Money or Life 美股频道 4, 美股投资网 3). Those 19 failed rows are now terminal `unavailable/members_only` (`route: null`, migrated in the catalog; recheck note: recheck 投机实验室, Money or Life 美股频道 and 美股投资网 around 2027-06). The consecutive-failure stop now fails the step (exit 3) only when it actually stops early; a streak at the very end of a batch exits 0. Backfill fetches unlisted catalog `pending`/`failed` rows by video id first (direct pass).
- Catalog: 1,099 videos, 638 transcripts (171 human captions, 466 auto captions, 1 whisper; 634 from Apify, 3 from Supadata AI), 355 pending (all captions-off `pending/no_captions` with `route: whisper`), 106 unavailable (83 `no_captions` + 4 `no_transcript_found` + 19 `members_only`), 0 failed. Rows without any transcript text: 461. Remaining listed backlog: 2,958 (4,016 listed uploads; 4 channels capped at 500).

- Whisper backfill (real runs, `source=whisper`, `whisper=true`, savenow primary, free-proxy fallback, Actions): the dedup queue is **439** videos = 355 pending `route: whisper` + 84 `unavailable/no_captions` (156 h of audio). Run 14 (batch 1, 1m48 wall): `o_5O_qXXe0c` (ARK Wrapped 2026, 50 s) downloaded (1 request) but whisper found no speech (empty text), so it stays `unavailable/no_captions`. Run 15 (5-video batch, canceled at ~9 min on an 8,525 s video): `vAoYhmA7Yzw` (392 s, zh-Hans) transcribed by whisper from savenow audio, **2,004 chars**, saved in `data/youtube/transcripts/UCWRAtzLosbGhVt4-fDDSNPw/2026-12.jsonl`; `o_5O_qXXe0c` retried (empty), `ITkjdp8VRLM` audio downloaded but not transcribed; 4 requests in the month ledger. Run 16 (batch 2, canceled at ~10 min): `o_5O_qXXe0c` + `ITkjdp8VRLM` audio requests, 0 new transcripts. Total this month: **6 MP3 requests, all within the 25 free requests -> $0.00 spent** (would be $0.0828 for all 439 requests at 25 free + 414 x $0.0002). Whisper totals so far: **1 video, 2,004 chars**; failures: 1 empty-speech video (`o_5O_qXXe0c`, 0 chars, no speech detected), 1 long video downloaded but not transcribed due to cancel (`ITkjdp8VRLM`, 8,525 s). The catalog row for `vAoYhmA7Yzw` was reconciled to `ok/whisper` after the cancelled run left the transcript file without the catalog update.
- Why the full queue is not done: whisper `small` CPU int8 runs at about 0.5x realtime (34 s audio -> 16 s; the 392 s video took about 3-4 min). The 439-video queue holds 156 h of audio (average 21 min/video; several videos are 2.4-4.2 h), so it needs roughly 300 h of CPU time and a single long video already exceeds a 5-minute batch. Batches that finish well under 5 minutes cannot cover 439 long videos on CPU Actions. Options: run a few short videos per batch over many runs, use a GPU/faster model, or lower the audio scope.

| Channel | Uploads listed (cap 500) | Transcripts | Pending (captions off / other) | Unavailable | Failed |
| --- | ---: | ---: | ---: | ---: | ---: |
| XTrader猫姐美股 | 255 | 6 | 76 / 0 | 69 | 0 |
| ARK Invest | 500 (capped) | 137 | 0 / 0 | 1 | 0 |
| Brooks Trading Course | 498 | 128 | 0 / 0 | 0 | 0 |
| 罗尼交易指南 | 500 (capped) | 5 | 68 / 0 | 0 | 0 |
| The Rumers | 71 | 82 | 0 / 0 | 0 | 0 |
| StockTalkwithJay美股 | 240 | 13 | 76 / 0 | 9 | 0 |
| 投机实验室 | 174 | 59 | 7 / 0 | 17 | 0 |
| 美股投资网 | 483 | 109 | 1 / 0 | 5 | 0 |
| The Inner Circle Trader | 500 (capped) | 93 | 13 / 0 | 0 | 0 |
| Money or Life 美股频道 | 348 | 6 | 47 / 0 | 4 | 0 |
| 牛顿师兄 | 447 | 0 | 67 / 0 | 1 | 0 |
| **Total** | **4,016** | **638** | **355 / 0** | **106** | **0** |

- Blockers: yt-dlp stays blocked from datacenter IPs (Buffy cloud VM and GitHub Actions; expected, `auto` falls through to Apify). Supadata free plan = 100 credits/month, almost used (98); XTrader, 罗尼交易指南, StockTalkwithJay美股, Money or Life and 牛顿师兄 uploads are mostly captions-off (`TranscriptsDisabled`), so 355 rows stay `pending/no_captions` with `route: whisper` plus 83 `unavailable/no_captions` in the 439-video whisper queue (savenow primary + free-proxy fallback). The whisper queue is CPU-bound at ~300 h (see above), not download-request bound. Some runs log transient RSS 503 warnings (not fatal). Four channels are capped at 500 listed uploads (`--max-list 0` lifts the cap).
- To continue: the 19 members-only rows are terminal (`unavailable/members_only`). Dispatch `youtube-backfill.yml` with `source=whisper`, `whisper=true`, `webdl_max_requests=439`, `webdl_monthly_cap=500`, `proxy_max_tries=8`, `proxy_pool_size=120`, and a small `max_transcripts`/`whisper_max`; set `max_transcripts` to 1-2 for short videos, or accept long runs for long videos. `python scripts/youtube/report.py` prints the `route: whisper` rows grouped by channel; `scripts/youtube/report.py --export-whisper-queue data/youtube/whisper_queue.json` writes the JSON input list (355 route-whisper videos; the dedup queue adds 84 `unavailable/no_captions`). The whisper rows are skipped by the Apify/Supadata path. The optional paid captions route (`docs/youtube.md`, `config/youtube_paid_captions.yaml` off by default) drains the same queue when the owner approves the spend: 582 videos x $0.002 = $1.164 max estimate. Otherwise dispatch `youtube-backfill.yml` with `source=auto` (each run ≈ 50-70 Apify transcripts, ~$0.15-0.20); for a one-off by-id fetch use `scripts/youtube/fetch_transcripts.py --from-file <ids> --source apify`.

## Order of work

1. ~~Build extractor scripts + tests (yt-dlp wrapper, RSS check, catalog merge, manifest).~~ Done 2026-12-28.
2. ~~Collect channel list from user~~ (11 channels in `channels.yaml`); backfill in progress.
3. Classify, then feed into think/score/backtest phases.


## Whisper backfill batch mode (2026-12-29)
- `--source whisper` processes the remaining dedup whisper queue (pending/failed route whisper + `unavailable/no_captions`) shortest first (`items` in `whisper_queue.json`), not grouped by channel. Queue file is rewritten after every transcript/video.
- Decode defaults: VAD on, greedy `beam_size=1`, `condition_on_previous_text=False`, CPU `int8`, `cpu_threads` = CPU count, `num_workers=1`, `no_speech_threshold=0.5`. Videos longer than 90 min are clipped to the first 45 min with ffmpeg `-t`, and the transcript gets `partial: true` and `transcribed_seconds`.
- Batches are capped by effective audio time: `--whisper-max-audio-minutes` default 90 (clipped videos count as 45 min); `--resume` continues from catalog state (rows with `transcript_status: ok` are skipped). Workflow `youtube-backfill.yml` has a 360-minute timeout, one job, no matrix, and passes `--whisper-max-audio-minutes` and `--resume`.
- Catalog and `whisper_queue.json` are saved immediately after each transcript write (`_persist_after_transcript`), so canceled runs keep completed rows.

### Free yt-dlp caption attempt (2026-12-30)

`scripts/youtube/captions_from_ytdlp.py` and `src/youtube/captions_from_ytdlp.py` add the free `ytdlp_proxy` caption route. On 2026-12-30 the free pool was weak for captions: a 966-proxy probe left 13 usable proxies (1.3%). A six-proxy fresh batch got one complete VTT (`Ee6XhNZKzHE`, auto `en`, 9,064 chars) through `110.93.218.62:8080`; most other proxies hid captions or returned HTTP 429 on timedtext. yt-dlp 2026.12.12 needs the free `bgutil-ytdlp-pot-provider` plugin and its local Node server for `exp=xpe` caption tracks. The run was stopped after 3 inspected videos instead of the 120 cap: one stored transcript plus two `no_captions` whisper rows.

## Whisper drain: free proxy audio only (2027-01-01)

- `--source whisper` uses the free yt-dlp proxy audio route only: `_setup_webdl` returns no client/budget with reason `source=whisper uses the free yt-dlp proxy audio route only`, and the workflow forces `--webdl-max-requests 0` when the dispatch source is `whisper`. No paid API, sign-up, Supadata or Apify credit is used by this path.
- Queue order is the five promoted channels first (by channel id: 已泰, Laofeng Trading, Financial Wisdom, Data Trader, 交易倫 - AT), then all other channels, oldest upload first inside each group; rows with `ok` or `unavailable` are skipped. `whisper_queue.json` records `order: promoted_first_oldest_first`.
- Per-run batch: `--whisper-max-wall-minutes` (default 5, workflow scheduled run 30) is converted to audio seconds with the measured realtime factor and capped by `--whisper-max-audio-minutes` (default 90). Download time is reserved from the wall window, and the remaining audio budget becomes a chunk limit for the row. Long rows (over the window or over the 45 min clip for >90 min videos) are split with ffmpeg `-ss`/`-t`; progress is saved in `data/youtube/whisper_parts/<video_id>.json` and the downloaded audio stays in the gitignored `data/youtube/audio_cache/<video_id>/`. The next run continues from `next_start_seconds`; the last chunk merges all segments into one transcript and deletes the part file and audio cache.
- Permanent audio reasons (`members_only`, `age_restricted`, `video_unavailable`, `no_audio_stream`) and `audio_unavailable` after all proxies fail are counted per row in catalog fields `audio_failure_count` / `audio_failure_reason`. Three failures for the same reason mark the row `unavailable` with that reason, `route: null`, and clear partial progress; fewer than three keep it in the queue with `(n/3)` in `transcript_error`. The wall guard does not count as a row failure. `no_speech` stays immediately terminal as before.
- Real hand drain (2027-01-01 UTC, free proxy audio only, webdl/Apify/Supadata/TubeAlfred 0): queue before **192** rows (103 five-channel rows, 3,069.8 effective audio min), after **190** rows (101 five-channel rows, 3,046.8 effective audio min). Final batch: **2 videos transcribed** (`m4WOwgUMQuc` Data Trader, 1,379 s full after an earlier 479 s chunk, 22,635 chars; `c-ZqEye4hXs` Data Trader, 122 s, 2,304 chars), **17.02 audio min**, **1.72 wall min**, realtime **0.101x**, **24,939 chars**, route `proxy+cache`, failures **0** (the earlier prep run transcribed the 479 s chunk, 7.98 audio min, and one probe before it was stopped by the proxy wall guard without counting a row failure). Remote `main` advanced during the drain (`3f6cb81a8`, auto backfill 12:41-12:47 UTC) with 145 new videos and 83 Apify transcripts; after rebase the merged state is 2,048 catalog rows, **247** whisper queue rows (**111** five-channel rows, **3,935.9** effective audio min), keeping both whisper transcripts above.

