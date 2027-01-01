"""Daily archive of keyless free options-chain and closing GEX/flow snapshots.

The source responses are stored as raw JSON bytes without changes. Every
attempt gets a row in the day's ``index.json``; a failure on one symbol or
source is recorded and does not stop the other requests.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable

import requests

DEFAULT_SYMBOLS = (
    "SPY",
    "QQQ",
    "IWM",
    "NDX",
    "AAPL",
    "GLD",
    "TSLA",
    "AMD",
    "META",
    "NVDA",
)

CBOE_URL_TEMPLATE = "https://cdn.cboe.com/api/global/delayed_quotes/options/{symbol}.json"
BULLFLOW_GEX_URL_TEMPLATE = "https://api.bullflow.io/v1/gexClosingSnapshotSummary?ticker={ticker}"
BULLFLOW_FLOW_URL_TEMPLATE = "https://api.bullflow.io/v1/optionsFlowClosingSnapshotSummary?ticker={ticker}"

BROWSER_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)

CBOE_HEADERS = {
    "User-Agent": BROWSER_USER_AGENT,
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.cboe.com/",
}

BULLFLOW_HEADERS = {
    "User-Agent": BROWSER_USER_AGENT,
    "Accept": "application/json",
}

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SYMBOL_RE = re.compile(r"^[A-Z0-9]+$")

Transport = Callable[[str, str, dict[str, str], float], tuple[int, dict[str, Any], bytes]]


def cboe_symbol(symbol: str) -> str:
    """Map a logical symbol to the CBOE URL path symbol."""
    upper = str(symbol).strip().upper()
    return "_NDX" if upper == "NDX" else upper


def _decode_json(body: bytes | str) -> Any:
    if isinstance(body, (bytes, bytearray, memoryview)):
        try:
            text = bytes(body).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"invalid UTF-8 JSON: {exc}") from exc
    elif isinstance(body, str):
        text = body
    else:
        raise ValueError(f"unsupported JSON body type: {type(body).__name__}")
    try:
        return json.loads(text)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"invalid JSON: {exc}") from exc


def parse_cboe_chain(body: bytes | str, symbol: str) -> dict[str, Any]:
    """Validate a CBOE delayed option-chain payload and return metadata."""
    payload = _decode_json(body)
    if not isinstance(payload, dict):
        raise ValueError("CBOE payload is not an object")
    timestamp = payload.get("timestamp")
    if not isinstance(timestamp, str) or not timestamp.strip():
        raise ValueError("CBOE payload has no timestamp")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise ValueError("CBOE payload has no data object")
    options = data.get("options")
    if not isinstance(options, list) or not options:
        raise ValueError("CBOE payload has no options list")
    with_gamma = 0
    with_open_interest = 0
    for index, contract in enumerate(options):
        if not isinstance(contract, dict):
            raise ValueError(f"CBOE option {index} is not an object")
        if "gamma" not in contract or "open_interest" not in contract:
            raise ValueError(f"CBOE option {index} lacks gamma or open_interest")
        if contract.get("gamma") is not None:
            with_gamma += 1
        if contract.get("open_interest") is not None:
            with_open_interest += 1
    return {
        "source": "cboe",
        "feed": "option_chain",
        "symbol": str(symbol).strip().upper(),
        "snapshot_timestamp": timestamp,
        "option_count": len(options),
        "contracts_with_gamma": with_gamma,
        "contracts_with_open_interest": with_open_interest,
    }


def _validate_bullflow_common(payload: Any, ticker: str, response_type: str) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("Bullflow payload is not an object")
    if payload.get("response_type") != response_type:
        raise ValueError(f"unexpected Bullflow response_type: {payload.get('response_type')!r}")
    if str(payload.get("ticker") or "").strip().upper() != str(ticker).strip().upper():
        raise ValueError(f"Bullflow ticker mismatch: {payload.get('ticker')!r} != {ticker!r}")
    snapshot_date = payload.get("snapshot_date")
    if not isinstance(snapshot_date, str) or not DATE_RE.match(snapshot_date):
        raise ValueError(f"invalid Bullflow snapshot_date: {snapshot_date!r}")
    try:
        date.fromisoformat(snapshot_date)
    except ValueError as exc:
        raise ValueError(f"invalid Bullflow snapshot_date: {snapshot_date!r}") from exc
    return payload


def parse_bullflow_gex(body: bytes | str, ticker: str) -> dict[str, Any]:
    payload = _validate_bullflow_common(_decode_json(body), ticker, "eod_snapshot_summary")
    return {
        "source": "bullflow",
        "feed": "gex",
        "symbol": str(ticker).strip().upper(),
        "snapshot_date": payload["snapshot_date"],
        "snapshot_timestamp": payload.get("snapshot_timestamp"),
        "spot_price": payload.get("spot_price"),
        "total_net_gex": payload.get("total_net_gex"),
    }


def parse_bullflow_flow(body: bytes | str, ticker: str) -> dict[str, Any]:
    payload = _validate_bullflow_common(
        _decode_json(body), ticker, "options_flow_closing_summary"
    )
    return {
        "source": "bullflow",
        "feed": "options_flow",
        "symbol": str(ticker).strip().upper(),
        "snapshot_date": payload["snapshot_date"],
        "trade_count": payload.get("trade_count"),
        "total_premium": payload.get("total_premium"),
    }


def already_stored(data_dir: Path, date_str: str) -> bool:
    """True when the day's index names at least one stored file that exists."""
    day_dir = Path(data_dir) / date_str
    index_path = day_dir / "index.json"
    if not index_path.is_file():
        return False
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(index, dict):
        return False
    rows = index.get("rows")
    if not isinstance(rows, list):
        return False
    for row in rows:
        if not isinstance(row, dict) or row.get("status") != "stored":
            continue
        filename = row.get("file")
        if isinstance(filename, str) and filename and (day_dir / filename).is_file():
            return True
    return False


def default_transport(
    method: str, url: str, headers: dict[str, str], timeout: float
) -> tuple[int, dict[str, Any], bytes]:
    """Fetch one URL with requests; HTTP error statuses are returned, not raised."""
    session = requests.Session()
    try:
        response = session.request(
            method,
            url,
            headers=headers,
            timeout=timeout,
            allow_redirects=True,
        )
        return response.status_code, dict(response.headers), response.content
    finally:
        session.close()


def _normalize_symbols(symbols: Any) -> list[str]:
    if symbols is None:
        raw_symbols = list(DEFAULT_SYMBOLS)
    elif isinstance(symbols, str):
        raw_symbols = [part for part in re.split(r"[,\s]+", symbols.strip()) if part]
    else:
        raw_symbols = list(symbols)
    if not raw_symbols:
        raise ValueError("no symbols requested")
    normalized: list[str] = []
    for raw in raw_symbols:
        symbol = str(raw).strip().upper()
        if not SYMBOL_RE.match(symbol):
            raise ValueError(f"invalid symbol: {raw!r}")
        if symbol not in normalized:
            normalized.append(symbol)
    return normalized


def _normalize_date(date_str: str | None, now: datetime) -> str:
    if date_str is None:
        return now.strftime("%Y-%m-%d")
    value = str(date_str).strip()
    if not DATE_RE.match(value):
        raise ValueError(f"invalid date (need YYYY-MM-DD): {date_str!r}")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"invalid date (need YYYY-MM-DD): {date_str!r}") from exc
    return value


def _now(now_fn: Callable[[], datetime] | None) -> datetime:
    moment = now_fn() if now_fn is not None else datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def _display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _request_specs(symbol: str) -> list[dict[str, Any]]:
    return [
        {
            "source": "cboe",
            "feed": "option_chain",
            "filename": f"cboe_{symbol}.json",
            "url": CBOE_URL_TEMPLATE.format(symbol=cboe_symbol(symbol)),
            "headers": CBOE_HEADERS,
            "parser": lambda body: parse_cboe_chain(body, symbol),
        },
        {
            "source": "bullflow",
            "feed": "gex",
            "filename": f"bullflow_gex_{symbol}.json",
            "url": BULLFLOW_GEX_URL_TEMPLATE.format(ticker=symbol),
            "headers": BULLFLOW_HEADERS,
            "parser": lambda body: parse_bullflow_gex(body, symbol),
        },
        {
            "source": "bullflow",
            "feed": "options_flow",
            "filename": f"bullflow_flow_{symbol}.json",
            "url": BULLFLOW_FLOW_URL_TEMPLATE.format(ticker=symbol),
            "headers": BULLFLOW_HEADERS,
            "parser": lambda body: parse_bullflow_flow(body, symbol),
        },
    ]


def _base_row(symbol: str, spec: dict[str, Any]) -> dict[str, Any]:
    return {
        "source": spec["source"],
        "feed": spec["feed"],
        "symbol": symbol,
        "url": spec["url"],
        "http_status": None,
        "status": "failed",
        "file": None,
        "path": None,
        "bytes": 0,
        "sha256": None,
        "error": None,
    }


def run_archive(
    data_dir: Path | str,
    date_str: str | None = None,
    symbols: Any = None,
    *,
    transport: Transport | None = None,
    timeout: float = 30.0,
    now_fn: Callable[[], datetime] | None = None,
) -> dict[str, Any]:
    """Fetch one day of CBOE chains and Bullflow closing summaries.

    Raw response bytes are stored unchanged. Any request failure becomes a
    failed row in the day's index; the run continues with the other requests.
    """
    data_dir = Path(data_dir)
    now = _now(now_fn)
    date_str = _normalize_date(date_str, now)
    symbol_list = _normalize_symbols(symbols)

    if already_stored(data_dir, date_str):
        return {
            "status": "skipped",
            "reason": "already_stored",
            "date": date_str,
            "http_calls": 0,
            "stored": 0,
            "failed": 0,
            "total": 0,
            "rows": [],
        }

    day_dir = data_dir / date_str
    transport_fn = transport or default_transport
    rows: list[dict[str, Any]] = []
    http_calls = 0

    for symbol in symbol_list:
        for spec in _request_specs(symbol):
            row = _base_row(symbol, spec)
            http_calls += 1
            try:
                status, _response_headers, body = transport_fn(
                    "GET", spec["url"], dict(spec["headers"]), timeout
                )
            except Exception as exc:  # noqa: BLE001 - one failure must not stop the run
                row["error"] = f"request failed: {type(exc).__name__}: {exc}"
                rows.append(row)
                continue

            try:
                http_status = int(status)
            except (TypeError, ValueError):
                row["error"] = f"invalid HTTP status: {status!r}"
                rows.append(row)
                continue
            row["http_status"] = http_status
            if http_status != 200:
                row["error"] = f"HTTP {http_status}"
                rows.append(row)
                continue

            if isinstance(body, (bytes, bytearray, memoryview)):
                raw = bytes(body)
            elif isinstance(body, str):
                raw = body.encode("utf-8")
            else:
                row["error"] = f"parse failed: unsupported response body type {type(body).__name__}"
                rows.append(row)
                continue

            try:
                parsed = spec["parser"](raw)
            except Exception as exc:  # noqa: BLE001 - malformed payload is one failed row
                row["error"] = f"parse failed: {exc}"
                rows.append(row)
                continue

            try:
                day_dir.mkdir(parents=True, exist_ok=True)
                file_path = day_dir / spec["filename"]
                file_path.write_bytes(raw)
            except OSError as exc:
                row["error"] = f"write failed: {exc}"
                rows.append(row)
                continue

            row.update(
                {
                    "status": "stored",
                    "file": spec["filename"],
                    "path": _display_path(file_path),
                    "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "error": None,
                }
            )
            row.update(parsed)
            rows.append(row)

    stored = sum(1 for row in rows if row["status"] == "stored")
    failed = len(rows) - stored
    total = len(rows)
    if stored > 0 and failed == 0:
        summary_status = "ok"
    elif stored > 0:
        summary_status = "partial"
    else:
        summary_status = "failed"

    index = {
        "schema": 1,
        "date": date_str,
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sources": {
            "cboe": {"option_chain_url_template": CBOE_URL_TEMPLATE},
            "bullflow": {
                "gex_url_template": BULLFLOW_GEX_URL_TEMPLATE,
                "flow_url_template": BULLFLOW_FLOW_URL_TEMPLATE,
            },
        },
        "symbols": symbol_list,
        "http_calls": http_calls,
        "rows": rows,
        "summary": {
            "total": total,
            "stored": stored,
            "failed": failed,
            "status": summary_status,
        },
    }
    day_dir.mkdir(parents=True, exist_ok=True)
    index_path = day_dir / "index.json"
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return {
        "status": summary_status,
        "date": date_str,
        "http_calls": http_calls,
        "stored": stored,
        "failed": failed,
        "total": total,
        "index_path": _display_path(index_path),
        "rows": rows,
    }
