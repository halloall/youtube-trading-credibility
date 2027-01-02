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
WHISPER_VAD_FILTER = True
WHISPER_BEAM_SIZE = 1
WHISPER_CONDITION_ON_PREVIOUS_TEXT = False
WHISPER_NO_SPEECH_THRESHOLD = 0.5
WHISPER_LONG_VIDEO_SECONDS = 90 * 60
WHISPER_MAX_CLIP_SECONDS = 45 * 60
WHISPER_MAX_AUDIO_MINUTES_DEFAULT = 90.0
# Wall-clock window for one whisper batch (local/sync commands default 5 min).
# The planner turns it into an audio-minute cap with the measured realtime factor
# from whisper_status.json (fallback below) so the batch stops before the window ends.
WHISPER_MAX_WALL_MINUTES_DEFAULT = 5.0
WHISPER_REALTIME_FACTOR_DEFAULT = 0.3
# GitHub Actions job limit is 6 h (360 min). Leave 60 min for setup, proxy
# refresh, commit and push; the scheduled whisper batch uses the rest of the window.
GITHUB_ACTIONS_JOB_TIMEOUT_MINUTES = 360.0
WHISPER_JOB_SAFETY_MARGIN_MINUTES = 60.0
WHISPER_SCHEDULED_WALL_MINUTES = GITHUB_ACTIONS_JOB_TIMEOUT_MINUTES - WHISPER_JOB_SAFETY_MARGIN_MINUTES
WHISPER_STATUS_FILENAME = "whisper_status.json"
WHISPER_MAX_CONSECUTIVE_AUDIO_FAILURES = 3
# A permanent audio/video failure gets this many attempts before the row is
# marked unavailable with that reason and leaves the whisper queue.
WHISPER_PERMANENT_FAILURE_LIMIT = 3
PERMANENT_AUDIO_FAILURE_REASONS = ("members_only", "age_restricted", "video_unavailable", "no_audio_stream")
# Promoted channels whose whisper rows go first (order within the group is oldest first).
WHISPER_PRIORITY_CHANNEL_IDS = (
    "UCLIFrck8EUhjRySvJAALa9Q",  # 已泰
    "UC6WClMPoj6kuZCG556SWnBg",  # Laofeng Trading
    "UC3z9dDPBBClk-9IJJlXuMQg",  # Financial Wisdom
    "UCwIsRM8qBXobpAnzVJ0c4IQ",  # Data Trader
    "UCGTDHRerNo4eIyaliexDxtA",  # 交易倫 - AT
)
# Promoted first batch from candidates.yaml on 2026-12-29 (9 channels).
# --apify-promoted-only keeps Apify batch work on these channels while RSS and
# upload listings still cover all selected channels.
PROMOTED_CHANNEL_IDS = (
    "UC8RPLwZ7_EgF4kR0KlBQEOQ",  # Swing Trading and Coffee
    "UCE07m5dviDYGkJsnvXJNvBg",  # Simple Swing Trading
    "UC0kZJEdb71gpMuJ9q04WyYg",  # Day Trading Geek
    "UCZrzu9pvaTEvxITTATBq2fQ",  # 美股大数据
    "UCxrzgR-F4jG2ISilVvAZZkA",  # 罗尼的图表
    "UCQ_ur3qQOQhzPLpX5zNk9lWQ",  # AI賦能:量化交易策略Lab
    "UC04-HvUvHG4hpMnQx07ObYQ",  # Trade with Pat
    "UCph2WI_i_AVpsxsDfSZ3w6w",  # 布欧的量化日记
    "UCBUH38E0ngqvmTqdchWunwQ",  # 美投讲美股
)
WHISPER_PARTS_DIRNAME = "whisper_parts"
# Keep this many requests of the monthly savenow cap unused as a safety margin.
WEBDL_MONTHLY_SAFETY_MARGIN = 20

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
# Native YouTube caption tracks only (manual + auto); the actor does no ASR/AI generation.
APIFY_TRANSCRIPT_TYPE = "any"

# Paid captions route: Apify actor tubetext/youtube-transcript-fast (caption text, no proxy).
# Input field is ``urls`` (watch URLs). Price: $2.00 per 1,000 transcripts = $0.002 per video.
# Off by default behind config/youtube_paid_captions.yaml; dry-run unless --live is passed.
PAID_CAPTIONS_ACTOR_ID = "tubetext~youtube-transcript-fast"
PAID_CAPTIONS_RUN_SYNC_PATH = "/v2/acts/{actor}/run-sync-get-dataset-items"
PAID_CAPTIONS_COST_PER_VIDEO_USD = 0.002
PAID_CAPTIONS_MAX_VIDEOS_PER_RUN = 100
PAID_CAPTIONS_DEFAULT_MONTHLY_CAP_USD = 5.00
PAID_CAPTIONS_TIMEOUT_SECONDS = 300.0
PAID_CAPTIONS_MAX_RETRIES = 2
PAID_CAPTIONS_BACKOFF_BASE = 10.0
PAID_CAPTIONS_BACKOFF_MAX = 60.0
PAID_CAPTIONS_USAGE_FILENAME = "paid_captions_usage.json"
PAID_CAPTIONS_CONFIG_FILE = "config/youtube_paid_captions.yaml"
PAID_CAPTIONS_ROUTE = "paid_captions"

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

# loader.to / y2down.cc audio download (p.savenow.to API) for the whisper fallback.
# Free key: 25 requests on the account, then pay-as-you-go (crypto only).
WEBDL_API_KEY_ENV = "VIDEODOWNLOADAPI_KEY"
WEBDL_BASE_URL = "https://p.savenow.to"
WEBDL_DOWNLOAD_PATH = "/api/v2/download"
WEBDL_TIMEOUT_SECONDS = 40.0
WEBDL_POLL_INTERVAL_SECONDS = 2.0
WEBDL_POLL_TIMEOUT_SECONDS = 180.0
WEBDL_DEFAULT_MONTHLY_CAP = 25
WEBDL_FORMATS = ("mp3", "360")
WEBDL_USAGE_FILENAME = "webdl_usage.json"

# Free HTTP proxy pool for yt-dlp audio downloads (no key, no cost).
# Only use free proxies for public video fetches; never for logins, keys or payments.
# Sources in probe order: first the 2026-12-31 residential/mobile-labelled lists
# (solproxy/sol-free-proxy-list re-tested every minute: mobile, residential,
# datacenter; proxmint/free-proxy-list re-validated every 30 minutes: all
# protocols), then hourly-tested monosans http, then the two sources that
# measured best in the 2026-12-30 watch-page probe (ALIILAPRO HTTP, roosterkid
# HTTPS), then the 2026-12-30 wide round of GitHub lists that auto-test their
# own proxies (Vann-Dev checked against YouTube, iplocate, ProxyHatCom, mzyui
# working subset, didsoft, elliottophellia, maximilianfeix, ErcinDedeoglu), then
# monosans socks5, proxifly and raw proxyscrape, then the 2027-01-01
# auto-tested additions (Free-Proxy-Hunter, deproxy, vakhov, Proxy-Pulse,
# ProxyGather).
# Every source tests its own proxies before publishing them.
# A source list is already sorted fastest first, so only the first N entries from each
# source are probed (N = --proxy-pool-size, default 120).
PROXY_SOURCES = (
    ("solproxy-mobile", "https://raw.githubusercontent.com/solproxy/sol-free-proxy-list/main/mobile.txt", "http"),
    ("solproxy-residential", "https://raw.githubusercontent.com/solproxy/sol-free-proxy-list/main/residential.txt", "http"),
    (
        "proxmint-all",
        "https://raw.githubusercontent.com/proxmint/free-proxy-list/main/proxies/all.txt",
        "http",
    ),
    ("solproxy-datacenter", "https://raw.githubusercontent.com/solproxy/sol-free-proxy-list/main/datacenter.txt", "http"),
    ("monosans-http", "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt", "http"),
    ("aliilapro-http", "https://raw.githubusercontent.com/ALIILAPRO/Proxy/main/http.txt", "http"),
    ("roosterkid-https", "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt", "http"),
    ("vann-youtube-http", "https://raw.githubusercontent.com/Vann-Dev/proxy-list/main/proxies/http-tested/youtube.txt", "http"),
    ("vann-youtube-https", "https://raw.githubusercontent.com/Vann-Dev/proxy-list/main/proxies/https-tested/youtube.txt", "http"),
    ("thespeedx-http", "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt", "http"),
    ("iplocate-http", "https://raw.githubusercontent.com/iplocate/free-proxy-list/main/protocols/http.txt", "http"),
    ("proxyhat-http", "https://raw.githubusercontent.com/ProxyHatCom/free-proxy-list/main/proxies/http.txt", "http"),
    ("mzyui-working-http", "https://raw.githubusercontent.com/mzyui/proxy-list/main/working/http.txt", "http"),
    ("didsoft-http", "https://raw.githubusercontent.com/didsoft-ltd/free-proxy-list/main/proxies/free-proxy-list.txt", "http"),
    ("elliottophellia-http", "https://raw.githubusercontent.com/elliottophellia/proxylist/master/results/http/global/http_checked.txt", "http"),
    ("maxfeix-http", "https://raw.githubusercontent.com/maximilianfeix/free-proxy-list/main/http.txt", "http"),
    ("ercin-http", "https://raw.githubusercontent.com/ErcinDedeoglu/proxies/main/proxies/http.txt", "http"),
    ("monosans-socks5", "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt", "socks5"),
    ("proxifly-http", "https://cdn.jsdelivr.net/gh/proxifly/free-proxy-list@main/proxies/protocols/http/data.txt", "http"),
    (
        "proxyscrape-http",
        "https://api.proxyscrape.com/v4/free-proxy-list/get"
        "?request=display_proxies&protocol=http&proxy_format=protocolipport&format=text&timeout=5000",
        "http",
    ),
    ("stormsia-http", "https://raw.githubusercontent.com/stormsia/proxy-list/main/http.txt", "http"),
    (
        "proxy-monster-http",
        "https://raw.githubusercontent.com/proxy-monster/free-proxy-list/main/protocols/http.txt",
        "http",
    ),
    ("hproxy-http", "https://raw.githubusercontent.com/hproxy-com/free-proxy-list/main/http.txt", "http"),
    (
        "vmheaven-http",
        "https://raw.githubusercontent.com/vmheaven/VMHeaven.io-Free-Proxy-List/main/verified/http.txt",
        "http",
    ),
    ("bond2bill-http", "https://raw.githubusercontent.com/bond2bill/free-proxies/main/http.txt", "http"),
    (
        "proxygenerator-http",
        "https://raw.githubusercontent.com/proxygenerator1/ProxyGenerator/main/Stable/http.txt",
        "http",
    ),
    (
        "proxygenerator-top-http",
        "https://raw.githubusercontent.com/proxygenerator1/ProxyGenerator/main/MostStable/http.txt",
        "http",
    ),
    (
        "thordata-top-http",
        "https://raw.githubusercontent.com/Thordata/awesome-free-proxy-list/main/proxies/top-http.txt",
        "http",
    ),
    (
        "proxyscrape-socks5",
        "https://api.proxyscrape.com/v4/free-proxy-list/get"
        "?request=display_proxies&protocol=socks5&proxy_format=protocolipport&format=text&timeout=5000",
        "socks5",
    ),
    (
        "free-proxy-hunter-http",
        "https://raw.githubusercontent.com/MuhammadUsamaMX/Free-Proxy-Hunter/main/proxies/http.txt",
        "http",
    ),
    (
        "deproxy-http",
        "https://raw.githubusercontent.com/deproxy-io/free-proxy-list/main/proxies/http.txt",
        "http",
    ),
    (
        "vakhov-http",
        "https://raw.githubusercontent.com/vakhov/fresh-proxy-list/master/http.txt",
        "http",
    ),
    (
        "proxypulse-http",
        "https://raw.githubusercontent.com/BlacKSnowDot0/Proxy-Pulse/main/http.txt",
        "http",
    ),
    (
        "skillter-http",
        "https://raw.githubusercontent.com/Skillter/ProxyGather/master/proxies/working-proxies-http.txt",
        "http",
    ),
)
# Licence note for every source list (shown in the pool file by_source entries and docs).
PROXY_SOURCE_LICENSES = {
    "solproxy-mobile": "No licence file (solproxy/sol-free-proxy-list; public list, link only; re-tested every minute)",
    "solproxy-residential": "No licence file (solproxy/sol-free-proxy-list; public list, link only; re-tested every minute)",
    "solproxy-datacenter": "No licence file (solproxy/sol-free-proxy-list; public list, link only; re-tested every minute)",
    "proxmint-all": "CC-BY-4.0 (proxmint/free-proxy-list; attribution in docs; re-validated every 30 minutes)",
    "monosans-http": "MIT (monosans/proxy-list)",
    "aliilapro-http": "MIT (ALIILAPRO/Proxy)",
    "roosterkid-https": "No licence file (roosterkid/openproxylist; public list, link only)",
    "vann-youtube-http": "No licence file (Vann-Dev/proxy-list; public list, link only)",
    "vann-youtube-https": "No licence file (Vann-Dev/proxy-list; public list, link only)",
    "thespeedx-http": "No licence file (TheSpeedX/PROXY-List; public list, link only)",
    "iplocate-http": "MIT (iplocate/free-proxy-list)",
    "proxyhat-http": "MIT (ProxyHatCom/free-proxy-list)",
    "mzyui-working-http": "MIT (mzyui/proxy-list)",
    "didsoft-http": "CC-BY-4.0 (didsoft-ltd/free-proxy-list; attribution in docs)",
    "elliottophellia-http": "WTFPL (elliottophellia/proxylist)",
    "maxfeix-http": "MIT (maximilianfeix/free-proxy-list)",
    "ercin-http": "MIT (ErcinDedeoglu/proxies)",
    "monosans-socks5": "MIT (monosans/proxy-list)",
    "proxifly-http": "GPL-3.0 (proxifly/free-proxy-list)",
    "proxyscrape-http": "ProxyScrape free API (ProxyScrape/free-proxy-list repo MIT)",
    "stormsia-http": "MIT (stormsia/proxy-list; re-tested every minute by its Hydra checker)",
    "proxy-monster-http": "MIT (proxy-monster/free-proxy-list; tested by proxy.monster and updated every minute)",
    "hproxy-http": "MIT (hproxy-com/free-proxy-list; tested around the clock, each entry labelled)",
    "vmheaven-http": "No licence file (vmheaven/VMHeaven.io-Free-Proxy-List; public list, link only; rebuilt every 15 minutes from live test servers)",
    "bond2bill-http": "CC0-1.0 (bond2bill/free-proxies; hourly-verified proxycheck.app pool)",
    "proxygenerator-http": "MIT (proxygenerator1/ProxyGenerator; Stable tier, deeply verified and auto-updated)",
    "proxygenerator-top-http": "MIT (proxygenerator1/ProxyGenerator; MostStable tier, TLS-verified and auto-updated)",
    "thordata-top-http": "MIT (Thordata/awesome-free-proxy-list; daily-verified top HTTP proxies)",
    "proxyscrape-socks5": "ProxyScrape free API (ProxyScrape/free-proxy-list repo MIT; auto-refreshed every 5 minutes)",
    "free-proxy-hunter-http": "MIT (MuhammadUsamaMX/Free-Proxy-Hunter; real HTTP/CONNECT/SOCKS handshake checks every 6 hours)",
    "deproxy-http": "MIT (deproxy-io/free-proxy-list; hourly HTTPS page check in GitHub Actions)",
    "vakhov-http": "MIT (vakhov/fresh-proxy-list; auto-updated every 10 minutes)",
    "proxypulse-http": "No licence file (BlacKSnowDot0/Proxy-Pulse; public list, link only; validation pipeline every 6 hours)",
    "skillter-http": "No licence file (Skillter/ProxyGather; public checked list, link only; Actions checker about every 30 minutes)",
}
PROXY_LIST_URL = PROXY_SOURCES[-1][1]
PROXY_POOL_FILENAME = "proxy_pool.json"
PROXY_PROBE_URL = "https://www.youtube.com/watch?v={video_id}"
PROXY_PROBE_TIMEOUT_SECONDS = 7.0
PROXY_PROBE_WORKERS = 30
PROXY_MAX_TRIES_DEFAULT = 8
# Each proxy gets the download attempt plus one retry on a fresh connection before it
# is benched and the next proxy is tried; a row becomes audio_unavailable only after
# all tries fail.
PROXY_ATTEMPTS_PER_PROXY_DEFAULT = 2
PROXY_POOL_SIZE_DEFAULT = 120
PROXY_MIN_AUDIO_BYTES = 100 * 1024
PROXY_AUDIO_MAX_AGE_SECONDS = 3600.0
PROXY_YTDLP_TIMEOUT_SECONDS = 90.0
# Short timeout for the scored-pool check script (one audio try per proxy).
PROXY_AUDIO_CHECK_TIMEOUT_SECONDS = 25.0
PROXY_DURATION_MARGIN_SECONDS = 30.0
PROXY_DURATION_MARGIN_RATIO = 0.15
# Pool is saved in data/youtube/proxy_pool.json; hard cap 200 entries.
PROXY_POOL_MAX_ENTRIES = 200
# Re-check on the 4-hour workflow schedule: pool entries older than this are re-probed.
PROXY_POOL_RECHECK_SECONDS = 4 * 3600.0
# Drop entries that have not been checked successfully for 7 days, or that failed
# PROXY_DROP_CONSECUTIVE_FAILURES times in a row (dead proxies).
PROXY_ENTRY_MAX_AGE_SECONDS = 7 * 24 * 3600.0
PROXY_DROP_CONSECUTIVE_FAILURES = 3
PROXY_BENCH_SECONDS = 3600.0
# Honest bot user-agent for proxy list fetches and watch-page probes (no browser spoofing).
PROXY_USER_AGENT = "youtube-credibility-bot/1.0 (+https://github.com/halloall/youtube-trading-credibility)"
# Public video used for the watch-page probe.
PROXY_PROBE_VIDEO_ID = "946sFU0XHCc"
# Audio-capability test: one real yt-dlp audio try per watch-alive proxy on a short
# public test video (34 s, ~548 KB m4a in the 2026-12-30 measured download).
PROXY_AUDIO_TEST_VIDEO_ID = "4a_80du_GCg"
PROXY_AUDIO_TEST_TIMEOUT_SECONDS = 90.0
PROXY_AUDIO_TEST_WORKERS = 8
# Optional local mihomo mixed-port HTTP proxy (for example http://127.0.0.1:7890).
# When set, the whisper audio route tries it before the saved HTTP proxy pool;
# the HTTP pool stays the fallback if it fails.
MIHOMO_PROXY_ENV = "YOUTUBE_MIHOMO_PROXY"

# Free captions-through-proxy route: youtube-transcript-api (pinned 1.2.6) through
# free HTTP proxies.  Separate from the yt-dlp proxy pool above.
# Measured 2026-12-30 (Buffy cloud): 800 random proxy probes -> 53 alive;
# captions fetch for one real queue video through the 53 alive -> 16 successes (30%).
CAPTIONS_PROXY_ROUTE = "proxy_captions"
# Full pool lives in an ignored file on disk (and is restored/saved through the
# workflow cache); git tracks only a small ranked sample in captions_proxy_pool.json.
CAPTIONS_PROXY_POOL_FILENAME = "captions_proxy_pool.full.json"
CAPTIONS_PROXY_POOL_SAMPLE_FILENAME = "captions_proxy_pool.json"
CAPTIONS_PROXY_POOL_SAMPLE_ENTRIES = 25
# Source order from the 2026-12-30 measured alive rates: monosans and roosterkid
# first (38% alive each), proxifly as bulk (20%), iplocate last resort (3%).
# zloi was dropped (0 alive); TheSpeedX was dropped from the caption pool.
CAPTIONS_PROXY_SOURCES = (
    ("monosans-http", "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt", "http"),
    ("roosterkid-https", "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt", "http"),
    (
        "proxifly-http",
        "https://cdn.jsdelivr.net/gh/proxifly/free-proxy-list@main/proxies/protocols/http/data.txt",
        "http",
    ),
    (
        "iplocate-http",
        "https://raw.githubusercontent.com/iplocate/free-proxy-list/main/protocols/http.txt",
        "http",
    ),
)
# Lower rank wins when choosing and ordering proxies from the pool.
CAPTIONS_PROXY_SOURCE_PRIORITY = {
    "monosans-http": 0,
    "roosterkid-https": 0,
    "proxifly-http": 1,
    "iplocate-http": 2,
}
CAPTIONS_PROXY_ALIVE_URL = "https://www.youtube.com/generate_204"
CAPTIONS_PROXY_ALIVE_TIMEOUT_SECONDS = 6.5
CAPTIONS_PROXY_ALIVE_WORKERS = 100
CAPTIONS_PROXY_RETEST_WORKERS = 50
CAPTIONS_PROXY_LIST_TIMEOUT_SECONDS = 20.0
CAPTIONS_PROXY_PROBE_LIMIT_DEFAULT = 0  # 0 = alive-test all de-duplicated list proxies
CAPTIONS_PROXY_PER_VIDEO_MAX = 8
CAPTIONS_PROXY_PER_VIDEO_DEFAULT = 8
CAPTIONS_PROXY_FIRST_WAVE_DEFAULT = 3
CAPTIONS_PROXY_TIMEOUT_SECONDS = 8.0
CAPTIONS_PROXY_WORKERS_DEFAULT = 3
CAPTIONS_PROXY_WORKERS_MAX = 16
CAPTIONS_PROXY_LIMIT_DEFAULT = 536
# Keep the whole alive set (1135 alive on the 2026-12-30 refresh) instead of 500.
CAPTIONS_PROXY_POOL_MAX_ENTRIES = 2000
CAPTIONS_PROXY_DROP_FAILURES = 3
CAPTIONS_PROXY_USER_AGENT = PROXY_USER_AGENT

# HTTP behaviour for the RSS fetcher.
RSS_TIMEOUT_SECONDS = 25
RSS_RETRIES = 2
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 youtube-trading-credibility/0.1"
)
