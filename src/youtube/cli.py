"""Command line interface for the YouTube extractor (also importable as a library)."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from .catalog import catalog_path, load_catalog
from .channels import Channel, load_channels, select_channels
from .constants import (
    APIFY_DEFAULT_MONTHLY_CAP,
    DEFAULT_MAX_LIST,
    DEFAULT_MAX_TRANSCRIPTS,
    DEFAULT_MONITOR_MAX_TRANSCRIPTS,
    MAX_RETRIES,
    PROXY_MAX_TRIES_DEFAULT,
    PROXY_POOL_SIZE_DEFAULT,
    SLEEP_MAX_SECONDS,
    SLEEP_MIN_SECONDS,
    SUPADATA_DEFAULT_MONTHLY_CAP,
    TUBEALFRED_DEFAULT_MONTHLY_CAP,
    WEBDL_DEFAULT_MONTHLY_CAP,
    WHISPER_MAX_PER_RUN,
    WHISPER_MAX_WALL_MINUTES_DEFAULT,
    YTDLP_PINNED_VERSION,
    default_channels_file,
    default_data_dir,
)
from .exporter import export_transcripts_parquet
from .manifest import build_manifest, manifest_path, save_manifest, uploads_path
from .rss import fetch_channel_rss
from .runner import (
    run_backfill,
    run_fetch_ids,
    run_list_uploads,
    run_monitor,
)
from .util import atomic_write_json, read_jsonl, utcnow_iso, write_jsonl
from .ytdlp import YtdlpClient


def _log(msg: str) -> None:
    print(msg, flush=True)


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--data-dir", default=None, help="Data directory (default: data/youtube)")
    parser.add_argument("--channels-file", default=None, help="Channel registry (default: <data-dir>/channels.yaml)")
    parser.add_argument("--ytdlp-bin", default=None, help="yt-dlp executable (default: YTDLP_BIN, PATH, .venv or module)")
    parser.add_argument("--sleep-min", type=float, default=SLEEP_MIN_SECONDS, help="Minimum sleep between videos (s)")
    parser.add_argument("--sleep-max", type=float, default=SLEEP_MAX_SECONDS, help="Maximum sleep between videos (s)")
    parser.add_argument("--max-retries", type=int, default=MAX_RETRIES, help="Retries per yt-dlp call (backoff)")
    parser.add_argument("--upgrade-ytdlp-on-fail", action="store_true", help="Try 'yt-dlp -U' once when extraction fails")


def _add_transcript_source_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--source",
        choices=("auto", "ytdlp", "apify", "supadata", "tubealfred", "whisper"),
        default="auto",
        help=(
            "Transcript source: auto = yt-dlp, then Apify batches, then Supadata for Apify "
            "TranscriptsDisabled ids, then whisper; apify = Apify batches only; supadata = Supadata only; "
            "tubealfred = extra option, off by default (default: auto)"
        ),
    )
    parser.add_argument(
        "--apify-max-runs",
        type=int,
        default=0,
        help="Max Apify runs (successful transcripts, $0.00276 each) to spend in this run (default 0 = Apify off)",
    )
    parser.add_argument(
        "--apify-monthly-cap",
        type=int,
        default=APIFY_DEFAULT_MONTHLY_CAP,
        help=f"Monthly Apify run cap from the ledger (default {APIFY_DEFAULT_MONTHLY_CAP})",
    )
    parser.add_argument(
        "--supadata-max-credits",
        type=int,
        default=0,
        help="Max Supadata credits (2 credits/minute of generated transcript) to spend in this run (default 0 = Supadata off)",
    )
    parser.add_argument(
        "--supadata-monthly-cap",
        type=int,
        default=SUPADATA_DEFAULT_MONTHLY_CAP,
        help=f"Monthly Supadata credit cap from the ledger (default {SUPADATA_DEFAULT_MONTHLY_CAP})",
    )
    parser.add_argument(
        "--tubealfred-max-credits",
        type=int,
        default=0,
        help="Max TubeAlfred credits to spend in this run (default 0 = TubeAlfred off)",
    )
    parser.add_argument(
        "--tubealfred-monthly-cap",
        type=int,
        default=TUBEALFRED_DEFAULT_MONTHLY_CAP,
        help=f"Monthly TubeAlfred credit cap from the ledger (default {TUBEALFRED_DEFAULT_MONTHLY_CAP})",
    )
    parser.add_argument(
        "--webdl-max-requests",
        type=int,
        default=0,
        help=(
            "Max loader.to/p.savenow.to audio requests this run for the whisper first audio route "
            "(default 0 = webdl off; free key has 25 requests on the account)"
        ),
    )
    parser.add_argument(
        "--webdl-monthly-cap",
        type=int,
        default=WEBDL_DEFAULT_MONTHLY_CAP,
        help=f"Monthly webdl request cap from the ledger (default {WEBDL_DEFAULT_MONTHLY_CAP})",
    )
    parser.add_argument(
        "--proxy-max-tries",
        type=int,
        default=PROXY_MAX_TRIES_DEFAULT,
        help=(
            "Max free HTTP proxies to try per video for the yt-dlp audio path "
            f"(default {PROXY_MAX_TRIES_DEFAULT}; 0 = proxy pool off)"
        ),
    )
    parser.add_argument(
        "--proxy-pool-size",
        type=int,
        default=PROXY_POOL_SIZE_DEFAULT,
        help=(
            "Probe only the first N proxies from each free list source (monosans http, "
            "roosterkid https, ALIILAPRO http, monosans socks5, proxifly, proxyscrape) "
            f"and keep up to N working proxies (default {PROXY_POOL_SIZE_DEFAULT})"
        ),
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="youtube-extract",
        description="YouTube video/transcript extractor for the trading creator credibility tracker.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # channels ---------------------------------------------------------------
    p = sub.add_parser("channels", help="List tracked channels from channels.yaml")
    p.add_argument("--channels-file", default=None)
    p.add_argument("--json", action="store_true")

    # rss --------------------------------------------------------------------
    p = sub.add_parser("rss", help="Fetch YouTube RSS feeds and print latest uploads (free, no key)")
    p.add_argument("--channel", default="all", help="Channel id/handle/name or comma list (default: all)")
    p.add_argument("--new-only", action="store_true", help="Print only videos that are not in the catalog yet")
    p.add_argument("--channels-file", default=None)
    p.add_argument("--data-dir", default=None)
    p.add_argument("--json-out", default=None, help="Write the listed videos to a JSON file")
    p.add_argument("--quiet", action="store_true")

    # list-uploads -----------------------------------------------------------
    p = sub.add_parser("list-uploads", help="Flat-playlist upload listing for one channel, filtered by date range")
    _add_common(p)
    p.add_argument("--channel", required=True, help="Channel id/handle/name")
    p.add_argument("--months", type=int, default=12, help="Only keep uploads from the last N months (default: 12)")
    p.add_argument("--limit", type=int, default=DEFAULT_MAX_LIST, help="Max newest uploads to list (0 = all)")
    p.add_argument("--refresh", action="store_true", help="Ignore cached listing")
    p.add_argument("--no-date-filter", action="store_true", help="Print the raw flat listing without metadata/date probing")
    p.add_argument("--out", default=None, help="Write JSONL rows to this file instead of stdout")

    # monitor ----------------------------------------------------------------
    p = sub.add_parser("monitor", help="Daily RSS monitor: list new videos and optionally fetch their transcripts")
    _add_common(p)
    p.add_argument("--channel", default="all")
    p.add_argument("--fetch", action="store_true", help="Fetch transcripts for new (and pending) videos")
    p.add_argument("--max-transcripts", type=int, default=DEFAULT_MONITOR_MAX_TRANSCRIPTS)
    p.add_argument("--whisper", action="store_true", help="Use whisper fallback when a video has no captions")
    p.add_argument("--whisper-max", type=int, default=WHISPER_MAX_PER_RUN, help="Max whisper transcriptions per run")
    p.add_argument("--out", default=None, help="Write the list of new videos to a JSON file")
    p.add_argument("--dry-run", action="store_true", help="Do not write catalog/manifest/transcripts")

    # fetch ------------------------------------------------------------------
    p = sub.add_parser("fetch", help="Fetch transcripts for explicit video ids")
    _add_common(p)
    p.add_argument("--video-id", action="append", default=[], help="Video id (repeatable)")
    p.add_argument("--from-file", default=None, help="File with one video id per line (or JSONL with video_id)")
    p.add_argument("--channel", default=None, help="Channel for video ids that are not in the catalog yet")
    p.add_argument("--max-transcripts", type=int, default=DEFAULT_MAX_TRANSCRIPTS)
    _add_transcript_source_args(p)
    p.add_argument("--whisper", action="store_true")
    p.add_argument("--whisper-max", type=int, default=WHISPER_MAX_PER_RUN)

    # backfill ---------------------------------------------------------------
    p = sub.add_parser("backfill", help="Backfill uploads + transcripts for tracked channels over the last N months")
    _add_common(p)
    p.add_argument("--channel", default="all", help="Channel id/handle/name, comma list, or all (default: all)")
    p.add_argument("--months", type=int, default=12, help="Months of uploads to cover (default: 12)")
    p.add_argument("--max-transcripts", type=int, default=DEFAULT_MAX_TRANSCRIPTS, help="Cap attempts per run (default: 150)")
    p.add_argument("--max-list", type=int, default=DEFAULT_MAX_LIST, help="Max newest uploads per channel to list (0 = all)")
    p.add_argument("--refresh-listing", action="store_true", help="Ignore cached upload listings")
    p.add_argument(
        "--apify-promoted-only",
        action="store_true",
        help="Keep Apify batch transcript work on the 9 promoted channels while RSS/listing covers the selected channels",
    )
    p.add_argument("--skip-transcripts", action="store_true", help="Only refresh RSS + upload listings")
    _add_transcript_source_args(p)
    p.add_argument("--whisper", action="store_true", help="Opt-in whisper fallback for videos without captions")
    p.add_argument(
        "--free-captions",
        action="store_true",
        help="Try the keyless free caption routes before audio in whisper source runs (order by remaining daily quota)",
    )
    p.add_argument("--whisper-max", type=int, default=WHISPER_MAX_PER_RUN, help="Max whisper transcriptions per run (whisper source batches by audio time instead)")
    p.add_argument("--whisper-max-audio-minutes", type=float, default=90.0, help="Audio minutes per whisper batch (default: 90)")
    p.add_argument(
        "--whisper-max-wall-minutes",
        type=float,
        default=WHISPER_MAX_WALL_MINUTES_DEFAULT,
        help=(
            "Wall-clock window per whisper batch in minutes; the audio-minute cap is derived "
            "from the measured realtime factor so the batch fits one command window "
            f"(default: {WHISPER_MAX_WALL_MINUTES_DEFAULT:g}; 0 = audio cap only)"
        ),
    )
    p.add_argument(
        "--whisper-realtime-factor",
        type=float,
        default=0.0,
        help="Override the measured realtime factor used for batch sizing (default 0 = use whisper_status.json, then 0.3)",
    )
    p.add_argument("--whisper-max-videos", type=int, default=0, help="Optional video count cap for a whisper batch (default 0 = no count cap)")
    p.add_argument("--resume", action="store_true", help="Continue from catalog state (skip rows already transcribed)")
    p.add_argument("--dry-run", action="store_true", help="RSS seed only; write nothing")

    # export -----------------------------------------------------------------
    p = sub.add_parser("export", help="Export transcript JSONL to Parquet with zstd (level 17)")
    p.add_argument("--data-dir", default=None)
    p.add_argument("--out", default=None, help="Output parquet path (default: <data-dir>/parquet/transcripts.parquet)")
    p.add_argument("--compression-level", type=int, default=17)

    # status -----------------------------------------------------------------
    p = sub.add_parser("status", help="Show catalog/transcript counts from data/youtube")
    p.add_argument("--data-dir", default=None)
    p.add_argument("--channels-file", default=None)
    p.add_argument("--json", action="store_true")

    # check-ytdlp ------------------------------------------------------------
    p = sub.add_parser("check-ytdlp", help="Show the yt-dlp version and the pinned version")
    p.add_argument("--ytdlp-bin", default=None)

    return parser


# --------------------------------------------------------------------------- commands


def _cmd_channels(args) -> int:
    channels = load_channels(args.channels_file)
    if args.json:
        print(json.dumps([ch.to_dict() for ch in channels], ensure_ascii=False, indent=2))
        return 0
    print(f"{'channel_id':<26} {'handle':<28} {'lang':<9} name")
    for ch in channels:
        print(f"{ch.id:<26} {ch.handle:<28} {ch.lang:<9} {ch.name}")
    print(f"{len(channels)} channels")
    return 0


def _cmd_rss(args) -> int:
    data_dir = Path(args.data_dir) if args.data_dir else default_data_dir()
    channels = select_channels(load_channels(args.channels_file or default_channels_file()), args.channel)
    catalog = load_catalog(catalog_path(data_dir)) if args.new_only else {}
    log = (lambda msg: None) if args.quiet else _log
    all_rows: list[dict] = []
    for ch in channels:
        try:
            rows = fetch_channel_rss(ch.id)
        except Exception as exc:  # noqa: BLE001
            log(f"[rss] {ch.name}: ERROR {exc}")
            continue
        new_count = 0
        for row in rows:
            is_new = row["video_id"] not in catalog
            record = {**row, "channel_id": ch.id, "channel_name": row.get("channel_name") or ch.name, "is_new": is_new}
            if args.new_only and not is_new:
                continue
            if is_new:
                new_count += 1
            all_rows.append(record)
            log(
                "{flag} {vid} | {cid} | {pub} | {title}".format(
                    flag="NEW" if is_new else "   ",
                    vid=row["video_id"],
                    cid=ch.id,
                    pub=row.get("published_at") or "?",
                    title=str(row.get("title") or "")[:90],
                )
            )
        log(f"[rss] {ch.name}: {len(rows)} entries, {new_count} new")
        time.sleep(0.3)
    if args.json_out:
        atomic_write_json(Path(args.json_out), {"generated_at": utcnow_iso(), "videos": all_rows})
    log(f"[rss] {len(channels)} channels, {len(all_rows)} videos listed")
    return 0


def _cmd_list_uploads(args) -> int:
    rows, exit_code = run_list_uploads(
        data_dir=args.data_dir,
        channels_file=args.channels_file,
        channel_spec=args.channel,
        months=args.months,
        limit=args.limit,
        refresh=args.refresh,
        no_date_filter=args.no_date_filter,
        sleep_min=args.sleep_min,
        sleep_max=args.sleep_max,
        max_retries=args.max_retries,
        upgrade_on_fail=args.upgrade_ytdlp_on_fail,
        ytdlp_bin=args.ytdlp_bin,
        log=_log,
    )
    if args.out:
        write_jsonl(Path(args.out), rows)
        _log(f"[list-uploads] wrote {len(rows)} rows to {args.out}")
    else:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False))
    return exit_code


def _cmd_monitor(args) -> int:
    _, exit_code = run_monitor(
        data_dir=args.data_dir,
        channels_file=args.channels_file,
        channel_spec=args.channel,
        fetch=args.fetch,
        max_transcripts=args.max_transcripts,
        whisper=args.whisper,
        whisper_max=args.whisper_max,
        dry_run=args.dry_run,
        out_path=args.out,
        sleep_min=args.sleep_min,
        sleep_max=args.sleep_max,
        max_retries=args.max_retries,
        upgrade_on_fail=args.upgrade_ytdlp_on_fail,
        ytdlp_bin=args.ytdlp_bin,
        log=_log,
    )
    return exit_code


def _read_video_ids(path: Path) -> list[str]:
    ids: list[str] = []
    if path.suffix.lower() == ".jsonl":
        for row in read_jsonl(path):
            vid = str(row.get("video_id") or "").strip()
            if vid:
                ids.append(vid)
    else:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("{"):
                try:
                    obj = json.loads(line)
                    vid = str(obj.get("video_id") or "").strip()
                    if vid:
                        ids.append(vid)
                        continue
                except ValueError:
                    pass
            ids.append(line.split()[0])
    return ids


def _cmd_fetch(args) -> int:
    video_ids = list(args.video_id or [])
    if args.from_file:
        video_ids.extend(_read_video_ids(Path(args.from_file)))
    if not video_ids:
        _log("No video ids given (use --video-id or --from-file)")
        return 1
    _, exit_code = run_fetch_ids(
        video_ids,
        data_dir=args.data_dir,
        channels_file=args.channels_file,
        channel_spec=args.channel,
        max_transcripts=args.max_transcripts,
        source=args.source,
        whisper=args.whisper,
        whisper_max=args.whisper_max,
        tubealfred_max_credits=args.tubealfred_max_credits,
        tubealfred_monthly_cap=args.tubealfred_monthly_cap,
        apify_max_runs=args.apify_max_runs,
        apify_monthly_cap=args.apify_monthly_cap,
        supadata_max_credits=args.supadata_max_credits,
        supadata_monthly_cap=args.supadata_monthly_cap,
        webdl_max_requests=args.webdl_max_requests,
        webdl_monthly_cap=args.webdl_monthly_cap,
        proxy_max_tries=args.proxy_max_tries,
        proxy_pool_size=args.proxy_pool_size,
        sleep_min=args.sleep_min,
        sleep_max=args.sleep_max,
        max_retries=args.max_retries,
        upgrade_on_fail=args.upgrade_ytdlp_on_fail,
        ytdlp_bin=args.ytdlp_bin,
        log=_log,
    )
    return exit_code


def _cmd_backfill(args) -> int:
    _, exit_code = run_backfill(
        data_dir=args.data_dir,
        channels_file=args.channels_file,
        channel_spec=args.channel,
        months=args.months,
        max_transcripts=args.max_transcripts,
        max_list=args.max_list,
        refresh_listing=args.refresh_listing,
        apify_promoted_only=args.apify_promoted_only,
        skip_transcripts=args.skip_transcripts,
        source=args.source,
        whisper=args.whisper,
        free_captions=args.free_captions,
        whisper_max=args.whisper_max,
        whisper_max_audio_minutes=args.whisper_max_audio_minutes,
        whisper_max_wall_minutes=args.whisper_max_wall_minutes,
        whisper_realtime_factor=args.whisper_realtime_factor,
        whisper_max_videos=args.whisper_max_videos,
        resume=args.resume,
        tubealfred_max_credits=args.tubealfred_max_credits,
        tubealfred_monthly_cap=args.tubealfred_monthly_cap,
        apify_max_runs=args.apify_max_runs,
        apify_monthly_cap=args.apify_monthly_cap,
        supadata_max_credits=args.supadata_max_credits,
        supadata_monthly_cap=args.supadata_monthly_cap,
        webdl_max_requests=args.webdl_max_requests,
        webdl_monthly_cap=args.webdl_monthly_cap,
        proxy_max_tries=args.proxy_max_tries,
        proxy_pool_size=args.proxy_pool_size,
        dry_run=args.dry_run,
        sleep_min=args.sleep_min,
        sleep_max=args.sleep_max,
        max_retries=args.max_retries,
        upgrade_on_fail=args.upgrade_ytdlp_on_fail,
        ytdlp_bin=args.ytdlp_bin,
        log=_log,
    )
    return exit_code


def _cmd_export(args) -> int:
    result = export_transcripts_parquet(args.data_dir, args.out, compression_level=args.compression_level)
    _log(f"[export] wrote {result['rows']} transcripts to {result['path']} ({result['bytes']} bytes, {result['compression']})")
    return 0


def _cmd_status(args) -> int:
    data_dir = Path(args.data_dir) if args.data_dir else default_data_dir()
    channels = load_channels(args.channels_file or default_channels_file())
    manifest = build_manifest(data_dir, channels, last_run=None)
    last_run = None
    existing = manifest_path(data_dir)
    if existing.exists():
        try:
            last_run = json.loads(existing.read_text(encoding="utf-8")).get("last_run")
        except ValueError:
            last_run = None
    manifest["last_run"] = last_run
    if args.json:
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
        return 0
    totals = manifest["totals"]
    print(f"data dir: {data_dir}")
    print(
        f"{'channel':<30} {'videos':>6} {'dated':>6} {'transcripts':>11} {'manual':>6} {'auto':>5} {'whisper':>7} {'pending':>7} {'unavail':>7} {'failed':>6} {'listed':>6}  latest"
    )
    for cid, entry in manifest["channels"].items():
        print(
            f"{entry['name'][:30]:<30} {entry['catalog_videos']:>6} {entry['catalog_dated']:>6} {entry['transcripts']:>11} "
            f"{entry['manual']:>6} {entry['auto']:>5} {entry['whisper']:>7} {entry['pending']:>7} {entry['unavailable']:>7} "
            f"{entry['failed']:>6} {entry['uploads_listed']:>6}  {entry.get('latest_published_at') or '-'}"
        )
    print(
        "TOTAL: catalog {catalog_videos} | dated {catalog_dated} | transcripts {transcripts} "
        "(manual {manual}, auto {auto}, whisper {whisper}) | pending {pending} | unavailable {unavailable} | "
        "failed {failed} | uploads listed {uploads_listed}".format(**totals)
    )
    if last_run:
        print(
            f"last run: {last_run.get('command')} at {last_run.get('finished_at')} | stop: "
            f"{last_run.get('stop_kind') or 'ok'} {('- ' + str(last_run.get('stop_reason'))) if last_run.get('stop_reason') else ''}"
        )
    return 0


def _cmd_check_ytdlp(args) -> int:
    client = YtdlpClient(ytdlp_bin=args.ytdlp_bin, log=_log)
    installed, matches = client.check_version()
    print(f"yt-dlp: {installed} | pinned: {YTDLP_PINNED_VERSION} | {'match' if matches else 'DIFFERENT'}")
    print(f"command: {' '.join(client.cmd)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    handlers = {
        "channels": _cmd_channels,
        "rss": _cmd_rss,
        "list-uploads": _cmd_list_uploads,
        "monitor": _cmd_monitor,
        "fetch": _cmd_fetch,
        "backfill": _cmd_backfill,
        "export": _cmd_export,
        "status": _cmd_status,
        "check-ytdlp": _cmd_check_ytdlp,
    }
    try:
        return int(handlers[args.command](args) or 0)
    except KeyboardInterrupt:
        print("Interrupted", file=sys.stderr)
        return 130
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
