"""Free captions-through-proxy route: youtube-transcript-api 1.2.6 + free HTTP proxies.

Measured 2026-12-30 from the Buffy cloud VM:

- youtube-transcript-api fetched captions directly from the data-centre address:
  RequestBlocked on 12 of 12 real queue videos.
- 800 random HTTP proxies from TheSpeedX/PROXY-List, monosans/proxy-list and
  proxifly/free-proxy-list, alive-tested with ``GET https://www.youtube.com/generate_204``
  (6-7 s timeout): 53 of 800 passed.
- A captions fetch for one real queue video through those 53 gave 16 successes
  (30% of alive proxies); each success was a full auto-generated transcript
  (8,123 chars).  Errors: RequestBlocked 18, ProxyError 11, SSLError 3,
  ConnectionError 3, IpBlocked 2.

The route tries a small pool of live proxies per video (at most 8, short
per-proxy timeout) and stops at the first transcript.  Outcomes:

- success: transcript stored; catalog row ``ok`` with ``route: proxy_captions``,
  ``language`` and ``transcript_source`` ``auto`` (auto-generated) or ``manual``;
  the row leaves the whisper queue.
- ``NoTranscriptFound`` / ``TranscriptsDisabled``: catalog row becomes terminal
  ``unavailable/no_transcript_found`` with ``route: null`` so a later pass does
  not retry it.
- blocked or failed proxies: the row is left unchanged (pending), so the
  existing audio + whisper route can handle it later.

The full pool lives on disk in ``data/youtube/captions_proxy_pool.full.json``
(ignored by git, restored/saved by the workflow cache).  Only a small ranked
sample is committed in ``data/youtube/captions_proxy_pool.json``.  Rows run in
parallel with disjoint proxy slices; each row tries a first wave of 3 proxies
and widens to at most 8 only when those fail.  The pool is reused across the
batch; before a batch only proxies marked dead by an earlier run are
re-probed.  A proxy that fails 3 times is never kept.  Free proxies are used
only for public video caption fetches (no logins, keys or payments).
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import requests
from youtube_transcript_api import (
    IpBlocked,
    NoTranscriptFound,
    RequestBlocked,
    TranscriptsDisabled,
    YouTubeRequestFailed,
    YouTubeTranscriptApi,
)
from youtube_transcript_api.proxies import GenericProxyConfig

from .constants import (
    CAPTIONS_PROXY_ALIVE_TIMEOUT_SECONDS,
    CAPTIONS_PROXY_ALIVE_URL,
    CAPTIONS_PROXY_ALIVE_WORKERS,
    CAPTIONS_PROXY_DROP_FAILURES,
    CAPTIONS_PROXY_LIST_TIMEOUT_SECONDS,
    CAPTIONS_PROXY_POOL_FILENAME,
    CAPTIONS_PROXY_POOL_MAX_ENTRIES,
    CAPTIONS_PROXY_POOL_SAMPLE_ENTRIES,
    CAPTIONS_PROXY_POOL_SAMPLE_FILENAME,
    CAPTIONS_PROXY_PROBE_LIMIT_DEFAULT,
    CAPTIONS_PROXY_RETEST_WORKERS,
    CAPTIONS_PROXY_SOURCES,
    CAPTIONS_PROXY_TIMEOUT_SECONDS,
    CAPTIONS_PROXY_USER_AGENT,
    CAPTIONS_PROXY_WORKERS_DEFAULT,
    CAPTIONS_PROXY_WORKERS_MAX,
)
from .proxy_pool import parse_proxy_list
from .transcript import normalize_language
from .util import atomic_write_json, parse_utc, to_utc_iso, utcnow, utcnow_iso

Logger = Callable[[str], None]

POOL_SCHEMA = (
    "Free captions-through-proxy pool: health per proxy (alive, last_ok, last_checked, "
    "successes, failures, consecutive_failures, caption_successes, caption_failures, "
    "source). Re-test before each batch; drop proxies after 3 failures."
)


class CaptionsProxyError(RuntimeError):
    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind
        self.message = message


# --------------------------------------------------------------------------- time helpers


def _utc(moment: datetime | None) -> datetime:
    if moment is None:
        return utcnow()
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def _resolve_now(now: Callable[[], datetime] | datetime | None) -> datetime:
    return _utc(now() if callable(now) else now)


def _stamp(moment: datetime) -> str:
    return to_utc_iso(moment) or utcnow_iso()


# --------------------------------------------------------------------------- proxy pool


def captions_pool_path(data_dir: str | Path) -> Path:
    """Full pool file on disk (ignored by git; persisted by the workflow cache)."""
    return Path(data_dir) / CAPTIONS_PROXY_POOL_FILENAME


def captions_pool_sample_path(data_dir: str | Path) -> Path:
    """Small ranked sample committed to git; used as a seed when the full pool is absent."""
    return Path(data_dir) / CAPTIONS_PROXY_POOL_SAMPLE_FILENAME


def new_captions_pool() -> dict:
    return {
        "schema": POOL_SCHEMA,
        "updated_at": None,
        "last_refresh": None,
        "last_retest": None,
        "proxies": {},
    }


def _normalize_proxy_entry(raw: dict | None) -> dict:
    data = raw if isinstance(raw, dict) else {}
    last_ok = data.get("last_ok")
    failures = int(data.get("failures") or 0)
    successes = data.get("successes")
    if successes is None:
        successes = 1 if last_ok else 0
    consecutive = data.get("consecutive_failures")
    if consecutive is None:
        consecutive = 0 if last_ok else failures
    alive = data.get("alive")
    if alive is None:
        alive = bool(last_ok) and int(consecutive or 0) < CAPTIONS_PROXY_DROP_FAILURES
    entry: dict[str, Any] = {
        "alive": bool(alive),
        "last_ok": last_ok,
        "last_checked": data.get("last_checked"),
        "successes": int(successes or 0),
        "failures": failures,
        "consecutive_failures": int(consecutive or 0),
        "caption_successes": int(data.get("caption_successes") or 0),
        "caption_failures": int(data.get("caption_failures") or 0),
    }
    for key in ("source", "last_error"):
        value = data.get(key)
        if value:
            entry[key] = value
    return entry


def _read_pool_file(path: Path) -> dict | None:
    if not path.exists():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(raw, dict):
        return None
    pool = new_captions_pool()
    proxies = raw.get("proxies")
    if isinstance(proxies, dict):
        pool["proxies"] = {
            str(proxy): _normalize_proxy_entry(entry)
            for proxy, entry in proxies.items()
            if isinstance(entry, dict)
        }
    pool["updated_at"] = raw.get("updated_at")
    if isinstance(raw.get("last_refresh"), dict):
        pool["last_refresh"] = raw["last_refresh"]
    if isinstance(raw.get("last_retest"), dict):
        pool["last_retest"] = raw["last_retest"]
    return pool


def load_captions_pool(data_dir: str | Path) -> dict:
    """Load the full on-disk pool; fall back to the committed small sample as a seed."""
    full = _read_pool_file(captions_pool_path(data_dir))
    if full is not None:
        return full
    sample = _read_pool_file(captions_pool_sample_path(data_dir))
    return sample if sample is not None else new_captions_pool()


def _dropped(entry: dict) -> bool:
    return int(entry.get("failures") or 0) >= CAPTIONS_PROXY_DROP_FAILURES or int(
        entry.get("consecutive_failures") or 0
    ) >= CAPTIONS_PROXY_DROP_FAILURES


def slice_captions_proxies(
    proxies: list[str],
    workers: int = CAPTIONS_PROXY_WORKERS_DEFAULT,
    *,
    max_workers: int = CAPTIONS_PROXY_WORKERS_MAX,
) -> list[list[str]]:
    """Split usable proxies into disjoint, balanced per-worker slices (round-robin)."""
    count = max(1, min(int(workers or 1), int(max_workers)))
    ordered = [str(proxy) for proxy in proxies]
    if not ordered:
        return []
    count = min(count, len(ordered))
    return [ordered[index::count] for index in range(count)]


def is_terminal_proxy_captions_row(row: dict) -> bool:
    """True when a row must not be tried again by the free proxy captions route."""
    if not isinstance(row, dict):
        return False
    status = row.get("transcript_status")
    if status == "ok":
        return True
    if status == "unavailable" and row.get("transcript_reason") != "no_captions":
        return True
    return False


def usable_captions_proxies(pool: dict, *, limit: int | None = None) -> list[str]:
    """Live proxies with fewer than 3 failures: caption winners first, then fewest failures."""
    entries = pool.get("proxies") if isinstance(pool.get("proxies"), dict) else {}
    rows: list[tuple[str, dict]] = []
    for proxy, raw in entries.items():
        entry = _normalize_proxy_entry(raw)
        if not entry["alive"] or _dropped(entry):
            continue
        rows.append((str(proxy), entry))

    def rank(item: tuple[str, dict]) -> tuple:
        proxy, entry = item
        # TheSpeedX is a raw list; monosans and proxifly re-test their lists, so
        # prefer their surviving proxies on ties (most stable first).
        source_rank = 0 if str(entry.get("source") or "") in ("monosans-http", "proxifly-http") else 1
        return (
            -int(entry.get("caption_successes") or 0),
            int(entry.get("consecutive_failures") or 0),
            int(entry.get("failures") or 0),
            source_rank,
            -int(entry.get("successes") or 0),
            str(entry.get("last_ok") or ""),
            proxy,
        )

    rows.sort(key=rank, reverse=False)
    chosen = [proxy for proxy, _ in rows]
    if limit is not None:
        chosen = chosen[: max(0, int(limit))]
    return chosen


def prune_captions_pool(
    pool: dict,
    *,
    max_entries: int = CAPTIONS_PROXY_POOL_MAX_ENTRIES,
    drop_failures: int = CAPTIONS_PROXY_DROP_FAILURES,
) -> tuple[dict, dict]:
    """Drop proxies with 3+ failures and cap the pool at max_entries best entries."""
    raw_entries = pool.get("proxies") if isinstance(pool.get("proxies"), dict) else {}
    kept: dict[str, dict] = {}
    dropped_dead = 0
    for proxy, raw in raw_entries.items():
        if not isinstance(raw, dict):
            dropped_dead += 1
            continue
        entry = _normalize_proxy_entry(raw)
        if (
            int(entry.get("failures") or 0) >= int(drop_failures)
            or int(entry.get("consecutive_failures") or 0) >= int(drop_failures)
        ):
            dropped_dead += 1
            continue
        kept[str(proxy)] = entry

    dropped_over_cap = 0
    if len(kept) > int(max_entries):
        def rank(item: tuple[str, dict]) -> tuple:
            proxy, entry = item
            source_rank = 0 if str(entry.get("source") or "") in ("monosans-http", "proxifly-http") else 1
            return (
                0 if entry.get("alive") else 1,
                -int(entry.get("caption_successes") or 0),
                int(entry.get("consecutive_failures") or 0),
                int(entry.get("failures") or 0),
                source_rank,
                -int(entry.get("successes") or 0),
                proxy,
            )

        ordered = sorted(kept.items(), key=rank)
        dropped_over_cap = len(ordered) - int(max_entries)
        kept = dict(ordered[: int(max_entries)])

    pool["proxies"] = kept
    return pool, {"dead": dropped_dead, "over_cap": dropped_over_cap, "kept": len(kept)}


def save_captions_pool(
    data_dir: str | Path,
    pool: dict,
    *,
    now: datetime | None = None,
    max_entries: int = CAPTIONS_PROXY_POOL_MAX_ENTRIES,
) -> Path:
    """Write the pool JSON (compact), dropping dead proxies and enforcing the entry cap."""
    moment = _utc(now)
    prune_captions_pool(pool, max_entries=max_entries)
    pool.setdefault("schema", POOL_SCHEMA)
    pool.setdefault("last_refresh", None)
    pool.setdefault("last_retest", None)
    pool["proxies"] = {str(k): _normalize_proxy_entry(v) for k, v in (pool.get("proxies") or {}).items()}
    pool["updated_at"] = _stamp(moment)
    path = captions_pool_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_json(path, pool, indent=None)
    return path


def write_captions_pool_sample(
    data_dir: str | Path,
    pool: dict | None = None,
    *,
    limit: int = CAPTIONS_PROXY_POOL_SAMPLE_ENTRIES,
    now: datetime | None = None,
) -> Path:
    """Write a small ranked sample of the full pool to the committed sample file."""
    moment = _utc(now)
    source = pool if isinstance(pool, dict) else load_captions_pool(data_dir)
    raw_entries = source.get("proxies") if isinstance(source.get("proxies"), dict) else {}
    items: list[tuple[str, dict]] = [
        (str(proxy), _normalize_proxy_entry(entry))
        for proxy, entry in raw_entries.items()
        if isinstance(entry, dict)
    ]

    def rank(item: tuple[str, dict]) -> tuple:
        proxy, entry = item
        source_rank = 0 if str(entry.get("source") or "") in ("monosans-http", "proxifly-http") else 1
        return (
            0 if entry.get("alive") else 1,
            -int(entry.get("caption_successes") or 0),
            int(entry.get("consecutive_failures") or 0),
            int(entry.get("failures") or 0),
            source_rank,
            -int(entry.get("successes") or 0),
            str(entry.get("last_ok") or ""),
            proxy,
        )

    items.sort(key=rank)
    keep_n = max(1, int(limit or CAPTIONS_PROXY_POOL_SAMPLE_ENTRIES))
    kept = dict(items[:keep_n])
    sample = {
        "schema": (
            "Small ranked sample of the free captions-through-proxy pool (committed). "
            f"The full pool lives on disk in {CAPTIONS_PROXY_POOL_FILENAME} and is not committed."
        ),
        "updated_at": _stamp(moment),
        "sample": True,
        "sample_size": len(kept),
        "full_pool_file": CAPTIONS_PROXY_POOL_FILENAME,
        "last_refresh": source.get("last_refresh"),
        "proxies": kept,
    }
    path = captions_pool_sample_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_json(path, sample, indent=None)
    return path


# --------------------------------------------------------------------------- alive probe + lists


def probe_alive(
    proxy: str,
    *,
    timeout: float = CAPTIONS_PROXY_ALIVE_TIMEOUT_SECONDS,
    url: str = CAPTIONS_PROXY_ALIVE_URL,
) -> bool:
    """Cheap alive test: GET generate_204 through the proxy; true only on HTTP 204."""
    session = requests.Session()
    session.trust_env = False
    try:
        response = session.get(
            url,
            proxies={"http": proxy, "https": proxy},
            timeout=float(timeout),
            headers={"User-Agent": CAPTIONS_PROXY_USER_AGENT},
            allow_redirects=False,
        )
        return int(response.status_code) == 204
    except requests.RequestException:
        return False
    finally:
        session.close()


def _safe_alive(fn: Callable[[str], bool], proxy: str) -> bool:
    try:
        return bool(fn(proxy))
    except Exception:  # noqa: BLE001 - a broken proxy must never crash the batch
        return False


def alive_proxies(
    proxies: list[str],
    *,
    workers: int = CAPTIONS_PROXY_ALIVE_WORKERS,
    timeout: float = CAPTIONS_PROXY_ALIVE_TIMEOUT_SECONDS,
    alive_fn: Callable[[str], bool] | None = None,
    url: str = CAPTIONS_PROXY_ALIVE_URL,
) -> list[str]:
    """Alive-test proxies with bounded concurrency; return the passing ones in input order."""
    if not proxies:
        return []
    fn = alive_fn or (lambda proxy: probe_alive(proxy, timeout=timeout, url=url))
    with ThreadPoolExecutor(max_workers=max(1, int(workers))) as pool:
        results = list(pool.map(lambda proxy: _safe_alive(fn, proxy), proxies))
    return [proxy for proxy, ok in zip(proxies, results) if ok]


def fetch_captions_proxy_list(
    url: str,
    *,
    default_scheme: str = "http",
    timeout: float = CAPTIONS_PROXY_LIST_TIMEOUT_SECONDS,
) -> list[str]:
    """Download one free proxy list (plain text) and parse it."""
    session = requests.Session()
    session.trust_env = False
    try:
        response = session.get(
            url,
            timeout=float(timeout),
            headers={"User-Agent": CAPTIONS_PROXY_USER_AGENT, "Accept": "text/plain"},
        )
        response.raise_for_status()
        text = response.text
    except requests.RequestException as exc:
        raise CaptionsProxyError("network", f"proxy list fetch failed: {exc}") from exc
    finally:
        session.close()
    return parse_proxy_list(text, default_scheme=default_scheme)


def refresh_captions_pool(
    data_dir: str | Path,
    *,
    sources: tuple[tuple[str, str, str], ...] | None = None,
    list_fetcher: Callable[[str], list[str] | str] | None = None,
    probe_limit: int = CAPTIONS_PROXY_PROBE_LIMIT_DEFAULT,
    workers: int = CAPTIONS_PROXY_ALIVE_WORKERS,
    timeout: float = CAPTIONS_PROXY_ALIVE_TIMEOUT_SECONDS,
    alive_fn: Callable[[str], bool] | None = None,
    url: str = CAPTIONS_PROXY_ALIVE_URL,
    now: Callable[[], datetime] | datetime | None = None,
    log: Logger | None = None,
    max_entries: int = CAPTIONS_PROXY_POOL_MAX_ENTRIES,
    list_timeout: float = CAPTIONS_PROXY_LIST_TIMEOUT_SECONDS,
) -> dict:
    """Download the free lists, de-duplicate, alive-test and keep the proxies that pass.

    Existing pool proxies not in the probed list are re-tested too; dead ones get a
    failure mark and are dropped at 3 failures.  Brand-new proxies that fail the
    alive test are not stored.
    """
    logger = log or (lambda msg: None)
    moment = _resolve_now(now)
    stamp = _stamp(moment)
    pool = load_captions_pool(data_dir)
    entries: dict = pool["proxies"]
    existing = set(entries)
    chosen_sources = tuple(sources) if sources is not None else tuple(CAPTIONS_PROXY_SOURCES)
    fetcher = list_fetcher or (lambda u: fetch_captions_proxy_list(u, timeout=list_timeout))
    listed: list[str] = []
    seen: set[str] = set()
    source_of: dict[str, str] = {}
    by_source: dict[str, dict] = {}
    for name, list_url, scheme in chosen_sources:
        info: dict[str, Any] = {"listed": 0}
        by_source[name] = info
        try:
            raw = fetcher(list_url)
        except Exception as exc:  # noqa: BLE001 - one source failure must not stop the rest
            message = getattr(exc, "message", None) or str(exc)
            info["error"] = str(message)[:160]
            logger(f"[proxy-captions] {name} list fetch failed: {str(message)[:160]}")
            continue
        if isinstance(raw, str):
            proxies = parse_proxy_list(raw, default_scheme=scheme)
        else:
            text = "\n".join(str(item) for item in (raw or []))
            proxies = parse_proxy_list(text, default_scheme=scheme)
        info["listed"] = len(proxies)
        added = 0
        for proxy in proxies:
            if proxy in seen:
                continue
            seen.add(proxy)
            listed.append(proxy)
            source_of[proxy] = name
            added += 1
        info["new"] = added

    if int(probe_limit or 0) > 0:
        listed_probe = listed[: int(probe_limit)]
    else:
        listed_probe = listed
    probed_set = set(listed_probe)
    # Only dead-marked existing proxies outside the probed list are re-tested.
    recheck = [
        proxy
        for proxy, entry in entries.items()
        if proxy not in probed_set and not bool(_normalize_proxy_entry(entry).get("alive"))
    ]
    skipped_alive = [
        proxy
        for proxy, entry in entries.items()
        if proxy not in probed_set and bool(_normalize_proxy_entry(entry).get("alive"))
    ]
    candidates = listed_probe + recheck
    working = set(alive_proxies(candidates, workers=workers, timeout=timeout, alive_fn=alive_fn, url=url))

    for proxy in candidates:
        was_existing = proxy in existing
        entry = _normalize_proxy_entry(entries.get(proxy))
        entry["last_checked"] = stamp
        if proxy in source_of:
            entry["source"] = source_of[proxy]
        if proxy in working:
            entry["alive"] = True
            entry["last_ok"] = stamp
            entry["successes"] = int(entry.get("successes") or 0) + 1
            entry["consecutive_failures"] = 0
            entry.pop("last_error", None)
            entries[proxy] = entry
        elif was_existing:
            entry["alive"] = False
            entry["failures"] = int(entry.get("failures") or 0) + 1
            entry["consecutive_failures"] = int(entry.get("consecutive_failures") or 0) + 1
            entry["last_error"] = "alive test failed"
            entries[proxy] = entry
        # else: a brand-new proxy that failed the alive test is never kept

    pool, pruned = prune_captions_pool(pool, max_entries=max_entries)
    usable = usable_captions_proxies(pool)
    stats = {
        "at": stamp,
        "by_source": by_source,
        "list_total": len(listed),
        "deduped": len(listed),
        "probe_limit": int(probe_limit or 0),
        "tested": len(candidates),
        "alive": len(working),
        "kept": len(pool["proxies"]),
        "usable": len(usable),
        "dead_rechecked": len(recheck),
        "skipped_alive": len(skipped_alive),
        "dropped_dead": pruned["dead"],
        "dropped_over_cap": pruned["over_cap"],
        "workers": int(workers),
        "timeout": float(timeout),
    }
    pool["last_refresh"] = stats
    save_captions_pool(data_dir, pool, now=moment, max_entries=max_entries)
    logger(
        f"[proxy-captions] pool refresh: {len(listed)} listed (deduped), tested {stats['tested']}, "
        f"alive {stats['alive']}, usable {stats['usable']}, kept {stats['kept']} "
        f"(dropped dead {pruned['dead']}, over cap {pruned['over_cap']})"
    )
    return stats


def retest_captions_pool(
    data_dir: str | Path,
    *,
    workers: int = CAPTIONS_PROXY_RETEST_WORKERS,
    timeout: float = CAPTIONS_PROXY_ALIVE_TIMEOUT_SECONDS,
    alive_fn: Callable[[str], bool] | None = None,
    url: str = CAPTIONS_PROXY_ALIVE_URL,
    now: Callable[[], datetime] | datetime | None = None,
    log: Logger | None = None,
    max_entries: int = CAPTIONS_PROXY_POOL_MAX_ENTRIES,
    only_dead: bool = True,
) -> dict:
    """Re-test only proxies a run marked dead (alive=False), drop at 3 failures."""
    logger = log or (lambda msg: None)
    moment = _resolve_now(now)
    stamp = _stamp(moment)
    pool = load_captions_pool(data_dir)
    entries: dict = pool["proxies"]
    for proxy in list(entries):
        entries[proxy] = _normalize_proxy_entry(entries.get(proxy))
    if only_dead:
        proxies = [proxy for proxy, entry in entries.items() if not bool(entry.get("alive"))]
    else:
        proxies = list(entries)
    skipped_alive = len(entries) - len(proxies)
    working = set(alive_proxies(proxies, workers=workers, timeout=timeout, alive_fn=alive_fn, url=url))
    for proxy in proxies:
        entry = _normalize_proxy_entry(entries.get(proxy))
        entry["last_checked"] = stamp
        if proxy in working:
            entry["alive"] = True
            entry["last_ok"] = stamp
            entry["successes"] = int(entry.get("successes") or 0) + 1
            entry["consecutive_failures"] = 0
            entry.pop("last_error", None)
        else:
            entry["alive"] = False
            entry["failures"] = int(entry.get("failures") or 0) + 1
            entry["consecutive_failures"] = int(entry.get("consecutive_failures") or 0) + 1
            entry["last_error"] = "alive test failed"
        entries[proxy] = entry
    pool, pruned = prune_captions_pool(pool, max_entries=max_entries)
    usable = usable_captions_proxies(pool)
    stats = {
        "at": stamp,
        "tested": len(proxies),
        "alive": len(working),
        "dead_rechecked": len(proxies),
        "skipped_alive": skipped_alive,
        "kept": len(pool["proxies"]),
        "usable": len(usable),
        "dropped_dead": pruned["dead"],
        "dropped_over_cap": pruned["over_cap"],
    }
    pool["last_retest"] = stats
    save_captions_pool(data_dir, pool, now=moment, max_entries=max_entries)
    logger(
        f"[proxy-captions] pool re-test: tested {stats['tested']} dead-marked "
        f"(skipped {skipped_alive} live), alive {stats['alive']}, usable {stats['usable']}, "
        f"kept {stats['kept']} (dropped dead {pruned['dead']})"
    )
    return stats


# --------------------------------------------------------------------------- transcript client


class _TimeoutSession(requests.Session):
    """requests.Session that gives every youtube-transcript-api call a short timeout."""

    def __init__(self, timeout: float):
        super().__init__()
        self._timeout = float(timeout)
        self.trust_env = False

    def request(self, method, url, **kwargs):  # type: ignore[override]
        kwargs.setdefault("timeout", self._timeout)
        return super().request(method, url, **kwargs)


def build_transcript_api(proxy: str, timeout: float = CAPTIONS_PROXY_TIMEOUT_SECONDS) -> YouTubeTranscriptApi:
    """Build youtube-transcript-api with GenericProxyConfig and a short per-proxy timeout."""
    session = _TimeoutSession(timeout)
    proxy_config = GenericProxyConfig(http_url=proxy, https_url=proxy)
    return YouTubeTranscriptApi(proxy_config=proxy_config, http_client=session)


def _first_available_track(exc: NoTranscriptFound):
    transcript_list = getattr(exc, "_transcript_data", None)
    if transcript_list is None:
        return None
    try:
        return next(iter(transcript_list))
    except (TypeError, StopIteration):
        return None


def transcript_from_fetched(fetched: Any) -> dict:
    """Map a FetchedTranscript (or snippet iterable) to transcript text + segments."""
    snippets = fetched.snippets if hasattr(fetched, "snippets") else fetched
    parts: list[str] = []
    segments: list[dict] = []
    for snippet in list(snippets or []):
        text = " ".join(str(getattr(snippet, "text", "") or "").split())
        if not text:
            continue
        try:
            start = float(getattr(snippet, "start", 0.0) or 0.0)
        except (TypeError, ValueError):
            start = 0.0
        try:
            duration = float(getattr(snippet, "duration", 0.0) or 0.0)
        except (TypeError, ValueError):
            duration = 0.0
        end = start + duration if duration > 0 else start
        segments.append({"start": round(start, 3), "end": round(end, 3), "text": text})
        parts.append(text)
    language_code = str(getattr(fetched, "language_code", "") or "")
    language = normalize_language(language_code) or (
        normalize_language(str(getattr(fetched, "language", "") or "")) or None
    )
    if not parts:
        return {
            "status": "no_transcript",
            "text": "",
            "segments": [],
            "language": language,
            "language_code": language_code,
            "auto_generated": bool(getattr(fetched, "is_generated", False)),
        }
    return {
        "status": "ok",
        "text": " ".join(parts),
        "segments": segments,
        "language": language,
        "language_code": language_code,
        "auto_generated": bool(getattr(fetched, "is_generated", False)),
    }


class ProxyCaptionsClient:
    """Fetch one transcript through one proxy with youtube-transcript-api 1.2.6."""

    def __init__(
        self,
        *,
        timeout: float = CAPTIONS_PROXY_TIMEOUT_SECONDS,
        api_factory: Callable[[str, float], Any] | None = None,
    ):
        self.timeout = float(timeout)
        self.api_factory = api_factory

    def _api(self, proxy: str, timeout: float):
        if self.api_factory is not None:
            return self.api_factory(proxy, timeout)
        return build_transcript_api(proxy, timeout=timeout)

    def fetch(
        self,
        video_id: str,
        proxy: str,
        *,
        languages: list[str] | tuple[str, ...] = ("en",),
        timeout: float | None = None,
    ) -> dict:
        api = self._api(proxy, self.timeout if timeout is None else float(timeout))
        try:
            fetched = api.fetch(video_id, languages=list(languages))
        except NoTranscriptFound as exc:
            # Captions may exist in another language only: fetch the first available track
            # instead of marking the video caption-less.  No track at all stays NoTranscriptFound.
            fallback = _first_available_track(exc)
            if fallback is None:
                raise
            fetched = fallback.fetch()
        return transcript_from_fetched(fetched)


# --------------------------------------------------------------------------- error classes


def classify_captions_error(exc: BaseException) -> str:
    """Map an exception to blocked / no_transcript / proxy_error / ... ."""
    if isinstance(exc, (RequestBlocked, IpBlocked)):
        return "blocked"
    if isinstance(exc, (NoTranscriptFound, TranscriptsDisabled)):
        return "no_transcript"
    name = type(exc).__name__
    if name in ("RequestBlocked", "IpBlocked"):
        return "blocked"
    if name in ("NoTranscriptFound", "TranscriptsDisabled"):
        return "no_transcript"
    if isinstance(exc, requests.exceptions.ProxyError):
        return "proxy_error"
    if isinstance(exc, requests.exceptions.SSLError):
        return "ssl_error"
    if isinstance(exc, requests.exceptions.Timeout):
        return "timeout"
    if isinstance(exc, requests.exceptions.ConnectionError):
        return "connection_error"
    if isinstance(exc, YouTubeRequestFailed):
        return "request_failed"
    return "error"


def short_error(exc: BaseException, limit: int = 240) -> str:
    text = str(exc).strip()
    first = text.splitlines()[0] if text else type(exc).__name__
    return f"{type(exc).__name__}: {first}"[:limit]
