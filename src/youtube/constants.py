"""Shared constants and defaults for the YouTube extractor."""

from __future__ import annotations

import os
from pathlib import Path

# Repository root (works for editable installs; src/youtube/constants.py -> repo root).
REPO_ROOT = Path(__file__).resolve().parents[2]


def default_data_dir() -> Path:
    """Directory that holds channels.yaml, catalog.jsonl and transcripts/."""
    env = os.environ.get("YOUTUBE_DATA_DIR")
    if env:
        return Path(env)
    cwd_data = Path.cwd() / "data" / "youtube"
    if (cwd_data / "channels.yaml").exists():
        return cwd_data
    return REPO_ROOT / "data" / "youtube"


def default_channels_file() -> Path:
    env = os.environ.get("YOUTUBE_CHANNELS_FILE")
    if env:
        return Path(env)
    return default_data_dir() / "channels.yaml"


# yt-dlp is pinned in pyproject.toml and here so the cache key and version check agree.
YTDLP_PINNED_VERSION = "2026.12.12"

# Preferred transcript languages: English, Simplified Chinese, Traditional Chinese.
PREFERRED_LANGUAGES = ("en", "zh-Hans", "zh-Hant")

YOUTUBE_RSS_URL = "https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
YOUTUBE_WATCH_URL = "https://www.youtube.com/watch?v={video_id}"
YOUTUBE_CHANNEL_VIDEOS_URL = "https://www.youtube.com/channel/{channel_id}/videos"
YOUTUBE_CHANNEL_URL = "https://www.youtube.com/channel/{channel_id}"

# Politeness and safety limits.
SLEEP_MIN_SECONDS = 2.0
SLEEP_MAX_SECONDS = 5.0
SHORT_SLEEP_MIN_SECONDS = 1.0
SHORT_SLEEP_MAX_SECONDS = 2.0
MAX_RETRIES = 3
RATE_LIMIT_BACKOFF_BASE = 60.0
RATE_LIMIT_BACKOFF_MAX = 300.0
DEFAULT_MAX_TRANSCRIPTS = 150
DEFAULT_MONITOR_MAX_TRANSCRIPTS = 50
DEFAULT_MAX_LIST = 500
BLOCKED_THRESHOLD = 3
FAILURE_THRESHOLD = 5

DESCRIPTION_MAX_CHARS = 500
WHISPER_MODEL = "small"
WHISPER_COMPUTE_TYPE = "int8"
WHISPER_MAX_PER_RUN = 5

# TubeAlfred REST transcript fallback (https://tubealfred.com/docs).
# 1 credit per available transcript, 0 credits for unavailable (no captions) transcripts.
TUBEALFRED_API_KEY_ENV = "TUBEALFRED_API_KEY"
TUBEALFRED_BASE_URL = "https://api.tubealfred.com"
TUBEALFRED_TRANSCRIPT_PATH = "/v1/youtube/video/{video_id}/transcript/fast"
TUBEALFRED_TIMEOUT_SECONDS = 40.0
TUBEALFRED_MAX_RETRIES = 3
TUBEALFRED_BACKOFF_BASE = 10.0
TUBEALFRED_BACKOFF_MAX = 120.0
TUBEALFRED_DEFAULT_MONTHLY_CAP = 50
TUBEALFRED_USAGE_FILENAME = "tubealfred_usage.json"

# HTTP behaviour for the RSS fetcher.
RSS_TIMEOUT_SECONDS = 25
RSS_RETRIES = 2
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 youtube-trading-credibility/0.1"
)
