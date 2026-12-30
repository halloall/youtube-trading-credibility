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
   - Saves the passing proxies in `data/youtube/captions_proxy_pool.json`.
     Existing pool proxies are re-tested too; dead proxies get a failure mark
     and are dropped at **3 failures**. Brand-new proxies that fail the alive
     test are not stored. Pool cap: 500 entries.
2. **Re-test before each batch** (`retest_captions_pool`): with no
   `--refresh-pool`, the saved pool is re-tested before the batch and dead
   proxies are dropped. When no live proxy remains after the re-test, the pool
   refreshes from the three lists automatically.
3. **Per video** (`ProxyCaptionsClient`):
   - Uses the pinned `youtube-transcript-api==1.2.6` with
     `GenericProxyConfig(http_url=proxy, https_url=proxy)`.
   - Tries at most **8 live proxies** per video (hard limit), each with a short
     per-proxy timeout (default **8 s**, added through a `requests.Session`
     wrapper), and stops at the **first** transcript.
   - Language order is the channel language first, then `en`, `zh-Hans`,
     `zh-Hant`. If captions exist only in another language, the first available
     track is fetched. A proxy that returns `NoTranscriptFound` /
     `TranscriptsDisabled` is alive; the row is truly caption-less.
   - Proxy health is updated after every attempt: success raises the proxy's
     rank, a block/proxy error adds a failure; a proxy that fails 3 times is
     dropped.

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
  `captions_found`, `no_transcript`, `rows_blocked`, `proxy_attempts`,
  `proxies_tested`, `proxies_alive`, `avg_seconds_per_row`, `elapsed_seconds`,
  `max_proxies_per_video`, `timeout_seconds`, `pool_refreshed`, `pool_usable`,
  `queue_size`, `run_id`, `updated_at`

`proxies_tested` / `proxies_alive` are the pool refresh/re-test numbers for the
batch (for example 800 tested / 53 alive in the cloud probe; 7853 tested /
1135 alive in the 50-row workflow run). `avg_seconds_per_row` is the row
loop wall time divided by `rows_tried`.

## Exact commands

Run from the repository root (needs `uv sync --frozen` once):

```sh
# 50 queue rows: refresh the pool from the three free lists, alive-test, then try 50 rows
uv run python scripts/youtube/captions_proxy.py --refresh-pool --limit 50

# Whole queue (536 rows after the 50-row run on 2026-12-30; --limit 0 = all remaining rows)
uv run python scripts/youtube/captions_proxy.py --refresh-pool --limit 0

# Later batch without a full list refresh: re-tests the saved pool, drops dead proxies
uv run python scripts/youtube/captions_proxy.py --limit 50

# Refresh/re-test the proxy pool only (no videos)
uv run python scripts/youtube/captions_proxy.py --refresh-pool --pool-only

# One or more explicit video ids instead of the queue
uv run python scripts/youtube/captions_proxy.py --refresh-pool --video-id XGprSA41GNA
```

Options: `--probe-limit N` (0 = alive-test all de-duplicated list proxies),
`--probe-workers` (default 100), `--probe-timeout` (default 6.5),
`--max-proxies-per-video` (default 8, hard max 8), `--timeout` (per-proxy
transcript timeout, default 8 s), `--data-dir`, `--channels-file`, `--json`.

Run it before the audio/whisper drain. Blocked rows remain in the queue for
that route.

### Run from GitHub Actions

Workflow `.github/workflows/youtube-proxy-captions.yml` (manual dispatch, no
secrets, commits `data/youtube` changes):

```sh
gh workflow run youtube-proxy-captions.yml -f limit=50 -f refresh_pool=true
```

Or in the GitHub UI: Actions -> "YouTube proxy captions (free)" -> Run workflow.
Inputs: `limit` (default 50, 0 = whole queue), `refresh_pool` (default true),
`probe_limit` (default 0 = all), `probe_workers` (default 100),
`max_proxies_per_video` (default 8), `timeout` (default 8). It uses the same
`youtube-pipeline` concurrency group as the backfill workflow.

## Dependencies and tests

- `youtube-transcript-api==1.2.6` is pinned in `pyproject.toml`, `uv.lock` and
  `requirements.txt`.
- `tests/youtube/test_proxy_captions.py`: 12 offline tests with a mocked client,
  mocked list fetcher and mocked alive probe (no network): success + row leaves
  the queue, stop at the first transcript with proxy health, `NoTranscriptFound`
  marks terminal and leaves the queue, all proxies blocked leaves the row
  pending (hard 8-proxy cap), pool refresh de-dupes / drops dead proxies /
  never stores failing new proxies, pool re-test drops dead proxies, 3-failure
  drop, `GenericProxyConfig` + short timeout, client normalization and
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
| `data/youtube/captions_proxy_pool.json` | Saved free proxy pool with health records (created/refreshed by the route). |

Free proxies can read traffic: use them only for public video caption fetches,
never for logins, keys or payments.
