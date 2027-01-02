#!/usr/bin/env python3
"""Low-resolution video frame review helper for blocked claim specs.

Downloads video-only 360p/144p files through the free proxy route with
yt-dlp, cuts frames with ffmpeg, and maps claim quote fields to timed
transcript segments. Frame images and videos stay outside git.

Examples:
    python scripts/claims/frame_review.py download --proxies-file /tmp/proxies.txt \
        --videos mHEBxLluTVE --out-dir /tmp/review2 --tasks .tmp/review2/task.json
    python scripts/claims/frame_review.py frames --video /tmp/review2/mHEBxLluTVE.mp4 \
        --times 118,122,135 --out-dir /tmp/review2/frames
"""

from __future__ import annotations

import argparse
import glob
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FORMAT = "134/160/269"
DEFAULT_PROXIES = [
    "http://80.209.227.196:8443",
    "http://102.244.78.61:8080",
    "http://206.245.166.167:8443",
    "http://87.192.135.38:8080",
]


def _ytdlp() -> str:
    local = ROOT / ".venv" / "bin" / "yt-dlp"
    if local.is_file():
        return str(local)
    found = shutil.which("yt-dlp")
    if not found:
        raise SystemExit("yt-dlp not found (install it or use the repo .venv)")
    return found


def _ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if not found:
        raise SystemExit("ffmpeg not found on PATH")
    return found


def load_proxies(proxies: str | None, proxies_file: str | None) -> list[str]:
    values: list[str] = []
    if proxies:
        values.extend(p.strip() for p in proxies.split(","))
    if proxies_file:
        path = Path(proxies_file)
        values.extend(line.strip() for line in path.read_text(encoding="utf-8").splitlines())
    values = [v for v in dict.fromkeys(values) if v]
    return values or list(DEFAULT_PROXIES)


def _existing_video(out_dir: Path, video_id: str) -> Path | None:
    for ext in ("mp4", "webm", "mkv"):
        candidate = out_dir / f"{video_id}.{ext}"
        if candidate.is_file() and candidate.stat().st_size > 100_000:
            return candidate
    return None


def download_one(
    video_id: str,
    out_dir: Path,
    proxies: list[str],
    fmt: str = DEFAULT_FORMAT,
    timeout: int = 180,
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    existing = _existing_video(out_dir, video_id)
    if existing:
        return {"video_id": video_id, "status": "cached", "path": str(existing), "proxy": None}
    url = f"https://www.youtube.com/watch?v={video_id}"
    last_error = ""
    for proxy in proxies:
        cmd = [
            _ytdlp(),
            "--proxy",
            proxy,
            "--no-playlist",
            "-f",
            fmt,
            "--no-audio",
            "--no-progress",
            "--retries",
            "2",
            "--socket-timeout",
            "20",
            "-o",
            str(out_dir / "%(id)s.%(ext)s"),
            url,
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            last_error = "timeout"
            continue
        found = _existing_video(out_dir, video_id)
        if proc.returncode == 0 and found:
            return {"video_id": video_id, "status": "downloaded", "path": str(found), "proxy": proxy}
        tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-1:] or [""]
        last_error = tail[0][:240]
    return {"video_id": video_id, "status": "failed", "path": None, "proxy": None, "error": last_error}


def cmd_download(args: argparse.Namespace) -> int:
    video_ids = list(args.videos or [])
    if args.videos_file:
        for line in Path(args.videos_file).read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.lstrip().startswith("#"):
                video_ids.append(line.strip().split()[0])
    if args.tasks:
        task = json.loads(Path(args.tasks).read_text(encoding="utf-8"))
        for row in task.get("claims", []):
            video_ids.append(row["source_id"])
    if args.video_ids:
        video_ids.extend(v.strip() for v in args.video_ids.split(",") if v.strip())
    video_ids = list(dict.fromkeys(video_ids))
    if not video_ids:
        raise SystemExit("no video ids given")
    proxies = load_proxies(args.proxies, args.proxies_file)
    results = []
    for video_id in video_ids:
        result = download_one(video_id, Path(args.out_dir), proxies, fmt=args.format, timeout=args.timeout)
        results.append(result)
        print(json.dumps(result, ensure_ascii=False), flush=True)
    if args.report:
        Path(args.report).write_text(json.dumps({"videos": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if all(r["status"] != "failed" for r in results) else 1


def cmd_frames(args: argparse.Namespace) -> int:
    video = Path(args.video)
    if not video.is_file():
        raise SystemExit(f"missing video: {video}")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    times = [float(t.strip()) for t in args.times.split(",") if t.strip()]
    results = []
    for t in times:
        label = f"{args.prefix or video.stem}_{int(round(t)):04d}s.png"
        out = out_dir / label
        vf = []
        if args.crop:
            crop = args.crop.strip()
            match = re.match(r"^(\d+)x(\d+)\+(\d+)\+(\d+)$", crop)
            if match:
                crop = ":".join(match.groups())
            vf.append(f"crop={crop}")
        if args.scale and float(args.scale) != 1.0:
            vf.append(f"scale=iw*{args.scale}:ih*{args.scale}:flags=lanczos")
        cmd = [_ffmpeg(), "-hide_banner", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1"]
        if vf:
            cmd += ["-vf", ",".join(vf)]
        cmd += ["-y", str(out)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        results.append({"time": t, "path": str(out) if proc.returncode == 0 else None, "error": proc.stderr.strip()[-200:] or None})
    print(json.dumps({"video": str(video), "frames": results}, ensure_ascii=False, indent=2))
    return 0 if all(r["path"] for r in results) else 1


def _norm(text: str) -> str:
    return re.sub(r"[\s,，。！？、；：,.!?;:()（）“”\"'\-]", "", text or "")


def _bigrams(text: str) -> set[str]:
    return {text[i : i + 2] for i in range(max(0, len(text) - 1))}


def load_transcript(video_id: str) -> dict | None:
    for path in glob.glob(str(ROOT / "data" / "youtube" / "transcripts" / "*" / "*.jsonl")):
        for line in Path(path).read_text(encoding="utf-8", errors="ignore").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("video_id") == video_id:
                return row
    return None


def best_span(segments: list[dict], text: str) -> dict | None:
    t = _norm(text)
    if not t or not segments:
        return None
    tb = _bigrams(t)
    best = (0.0, None, None, "")
    for i in range(len(segments)):
        joined = ""
        chunk_text = []
        for j in range(i, min(i + 10, len(segments))):
            joined += _norm(segments[j].get("text", ""))
            chunk_text.append(segments[j].get("text", ""))
            if len(joined) > max(len(t) + 30, 100):
                break
            score = len(tb & _bigrams(joined)) / max(1, len(tb))
            if score > best[0]:
                best = (score, float(segments[i]["start"]), float(segments[j]["end"]), " ".join(chunk_text))
    if best[1] is None or best[0] < 0.25:
        return None
    return {"score": round(best[0], 3), "start": best[1], "end": best[2], "text": best[3]}


def cmd_claim_times(args: argparse.Namespace) -> int:
    row = None
    for line in (ROOT / "data" / "claims" / "index.jsonl").read_text(encoding="utf-8").splitlines():
        item = json.loads(line)
        if item.get("claim_id") == args.claim_id:
            row = item
            break
    if not row:
        raise SystemExit(f"claim not found: {args.claim_id}")
    transcript = load_transcript(row["source_id"])
    if not transcript:
        raise SystemExit(f"transcript not found for {row['source_id']}")
    segments = transcript.get("segments") or []
    spans = {}
    for field in ("entry_rule", "stop_rule", "target_rule", "exit_rule", "risk_rule"):
        span = best_span(segments, row.get(field) or "")
        if span:
            spans[field] = span
    print(
        json.dumps(
            {
                "claim_id": row["claim_id"],
                "source_id": row["source_id"],
                "title": row.get("title"),
                "timeframe": row.get("timeframe"),
                "assets": row.get("assets"),
                "direction": row.get("direction"),
                "transcript_source": transcript.get("transcript_source"),
                "segments": len(segments),
                "duration": transcript.get("duration"),
                "spans": spans,
                "fields": {f: row.get(f) for f in ("entry_rule", "stop_rule", "target_rule", "exit_rule", "risk_rule") if row.get(f)},
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Frame review helper for blocked specs.")
    sub = parser.add_subparsers(dest="command", required=True)

    dl = sub.add_parser("download", help="Download low-res video-only files through free proxies.")
    dl.add_argument("--videos", nargs="*", help="Video ids")
    dl.add_argument("--video-ids", help="Comma-separated video ids")
    dl.add_argument("--videos-file", help="File with one video id per line")
    dl.add_argument("--tasks", help="Task JSON with claims[].source_id")
    dl.add_argument("--out-dir", required=True)
    dl.add_argument("--proxies", help="Comma-separated proxy URLs")
    dl.add_argument("--proxies-file", help="File with one proxy URL per line")
    dl.add_argument("--format", default=DEFAULT_FORMAT, help="yt-dlp format selector")
    dl.add_argument("--timeout", type=int, default=180, help="Per-proxy timeout in seconds")
    dl.add_argument("--report", help="Write download results JSON")
    dl.set_defaults(func=cmd_download)

    fr = sub.add_parser("frames", help="Cut frames from a downloaded video.")
    fr.add_argument("--video", required=True)
    fr.add_argument("--times", required=True, help="Comma-separated seconds")
    fr.add_argument("--out-dir", required=True)
    fr.add_argument("--prefix", help="Output filename prefix")
    fr.add_argument("--crop", help="Optional ffmpeg crop WxH+X+Y or W:H:X:Y")
    fr.add_argument("--scale", type=float, default=1.0, help="Optional upscale factor")
    fr.set_defaults(func=cmd_frames)

    ct = sub.add_parser("claim-times", help="Map claim fields to transcript segment spans.")
    ct.add_argument("--claim-id", required=True)
    ct.set_defaults(func=cmd_claim_times)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
