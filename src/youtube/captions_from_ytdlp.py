"""Free captions route: yt-dlp metadata + subtitles through the free proxy pool.

The route asks yt-dlp for both manual and automatic subtitles for the channel
language plus English, uses the honest bot user agent, and rotates free HTTP
proxies through :class:`youtube.proxy_pool.ProxyPool` on failure.  VTT is
cleaned with the existing ``youtube.vtt.clean_vtt`` helper.  Stored catalog
rows use route ``ytdlp_proxy``.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable

from .constants import (
    DESCRIPTION_MAX_CHARS,
    PROXY_YTDLP_TIMEOUT_SECONDS,
    PROXY_USER_AGENT,
    YOUTUBE_WATCH_URL,
)
from .proxy_pool import ProxyPool
from .transcript import normalize_language
from .util import to_utc_iso, truncate_description
from .vtt import clean_vtt
from .ytdlp import YtdlpClient, classify_ytdlp_error, resolve_ytdlp_command

Logger = Callable[[str], None]
CAPTION_ROUTE = "ytdlp_proxy"


class CaptionsFromYtdlpError(RuntimeError):
    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind
        self.message = message


def caption_language_keys(channel_lang: str | None) -> list[str]:
    """Priority language keys: channel language family first, then English."""
    lang = str(channel_lang or "en").strip()
    if lang.lower().startswith("zh"):
        raw = [lang, "zh-Hans", "zh-Hant", "zh", "zh-CN", "zh-TW", "en", "en-US", "en-GB", "en-orig"]
    elif lang.lower().startswith("en"):
        raw = ["en", "en-US", "en-GB", "en-orig"]
    else:
        raw = [lang, "en", "en-US", "en-GB", "en-orig"]
    keys: list[str] = []
    seen: set[str] = set()
    for key in raw:
        key = key.strip()
        if key and key.lower() not in seen:
            seen.add(key.lower())
            keys.append(key)
    return keys


def caption_lang_pattern(channel_lang: str | None) -> str:
    keys = caption_language_keys(channel_lang)
    return "^(?:" + "|".join(re.escape(key) for key in keys) + ")$"


def build_captions_command(
    video_id: str,
    proxy: str,
    workdir: str | Path,
    channel_lang: str | None,
    *,
    command: list[str] | None = None,
    user_agent: str = PROXY_USER_AGENT,
) -> list[str]:
    """Build the yt-dlp command: info JSON + manual/auto VTT subs for the languages."""
    wd = Path(workdir)
    return [
        *(command or resolve_ytdlp_command()),
        "--ignore-config",
        "--no-warnings",
        "--no-progress",
        "--no-playlist",
        "--socket-timeout",
        "15",
        "--extractor-retries",
        "0",
        "--retries",
        "1",
        "--fragment-retries",
        "1",
        "--proxy",
        proxy,
        "--js-runtimes",
        "node",
        "--user-agent",
        user_agent,
        "--skip-download",
        "--ignore-no-formats-error",
        "--write-info-json",
        "--write-auto-subs",
        "--write-subs",
        "--sub-langs",
        caption_lang_pattern(channel_lang),
        "--sub-format",
        "vtt",
        "--convert-subs",
        "vtt",
        "-o",
        str(wd / "%(id)s.%(ext)s"),
        YOUTUBE_WATCH_URL.format(video_id=video_id),
    ]


def metadata_from_info(info: dict[str, Any], video_id: str) -> dict[str, Any]:
    """Map yt-dlp info JSON to catalog metadata fields."""
    published = (
        to_utc_iso(info.get("timestamp"))
        or to_utc_iso(info.get("release_timestamp"))
        or to_utc_iso(info.get("upload_date"))
    )
    duration = info.get("duration")
    try:
        duration_value = int(round(float(duration))) if duration is not None else None
    except (TypeError, ValueError):
        duration_value = None
    view_count = info.get("view_count")
    try:
        view_value = int(view_count) if view_count is not None and not isinstance(view_count, bool) else None
    except (TypeError, ValueError):
        view_value = None
    tags = info.get("tags")
    tags_value = [str(tag) for tag in tags] if isinstance(tags, (list, tuple)) and tags else None
    was_live = info.get("was_live")
    return {
        "video_id": str(info.get("id") or video_id),
        "channel_id": str(info.get("channel_id") or ""),
        "channel_name": str(info.get("channel") or info.get("uploader") or ""),
        "title": str(info.get("title") or ""),
        "published_at": published,
        "duration": duration_value,
        "url": YOUTUBE_WATCH_URL.format(video_id=video_id),
        "description": truncate_description(info.get("description") or "", DESCRIPTION_MAX_CHARS),
        "view_count": view_value,
        "tags": tags_value,
        "was_live": bool(was_live) if isinstance(was_live, bool) else None,
    }


def _last_error_line(stdout: str, stderr: str, limit: int = 300) -> str:
    text = "\n".join(part for part in (stderr.strip(), stdout.strip()) if part).strip()
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    important = [line for line in lines if "error" in line.lower() or "unavailable" in line.lower()]
    msg = important[-1] if important else (lines[-1] if lines else "yt-dlp failed")
    return msg[:limit]


def _read_workdir(
    workdir: Path,
    video_id: str,
    channel_lang: str,
    proc: subprocess.CompletedProcess,
    log: Logger | None = None,
) -> dict[str, Any]:
    info_files = sorted(workdir.glob("*.info.json"))
    if not info_files:
        text = "\n".join(part for part in (proc.stderr, proc.stdout) if part)
        message = _last_error_line(proc.stdout, proc.stderr)
        low = text.lower()
        if any(word in low for word in ("video unavailable", "private video", "members-only", "members only", "removed by the uploader")):
            raise CaptionsFromYtdlpError("unavailable", message)
        raise CaptionsFromYtdlpError("failed", message)
    try:
        info = json.loads(info_files[0].read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError) as exc:
        raise CaptionsFromYtdlpError("failed", f"invalid info JSON: {exc}") from exc
    if not isinstance(info, dict):
        raise CaptionsFromYtdlpError("failed", "yt-dlp info JSON is not an object")
    metadata = metadata_from_info(info, video_id)
    manual_keys = [str(k) for k in (info.get("subtitles") or {}) if isinstance(info.get("subtitles"), dict)]
    auto_keys = [str(k) for k in (info.get("automatic_captions") or {}) if isinstance(info.get("automatic_captions"), dict)]
    requested = caption_language_keys(channel_lang)

    vtt_by_key: dict[str, Path] = {}
    for path in sorted(workdir.glob("*.vtt")):
        name = path.name
        if name == f"{video_id}.vtt":
            key = ""
        elif name.startswith(f"{video_id}.") and name.endswith(".vtt"):
            key = name[len(video_id) + 1 : -4]
        else:
            key = name[:-4]
        if key and key not in vtt_by_key:
            vtt_by_key[key] = path

    if not vtt_by_key:
        available = any(key in manual_keys or key in auto_keys for key in requested)
        if available:
            if log:
                log(f"[ytdlp_proxy] {video_id}: captions listed but no VTT file written; checking error")
            if proc.returncode != 0:
                raise CaptionsFromYtdlpError("failed", _last_error_line(proc.stdout, proc.stderr))
            raise CaptionsFromYtdlpError("failed", "yt-dlp listed captions but wrote no VTT file")
        return {"status": "no_captions", "metadata": metadata, "manual_keys": manual_keys, "auto_keys": auto_keys}

    chosen_key: str | None = None
    is_auto = True
    for key in requested:
        if key in manual_keys and key in vtt_by_key:
            chosen_key, is_auto = key, False
            break
    if chosen_key is None:
        for key in requested:
            if key in auto_keys and key in vtt_by_key:
                chosen_key, is_auto = key, True
                break
    if chosen_key is None:
        # Fall back to an already downloaded requested file, a case-insensitive match,
        # then any VTT produced by the command.
        lower_map = {key.lower(): key for key in vtt_by_key}
        for key in requested:
            if key.lower() in lower_map:
                chosen_key = lower_map[key.lower()]
                break
        if chosen_key is None:
            chosen_key = next(iter(vtt_by_key))
        is_auto = chosen_key not in manual_keys

    try:
        vtt_text = vtt_by_key[chosen_key].read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise CaptionsFromYtdlpError("failed", f"cannot read subtitle file: {exc}") from exc
    plain, segments = clean_vtt(vtt_text)
    if not plain or not segments:
        return {"status": "no_captions", "metadata": metadata, "manual_keys": manual_keys, "auto_keys": auto_keys, "reason": "empty_captions"}
    return {
        "status": "transcript",
        "metadata": metadata,
        "language": normalize_language(chosen_key) or normalize_language(channel_lang) or chosen_key,
        "language_code": chosen_key,
        "is_auto_generated": is_auto,
        "source": "auto" if is_auto else "manual",
        "text": plain,
        "segments": segments,
    }


def run_ytdlp_captions_proxy(
    proxy: str,
    video_id: str,
    workdir: str | Path,
    *,
    channel_lang: str | None,
    command: list[str] | None = None,
    timeout: float = 35.0,
    user_agent: str = PROXY_USER_AGENT,
    log: Logger | None = None,
) -> dict[str, Any]:
    """Run one yt-dlp caption attempt through one proxy."""
    wd = Path(workdir)
    wd.mkdir(parents=True, exist_ok=True)
    cmd = build_captions_command(video_id, proxy, wd, channel_lang, command=command, user_agent=user_agent)
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise CaptionsFromYtdlpError("timeout", f"yt-dlp captions timed out after {timeout:.0f}s") from exc
    except OSError as exc:
        raise CaptionsFromYtdlpError("failed", f"yt-dlp failed to start: {exc}") from exc
    if proc.returncode != 0:
        info_path = wd / f"{video_id}.info.json"
        if not info_path.exists():
            message = _last_error_line(proc.stdout, proc.stderr)
            kind = classify_ytdlp_error(message + "\n" + proc.stderr)
            raise CaptionsFromYtdlpError("unavailable" if kind == "unavailable" else "failed", message)
    return _read_workdir(wd, video_id, str(channel_lang or "en"), proc, log=log)


def fetch_captions_from_ytdlp(
    video_id: str,
    channel_lang: str | None,
    *,
    pool: ProxyPool,
    max_tries: int | None = None,
    workdir: str | Path | None = None,
    attempt_fn: Callable[..., dict[str, Any]] | None = None,
    log: Logger | None = None,
) -> dict[str, Any]:
    """Try pooled proxies in order; return transcript/no_captions/pool_exhausted."""
    if pool.max_tries <= 0:
        return {"status": "pool_exhausted", "reason": "proxy pool is off"}
    tries = max(1, int(pool.max_tries if max_tries is None else max_tries))
    candidates = pool.candidates(video_id)
    if not candidates:
        return {"status": "pool_exhausted", "reason": "no working proxy"}
    attempt = attempt_fn or run_ytdlp_captions_proxy
    base_dir = Path(workdir) if workdir is not None else Path(tempfile.mkdtemp(prefix="yt-cap-proxy-"))
    attempted = 0
    last_error = ""
    no_caps: dict[str, Any] | None = None
    no_caps_proxy = ""
    for proxy in candidates:
        if attempted >= tries:
            break
        attempted += 1
        pool.tried += 1
        try:
            if attempt_fn is None:
                attempt_wd = Path(tempfile.mkdtemp(prefix="try-", dir=str(base_dir)))
            else:
                attempt_wd = base_dir / f"try-{attempted}"
                attempt_wd.mkdir(parents=True, exist_ok=True)
            result = attempt(
                proxy,
                video_id,
                attempt_wd,
                channel_lang=channel_lang,
                log=log,
            )
            if result.get("status") == "transcript":
                pool.mark_ok(proxy)
                pool.downloads += 1
                result["proxy"] = proxy
                if log:
                    log(
                        f"[ytdlp_proxy] ok {video_id} via {proxy} | {result.get('source')} | "
                        f"{result.get('language')} | {len(result.get('text') or '')} chars"
                    )
                return result
            if result.get("status") == "no_captions":
                pool.mark_ok(proxy, download=False)
                no_caps = result
                no_caps_proxy = proxy
                if log:
                    log(f"[ytdlp_proxy] no captions on {proxy} for {video_id}; checking another proxy")
                continue
            last_error = str(result.get("reason") or "empty result")
        except CaptionsFromYtdlpError as exc:
            last_error = exc.message
            pool.mark_failed(proxy, exc.message)
            pool.failures += 1
            if log:
                log(f"[ytdlp_proxy] {proxy} failed for {video_id} ({exc.kind}): {exc.message[:160]}")
            if exc.kind == "unavailable":
                return {"status": "unavailable", "reason": exc.message, "attempts": attempted}
        except Exception as exc:  # noqa: BLE001 - a bad proxy must not crash the run
            last_error = str(exc)
            pool.mark_failed(proxy, str(exc))
            pool.failures += 1
            if log:
                log(f"[ytdlp_proxy] {proxy} failed for {video_id}: {exc}")
    if no_caps is not None:
        no_caps["proxy"] = no_caps_proxy
        no_caps["attempts"] = attempted
        if log:
            log(f"[ytdlp_proxy] no captions {video_id} on {attempted} proxies (last {no_caps_proxy})")
        return no_caps
    if pool.exhausted:
        return {"status": "pool_exhausted", "reason": "proxy pool exhausted", "attempts": attempted}
    return {"status": "proxy_failed", "reason": last_error[:300], "attempts": attempted}
