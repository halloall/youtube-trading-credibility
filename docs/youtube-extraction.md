# YouTube information extraction: plan, limits and schedule

Goal: keep a clean catalog of videos + transcripts for tracked trading creators, cheaply and without blocks.

## What we store per video

- video_id, channel_id, channel_handle, title, published_at (UTC), duration, language (manual/auto captions), url, description.
- transcript text with timestamps, source (manual / auto / TubeAlfred), fetch time.
- Later: classification (strategy / pick / fundamentals / other) and extracted picks.

Storage: JSONL per channel in repo while small (transcripts are ~10-50 KB each; ~2,000 videos is under ~100 MB); move to GitHub Releases if over 100 MB. Cache by video_id so nothing is fetched twice.

## Sources and limits

| Source | Cost | Limit | Use for |
| --- | --- | --- | --- |
| YouTube RSS feed (`youtube.com/feeds/videos.xml?channel_id=...`) | free | last 15 uploads, no transcript | daily new-video check |
| yt-dlp (direct in scripts) | free | may be blocked on cloud IP; needs throttling | channel uploads list + transcripts in bulk |
| TubeAlfred CLI (our key) | credits (free plan = 50/month, resets monthly) | small budget | channel discovery search, gap filling when yt-dlp fails |
| Freebuff session on user's computer (hallo) | user's Freebuff hours | residential IP | fallback for transcripts if cloud IP is blocked |

TubeAlfred balance cannot be checked with the current key (no billing.read scope). Assume <= 50 credits/month. Spend at most ~10/month on discovery search and keep the rest for gaps.

Other limits: YouTube throttles bursts. yt-dlp concurrency 2-3, sleep 2-5 s between requests, retry with backoff, cap 150-200 transcripts per run. Request only ONE subtitle language per video (multiple languages in one call hit HTTP 429). GitHub Actions on a public repo is free; keep <= 8 parallel jobs total.

### yt-dlp test (2026-12-28, Buffy cloud)

Installed yt-dlp 2026.12.12 binary. Fetched auto subtitles for a test video successfully (en VTT file), then got HTTP 429 on the 4th subtitle track in the same call. Conclusion: the free local route works from cloud; fetch one language per video, throttle.

## Hosted YouTube APIs evaluated (2026-12-28)

| Option | Free allowance | Cost per transcript | Verdict |
| --- | --- | --- | --- |
| TubeAlfred (installed) | 50 credits/month | 1 credit | keep as-is, discovery + gaps |
| Manifold MCP | 250 credits/month, resets monthly | from 1 credit | best free fallback; needs user signup + API key |
| TranscriptAPI | 100 starter credits (expire in 90 days); free video info + latest-videos RSS | 1 credit | good paid option ($5/mo = 1,000 credits); free tier one-time only |
| HasData | 1,000 credits/month = ~100 calls | 10 credits per call | costly per call; 100 calls/month OK for discovery/comments only |
| BulkTranscripts, TranscriptFetch | ChatGPT/Claude apps | n/a | not usable from Buffy scripts; skip |
| anaisbetts/mcp-youtube | MIT, local, stdio MCP | free via yt-dlp | thin wrapper over yt-dlp; we call yt-dlp directly, so not needed |

Decision: yt-dlp direct is primary (free, unlimited, tested working). TubeAlfred stays. If cloud IP blocks yt-dlp, add Manifold as the fallback with a user-provided key.

## Pipeline stages

1. **Channel registry** (`data/youtube/channels.yaml`): channel_id, handle, language, notes, date added. Seed with user's list (10-20 channels). Until the user gives names, discover candidates with TubeAlfred search (few credits) plus known channels.
2. **Backfill (one-off):** for each seed channel, list uploads for the last 12 months (yt-dlp flat playlist, then RSS/YouTube page). Fetch transcripts day by day in batches of <= 200/run. Save as JSONL -> Parquet (zstd 17).
3. **Daily monitor (GitHub Actions cron, 06:00 UTC):** read RSS for every channel (free, fast), compare with catalog, fetch transcripts for new videos only, commit new rows + manifest. Manual trigger for backfill.
4. **Classification (Freebuff session, after each batch):** LLM sorts each video into strategy / pick / fundamentals / other and extracts picks (ticker, direction, date). Runs as a separate heavy-coding session, not inside Actions.

## Schedule

| When | What | Runs on |
| --- | --- | --- |
| Now (one-off) | Seed registry + 12-month backfill in batches | Actions manual run / local session |
| Weekly, Mon 05:00 UTC | Channel discovery via TubeAlfred search (<= 3 calls), review new channels | Actions manual or Buffy trigger |
| Daily, 06:00 UTC | RSS check + fetch new transcripts | GitHub Actions cron |
| After each new batch | Classify new videos, update catalog | Freebuff session (effort ultra) |
| Daily 08:00 ET (later phase) | English brief of red-list non-EN/ZH videos | Buffy |

## Order of work

1. Build extractor scripts + tests (yt-dlp wrapper, RSS check, catalog merge, manifest).
2. Collect channel list from user, backfill.
3. Classify, then feed into think/score/backtest phases.
