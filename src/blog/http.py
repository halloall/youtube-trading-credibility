"""Polite HTTP client: robots.txt, per-host rate limit, on-disk cache."""

from __future__ import annotations

import gzip
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

from youtube.util import atomic_write_json

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36 youtube-credibility-blog/1.0"
)


class FetchError(Exception):
    """Base error for a failed blog fetch."""


class RobotsDisallowed(FetchError):
    """robots.txt disallows the URL for our user agent."""


class HttpStatusError(FetchError):
    """The server answered with an HTTP error status."""


def quote_url(url: str) -> str:
    """Percent-encode non-ASCII characters while keeping URL delimiters."""
    return urllib.parse.quote(url.strip(), safe=":/?&=#%[]!$&'()*+,;@~-._")


def host_of(url: str) -> str:
    return (urllib.parse.urlsplit(url).hostname or "").lower()


class PoliteFetcher:
    """Fetch pages with robots.txt checks, 1 req/sec/host spacing and a disk cache."""

    def __init__(
        self,
        cache_dir: str | Path,
        *,
        min_interval: float = 1.0,
        cache_ttl_seconds: float = 6 * 3600,
        timeout: float = 20.0,
        user_agent: str = USER_AGENT,
        clock=time.time,
        sleeper=time.sleep,
    ) -> None:
        self.cache_dir = Path(cache_dir)
        self.min_interval = float(min_interval)
        self.cache_ttl_seconds = float(cache_ttl_seconds)
        self.timeout = float(timeout)
        self.user_agent = user_agent
        self._clock = clock
        self._sleep = sleeper
        self._last_request: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self.network_requests = 0
        self.cache_hits = 0

    # -- cache -------------------------------------------------------------
    def _cache_path(self, url: str) -> Path:
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return self.cache_dir / f"{digest}.json"

    def read_cache(self, url: str) -> dict | None:
        path = self._cache_path(url)
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return data if isinstance(data, dict) and data.get("url") == url else None

    def write_cache(self, url: str, text: str, status: int = 200, content_type: str = "") -> None:
        atomic_write_json(
            self._cache_path(url),
            {
                "url": url,
                "status": int(status),
                "content_type": content_type,
                "fetched_at": float(self._clock()),
                "text": text,
            },
            indent=None,
        )

    def seed_cache(self, url: str, text: str, *, status: int = 200) -> None:
        """Store a response as fetched now (used by tests and manual seeding)."""
        self.write_cache(url, text, status=status)

    # -- transport ---------------------------------------------------------
    def _http_get(self, url: str) -> tuple[int, dict[str, str], bytes]:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": self.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = resp.read(3_000_000)
                headers = {k.lower(): v for k, v in resp.headers.items()}
                if headers.get("content-encoding", "").lower() == "gzip":
                    body = gzip.decompress(body)
                return int(resp.status), headers, body
        except urllib.error.HTTPError as exc:
            return int(exc.code), {}, b""
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise FetchError(f"{url}: {type(exc).__name__}: {exc}") from exc

    def _throttle(self, host: str) -> None:
        now = float(self._clock())
        last = self._last_request.get(host)
        if last is not None and self.min_interval > 0:
            wait = self.min_interval - (now - last)
            if wait > 0:
                self._sleep(wait)
        self._last_request[host] = float(self._clock())

    def _robots_parser(self, host: str, scheme: str) -> urllib.robotparser.RobotFileParser | None:
        if host in self._robots:
            return self._robots[host]
        robots_url = f"{scheme}://{host}/robots.txt"
        parser = urllib.robotparser.RobotFileParser(robots_url)
        try:
            self._throttle(host)
            self.network_requests += 1
            status, headers, body = self._http_get(robots_url)
        except FetchError:
            self._robots[host] = None
            return None
        if status >= 400:
            # No robots.txt (404 etc.) means no restriction. 401/403: disallow all.
            if status in (401, 403):
                parser.disallow_all = True
                parser.parse(["User-agent: *", "Disallow: /"])
            else:
                parser.allow_all = True
            self._robots[host] = parser
            return parser
        charset = _charset(headers.get("content-type", ""))
        parser.parse(body.decode(charset, "replace").splitlines())
        self._robots[host] = parser
        return parser

    def allowed(self, url: str) -> bool:
        parts = urllib.parse.urlsplit(url)
        host = (parts.hostname or "").lower()
        parser = self._robots_parser(host, parts.scheme or "https")
        if parser is None:
            return True
        return parser.can_fetch(self.user_agent, url)

    # -- public API --------------------------------------------------------
    def fetch(self, url: str, *, use_cache: bool = True) -> str:
        canonical = quote_url(url)
        if use_cache:
            cached = self.read_cache(canonical)
            if cached is not None:
                age = float(self._clock()) - float(cached.get("fetched_at") or 0)
                if age < self.cache_ttl_seconds and cached.get("status") == 200:
                    self.cache_hits += 1
                    return str(cached.get("text") or "")
        if not self.allowed(canonical):
            raise RobotsDisallowed(f"robots.txt disallows {canonical}")
        host = host_of(canonical)
        self._throttle(host)
        self.network_requests += 1
        status, headers, body = self._http_get(canonical)
        if status >= 400:
            raise HttpStatusError(f"HTTP {status} for {canonical}")
        charset = _charset(headers.get("content-type", ""))
        text = body.decode(charset, "replace")
        self.write_cache(canonical, text, status=status, content_type=headers.get("content-type", ""))
        return text


def _charset(content_type: str) -> str:
    for part in content_type.split(";")[1:]:
        part = part.strip()
        if part.lower().startswith("charset="):
            value = part.split("=", 1)[1].strip().strip('"').strip("'")
            if value:
                return value
    return "utf-8"
