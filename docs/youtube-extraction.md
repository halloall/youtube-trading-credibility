# YouTube information extraction: plan, limits, pipeline and status

Goal: keep a clean catalog of videos + transcripts for tracked trading creators, cheaply and without blocks.

## What we store per video

Catalog row (`data/youtube/catalog.jsonl`, one JSON object per known video, no transcript text):

- `video_id`, `channel_id`, `channel_name`, `title`, `published_at` (UTC ISO `YYYY-MM-DDTHH:MM:SSZ`), `duration` (seconds), `url`, `description` (short, <= 500 chars), `language` (selected transcript language), `transcript_source` (`manual` / `auto` / `whisper`), `transcript_status` (`pending` / `ok` / `unavailable` / `failed`), `fetched_at`, `updated_at`.

Transcript row (`data/youtube/transcripts/<channel_id>/<YYYY-MM>.jsonl`, month = UTC month of `published_at`, falling back to `fetched_at`):

- all metadata fields above plus `text` (clean plain text) and `segments` (`[{"start": 2.5, "end": 4.0, "text": "..."}, ...]`, start/end in seconds; VTT markup and rolling auto-caption duplicates removed).

Other files under `data/youtube/`:

- `channels.yaml`: tracked channel registry (11 channels).
- `candidates.yaml`: candidate channels for later review (not fetched by the pipeline).
- `uploads/<channel_id>.json`: cached flat-playlist listing of the channel's `/videos` tab (newest first: `video_id`, `title`, `duration`, `url`). Used as the backfill queue; upload dates are resolved from the catalog or yt-dlp metadata.
- `manifest.json`: totals and per-channel counts (catalog rows, dated rows, transcripts by source, pending/unavailable/failed, uploads listed, date ranges) plus the last run summary (`last_run`).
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
| `src/youtube/whisper.py` | Opt-in fallback: yt-dlp audio -> ffmpeg 16 kHz mono WAV -> faster-whisper `small` on CPU `int8`; source = `whisper`. |
| `src/youtube/manifest.py`, `exporter.py` | Manifest counts/date ranges; JSONL -> Parquet (zstd level 17). |
| `src/youtube/runner.py`, `cli.py` | Monitor / backfill / fetch / list-uploads / export / status logic and CLI. |
| `scripts/youtube/*.py` | Thin CLI wrappers: `channels.py`, `rss.py`, `monitor.py`, `list_uploads.py`, `fetch_transcripts.py`, `backfill.py`, `export_parquet.py`, `status.py`. |
| `tests/youtube/` | 25 pytest tests without network: VTT cleaning (fixture VTT), RSS parsing (fixture XML), catalog dedupe, track selection, storage. |

## Sources and limits

| Source | Cost | Limit | Use for |
| --- | --- | --- | --- |
| YouTube RSS feed (`youtube.com/feeds/videos.xml?channel_id=...`) | free | last 15 uploads, no transcript | daily new-video check, seed metadata |
| yt-dlp (direct in scripts) | free | may be blocked on cloud IP; needs throttling | channel uploads list + transcripts in bulk |
| faster-whisper (local CPU) | free | slow; opt-in, capped per run | videos with no captions at all |
| TubeAlfred REST API (transcript fallback) | 1 credit per available transcript, 0 for no captions; free plan 50/month, Creator $5/month = 3,500 | small budget | transcripts when yt-dlp is blocked; channel discovery search |
| Freebuff session on user's computer (hallo) | user's Freebuff hours | residential IP | fallback for transcripts if cloud IP is blocked |

TubeAlfred balance cannot be checked with the current key (no billing.read scope). Assume <= 50 credits/month. Spend at most ~10/month on discovery search and keep the rest for gaps. Do not use TubeAlfred in bulk.

Politeness and limits built into the scripts:

- yt-dlp calls are sequential (one at a time), sleep 2-5 s (default, `--sleep-min/--sleep-max`) between videos, and 1-2 s between the metadata call and the subtitle/audio call of the same video.
- One subtitle language per video: metadata (`yt-dlp -J`) lists available tracks, then one download call requests exactly one key via `--sub-langs`.
- Retries with exponential backoff (HTTP 429 waits 60 s, 120 s, 240 s ... max 300 s). Transient failures retry up to 3 times.
- Blocked detection: "Sign in to confirm you're not a bot" / `LOGIN_REQUIRED` stops the run after 3 consecutive blocked videos (exit code 3); the run still saves catalog/listing updates. 5 consecutive other failures also stop the run.
- Cap of 150 transcript attempts per backfill run (`--max-transcripts`, default 150) and 50 per daily monitor run. `--whisper` is opt-in with `--whisper-max` (default 5 per run).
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
- Sources: `--source auto|ytdlp|tubealfred|whisper` on `scripts/youtube/fetch_transcripts.py` and `scripts/youtube/backfill.py`. `auto` (default) = yt-dlp, then TubeAlfred when enabled, then whisper. `tubealfred` = TubeAlfred only (no yt-dlp metadata/subtitle calls; uploads without a catalog date pause that channel's scan). 401/403/402 disable TubeAlfred for the rest of the run; 429/5xx retry with backoff and then fail the request (failed requests are free).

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
uv run python scripts/youtube/backfill.py --source tubealfred --tubealfred-max-credits 50  # needs TUBEALFRED_API_KEY
uv run python scripts/youtube/fetch_transcripts.py --video-id <id> --channel <name> --source tubealfred --tubealfred-max-credits 1
uv run python scripts/youtube/fetch_transcripts.py --video-id <id> --channel all
uv run python scripts/youtube/status.py                    # counts per channel + last run
uv run python scripts/youtube/export_parquet.py            # data/youtube/parquet/transcripts.parquet (zstd 17)
uv run pytest                                              # all tests, no network
```

The same commands work through the installed CLI: `uv run youtube-extract <command> ...` (`channels`, `rss`, `list-uploads`, `monitor`, `fetch`, `backfill`, `export`, `status`, `check-ytdlp`).

Pip/venv alternative: `pip install -r requirements.txt` and set `PYTHONPATH=src` (the wrapper scripts already add `src/`).

Exit codes: `0` = done (individual video failures are counted in the summary), `3` = stopped early by YouTube block / HTTP 429 / consecutive failures (data saved), `1` = fatal error.

### GitHub Actions

- `.github/workflows/youtube-daily.yml`: cron `0 6 * * *` (06:00 UTC) + `workflow_dispatch` (inputs `max_transcripts`, `whisper`, `whisper_max`). Runs `monitor.py --fetch`, uploads the log artifact, commits `data/youtube/` changes with `GITHUB_TOKEN`. Exit 3 from a YouTube block becomes a workflow warning.
- `.github/workflows/youtube-backfill.yml`: manual `workflow_dispatch` with inputs `channel` (default `all`), `months` (default `12`), `max_transcripts` (default `150`), `source` (`auto`/`ytdlp`/`tubealfred`/`whisper`, default `auto`), `tubealfred_max_credits` (default `0` = TubeAlfred off), `whisper` (default `false`), `whisper_max` (default `5`). Runs `backfill.py --upgrade-ytdlp-on-fail`, commits `data/youtube/`. The TubeAlfred key is read from `secrets.TUBEALFRED_API_KEY`; if the secret is missing, the source is skipped with a clear warning and the job does not fail.
- Both workflows run 1 job, use `astral-sh/setup-uv` with uv-managed Python 3.12, `actions/cache` for the pinned yt-dlp binary (`~/.cache/yt-dlp/yt-dlp`, key `yt-dlp-<os>-2026.12.12`), the uv cache and (backfill) the whisper model cache. They share the concurrency group `youtube-pipeline` (`cancel-in-progress: false`), so the YouTube pipeline never runs in parallel with itself and total parallel jobs stay <= 8.

To continue a partially finished backfill: dispatch `youtube-backfill.yml` again (or rerun `backfill.py`). RSS + cached listings are reused; only `pending`/`failed` videos are attempted, up to `max_transcripts` per run. To cover more uploads per channel than the latest 500, pass `--max-list 0` (all uploads; slower).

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

## First backfill status (as of 2026-12-29 00:10 UTC)

| Channel | Uploads listed (cap 500) | Catalog rows (RSS) | Transcripts |
| --- | ---: | ---: | ---: |
| XTrader猫姐美股 | 255 | 15 | 0 |
| ARK Invest | 500 (capped) | 15 | 0 |
| Brooks Trading Course | 498 | 15 | 0 |
| 罗尼交易指南 | 500 (capped) | 15 | 0 |
| The Rumers | 71 | 15 | 0 |
| StockTalkwithJay美股 | 240 | 15 | 0 |
| 投机实验室 | 174 | 15 | 0 |
| 美股投资网 | 483 | 15 | 0 |
| The Inner Circle Trader | 500 (capped) | 15 | 0 |
| Money or Life 美股频道 | 348 | 15 | 0 |
| 牛顿师兄 | 447 | 15 | 0 |
| **Total** | **4,016** | **165** | **0** |

- In git: `data/youtube/catalog.jsonl` (165 rows, all `transcript_status: pending`), `data/youtube/uploads/*.json` (11 listing caches), `data/youtube/manifest.json`. No `data/youtube/transcripts/` files yet.
- Remaining backfill: 165 catalog videos + 4,016 listed uploads (4,013 not yet in the catalog). The exact count inside the 12-month window is unknown until upload dates are resolved from metadata, which is blocked. The 3 channels capped at 500 uploads need `--max-list 0` to list older uploads.
- Blocked fetches (2026-12-28 23:47 UTC, Buffy cloud VM, egress 147.135.105.33): every metadata/player request -> `Sign in to confirm you're not a bot`; 3 blocked errors; exit code 3; 0 transcripts.
- Blocked fetches (2026-12-29 00:06 UTC, GitHub Actions `youtube-backfill.yml` run 52413949864, Azure eastus2): same block on the first 3 channels; exit code 3 -> workflow warning; 0 transcript attempts; 0 transcripts; data commit `7aa0927`.
- TubeAlfred: no CLI and no key in the Buffy VM or in Actions, so the limited-credit fallback was not used.
- To unblock: run from an IP YouTube allows (residential machine: `uv run python scripts/youtube/backfill.py --months 12 --max-transcripts 150`, repeat until remaining is 0), or give yt-dlp authenticated YouTube cookies, or add a transcript API key (Manifold, 250 free credits/month) as fallback.

## Order of work

1. ~~Build extractor scripts + tests (yt-dlp wrapper, RSS check, catalog merge, manifest).~~ Done 2026-12-28.
2. ~~Collect channel list from user~~ (11 channels in `channels.yaml`); backfill in progress.
3. Classify, then feed into think/score/backtest phases.
