#!/usr/bin/env python3
"""Polite crawler for the public free pages of litmustrade.live.

Fetches /c/ (index of every channel) and each /c/<slug>/ page into a raw-HTML
cache outside git (default data/_cache/litmustrade/). One request at a time,
short delay, plain user agent. Existing cached files are reused unless --force.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from marketdb.retry import with_retries  # noqa: E402
from litmustrade_parse import index_slugs  # noqa: E402

BASE_URL = "https://litmustrade.live"
USER_AGENT = "youtube-trading-credibility-snapshot/1.0 (+https://github.com/halloall/youtube-trading-credibility)"
DEFAULT_CACHE = REPO_ROOT / "data" / "_cache" / "litmustrade"


def fetch_text(url: str, timeout: float = 30.0) -> str:
    def do() -> str:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
        resp.raise_for_status()
        return resp.text

    return with_retries(do, attempts=4, base_delay=2.0, what=url, log=lambda msg: print(msg, flush=True))


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def crawl(cache_dir: Path, delay: float, force: bool) -> dict:
    cache_dir.mkdir(parents=True, exist_ok=True)
    index_path = cache_dir / "index.html"
    if force or not index_path.exists():
        index_path.write_text(fetch_text(f"{BASE_URL}/c/"), encoding="utf-8")
        time.sleep(delay)
    slugs = index_slugs(index_path.read_text(encoding="utf-8"))
    print(f"index: {len(slugs)} channels", flush=True)

    log_path = cache_dir / "fetch_log.json"
    log = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else {}
    errors: list[str] = []
    fetched = 0
    for i, slug in enumerate(slugs, 1):
        path = cache_dir / f"{slug}.html"
        if path.exists() and not force and log.get(slug, {}).get("status") == 200:
            continue
        url = f"{BASE_URL}/c/{slug}/"
        try:
            html = fetch_text(url)
        except Exception as exc:  # noqa: BLE001 - keep going, record the failure
            errors.append(slug)
            log[slug] = {"status": None, "fetched_at": utc_now(), "error": repr(exc)}
            print(f"[{i}/{len(slugs)}] FAIL {slug}: {exc!r}", flush=True)
        else:
            path.write_text(html, encoding="utf-8")
            log[slug] = {"status": 200, "fetched_at": utc_now()}
            fetched += 1
            print(f"[{i}/{len(slugs)}] ok {slug}", flush=True)
        if i % 25 == 0:
            log_path.write_text(json.dumps(log, indent=1, sort_keys=True), encoding="utf-8")
        time.sleep(delay)
    log_path.write_text(json.dumps(log, indent=1, sort_keys=True), encoding="utf-8")
    return {"channels": len(slugs), "fetched": fetched, "errors": errors}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE)
    ap.add_argument("--delay", type=float, default=0.6, help="seconds between requests")
    ap.add_argument("--force", action="store_true", help="refetch cached pages")
    args = ap.parse_args()
    result = crawl(args.cache_dir, args.delay, args.force)
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
