# Free captions-through-proxy route (`proxy_captions`)

Captions for the whisper queue with **no spend**: `youtube-transcript-api` 1.2.6
through a small pool of free live HTTP proxies. The route runs **before** the
audio download and whisper route. Rows it cannot fetch stay pending for that
existing route. The paid Apify captions route stays off and untouched.

## Measured rates (2026-12-30, Buffy cloud VM)

| Step | Result |
| --- | --- |
| Direct `youtube-transcript-api` 1.2.x from the data-centre address | `RequestBlocked` on **12 of 12** real queue videos |
| 800 random HTTP proxies from TheSpeedX/PROXY-List, monosans/proxy-list and proxifly/free-proxy-list; alive test `GET https://www.youtube.com/generate_204`, 6-7 s timeout | **53 of 800** passed (6.6%) |
| Captions fetch for one real queue video through those 53 alive proxies | **16 successes** (30% of alive proxies); each success was a full auto-generated transcript (8,123 chars) |
| Errors seen in that probe | RequestBlocked 18, ProxyError 11, SSLError 3, ConnectionError 3, IpBlocked 2 |

Key point: the tested video was one of the 582 rows marked as needing whisper,
and it did have captions. Many queue rows are blocked by YouTube on data-centre
addresses, not captions-less.

### Measured proxy list source order (2026-12-30)

| Source | Alive rate | Pool role |
| --- | --- | --- |
| monosans/proxy-list `http.txt` | **38%** | first |
| roosterkid/openproxylist `HTTPS_RAW.txt` | **38%** | first |
| proxifly/free-proxy-list `http/data.txt` | **20%** | bulk |
| iplocate/free-proxy-list `protocols/http.txt` | **3%** | last resort |
| zloi | **0%** | dropped (not in the source list) |

The applied order in `CAPTIONS_PROXY_SOURCES` is monosans-http, roosterkid-https,
proxifly-http, iplocate-http. De-duplication keeps the first source that lists a
proxy, and equal-health proxies rank by source priority (monosans/roosterkid
first, then proxifly, then iplocate); TheSpeedX is no longer a caption source.

### 50-row workflow run (2026-12-30, GitHub Actions run 52702244275)

Inputs: `limit=50`, `refresh_pool=true`, `probe_limit=0`, `probe_workers=100`,
`max_proxies_per_video=8`, `timeout=8`. Data commit `4187f6fc`.

| Step | Result |
| --- | --- |
| Queue before / after | **582 -> 536** (46 rows cleared) |
| Rows tried | **50** |
| Captions found (`route: proxy_captions`) | **9** (18% of rows tried; 8 auto `en`, 1 manual `zh-Hans`) |
| `NoTranscriptFound` / `TranscriptsDisabled` (terminal `unavailable/no_transcript_found`) | **37** (74%) |
| Blocked / all proxies failed (still pending for audio) | **4** (8%) |
| Proxy attempts | **125** |
| Proxies alive-tested on refresh | **7853 tested, 1135 alive** (14.5%); pool usable **496** (cap 500) |
| Wall time / average | **1062.19 s total, 21.24 s per row** |

Rows cleared = 9 + 37 = **46 of 50** (92%). The 4 blocked rows remain in the
whisper queue for the audio route. `remaining_effective_minutes` went from
9929.6 to 9499.8.

### 100-row speed run and worker tuning (2026-12-30)

Run **52709061771** (data commit `3d3d2a75`): inputs `limit=100`, `workers=6`,
`first_wave=3`, `refresh_pool=true`, `probe_limit=0`, `probe_workers=100`,
`max_proxies_per_video=8`, `timeout=8`.

| Step | Result |
| --- | --- |
| Queue before / after | **536 -> 467** (69 rows cleared) |
| Rows tried | **100** |
| Captions found (`route: proxy_captions`) | **7** (7% of rows tried) |
| `NoTranscriptFound` / `TranscriptsDisabled` (terminal) | **62** (62%) |
| Blocked / all proxies failed (still pending for audio) | **31** (31%) |
| Proxy attempts | **487** (253 first-wave + 234 wider) |
| Proxies alive-tested on refresh | **7822 tested, 1238 alive** (15.8%); pool usable **1246 -> 828** after batch |
| Wall time / average | pool **395.61 s**; row loop **677.75 s**; total **1073.4 s**; **6.78 s/row** |
| Projected 536 rows | `536 x 6.78 = 3634 s` = **60.6 min** row loop (~1 h at 6 workers) |

Rows cleared = 7 + 62 = **69 of 100** (69%). The 31 blocked rows stay in the
whisper queue for the audio route.

**Worker tuning.** Log analysis of the 31 blocked rows shows 22 ended on
`proxy_error`, 7 on `blocked`, 1 on `request_failed` and 1 on `timeout`.
Across all 487 attempts, proxy transport errors were 341/487 (70.0%) and
YouTube `RequestBlocked` was 77/487 (15.8%). A retry of those 31 blocked rows
with **3 workers** and the cached pool (`refresh_pool=false`, run
**52713254356**, no full refresh): the dead-only re-test checked 427 dead-marked
proxies (828 live skipped), revived 128, pool usable **956**; 31 rows tried,
**7 captions**, **22 `no_transcript`**, **2 blocked**, **29 cleared**; queue
467 -> 438; 98 attempts (66 first-wave + 32 wider); pool **33.73 s**, row loop
**295.89 s**, total **329.68 s**, **9.54 s/row**. YouTube `RequestBlocked` rate
was flat (14.3% at 3 workers vs 15.8% at 6 workers); the failure reduction came
from reusing the cleaned pool. The default worker count is therefore **3**
(CLI and workflow default changed from 6 to 3, max 16). With the reused pool,
a 536-row drain is projected at roughly **1.5-2 h** at 3 workers (85 min if the 3-worker retry rate holds; 121 min if the 6-worker row work scales linearly),
versus **~3.16 h** at the old 21.24 s/row single-worker rate. Pool reuse cuts
the pool step from 395.6 s (fresh refresh) to 33.7 s.

### Whole-queue drain run (2026-12-30, GitHub Actions run 52714614490)

A whole-queue run (`limit=0`, `refresh_pool=true`, 6 workers) was already
running in the Actions tab at 08:45 UTC, so no second run was dispatched; its
result was used instead. It ran head `fdf90b12` (before the default-worker and
push-retry changes) and committed data in `e2376b75`.

| Step | Result |
| --- | --- |
| Queue before / after | **438 -> 83** (355 rows cleared) |
| Rows tried | **437** |
| Captions found (`route: proxy_captions`) | **57** |
| `NoTranscriptFound` / `TranscriptsDisabled` (terminal) | **298** |
| Blocked / all proxies failed (still pending for audio) | **82** |
| Proxy attempts | **1646** (999 first-wave + 647 wider) |
| Proxies alive-tested on refresh | **7849 tested, 1196 alive** (15.2%) |
| Wall time / average | pool **403.31 s**; row loop **2527.33 s**; total **2930.71 s**; **5.78 s/row** |
| Workers | 6 requested / 6 active |

Queue left after the run: **83** rows (67 pending `route: whisper` + 16
`unavailable/no_captions`). The last 2 blocked rows from the 3-worker retry,
`-AT1oS_KozY` (牛顿师兄) and `iOyDmdADCho` (XTrader猫姐美股), were tried in this
run and returned `NoTranscriptFound` / `TranscriptsDisabled`, so both are now
terminal `unavailable/no_transcript_found` with `route: null` like the other
caption-less rows. They left the queue, so no audio + whisper download was
needed for them.

### Remaining-queue run at 3 workers on the cached pool (2026-12-30, GitHub Actions run 52725955866)

After the code push (`bb3fbf4e`, temp workflow removed in `3869e8b4`) and a
fresh Actions check (nothing running or queued), the remaining queue was run
with inputs `limit=0`, `workers=3`, `refresh_pool=false`, `first_wave=3`,
`probe_limit=0`, `probe_workers=100`, `max_proxies_per_video=8`, `timeout=8`.
The run used the new push helper and committed the pool sample separately
(`14f1f95a`) from catalog/queue/status changes (`34d65900`).

| Step | Result |
| --- | --- |
| Queue before / after | **83 -> 18** (65 rows cleared) |
| Rows tried | **83** |
| Captions found (`route: proxy_captions`) | **7** |
| `NoTranscriptFound` / `TranscriptsDisabled` (terminal) | **58** |
| Blocked / all proxies failed (still pending for audio) | **18** |
| Proxy attempts | **351** (205 first-wave + 146 wider) |
| Dead-only pool re-test | **1756 tested, 479 alive** (0 live skipped; kept 1613, dropped 143 dead) |
| Pool usable | **479** before the batch, **193** after |
| Wall time / average | pool **108.49 s**; row loop **948.58 s**; total **1057.12 s**; **11.43 s/row** |
| Workers | 3 requested / 3 active |

Queue left after the run: **18** rows (15 pending `route: whisper` + 3
`unavailable/no_captions`).

## How the route works

1. **Proxy pool refresher** (`refresh_captions_pool`):
   - Downloads the four free HTTP lists in measured order:
     - monosans/proxy-list `proxies/http.txt`
     - roosterkid/openproxylist `HTTPS_RAW.txt`
     - proxifly/free-proxy-list `proxies/protocols/http/data.txt`
     - iplocate/free-proxy-list `protocols/http.txt`
   - De-duplicates across the four lists; the first source in order keeps a
     duplicate proxy's attribution. zloi is dropped (0% alive).
   - Runs the cheap alive test on every proxy with bounded concurrency (default
     100 workers): `GET https://www.youtube.com/generate_204`, HTTP 204, 6.5 s
     timeout.
   - Saves the passing proxies in the full pool file
     `data/youtube/captions_proxy_pool.full.json` (ignored by git, cap **2000**
     entries so the whole alive set is kept instead of only 500). Existing
     live proxies outside the probed list are not re-probed; existing
     dead-marked proxies are re-tested. Dead proxies get a failure mark and are
     dropped at **3 failures**. Brand-new proxies that fail the alive test are
     not stored.
   - Only a small ranked **sample** (25 entries, about 7 KB) is committed in
     `data/youtube/captions_proxy_pool.json`. The workflow restores and saves the
     full pool with `actions/cache`, and `load_captions_pool` falls back to the
     committed sample as a seed when the full file is absent.
2. **Reuse the pool across the batch** (`retest_captions_pool`): with no
   `--refresh-pool`, live proxies are reused as-is and **only proxies marked
   dead by an earlier run** (`alive: false`) are alive-tested before the batch.
   A proxy that fails a caption attempt is marked dead for the rest of the
   batch and excluded from later rows; it is re-tested at the next batch and
   dropped after 3 failures. When no live proxy remains after the dead-only
   re-test, the pool refreshes from the four lists automatically.
3. **Parallel workers with disjoint slices** (`--workers`, default **3**, max 16):
   rows run concurrently through `ThreadPoolExecutor`; each worker owns its own
   round-robin slice of the usable pool (`slice_captions_proxies`), so two
   workers never use the same proxy. Each worker rotates through its slice
   across rows and reuses the pool for the whole batch.
4. **Per row** (`ProxyCaptionsClient`):
   - Uses the pinned `youtube-transcript-api==1.2.6` with
     `GenericProxyConfig(http_url=proxy, https_url=proxy)`.
   - Tries a short **first wave of 3 proxies** (`--first-wave`, default 3) from
     the worker's slice; only when those 3 fail does it widen to at most **8
     live proxies** per video (hard limit). Stop at the **first** transcript or
     `NoTranscriptFound`. Each proxy has a short per-proxy timeout (default
     **8 s**, added through a `requests.Session` wrapper).
   - Language order is the channel language first, then `en`, `zh-Hans`,
     `zh-Hant`. If captions exist only in another language, the first available
     track is fetched. A proxy that returns `NoTranscriptFound` /
     `TranscriptsDisabled` is alive; the row is truly caption-less.
   - Proxy health is updated after every attempt: success raises the proxy's
     rank, a block/proxy error adds a failure and marks it dead; a proxy that
     fails 3 times is dropped.
5. **Skip terminal rows**: `transcript_status: ok` and
   `unavailable/no_transcript_found` rows stay out of the whisper queue and
   are skipped even when passed with `--video-id`, so a second run never pays
   for them again.

## What a run does to the catalog

| Outcome | Catalog row | Whisper queue |
| --- | --- | --- |
| Transcript found (`ok`) | `transcript_status: ok`, `route: proxy_captions`, `language`, `transcript_source: auto` (auto-generated) or `manual`, `transcript_reason: null`; transcript text + segments stored in `transcripts/` | Row leaves the queue |
| `NoTranscriptFound` / `TranscriptsDisabled` | `transcript_status: unavailable`, `transcript_reason: no_transcript_found`, `route: null` | Row leaves the queue; later passes do not retry it |
| All proxies blocked or failed | Row is left unchanged (`pending`, `route: whisper`) | Row stays queued for the audio + whisper route |

The run also rewrites `data/youtube/whisper_queue.json` and updates the
manifest `last_run` (`command: proxy_captions`). Existing whisper and paid
fields are never removed.

## Counters in `data/youtube/whisper_status.json`

Merged beside the existing whisper fields (`videos_done`, `audio_minutes`,
`route_used`, ...) and the paid fields (`videos_requested`, `paid_captions`, ...):

- Top level: `rows_tried`, `captions_found`, `proxies_tested`, `proxies_alive`,
  `avg_seconds_per_row`
- `queue_size` and `remaining_effective_minutes` refreshed from the catalog
- `proxy_captions` detail block: `status`, `route`, `rows_tried`,
  `captions_found`, `no_transcript`, `rows_blocked`, `rows_cleared`,
  `terminal_rows_skipped`, `proxy_attempts`, `wave1_attempts`, `wider_attempts`,
  `proxies_tested`, `proxies_alive`, `avg_seconds_per_row`, `elapsed_seconds`,
  `pool_seconds`, `total_seconds`, `workers_requested`, `workers_active`,
  `first_wave_proxies`, `max_proxies_per_video`, `timeout_seconds`,
  `pool_refreshed`, `pool_usable`, `queue_size`, `run_id`, `updated_at`
- Top level also carries `rows_cleared` (captions found + `no_transcript`).
  `avg_seconds_per_row` is row-loop wall time divided by `rows_tried`; with
  parallel workers it is the effective throughput per row, so the projected
  time for 536 rows is `avg_seconds_per_row * 536`.

`proxies_tested` / `proxies_alive` are the pool refresh/re-test numbers for the
batch (for example 800 tested / 53 alive in the cloud probe; 7853 tested /
1135 alive in the 50-row workflow run). `avg_seconds_per_row` is the row
loop wall time divided by `rows_tried`.

## Exact commands

Run from the repository root (needs `uv sync --frozen` once):

```sh
# 100 queue rows, 3 workers, fresh pool from the four free lists
uv run python scripts/youtube/captions_proxy.py --refresh-pool --limit 100 --workers 3

# Whole queue (remaining rows; --limit 0 = all remaining rows)
uv run python scripts/youtube/captions_proxy.py --limit 0 --workers 3 --refresh-pool

# Later batch, fast: reuse the on-disk full pool; only dead-marked proxies are re-tested
uv run python scripts/youtube/captions_proxy.py --limit 536 --workers 3

# Refresh the pool only (no videos)
uv run python scripts/youtube/captions_proxy.py --refresh-pool --pool-only

# Write the small committed pool sample from the full on-disk pool (no network)
uv run python scripts/youtube/captions_proxy.py --sample-only --sample-size 25

# One or more explicit video ids instead of the queue
uv run python scripts/youtube/captions_proxy.py --refresh-pool --video-id XGprSA41GNA
```

Options: `--limit` (default 536; 0 = whole queue), `--workers` (default 3,
max 16), `--first-wave` (default 3), `--probe-limit N` (0 = alive-test all
de-duplicated list proxies), `--probe-workers` (default 100), `--probe-timeout`
(default 6.5), `--max-proxies-per-video` (default 8, hard max 8), `--timeout`
(per-proxy transcript timeout, default 8 s), `--sample-only`,
`--sample-size` (default 25, max 50), `--data-dir`, `--channels-file`, `--json`.

Run it before the audio/whisper drain. Blocked rows remain in the queue for
that route.

### Run from GitHub Actions

Workflow `.github/workflows/youtube-proxy-captions.yml` (manual dispatch, no
secrets, commits `data/youtube` changes):

```sh
# 100-row measured run: fresh pool, 3 workers
gh workflow run youtube-proxy-captions.yml -f limit=100 -f workers=3 -f refresh_pool=true

# 536-row drain reusing the cached full pool (only dead proxies retested)
gh workflow run youtube-proxy-captions.yml -f limit=536 -f workers=3 -f refresh_pool=false
```

Or in the GitHub UI: Actions -> "YouTube proxy captions (free)" -> Run workflow.
Inputs: `limit` (default 536, 0 = whole queue), `workers` (default 3, max 16),
`first_wave` (default 3), `refresh_pool` (default true), `probe_limit`
(default 0 = all), `probe_workers` (default 100), `max_proxies_per_video`
(default 8), `timeout` (default 8). It uses the same `youtube-pipeline`
concurrency group as the backfill workflow. The workflow restores/saves the
full pool (`data/youtube/captions_proxy_pool.full.json`) with `actions/cache`
and commits only the small sample `data/youtube/captions_proxy_pool.json`
along with catalog, transcripts, queue, status and manifest changes.

### Data-commit push race fix

The workflow's **Commit data changes** step calls
`scripts/youtube/push_data_changes.py` (`src/youtube/push_data.py`) instead of
the old pull/push loop that retried 5 times without rebasing while `main`
moved. On every attempt the helper:

1. stashes the `data/youtube` changes and runs `git fetch origin` then
   `git rebase origin/main` (fast-forwarding to the latest `main`);
2. restores the changes and commits the **proxy pool sample**
   (`data/youtube/captions_proxy_pool.json`) in its own commit, then commits
   the catalog, transcripts, queue, status and manifest changes in a second
   commit;
3. pushes `HEAD:main`; if the push is rejected, it uncommits with
   `git reset --soft` and retries with jittered exponential backoff.

The default retry budget is 8 attempts with delays 6, 12, 24, 48, 96, 192,
240 s x a random 0.5-1.5 jitter (about 10.3 minutes at the midpoint, at most
15.5 minutes). Every attempt fetches and rebases before committing and pushing
again, so a moving `main` cannot exhaust the loop while it stays stale. The
3-worker run 52725955866 used this helper live: it created the separate pool
commit `14f1f95a` and catalog/queue commit `34d65900` and pushed successfully
on its first attempt.

## Tail handoff and whisper-route measurement (2026-12-30)

The last 18 queue rows were 15 pending `route: whisper` rows and 3 terminal
`unavailable/no_captions` rows. `is_whisper_queue_row` now includes only
pending/failed rows with `route == "whisper"`, and `whisper_queue_item` carries
both `route` and `transcript_reason` (`no_captions`). After the tail handoff the
queue had **15 pending items** (3 terminal excluded). The concurrent scheduled
run 52743963038 transcribed 4 rows (`oZKiAfWfQso`, `D24jFFyBJCE`, `Gaz0j4idCZo`,
`5kL2vTdHqk0`; 77.54 audio min, 18.35 wall min, 0.237x, route proxy), so the
merged `data/youtube/whisper_queue.json` has **12 pending items** (232.6
effective min) and 2 terminal `unavailable/no_captions` rows stay out.
Caption-route pending rows: **0**. A failed audio attempt keeps
`route: whisper` on the caption-off row, so it stays in the whisper queue.

Whisper audio route measurements (no paid spend; webdl off):

| Item | Result |
| --- | --- |
| Pool refresh with new order (probe limit 120) | 862 tested, 18 worked, 16 usable, 200/200 kept; monosans-http 2/120, aliilapro-http 5/120, roosterkid-https 1/120, socks5 0/120, proxifly 0/120, proxyscrape 0/120, pool-recheck 10/142 |
| Concurrent scheduled run refresh (old 4-source order, 11:51:37Z) | 667 tested, 35 worked, 35 usable, 200/200 kept; monosans-http 8/120, monosans-socks5 0/120, proxifly-http 13/120, proxyscrape-http 7/120, pool-recheck 7/187; found audio proxy `102.244.78.61:8081` (4 downloads) |
| Final merged pool | 200 entries, **37 fresh usable**; top 5 audio-capable: `102.244.78.61:8081`, `102.244.78.61:8080`, `5.83.158.235:8443`, `49.150.48.234:8080`, `179.49.115.201:8080` |
| As-is audio batch (two 285 s chunks, 18 candidates) | 2 got audio via free proxy pool (`oZKiAfWfQso` 231.64 s / 4 attempts, `D24jFFyBJCE` 68.88 s / 1 attempt), 1 failed (`5kL2vTdHqk0`, 3 proxy failures then retry at cutoff), 15 not reached; cached 0, other 0; 37.93 audio min / 9.5 wall min = **3.99 audio min per wall min** |
| Audio-capable proxies at 75 s timeout | 4/46 watch-alive proxies tested: iplocate `102.244.78.61:8080` (36.4 s), ALIILAPRO `5.83.158.235:8443` (13-20 s) and `179.49.115.201:8080` (47.7 s), TheSpeedX `49.150.48.234:8080` (63.6 s); roosterkid 0/4, monosans 0/8 |
| Other free audio routes | direct yt-dlp 0/14 player clients; 16 Piped + 8 Invidious endpoint checks 0 usable; 5 cobalt endpoints 0 usable |
| Post-fix saved audio cache | 12/15 queue files cached (257 MB, 227.1 audio min; 3 failed audio); `route_used: cache` and `cache_transcripts` record saved-cache transcripts |
| Saved-audio measured batches (back-to-back, one video per background command) | 3 transcripts: `oZKiAfWfQso` 18.89 min / 6.52 wall min / 0.345x, `D24jFFyBJCE` 19.03 / 5.83 / 0.306x, `Gaz0j4idCZo` 19.87 / 9.27 / 0.466x; total 57.79 audio min, 21.62 wall min, aggregate 0.374x, 19,379 chars; route `cache`; queue 15 -> 12 |
| Concurrent scheduled run 52743963038 (old main, proxy route) | 4 transcripts (`oZKiAfWfQso`, `D24jFFyBJCE`, `Gaz0j4idCZo`, `5kL2vTdHqk0`): 77.54 audio min, 18.35 wall min, 0.237x, 25,845 chars; merged main: catalog 1,559 rows, 886 transcripts, 93 whisper, 12 pending whisper queue rows, 2 terminal excluded |

## Free proxy audio yield and owner decision (2026-12-31)

Free proxies cannot carry the whisper audio queue. The latest short refresh (probe limit 120, 25 s audio try) tested **2,979 proxies, 4 reached YouTube and 1 delivered audio** (failure reasons: bot_blocked 2, slow_download 1); wide rounds gave 0-1 audio proxy out of 7,500-7,900 tested. Yield is about **1 audio-capable proxy per 3,000 tested**, and one working proxy delivers only 1-3 videos before it fails. The queue holds 95 rows / 2,037.1 effective audio minutes. The free proxy route stays for opportunistic single videos only. **Status: waiting on an owner decision; do not run any alternative below until the owner picks one.**

Free alternatives, in order of promise:

1. **Apify captions actor (already wired, off).** Needs `APIFY_TOKEN` and the free-plan reset/credits; costs $0.00276 per successful transcript and the free plan covers about 1,800 transcripts/month, then paid.
2. **Supadata generate (already wired).** Needs `SUPADATA_API_KEY`; costs 2 credits per audio minute, free plan 100 credits/month (about 50 minutes), then paid.
3. **TubeAlfred API (already wired, off).** Needs `TUBEALFRED_API_KEY`; costs 1 credit per available transcript, free plan 50 credits/month, Creator plan $5/month for 3,500 credits.
4. **loader.to / savenow audio (already wired, off).** Needs `VIDEODOWNLOADAPI_KEY` and `--webdl-max-requests > 0`; costs $0 for the first 25 requests on the free key, then pay-as-you-go (crypto).
5. **YouTube Data API `captions.download` (not wired).** Needs owner OAuth and a Google Cloud project; costs $0 within the free 10,000 units/day quota, but third-party captions often need the uploader's permission.
6. **Freebuff session on the owner's computer (residential IP, not automated).** Needs the owner to run the fetch on their machine; costs the owner's Freebuff hours, $0 cash.
7. **Manifold MCP (evaluated, not wired).** Needs owner signup and an API key; costs 1+ credit per transcript, free plan 250 credits/month, then paid.

Ruled out this pass: direct yt-dlp player clients 0/7 (bot check), Piped/Invidious endpoints 0/18 usable, and freeapi.pro (HTTP 502/401).

## Dependencies and tests

- `youtube-transcript-api==1.2.6` is pinned in `pyproject.toml`, `uv.lock` and
  `requirements.txt`.
- `tests/youtube/test_proxy_captions.py`: 19 offline tests with a mocked client,
  mocked list fetcher and mocked alive probe (no network): success + row leaves
  the queue, stop at the first transcript with proxy health, `NoTranscriptFound`
  marks terminal and leaves the queue, all proxies blocked leaves the row
  pending (3 first-wave + 5 wider, hard 8-proxy cap), pool refresh de-dupes /
  drops dead proxies / never stores failing new proxies / skips live proxies,
  dead-only pool re-test and revival, 3-failure drop, parallel workers run rows
  concurrently with disjoint slices, first-wave then wider retry, terminal rows
  skipped on the next run and kept out of the queue, full pool file reuse with
  sample seed, `GenericProxyConfig` + short timeout, client normalization and
  fallback, error classification, measured source order and ranking.
- `tests/youtube/test_push_data.py`: 4 offline tests with temporary local git
  repositories and a bare remote: pool sample committed separately from the
  catalog/queue commit, a rejected push rebases on the moved `main`, retries
  with jittered delay and succeeds, changes stay in the working tree after
  max attempts, jittered exponential backoff totals about 10 minutes, and the
  workflow calls the helper.

```sh
uv run pytest -q tests/youtube/test_proxy_captions.py tests/youtube/test_push_data.py
```

## Code

| Path | Purpose |
| --- | --- |
| `src/youtube/captions_proxy.py` | Proxy pool refresh/retest, alive probe, `ProxyCaptionsClient` (`GenericProxyConfig` + short timeout), transcript mapping, error classification. |
| `scripts/youtube/captions_proxy.py` | CLI: pool preparation, queue selection, catalog/transcript/queue/status updates. |
| `src/youtube/push_data.py`, `scripts/youtube/push_data_changes.py` | Data commit/push helper: separate pool-sample commit, fetch+rebase every attempt, jittered retry. |
| `.github/workflows/youtube-proxy-captions.yml` | Manual workflow: refreshes pool, runs the route, pushes `data/youtube` through the retry helper. |
| `tests/youtube/test_proxy_captions.py` | Offline mocked-transport tests (19). |
| `tests/youtube/test_push_data.py` | Offline local-git retry tests (4). |
| `data/youtube/captions_proxy_pool.full.json` | Full free proxy pool with health records on disk (ignored by git; restored/saved by workflow cache; cap 2000). |
| `data/youtube/captions_proxy_pool.json` | Small committed ranked sample (25 entries) and seed when the full pool is absent. |

Free proxies can read traffic: use them only for public video caption fetches,
never for logins, keys or payments.
