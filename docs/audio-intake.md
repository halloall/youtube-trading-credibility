# Manual audio intake: one MP3/M4A to one stored transcript

The free proxy route is closed. The one free audio route that works is a web download site used by hand in a browser: the owner converts a queue video to MP3 there, about 10 videos a day, up to 60 minutes each. This page gives the exact steps to turn that MP3 (or M4A) into a normal stored transcript.

No proxy is used, no paid key is used, and the audio file is deleted after the transcript is stored so the repository stays small.

## What the path does

- Script: `scripts/transcribe_audio.py` (logic in `src/youtube/audio_intake.py`).
- Workflow: `.github/workflows/youtube-audio-intake.yml` (manual `workflow_dispatch` only). The audio input is a temporary GitHub Release asset URL; the workflow downloads it into the runner temp folder, never into the repository.
- Model and settings: the same faster-whisper settings as the backfill workflow: model `small` (override with `--model` / the `model` input), CPU `int8`, VAD on, beam 1, no conditioning on previous text, no-speech threshold 0.5, one worker thread per CPU. `--language` / the `language` input takes `auto` (the channel language from `channels.yaml`), `en`, `zh-Hans` or `zh-Hant`.
- Checks: file exists, suffix is `.mp3` or `.m4a`, header (MP3 `ID3`/frame sync or M4A `ftyp`), size above 1 KiB, ffprobe audio duration against the catalog duration (allowed difference `max(30 s, 15 %)`), non-empty text and segments, and the stored-transcript quality flags (`empty`, `too_short`, `truncated`, `repetitive`). A failed check stops before any data change.
- Output: one transcript row in the same schema and at the same path as normal intake: `data/youtube/transcripts/<channel_id>/<YYYY-MM>.jsonl`. It sets the catalog row to `transcript_status: ok`, `transcript_source: whisper`, `transcript_reason: generated_from_audio`, clears `route`, rewrites `whisper_queue.json`, updates `whisper_status.json` (`queue_size`, `remaining_effective_minutes`) and rebuilds `manifest.json`.
- Skip: if the video already has a transcript (catalog status `ok` or a stored transcript row), the script prints a skip line and changes nothing.
- Delete: after the transcript is stored, the script deletes the local audio file(s); the workflow also removes its temporary download folder. `--keep-audio` keeps local files when you run the script yourself.

## Size rule (numbers from one real trial)

Real trial on 2026-12-31 with the real `small` whisper model: a 33.7 s English speech MP3 (`OSR_us_000_0010_8k.wav`, 8 kHz speech, encoded to 16 kHz mono MP3):

| MP3 setting | File size | Measured rate | Length under 25 MiB (26.2 MB) | Length under 25.0 MB | Suggested part length | Part size |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 64 kbps mono | 269,900 bytes (263.6 KiB) | 8,010 bytes/s = 0.481 MB/min | 54 min | 52 min | **50 min** | **24.0 MB** |
| 48 kbps mono | 202,436 bytes (197.7 KiB) | 6,008 bytes/s = 0.360 MB/min | 72 min | 69 min | **68 min** | **24.5 MB** |

The trial transcription itself took 8.2 s wall for the 33.7 s clip (0.24x realtime), gave 407 characters in 10 segments, language `en`, quality `ok` with no flags, queue `1 -> 0`, and the audio was deleted.

**Rule:** use a 64 kbps mono MP3 and keep each file at **50 minutes or less** (about 24.0 MB, safely under 25 MB). At 48 kbps, 68 minutes or less (about 24.5 MB). If the download site gives a higher bitrate (for example 128 kbps), re-encode or split with ffmpeg; for example `ffmpeg -i full.mp3 -ac 1 -ar 16000 -b:a 64k fixed.mp3`.

## Split a longer video into parts (ffmpeg)

Cut the MP3 into 50-minute (3,000 s) parts with a clean re-encode:

```sh
ffmpeg -i full.mp3 -ac 1 -ar 16000 -b:a 64k -f segment -segment_time 3000 -reset_timestamps 1 part_%02d.mp3
```

This writes `part_00.mp3`, `part_01.mp3`, ... in order, each about 24 MB at 64 kbps. Upload each part as its own Release asset and give the asset links in order, separated by commas, in the workflow `audio_url` input. The script transcribes each part, shifts every segment's `start`/`end` by the total duration of the earlier parts, joins the text with single spaces, and writes **one** transcript row for the video. (If you prefer one file, `-c copy` in the same segment command avoids re-encoding, but cuts can be less exact; do not join the parts into one >25 MB file for upload.)

## Exact steps for one video

1. **Pick the next video.** Open `data/youtube/whisper_queue.json` on `main`; `items[0]` is the shortest remaining row. Copy its `video_id`, `url` and `duration` (seconds). Or use the GitHub web view of the file and search for a `video_id`.
2. **Convert it to MP3 by hand.** In your browser, open the web download site, paste the watch URL, choose MP3 audio, and download the file. Aim for 64 kbps mono. Name the local file `<video_id>.mp3` (for example `edoxODS5ykc.mp3`).
3. **Check size and length.** On your machine:

   ```sh
   ls -l <video_id>.mp3
   ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 <video_id>.mp3
   ```

   If it is over 25 MB or longer than 50 minutes at 64 kbps, split it with the ffmpeg command above. (If the site gave a higher bitrate, re-encode to 64 kbps as shown above.)
4. **Put the audio on a temporary GitHub Release.** On GitHub: **Releases -> Draft a new release**. Use a throwaway tag such as `audio-intake-tmp`, attach `<video_id>.mp3` (or every `part_XX.mp3`), and **Publish release** so the asset link is public. Right-click each asset and **Copy link address**. The link looks like:

   `https://github.com/halloall/youtube-trading-credibility/releases/download/audio-intake-tmp/edoxODS5ykc.mp3`

   For parts, keep the links in playback order and separate them with commas.
5. **Run the workflow.** GitHub -> **Actions** -> **YouTube audio intake (manual)** -> **Run workflow**:
   - `video_id`: the id from step 1 (for example `edoxODS5ykc`).
   - `audio_url`: the asset link, or comma-separated part links in order.
   - `language`: `auto` (use the channel language), or `en`, `zh-Hans`, `zh-Hant`.
   - `model`: `small` (the workflow model; change only if you really need a different whisper size).
   - `allow_partial`: leave unchecked. Check it only when you could not get the full video audio (for example the site stopped at 60 minutes) and want to store a partial transcript; the row is marked `partial: true`.
6. **Watch the log.** The job downloads the audio to the runner temp folder, runs the script, and shows lines such as `audio ok`, `part 1/1 done`, `checks: quality=...`, `stored <video_id>`, `deleted audio ...`, `queue N -> N-1`. The `Commit data changes` step commits and pushes the data with the retry helper (`scripts/youtube/push_data_changes.py`, 3 fetch+rebase retries on a rejected push). If the video already had a transcript, the log says `skip ... already has a transcript` and the run exits 0 with no data change.
7. **Clean up the release.** After the run succeeds, delete the temporary release (tag `audio-intake-tmp`) and its asset(s). The audio is already deleted on the runner and was never committed; the repository only gains the transcript and data files.

## Run it locally instead of Actions

```sh
PYTHONPATH=src .venv/bin/python scripts/transcribe_audio.py \
  --video-id edoxODS5ykc --audio edoxODS5ykc.mp3
```

- Parts: add `--audio part_01.mp3` in order (repeat `--audio`).
- Options: `--model small`, `--language auto|en|zh-Hans|zh-Hant`, `--data-dir data/youtube`, `--channels-file <path>`, `--allow-partial`, `--keep-audio`, `--json`.
- It deletes the audio files after storing the transcript (use `--keep-audio` to keep them). `ffmpeg` and `ffprobe` must be on `PATH` (or set `FFMPEG_BIN` for ffmpeg; ffprobe is looked up next to it).

## Limits

- One video per workflow run. The workflow is manual only; it is not on a schedule.
- The workflow `curl` refuses audio files over 100 MB; keep each file under 25 MB as above.
- A failed check or a transcription error exits 1, leaves the catalog, queue and transcript files unchanged, and keeps the audio on the runner for the run log; nothing is committed.
- No proxy, paid API, login or new key is used.
