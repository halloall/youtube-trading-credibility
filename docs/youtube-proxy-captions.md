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
a 536-row drain is projected at roughly **1.5-2 h** at 3 workers (85 min if the
3-worker retry rate holds; 121 min if the 6-worker row work scales linearly),
versus **~3.16 h** at the old 21.24 s/row single-worker rate. Pool reuse cuts
the pool step from 395.6 s (fresh refresh) to 33.7 s.

## How the route works

1. **Proxy pool refresher** (`refresh_captions_pool`):
   - Downloads the three free HTTP lists:
     - TheSpeedX/PROXY-List `http.txt`
     - monosans/proxy-list `proxies/http.txt`
     - proxifly/free-proxy-list `proxies/protocols/http/data.txt`
   - De-duplicates across the three lists.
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
   re-test, the pool refreshes from the three lists automatically.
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
# 100 queue rows, 3 workers, fresh pool from the three free lists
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

## Dependencies and tests

- `youtube-transcript-api==1.2.6` is pinned in `pyproject.toml`, `uv.lock` and
  `requirements.txt`.
- `tests/youtube/test_proxy_captions.py`: 18 offline tests with a mocked client,
  mocked list fetcher and mocked alive probe (no network): success + row leaves
  the queue, stop at the first transcript with proxy health, `NoTranscriptFound`
  marks terminal and leaves the queue, all proxies blocked leaves the row
  pending (3 first-wave + 5 wider, hard 8-proxy cap), pool refresh de-dupes /
  drops dead proxies / never stores failing new proxies / skips live proxies,
  dead-only pool re-test and revival, 3-failure drop, parallel workers run rows
  concurrently with disjoint slices, first-wave then wider retry, terminal rows
  skipped on the next run and kept out of the queue, full pool file reuse with
  sample seed, `GenericProxyConfig` + short timeout, client normalization and
  fallback, error classification.

```sh
uv run pytest -q tests/youtube/test_proxy_captions.py
```

## Code

| Path | Purpose |
| --- | --- |
| `src/youtube/captions_proxy.py` | Proxy pool refresh/retest, alive probe, `ProxyCaptionsClient` (`GenericProxyConfig` + short timeout), transcript mapping, error classification. |
| `scripts/youtube/captions_proxy.py` | CLI: pool preparation, queue selection, catalog/transcript/queue/status updates. |
| `.github/workflows/youtube-proxy-captions.yml` | Manual workflow: refreshes pool, runs the route, commits `data/youtube`. |
| `tests/youtube/test_proxy_captions.py` | Offline mocked-transport tests. |
| `data/youtube/captions_proxy_pool.full.json` | Full free proxy pool with health records on disk (ignored by git; restored/saved by workflow cache; cap 2000). |
| `data/youtube/captions_proxy_pool.json` | Small committed ranked sample (25 entries) and seed when the full pool is absent. |

Free proxies can read traffic: use them only for public video caption fetches,
never for logins, keys or payments.
