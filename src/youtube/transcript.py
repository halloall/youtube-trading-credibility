"""Caption track selection and transcript helpers.

Track selection rules:
- Manual captions are preferred over auto-generated captions.
- Within each kind, languages are tried in priority order: the channel's
  registered language first (when it is one of the supported languages), then
  the global order en, zh-Hans, zh-Hant.
- Exactly one language key is returned and requested per video.
"""

from __future__ import annotations

import re

from .constants import DESCRIPTION_MAX_CHARS, PREFERRED_LANGUAGES, YOUTUBE_WATCH_URL
from .util import truncate_description


def normalize_language(code: str | None) -> str:
    """Normalize language keys (en-US, zh-CN, zh-Hant-TW ...) to canonical codes."""
    if not code:
        return ""
    low = str(code).strip().replace("_", "-").lower()
    if low in ("zh", "zh-cn", "zh-sg", "zh-hans", "zh-hans-cn") or low.startswith("zh-hans"):
        return "zh-Hans"
    if low in ("zh-tw", "zh-hk", "zh-mo", "zh-hant") or low.startswith("zh-hant"):
        return "zh-Hant"
    if low in ("en", "en-orig", "en-us", "en-gb", "en-au", "en-ca") or low.startswith("en-"):
        return "en"
    return str(code).strip()


def language_priority(channel_lang: str | None, preferred: tuple[str, ...] = PREFERRED_LANGUAGES) -> list[str]:
    order: list[str] = []
    channel_norm = normalize_language(channel_lang)
    if channel_norm in preferred:
        order.append(channel_norm)
    for lang in preferred:
        if lang not in order:
            order.append(lang)
    return order


def _best_key_for_language(available, language: str, preferred: tuple[str, ...]) -> str | None:
    """Pick the best available subtitle key for a normalized language."""
    matching = [key for key in available if normalize_language(key) == language]
    if not matching:
        return None

    def key_rank(key: str) -> tuple:
        low = key.lower()
        # Prefer the plain code ("en", "zh-hans"), then original auto track ("en-orig"),
        # then other regional variants; deterministic tie-break by key.
        exact = 0 if normalize_language(key) == key else 1
        if key in preferred:
            exact = 0
        orig = 0 if low.endswith("-orig") else 1
        return (exact, orig, len(key), key)

    return sorted(matching, key=key_rank)[0]


def select_track(
    manual_langs: list[str] | dict,
    auto_langs: list[str] | dict,
    channel_lang: str | None = None,
    preferred: tuple[str, ...] = PREFERRED_LANGUAGES,
) -> dict | None:
    """Choose ONE caption track. Returns {'key', 'language', 'auto'} or None."""
    manual_set = set(manual_langs or [])
    auto_set = set(auto_langs or [])
    order = language_priority(channel_lang, preferred)
    for lang in order:
        key = _best_key_for_language(manual_set, lang, preferred)
        if key:
            return {"key": key, "language": lang, "auto": False}
    for lang in order:
        key = _best_key_for_language(auto_set, lang, preferred)
        if key:
            return {"key": key, "language": lang, "auto": True}
    return None


def select_track_from_metadata(metadata: dict, channel_lang: str | None = None, preferred: tuple[str, ...] = PREFERRED_LANGUAGES) -> dict | None:
    return select_track(
        metadata.get("subtitles") or [],
        metadata.get("automatic_captions") or [],
        channel_lang=channel_lang,
        preferred=preferred,
    )


def build_transcript_row(
    *,
    video_id: str,
    channel_id: str,
    channel_name: str,
    title: str,
    published_at: str | None,
    duration: int | None,
    url: str | None,
    description: str | None,
    language: str | None,
    transcript_source: str,
    transcript_reason: str | None = None,
    fetched_at: str,
    text: str,
    segments: list[dict],
    partial: bool = False,
    transcribed_seconds: float | None = None,
) -> dict:
    return {
        "video_id": video_id,
        "channel_id": channel_id,
        "channel_name": channel_name,
        "title": title,
        "published_at": published_at,
        "duration": duration,
        "url": url or YOUTUBE_WATCH_URL.format(video_id=video_id),
        "description": truncate_description(description or "", DESCRIPTION_MAX_CHARS),
        "language": language,
        "transcript_source": transcript_source,
        "transcript_reason": transcript_reason,
        "fetched_at": fetched_at,
        "text": text,
        "segments": segments,
        "partial": bool(partial),
        "transcribed_seconds": transcribed_seconds,
    }


def subtitle_lang_args(lang_key: str) -> list[str]:
    """Arguments for --sub-langs that match exactly one key (yt-dlp uses fullmatch)."""
    return ["--sub-langs", re.escape(lang_key)]
