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

# Apify actor johnvc/YoutubeTranscripts: transcript + video metadata source.
# $0.00276 per successful transcript ("run" unit); error rows (TranscriptsDisabled ...) are free.
# Free plan: $5 monthly usage credit = about 1,800 successful transcripts per month.
APIFY_TOKEN_ENV = "APIFY_TOKEN"
APIFY_BASE_URL = "https://api.apify.com"
APIFY_ACTOR_ID = "johnvc~YoutubeTranscripts"
APIFY_RUN_SYNC_PATH = "/v2/acts/{actor}/run-sync-get-dataset-items"
APIFY_LANGUAGES = ("zh-Hans", "zh-Hant", "zh", "en")
APIFY_BATCH_SIZE = 100
APIFY_TIMEOUT_SECONDS = 300.0
APIFY_MAX_RETRIES = 2
APIFY_BACKOFF_BASE = 10.0
APIFY_BACKOFF_MAX = 60.0
APIFY_DEFAULT_MONTHLY_CAP = 1800
APIFY_COST_PER_RUN_USD = 0.00276
APIFY_USAGE_FILENAME = "apify_usage.json"
APIFY_CACHE_FILENAME = "apify_cache.jsonl"

# Supadata AI transcript generation (mode=generate), only for TranscriptsDisabled videos.
# 2 credits per minute of generated transcript; free plan: 100 credits per month.
SUPADATA_API_KEY_ENV = "SUPADATA_API_KEY"
SUPADATA_BASE_URL = "https://api.supadata.ai"
SUPADATA_TRANSCRIPT_PATH = "/v1/transcript"
SUPADATA_TIMEOUT_SECONDS = 40.0
SUPADATA_MAX_RETRIES = 3
SUPADATA_BACKOFF_BASE = 10.0
SUPADATA_BACKOFF_MAX = 120.0
SUPADATA_DEFAULT_MONTHLY_CAP = 100
SUPADATA_CREDITS_PER_MINUTE = 2.0
SUPADATA_POLL_INTERVAL_SECONDS = 2.0
SUPADATA_MIN_REQUEST_INTERVAL = 1.25
SUPADATA_RATE_LIMIT_BACKOFF = 5.0
SUPADATA_POLL_TIMEOUT_SECONDS = 120.0
SUPADATA_POLL_MAX_ATTEMPTS = 45
SUPADATA_UNKNOWN_DURATION_ESTIMATE = 30
SUPADATA_USAGE_FILENAME = "supadata_usage.json"

# HTTP behaviour for the RSS fetcher.
RSS_TIMEOUT_SECONDS = 25
RSS_RETRIES = 2
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 youtube-trading-credibility/0.1"
)
