"""yt-dlp wrapper: flat channel listings, video metadata, one subtitle track, audio.

All calls are sequential and polite by design.  Errors are classified so the
runner can react to rate limits (HTTP 429) and YouTube bot blocks.
"""

from __future__ import annotations

import json
import os
import random
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable

from .constants import (
    DESCRIPTION_MAX_CHARS,
    MAX_RETRIES,
    MIHOMO_PROXY_ENV,
    RATE_LIMIT_BACKOFF_BASE,
    RATE_LIMIT_BACKOFF_MAX,
    REPO_ROOT,
    SHORT_SLEEP_MAX_SECONDS,
    SHORT_SLEEP_MIN_SECONDS,
    SLEEP_MAX_SECONDS,
    SLEEP_MIN_SECONDS,
    YOUTUBE_CHANNEL_VIDEOS_URL,
    YOUTUBE_WATCH_URL,
    YTDLP_PINNED_VERSION,
)
from .util import to_utc_iso, truncate_description

Logger = Callable[[str], None]

BLOCKED_PATTERNS = (
    "sign in to confirm",
    "not a bot",
    "login_required",
    "use --cookies",
    "confirm you’re not a bot",
    "confirm you're not a bot",
)
RATE_LIMIT_PATTERNS = (
    "http error 429",
    "too many requests",
    "rate limit",
    "rate-limit",
    "429:",
)
UNAVAILABLE_PATTERNS = (
    "video unavailable",
    "this video is unavailable",
    "this video is not available",
    "private video",
    "members-only",
    "members only",
    "join this channel",
    "removed by the uploader",
    "has been terminated",
    "premieres in",
    "upcoming",
    "live event will begin",
    "sign in if you've been granted access",
)
NO_MEDIA_PATTERNS = (
    "requested format is not available",
    "no video formats found",
    "there are no subtitles",
    "no subtitles",
)
EXTRACTOR_PATTERNS = (
    "unable to extract",
    "failed to extract",
    "nsig extraction failed",
    "signature extraction failed",
    "player response",
    "some formats may be missing",
    "no title found in player responses",
)
TRANSIENT_PATTERNS = (
    "timed out",
    "timeout",
    "connection reset",
    "connection refused",
    "temporary failure in name resolution",
    "read error",
    "network is unreachable",
    "http error 5",
    "remote end closed",
)


class YtdlpError(RuntimeError):
    def __init__(self, kind: str, message: str, *, returncode: int | None = None, stderr: str = ""):
        super().__init__(message)
        self.kind = kind
        self.message = message
        self.returncode = returncode
        self.stderr = stderr


def classify_ytdlp_error(text: str) -> str:
    low = (text or "").lower()
    if any(p in low for p in BLOCKED_PATTERNS):
        return "blocked"
    if any(p in low for p in RATE_LIMIT_PATTERNS):
        return "rate_limited"
    if any(p in low for p in EXTRACTOR_PATTERNS):
        return "extractor"
    if any(p in low for p in UNAVAILABLE_PATTERNS):
        return "unavailable"
    if any(p in low for p in NO_MEDIA_PATTERNS):
        return "no_media"
    if any(p in low for p in TRANSIENT_PATTERNS):
        return "transient"
    return "other"


def resolve_ytdlp_command(explicit: str | None = None) -> list[str]:
    """Find the yt-dlp command: --ytdlp-bin / YTDLP_BIN, PATH, repo venv, Python module."""
    candidate = explicit or os.environ.get("YTDLP_BIN")
    if candidate:
        parts = shlex.split(candidate)
        if len(parts) == 1 and os.path.sep in parts[0] and not os.path.exists(parts[0]):
            raise FileNotFoundError(f"yt-dlp binary not found: {parts[0]}")
        if len(parts) == 1 and os.path.sep not in parts[0] and shutil.which(parts[0]) is None:
            raise FileNotFoundError(f"yt-dlp command not found: {parts[0]}")
        return parts
    on_path = shutil.which("yt-dlp")
    if on_path:
        return [on_path]
    venv_bin = REPO_ROOT / ".venv" / "bin" / "yt-dlp"
    if venv_bin.exists():
        return [str(venv_bin)]
    return [sys.executable, "-m", "yt_dlp"]


def _short_error(stdout: str, stderr: str, limit: int = 400) -> str:
    text = "\n".join(part for part in (stderr.strip(), stdout.strip()) if part).strip()
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    important = [line for line in lines if "ERROR" in line or "error" in line.lower()]
    msg = important[-1] if important else (lines[-1] if lines else "yt-dlp failed")
    return msg[:limit]


class YtdlpClient:
    def __init__(
        self,
        *,
        ytdlp_bin: str | None = None,
        sleep_min: float = SLEEP_MIN_SECONDS,
        sleep_max: float = SLEEP_MAX_SECONDS,
        max_retries: int = MAX_RETRIES,
        timeout: float = 180.0,
        upgrade_on_fail: bool = False,
        log: Logger | None = None,
    ):
        self.cmd = resolve_ytdlp_command(ytdlp_bin)
        self.sleep_min = max(0.0, float(sleep_min))
        self.sleep_max = max(self.sleep_min, float(sleep_max))
        self.max_retries = max(0, int(max_retries))
        self.timeout = float(timeout)
        self.upgrade_on_fail = bool(upgrade_on_fail)
        self.log: Logger = log or (lambda msg: print(msg, flush=True))
        self._upgrade_attempted = False
        self._version: str | None = None

    # ------------------------------------------------------------------ helpers
    def sleep_between_videos(self) -> None:
        """Sleep 2-5 s (configurable) between videos."""
        if self.sleep_max > 0:
            time.sleep(random.uniform(self.sleep_min, self.sleep_max))

    def sleep_short(self) -> None:
        """Short pause between the metadata call and the subtitle/audio call."""
        time.sleep(random.uniform(SHORT_SLEEP_MIN_SECONDS, SHORT_SLEEP_MAX_SECONDS))

    def _exec(self, args: list[str], timeout: float | None = None) -> subprocess.CompletedProcess:
        cmd = [*self.cmd, *args]
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout or self.timeout,
            check=False,
        )

    def version(self) -> str:
        if self._version is None:
            try:
                proc = self._exec(["--version"], timeout=30)
                self._version = (proc.stdout or proc.stderr).strip().splitlines()[0] if (proc.stdout or proc.stderr).strip() else "unknown"
            except Exception:  # noqa: BLE001
                self._version = "unknown"
        return self._version

    def check_version(self) -> tuple[str, bool]:
        """Return (installed_version, matches_pin)."""
        installed = self.version()
        return installed, installed == YTDLP_PINNED_VERSION

    def _try_upgrade(self) -> bool:
        """Upgrade a standalone yt-dlp binary once when extraction fails."""
        if self._upgrade_attempted:
            return False
        self._upgrade_attempted = True
        exe = self.cmd[0]
        if len(self.cmd) == 1 and Path(exe).is_file() and os.access(exe, os.X_OK) and os.path.basename(exe).startswith("yt-dlp"):
            self.log(f"[ytdlp] fetch failed; trying to upgrade yt-dlp binary: {exe} -U")
            try:
                proc = self._exec(["-U"], timeout=180)
            except Exception as exc:  # noqa: BLE001
                self.log(f"[ytdlp] upgrade failed: {exc}")
                return False
            out = (proc.stdout or proc.stderr).strip().splitlines()
            self.log(f"[ytdlp] upgrade result (exit {proc.returncode}): {out[-1] if out else ''}")
            self._version = None
            return proc.returncode == 0
        self.log(
            "[ytdlp] fetch failed; yt-dlp is pinned by uv. Upgrade with: "
            "uv lock --upgrade-package yt-dlp && uv sync"
        )
        return False

    def _run_with_retries(self, args: list[str], *, op: str, timeout: float | None = None) -> subprocess.CompletedProcess:
        attempts = self.max_retries + 1
        last_text = ""
        for attempt in range(1, attempts + 1):
            try:
                proc = self._exec(args, timeout=timeout)
            except subprocess.TimeoutExpired:
                proc = None
                kind = "transient"
                last_text = f"{op}: timed out after {timeout or self.timeout:.0f}s"
            else:
                if proc.returncode == 0:
                    return proc
                last_text = "\n".join(part for part in (proc.stderr, proc.stdout) if part)
                kind = classify_ytdlp_error(last_text)

            if kind in ("extractor", "blocked") and self.upgrade_on_fail and self._try_upgrade():
                # Retry after an upgrade without consuming an extra backoff step.
                try:
                    proc = self._exec(args, timeout=timeout)
                except subprocess.TimeoutExpired:
                    proc = None
                if proc is not None and proc.returncode == 0:
                    return proc
                if proc is not None:
                    last_text = "\n".join(part for part in (proc.stderr, proc.stdout) if part)
                    kind = classify_ytdlp_error(last_text)

            if kind in ("blocked", "unavailable", "no_media"):
                raise YtdlpError(kind, _short_error("", last_text), stderr=last_text)
            if attempt >= attempts:
                raise YtdlpError(kind, _short_error("", last_text), stderr=last_text)

            if kind == "rate_limited":
                delay = min(RATE_LIMIT_BACKOFF_MAX, RATE_LIMIT_BACKOFF_BASE * (2 ** (attempt - 1))) + random.uniform(0, 10)
            else:
                delay = min(90.0, 5.0 * (3 ** (attempt - 1))) + random.uniform(0, 3)
            self.log(f"[ytdlp] {op} failed ({kind}): {_short_error('', last_text, 200)}; retry {attempt}/{attempts - 1} in {delay:.0f}s")
            time.sleep(delay)
        raise YtdlpError("other", _short_error("", last_text), stderr=last_text)

    def _base_args(self) -> list[str]:
        args = ["--ignore-config", "--no-warnings", "--no-progress", "--socket-timeout", "20"]
        proxy = os.environ.get(MIHOMO_PROXY_ENV, "").strip().split(",", 1)[0].strip()
        if proxy:
            args.extend(["--proxy", proxy])
        return args

    # ------------------------------------------------------------- public API
    def list_uploads(self, channel_id: str, limit: int = 500) -> list[dict]:
        """Flat playlist of a channel's /videos tab (free; no per-video requests)."""
        args = [
            *self._base_args(),
            "--flat-playlist",
            "-J",
            "--playlist-end",
            str(max(1, int(limit))),
            YOUTUBE_CHANNEL_VIDEOS_URL.format(channel_id=channel_id),
        ]
        proc = self._run_with_retries(args, op=f"list uploads {channel_id}", timeout=max(self.timeout, 240.0))
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise YtdlpError("other", f"invalid JSON from yt-dlp playlist listing: {exc}") from exc
        if not isinstance(data, dict):
            raise YtdlpError("other", "unexpected playlist listing output from yt-dlp")
        rows: list[dict] = []
        seen: set[str] = set()
        for entry in data.get("entries") or []:
            if not isinstance(entry, dict):
                continue
            vid = str(entry.get("id") or "").strip()
            if not vid or vid in seen:
                continue
            seen.add(vid)
            duration = entry.get("duration")
            rows.append(
                {
                    "video_id": vid,
                    "title": str(entry.get("title") or ""),
                    "duration": int(round(float(duration))) if isinstance(duration, (int, float)) else None,
                    "url": YOUTUBE_WATCH_URL.format(video_id=vid),
                }
            )
        return rows

    def fetch_metadata(self, video_id: str) -> dict:
        """Full metadata for one video (one player request; no subtitle download)."""
        args = [
            *self._base_args(),
            "-J",
            "--skip-download",
            "--no-playlist",
            YOUTUBE_WATCH_URL.format(video_id=video_id),
        ]
        proc = self._run_with_retries(args, op=f"metadata {video_id}")
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise YtdlpError("other", f"invalid JSON from yt-dlp metadata for {video_id}: {exc}") from exc
        if not isinstance(data, dict):
            raise YtdlpError("other", f"unexpected metadata output for {video_id}")

        published = to_utc_iso(data.get("timestamp")) or to_utc_iso(data.get("release_timestamp")) or to_utc_iso(data.get("upload_date"))
        duration = data.get("duration")
        subtitles = data.get("subtitles") or {}
        automatic = data.get("automatic_captions") or {}
        return {
            "video_id": str(data.get("id") or video_id),
            "channel_id": str(data.get("channel_id") or ""),
            "channel_name": str(data.get("channel") or data.get("uploader") or ""),
            "title": str(data.get("title") or ""),
            "published_at": published,
            "duration": int(round(float(duration))) if isinstance(duration, (int, float)) else None,
            "url": YOUTUBE_WATCH_URL.format(video_id=video_id),
            "description": truncate_description(data.get("description") or "", DESCRIPTION_MAX_CHARS),
            "declared_language": data.get("language"),
            "subtitles": sorted(str(k) for k in subtitles.keys()),
            "automatic_captions": sorted(str(k) for k in automatic.keys()),
        }

    def download_subtitle(self, video_id: str, lang_key: str, auto: bool, workdir: str | Path) -> Path:
        """Download exactly ONE subtitle language track as WebVTT."""
        wd = Path(workdir)
        wd.mkdir(parents=True, exist_ok=True)
        args = [
            *self._base_args(),
            "--skip-download",
            "--no-playlist",
            "--write-auto-subs" if auto else "--write-subs",
            "--sub-langs",
            re.escape(lang_key),
            "--sub-format",
            "vtt",
            "--convert-subs",
            "vtt",
            "-o",
            str(wd / "%(id)s.%(ext)s"),
            YOUTUBE_WATCH_URL.format(video_id=video_id),
        ]
        self._run_with_retries(args, op=f"subtitle {video_id} [{lang_key}]", timeout=max(self.timeout, 240.0))
        candidates = sorted(wd.glob("*.vtt"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not candidates:
            raise YtdlpError("no_media", f"yt-dlp did not write a VTT subtitle file for {video_id} [{lang_key}]")
        return candidates[0]

    def download_audio(self, video_id: str, workdir: str | Path) -> Path:
        """Download the best audio stream for one video (used only by whisper fallback)."""
        wd = Path(workdir)
        wd.mkdir(parents=True, exist_ok=True)
        args = [
            *self._base_args(),
            "--no-playlist",
            "-f",
            "bestaudio/best",
            "-o",
            str(wd / "%(id)s.%(ext)s"),
            YOUTUBE_WATCH_URL.format(video_id=video_id),
        ]
        self._run_with_retries(args, op=f"audio {video_id}", timeout=max(self.timeout, 600.0))
        files = [
            p
            for p in sorted(wd.glob(f"{video_id}*"))
            if p.is_file() and p.suffix not in (".vtt", ".part", ".ytdl", ".json")
        ]
        if not files:
            raise YtdlpError("no_media", f"yt-dlp did not write an audio file for {video_id}")
        return files[0]
