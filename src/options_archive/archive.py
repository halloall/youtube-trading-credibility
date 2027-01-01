"""Daily compact archive of keyless free options-chain and closing GEX data.

The day folder has two layers:

- ``raw/`` has gzip-compressed raw source responses for SPY, QQQ, IWM and NDX.
- ``chains.parquet`` and ``gex.parquet`` have compact tidy tables for all
  requested symbols (Parquet zstd level 17).

Every attempt gets a row in the day's ``index.json``; a failure on one symbol
or source is recorded and does not stop the other requests. The index also
records uncompressed and stored byte totals and the daily size guard.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable

import pyarrow as pa
import pyarrow.parquet as pq
import requests

from .derive_gex import (
    GEX_SCOPE_BOTH_ROOTS,
    GEX_SCOPE_ROOT,
    GEX_SOURCE_BULLFLOW,
    GEX_SOURCE_CBOE_DERIVED,
    compute_gex_metrics,
    derive_gex_for_day,
    derive_gex_from_rows,
)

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

RAW_SYMBOLS = ("SPY", "QQQ", "IWM", "NDX")
SIZE_LIMIT_BYTES = 15_000_000
GZIP_COMPRESS_LEVEL = 9
PARQUET_COMPRESSION = "zstd"
PARQUET_COMPRESSION_LEVEL = 17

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
OCC_RE = re.compile(
    r"^(?P<root>.+?)(?P<yy>\d{2})(?P<mm>\d{2})(?P<dd>\d{2})"
    r"(?P<cp>[CP])(?P<strike>\d{8})$"
)

CHAINS_COLUMNS = (
    "symbol",
    "option_root",
    "source_timestamp",
    "expiry",
    "strike",
    "option_type",
    "bid",
    "ask",
    "last",
    "volume",
    "open_interest",
    "implied_volatility",
    "delta",
    "gamma",
    "theta",
    "vega",
    "underlying_price",
)

GEX_COLUMNS = (
    "symbol",
    "option_root",
    "scope",
    "snapshot_date",
    "snapshot_timestamp",
    "total_gex",
    "total_gex_source",
    "net_gex",
    "net_gex_source",
    "call_gex",
    "call_gex_source",
    "put_gex",
    "put_gex_source",
    "gamma_flip_strike",
    "gamma_flip_strike_source",
    "gamma_flip_strike_low",
    "gamma_flip_strike_low_source",
    "gamma_flip_strike_high",
    "gamma_flip_strike_high_source",
    "total_open_interest",
    "total_open_interest_source",
)

GEX_DERIVED_FIELDS = (
    "call_gex",
    "put_gex",
    "net_gex",
    "gamma_flip_strike",
    "gamma_flip_strike_low",
    "gamma_flip_strike_high",
    "total_open_interest",
)

GEX_SOURCE_VALUES = {
    "total_gex_source": GEX_SOURCE_BULLFLOW,
    "net_gex_source": GEX_SOURCE_CBOE_DERIVED,
    "call_gex_source": GEX_SOURCE_CBOE_DERIVED,
    "put_gex_source": GEX_SOURCE_CBOE_DERIVED,
    "gamma_flip_strike_source": GEX_SOURCE_CBOE_DERIVED,
    "gamma_flip_strike_low_source": GEX_SOURCE_CBOE_DERIVED,
    "gamma_flip_strike_high_source": GEX_SOURCE_CBOE_DERIVED,
    "total_open_interest_source": GEX_SOURCE_CBOE_DERIVED,
}

CHAINS_SCHEMA = pa.schema(
    [
        pa.field("symbol", pa.string()),
        pa.field("option_root", pa.string()),
        pa.field("source_timestamp", pa.string()),
        pa.field("expiry", pa.date32()),
        pa.field("strike", pa.float64()),
        pa.field("option_type", pa.string()),
        pa.field("bid", pa.float64()),
        pa.field("ask", pa.float64()),
        pa.field("last", pa.float64()),
        pa.field("volume", pa.int64()),
        pa.field("open_interest", pa.int64()),
        pa.field("implied_volatility", pa.float64()),
        pa.field("delta", pa.float64()),
        pa.field("gamma", pa.float64()),
        pa.field("theta", pa.float64()),
        pa.field("vega", pa.float64()),
        pa.field("underlying_price", pa.float64()),
    ]
)

GEX_SCHEMA = pa.schema(
    [
        pa.field("symbol", pa.string()),
        pa.field("option_root", pa.string()),
        pa.field("scope", pa.string()),
        pa.field("snapshot_date", pa.string()),
        pa.field("snapshot_timestamp", pa.string()),
        pa.field("total_gex", pa.float64()),
        pa.field("total_gex_source", pa.string()),
        pa.field("net_gex", pa.float64()),
        pa.field("net_gex_source", pa.string()),
        pa.field("call_gex", pa.float64()),
        pa.field("call_gex_source", pa.string()),
        pa.field("put_gex", pa.float64()),
        pa.field("put_gex_source", pa.string()),
        pa.field("gamma_flip_strike", pa.float64()),
        pa.field("gamma_flip_strike_source", pa.string()),
        pa.field("gamma_flip_strike_low", pa.float64()),
        pa.field("gamma_flip_strike_low_source", pa.string()),
        pa.field("gamma_flip_strike_high", pa.float64()),
        pa.field("gamma_flip_strike_high_source", pa.string()),
        pa.field("total_open_interest", pa.int64()),
        pa.field("total_open_interest_source", pa.string()),
    ]
)

Transport = Callable[[str, str, dict[str, str], float], tuple[int, dict[str, Any], bytes]]


class ArchiveSizeError(RuntimeError):
    """Raised after the day index is written when stored bytes exceed the limit."""

    def __init__(
        self,
        message: str,
        *,
        date: str,
        stored_bytes: int,
        limit_bytes: int,
        result: dict[str, Any],
        index_path: str,
    ) -> None:
        super().__init__(message)
        self.date = date
        self.stored_bytes = stored_bytes
        self.limit_bytes = limit_bytes
        self.result = result
        self.index_path = index_path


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


def _as_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(result):
        return None
    return result


def _as_int(value: Any) -> int | None:
    number = _as_float(value)
    if number is None:
        return None
    return int(round(number))


def _optional_number(payload: dict[str, Any], keys: tuple[str, ...]) -> float | None:
    for key in keys:
        if key in payload and payload[key] is not None:
            return _as_float(payload[key])
    return None


def _optional_int(payload: dict[str, Any], keys: tuple[str, ...]) -> int | None:
    for key in keys:
        if key in payload and payload[key] is not None:
            return _as_int(payload[key])
    return None


def parse_occ_symbol(occ_symbol: str) -> dict[str, Any]:
    """Parse an OCC option id into expiry date, strike and option type."""
    match = OCC_RE.match(str(occ_symbol or "").strip())
    if not match:
        raise ValueError(f"invalid OCC option symbol: {occ_symbol!r}")
    try:
        expiry = date(
            2000 + int(match.group("yy")),
            int(match.group("mm")),
            int(match.group("dd")),
        )
    except ValueError as exc:
        raise ValueError(f"invalid OCC expiry date in {occ_symbol!r}") from exc
    return {
        "expiry": expiry,
        "strike": int(match.group("strike")) / 1000.0,
        "option_type": "call" if match.group("cp") == "C" else "put",
    }


def parse_option_root(occ_symbol: str) -> str:
    """Return the raw CBOE option root from an OCC option id."""
    match = OCC_RE.match(str(occ_symbol or "").strip())
    if not match:
        raise ValueError(f"invalid OCC option symbol: {occ_symbol!r}")
    parse_occ_symbol(occ_symbol)
    return match.group("root")


def _parse_cboe_bundle(body: bytes | str, symbol: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Validate a CBOE chain payload and return metadata plus tidy rows."""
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
    logical_symbol = str(symbol).strip().upper()
    underlying_price = _as_float(data.get("current_price"))
    rows: list[dict[str, Any]] = []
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
        occ_id = contract.get("option", "")
        occ = parse_occ_symbol(occ_id)
        option_root = parse_option_root(occ_id)
        rows.append(
            {
                "symbol": logical_symbol,
                "option_root": option_root,
                "source_timestamp": timestamp,
                "expiry": occ["expiry"],
                "strike": occ["strike"],
                "option_type": occ["option_type"],
                "bid": _as_float(contract.get("bid")),
                "ask": _as_float(contract.get("ask")),
                "last": _as_float(contract.get("last_trade_price")),
                "volume": _as_int(contract.get("volume")),
                "open_interest": _as_int(contract.get("open_interest")),
                "implied_volatility": _as_float(contract.get("iv")),
                "delta": _as_float(contract.get("delta")),
                "gamma": _as_float(contract.get("gamma")),
                "theta": _as_float(contract.get("theta")),
                "vega": _as_float(contract.get("vega")),
                "underlying_price": underlying_price,
            }
        )
    meta = {
        "source": "cboe",
        "feed": "option_chain",
        "symbol": logical_symbol,
        "snapshot_timestamp": timestamp,
        "option_count": len(options),
        "contracts_with_gamma": with_gamma,
        "contracts_with_open_interest": with_open_interest,
    }
    return meta, rows


def parse_cboe_chain(body: bytes | str, symbol: str) -> dict[str, Any]:
    """Validate a CBOE delayed option-chain payload and return metadata."""
    meta, _rows = _parse_cboe_bundle(body, symbol)
    return meta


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
        "call_gex": _optional_number(payload, ("call_gex", "call_net_gex")),
        "put_gex": _optional_number(payload, ("put_gex", "put_net_gex")),
        "gamma_flip_strike": _optional_number(payload, ("gamma_flip_strike", "gamma_flip")),
        "total_open_interest": _optional_int(payload, ("total_open_interest", "open_interest")),
    }


def _empty_gex_row(
    symbol: Any,
    option_root: str | None = None,
    scope: str | None = None,
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "symbol": symbol,
        "option_root": option_root,
        "scope": scope,
        "snapshot_date": None,
        "snapshot_timestamp": None,
        "total_gex": None,
    }
    row.update(GEX_SOURCE_VALUES)
    for field in GEX_DERIVED_FIELDS:
        row[field] = None
    return row


def _gex_row_from_meta(meta: dict[str, Any]) -> dict[str, Any]:
    row = _empty_gex_row(meta["symbol"])
    row["snapshot_date"] = meta.get("snapshot_date")
    row["snapshot_timestamp"] = meta.get("snapshot_timestamp")
    row["total_gex"] = _as_float(meta.get("total_net_gex"))
    return row


def _bullflow_fields(
    gex_rows: list[dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Collect one Bullflow metadata set per symbol from old or split rows."""
    by_symbol: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    for original in gex_rows:
        symbol = str(original.get("symbol") or "").strip().upper()
        if not symbol:
            continue
        if symbol not in by_symbol:
            order.append(symbol)
            by_symbol[symbol] = {
                "present": True,
                "snapshot_date": None,
                "snapshot_timestamp": None,
                "total_gex": None,
            }
        entry = by_symbol[symbol]
        for field in ("snapshot_date", "snapshot_timestamp"):
            if entry[field] is None and original.get(field) is not None:
                entry[field] = original.get(field)
        if "total_gex" in original:
            total = original.get("total_gex")
        else:
            total = original.get("total_net_gex")
        if entry["total_gex"] is None and total is not None:
            entry["total_gex"] = total
    return by_symbol, order


def _apply_bullflow_fields(row: dict[str, Any], entry: dict[str, Any]) -> None:
    row["snapshot_date"] = entry.get("snapshot_date")
    row["snapshot_timestamp"] = entry.get("snapshot_timestamp")
    row["total_gex"] = entry.get("total_gex")


def _merge_derived_gex_rows(
    gex_rows: list[dict[str, Any]],
    chain_rows: list[dict[str, Any]],
    *,
    derived: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Build root and both_roots rows while preserving every Bullflow total.

    Root rows use ``option_root=<raw root>`` and ``scope='root'``.  A symbol
    with several roots also gets ``option_root='both_roots'`` and
    ``scope='both_roots'``.  Bullflow fields attach to the root row matching
    the logical symbol when present, else to the first root row.  A symbol
    with Bullflow data but no chain rows keeps one root row with derived nulls.
    """
    if derived is None:
        derived = derive_gex_from_rows(chain_rows)
    bullflow, bullflow_order = _bullflow_fields(gex_rows)
    derived_by_symbol: dict[str, dict[tuple[str, str], dict[str, Any]]] = {}
    for metrics in derived.get("per_symbol", []):
        symbol = str(metrics.get("symbol") or "").strip().upper()
        if not symbol:
            continue
        raw_root = str(metrics.get("option_root") or symbol).strip()
        if raw_root.lower() == GEX_SCOPE_BOTH_ROOTS:
            root = GEX_SCOPE_BOTH_ROOTS
        else:
            root = raw_root.upper()
        scope = str(metrics.get("scope") or GEX_SCOPE_ROOT).strip().lower()
        derived_by_symbol.setdefault(symbol, {})[(root, scope)] = metrics

    symbols = list(bullflow_order)
    symbols.extend(
        symbol for symbol in sorted(derived_by_symbol) if symbol not in bullflow
    )
    merged: list[dict[str, Any]] = []
    for symbol in symbols:
        entries = derived_by_symbol.get(symbol, {})
        bull = bullflow.get(symbol)
        root_entries = {
            root: metrics
            for (root, scope), metrics in entries.items()
            if scope == GEX_SCOPE_ROOT
        }
        if not root_entries:
            row = _empty_gex_row(symbol, symbol, GEX_SCOPE_ROOT)
            if bull is not None:
                _apply_bullflow_fields(row, bull)
            merged.append(row)
            continue

        roots = sorted(root_entries)
        main_root = symbol if symbol in root_entries else roots[0]
        for root in roots:
            metrics = root_entries[root]
            row = _empty_gex_row(symbol, root, GEX_SCOPE_ROOT)
            for field in GEX_DERIVED_FIELDS:
                row[field] = metrics.get(field)
            if bull is not None and root == main_root:
                _apply_bullflow_fields(row, bull)
            merged.append(row)

        combined = None
        for key in (
            (GEX_SCOPE_BOTH_ROOTS, GEX_SCOPE_BOTH_ROOTS),
            (GEX_SCOPE_BOTH_ROOTS, GEX_SCOPE_ROOT),
            (symbol, GEX_SCOPE_BOTH_ROOTS),
        ):
            if key in entries:
                combined = entries[key]
                break
        if combined is not None:
            row = _empty_gex_row(
                symbol, GEX_SCOPE_BOTH_ROOTS, GEX_SCOPE_BOTH_ROOTS
            )
            for field in GEX_DERIVED_FIELDS:
                row[field] = combined.get(field)
            merged.append(row)
    return merged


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
    """True when the day index has a stored row and a stored artifact exists."""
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
    stored_rows = [
        row for row in rows if isinstance(row, dict) and row.get("status") == "stored"
    ]
    if not stored_rows:
        return False
    if (day_dir / "chains.parquet").is_file() or (day_dir / "gex.parquet").is_file():
        return True
    for row in stored_rows:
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


def _legacy_filename(source: str, feed: str, symbol: str) -> str:
    if source == "cboe" or feed == "option_chain":
        return f"cboe_{symbol}.json"
    if feed == "gex":
        return f"bullflow_gex_{symbol}.json"
    return f"bullflow_flow_{symbol}.json"


def _request_specs(symbol: str) -> list[dict[str, Any]]:
    return [
        {
            "source": "cboe",
            "feed": "option_chain",
            "url": CBOE_URL_TEMPLATE.format(symbol=cboe_symbol(symbol)),
            "headers": CBOE_HEADERS,
        },
        {
            "source": "bullflow",
            "feed": "gex",
            "url": BULLFLOW_GEX_URL_TEMPLATE.format(ticker=symbol),
            "headers": BULLFLOW_HEADERS,
        },
        {
            "source": "bullflow",
            "feed": "options_flow",
            "url": BULLFLOW_FLOW_URL_TEMPLATE.format(ticker=symbol),
            "headers": BULLFLOW_HEADERS,
        },
    ]


def _storage_layer(source: str, feed: str, symbol: str) -> str:
    if symbol in RAW_SYMBOLS:
        return "raw_gzip"
    if source == "cboe" or feed == "option_chain":
        return "chains_parquet"
    if feed == "gex":
        return "gex_parquet"
    return "not_retained"


def _write_day_from_attempts(
    day_dir: Path,
    date_str: str,
    attempts: list[dict[str, Any]],
    *,
    symbol_list: list[str],
    http_calls: int,
    generated_at: str,
    max_day_bytes: int,
) -> dict[str, Any]:
    """Write raw gz, parquet tables and index for one day, enforcing the size guard."""
    day_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = day_dir / "raw"
    rows: list[dict[str, Any]] = []
    chains_rows: list[dict[str, Any]] = []
    gex_rows: list[dict[str, Any]] = []
    raw_paths: list[Path] = []

    for attempt in attempts:
        source = attempt["source"]
        feed = attempt["feed"]
        symbol = attempt["symbol"]
        row: dict[str, Any] = {
            "source": source,
            "feed": feed,
            "symbol": symbol,
            "url": attempt.get("url", ""),
            "http_status": attempt.get("http_status"),
            "status": attempt.get("status", "failed"),
            "file": None,
            "path": None,
            "original_bytes": 0,
            "bytes": 0,
            "stored_bytes": 0,
            "sha256": None,
            "raw_stored": False,
            "storage": _storage_layer(source, feed, symbol),
            "error": attempt.get("error"),
        }
        if row["status"] != "stored" or attempt.get("raw") is None:
            row["status"] = "failed"
            row["storage"] = _storage_layer(source, feed, symbol)
            rows.append(row)
            continue

        raw = bytes(attempt["raw"])
        row["original_bytes"] = len(raw)
        row["bytes"] = len(raw)
        row["sha256"] = hashlib.sha256(raw).hexdigest()
        row["error"] = None
        parsed = attempt.get("parsed") or {}
        row.update(parsed)
        row["status"] = "stored"

        if symbol in RAW_SYMBOLS:
            raw_name = _legacy_filename(source, feed, symbol) + ".gz"
            raw_dir.mkdir(parents=True, exist_ok=True)
            raw_path = raw_dir / raw_name
            gz = gzip.compress(raw, compresslevel=GZIP_COMPRESS_LEVEL, mtime=0)
            raw_path.write_bytes(gz)
            raw_paths.append(raw_path)
            row.update(
                {
                    "file": f"raw/{raw_name}",
                    "path": _display_path(raw_path),
                    "stored_bytes": len(gz),
                    "raw_stored": True,
                    "storage": "raw_gzip",
                }
            )
        else:
            row.update(
                {
                    "file": None,
                    "path": None,
                    "stored_bytes": 0,
                    "raw_stored": False,
                    "storage": _storage_layer(source, feed, symbol),
                }
            )

        if attempt.get("chain_rows") is not None:
            chains_rows.extend(attempt["chain_rows"])
        if attempt.get("gex_row") is not None:
            gex_rows.append(attempt["gex_row"])
        rows.append(row)

    parquet_paths: list[Path] = []
    chains_path = day_dir / "chains.parquet"
    gex_path = day_dir / "gex.parquet"
    if chains_rows:
        table = pa.Table.from_pylist(chains_rows, schema=CHAINS_SCHEMA)
        pq.write_table(
            table,
            str(chains_path),
            compression=PARQUET_COMPRESSION,
            compression_level=PARQUET_COMPRESSION_LEVEL,
        )
        parquet_paths.append(chains_path)
    elif chains_path.exists():
        chains_path.unlink()
    merged_gex_rows = _merge_derived_gex_rows(gex_rows, chains_rows)
    if merged_gex_rows:
        table = pa.Table.from_pylist(merged_gex_rows, schema=GEX_SCHEMA)
        pq.write_table(
            table,
            str(gex_path),
            compression=PARQUET_COMPRESSION,
            compression_level=PARQUET_COMPRESSION_LEVEL,
        )
        parquet_paths.append(gex_path)
    elif gex_path.exists():
        gex_path.unlink()

    content_paths = raw_paths + parquet_paths
    stored_bytes = sum(path.stat().st_size for path in content_paths)
    uncompressed_bytes = sum(
        row["original_bytes"] for row in rows if row["status"] == "stored"
    )
    file_count = len(content_paths)
    stored = sum(1 for row in rows if row["status"] == "stored")
    failed = len(rows) - stored
    total = len(rows)
    if stored > 0 and failed == 0:
        summary_status = "ok"
    elif stored > 0:
        summary_status = "partial"
    else:
        summary_status = "failed"
    size_limit_ok = stored_bytes <= max_day_bytes

    index = {
        "schema": 1,
        "date": date_str,
        "generated_at": generated_at,
        "sources": {
            "cboe": {"option_chain_url_template": CBOE_URL_TEMPLATE},
            "bullflow": {
                "gex_url_template": BULLFLOW_GEX_URL_TEMPLATE,
                "flow_url_template": BULLFLOW_FLOW_URL_TEMPLATE,
            },
        },
        "symbols": list(symbol_list),
        "http_calls": http_calls,
        "rows": rows,
        "uncompressed_bytes": uncompressed_bytes,
        "stored_bytes": stored_bytes,
        "size_limit_bytes": max_day_bytes,
        "size_limit_ok": size_limit_ok,
        "file_count": file_count,
        "summary": {
            "total": total,
            "stored": stored,
            "failed": failed,
            "status": summary_status,
            "uncompressed_bytes": uncompressed_bytes,
            "stored_bytes": stored_bytes,
            "size_limit_bytes": max_day_bytes,
            "size_limit_ok": size_limit_ok,
            "file_count": file_count,
        },
    }
    index_path = day_dir / "index.json"
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    result = {
        "status": summary_status,
        "date": date_str,
        "http_calls": http_calls,
        "stored": stored,
        "failed": failed,
        "total": total,
        "index_path": _display_path(index_path),
        "rows": rows,
        "uncompressed_bytes": uncompressed_bytes,
        "stored_bytes": stored_bytes,
        "size_limit_bytes": max_day_bytes,
        "size_limit_ok": size_limit_ok,
        "file_count": file_count,
    }
    if not size_limit_ok:
        raise ArchiveSizeError(
            f"options archive size limit exceeded for {date_str}: "
            f"stored_bytes={stored_bytes} limit_bytes={max_day_bytes}",
            date=date_str,
            stored_bytes=stored_bytes,
            limit_bytes=max_day_bytes,
            result=result,
            index_path=_display_path(index_path),
        )
    return result


def run_archive(
    data_dir: Path | str,
    date_str: str | None = None,
    symbols: Any = None,
    *,
    transport: Transport | None = None,
    timeout: float = 30.0,
    now_fn: Callable[[], datetime] | None = None,
    max_day_bytes: int = SIZE_LIMIT_BYTES,
) -> dict[str, Any]:
    """Fetch one day of CBOE chains and Bullflow summaries into the compact layout."""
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
            "uncompressed_bytes": 0,
            "stored_bytes": 0,
            "size_limit_bytes": max_day_bytes,
            "size_limit_ok": True,
            "file_count": 0,
        }

    day_dir = data_dir / date_str
    transport_fn = transport or default_transport
    attempts: list[dict[str, Any]] = []
    http_calls = 0

    for symbol in symbol_list:
        for spec in _request_specs(symbol):
            attempt: dict[str, Any] = {
                "source": spec["source"],
                "feed": spec["feed"],
                "symbol": symbol,
                "url": spec["url"],
                "http_status": None,
                "status": "failed",
                "error": None,
                "raw": None,
                "parsed": None,
                "chain_rows": None,
                "gex_row": None,
            }
            http_calls += 1
            try:
                status, _response_headers, body = transport_fn(
                    "GET", spec["url"], dict(spec["headers"]), timeout
                )
            except Exception as exc:  # noqa: BLE001 - one failure must not stop the run
                attempt["error"] = f"request failed: {type(exc).__name__}: {exc}"
                attempts.append(attempt)
                continue

            try:
                http_status = int(status)
            except (TypeError, ValueError):
                attempt["error"] = f"invalid HTTP status: {status!r}"
                attempts.append(attempt)
                continue
            attempt["http_status"] = http_status
            if http_status != 200:
                attempt["error"] = f"HTTP {http_status}"
                attempts.append(attempt)
                continue

            if isinstance(body, (bytes, bytearray, memoryview)):
                raw = bytes(body)
            elif isinstance(body, str):
                raw = body.encode("utf-8")
            else:
                attempt["error"] = (
                    f"parse failed: unsupported response body type {type(body).__name__}"
                )
                attempts.append(attempt)
                continue

            try:
                if spec["source"] == "cboe":
                    parsed, chain_rows = _parse_cboe_bundle(raw, symbol)
                    attempt["parsed"] = parsed
                    attempt["chain_rows"] = chain_rows
                elif spec["feed"] == "gex":
                    parsed = parse_bullflow_gex(raw, symbol)
                    attempt["parsed"] = parsed
                    attempt["gex_row"] = _gex_row_from_meta(parsed)
                else:
                    parsed = parse_bullflow_flow(raw, symbol)
                    attempt["parsed"] = parsed
            except Exception as exc:  # noqa: BLE001 - malformed payload is one failed row
                attempt["error"] = f"parse failed: {exc}"
                attempts.append(attempt)
                continue

            attempt["status"] = "stored"
            attempt["raw"] = raw
            attempts.append(attempt)

    return _write_day_from_attempts(
        day_dir,
        date_str,
        attempts,
        symbol_list=symbol_list,
        http_calls=http_calls,
        generated_at=now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        max_day_bytes=max_day_bytes,
    )


def migrate_legacy_day(
    data_dir: Path | str,
    date_str: str,
    *,
    max_day_bytes: int = SIZE_LIMIT_BYTES,
    now_fn: Callable[[], datetime] | None = None,
) -> dict[str, Any]:
    """Convert an old flat raw JSON day into the compact layout offline."""
    data_dir = Path(data_dir)
    now = _now(now_fn)
    date_str = _normalize_date(date_str, now)
    day_dir = data_dir / date_str
    index_path = day_dir / "index.json"
    if not index_path.is_file():
        raise FileNotFoundError(f"legacy day index not found: {index_path}")
    old_index = json.loads(index_path.read_text(encoding="utf-8"))
    if not isinstance(old_index, dict) or not isinstance(old_index.get("rows"), list):
        raise ValueError(f"invalid legacy day index: {index_path}")

    attempts: list[dict[str, Any]] = []
    for old_row in old_index["rows"]:
        if not isinstance(old_row, dict):
            raise ValueError(f"invalid legacy row in {index_path}")
        source = str(old_row.get("source") or "")
        feed = str(old_row.get("feed") or "")
        symbol = str(old_row.get("symbol") or "").upper()
        attempt: dict[str, Any] = {
            "source": source,
            "feed": feed,
            "symbol": symbol,
            "url": old_row.get("url") or "",
            "http_status": old_row.get("http_status"),
            "status": old_row.get("status") or "failed",
            "error": old_row.get("error"),
            "raw": None,
            "parsed": None,
            "chain_rows": None,
            "gex_row": None,
        }
        if attempt["status"] == "stored":
            filename = old_row.get("file") or _legacy_filename(source, feed, symbol)
            old_path = day_dir / str(filename)
            if not old_path.is_file():
                raise FileNotFoundError(f"legacy raw file not found: {old_path}")
            raw = old_path.read_bytes()
            try:
                if source == "cboe" or feed == "option_chain":
                    parsed, chain_rows = _parse_cboe_bundle(raw, symbol)
                    attempt["parsed"] = parsed
                    attempt["chain_rows"] = chain_rows
                elif feed == "gex":
                    parsed = parse_bullflow_gex(raw, symbol)
                    attempt["parsed"] = parsed
                    attempt["gex_row"] = _gex_row_from_meta(parsed)
                else:
                    parsed = parse_bullflow_flow(raw, symbol)
                    attempt["parsed"] = parsed
            except Exception as exc:  # noqa: BLE001
                raise ValueError(f"cannot parse legacy {symbol}/{feed}: {exc}") from exc
            attempt["raw"] = raw
        attempts.append(attempt)

    symbol_list = old_index.get("symbols")
    if not isinstance(symbol_list, list):
        symbol_list = []
        for attempt in attempts:
            if attempt["symbol"] not in symbol_list:
                symbol_list.append(attempt["symbol"])
    try:
        http_calls = int(old_index.get("http_calls") or len(attempts))
    except (TypeError, ValueError):
        http_calls = len(attempts)
    generated_at = old_index.get("generated_at") or now.strftime("%Y-%m-%dT%H:%M:%SZ")
    result = _write_day_from_attempts(
        day_dir,
        date_str,
        attempts,
        symbol_list=[str(s).upper() for s in symbol_list],
        http_calls=http_calls,
        generated_at=str(generated_at),
        max_day_bytes=max_day_bytes,
    )

    # Remove the old uncompressed flat source files only after the new day is valid.
    for path in day_dir.iterdir():
        if not path.is_file() or path.name == "index.json":
            continue
        if path.suffix != ".json":
            continue
        if path.name.startswith(("cboe_", "bullflow_gex_", "bullflow_flow_")):
            path.unlink()
    return result


def update_gex_with_derived(
    data_dir: Path | str,
    date_str: str,
    *,
    max_day_bytes: int = SIZE_LIMIT_BYTES,
) -> dict[str, Any]:
    """Recompute CBOE-derived columns in an existing day's gex.parquet offline."""
    if date_str is None:
        raise ValueError("date is required for update_gex_with_derived")
    date_str = _normalize_date(date_str, datetime.now(timezone.utc))
    day_dir = Path(data_dir) / date_str
    if not day_dir.is_dir():
        raise FileNotFoundError(f"options day directory not found: {day_dir}")
    chains_path = day_dir / "chains.parquet"
    if not chains_path.is_file():
        raise FileNotFoundError(f"chains parquet not found: {chains_path}")
    chain_rows = pq.read_table(str(chains_path)).to_pylist()

    gex_path = day_dir / "gex.parquet"
    old_rows: list[dict[str, Any]] = []
    old_columns: set[str] = set()
    if gex_path.is_file():
        old_table = pq.read_table(str(gex_path))
        old_rows = old_table.to_pylist()
        old_columns = set(old_table.column_names)
    normalized: list[dict[str, Any]] = []
    for old in old_rows:
        if "scope" in old_columns and not any(
            old.get(field) is not None
            for field in ("total_gex", "snapshot_date", "snapshot_timestamp")
        ):
            continue
        row = _empty_gex_row(old.get("symbol"))
        row["snapshot_date"] = old.get("snapshot_date")
        row["snapshot_timestamp"] = old.get("snapshot_timestamp")
        if "total_gex" in old:
            row["total_gex"] = old.get("total_gex")
        elif "total_net_gex" in old:
            row["total_gex"] = old.get("total_net_gex")
        normalized.append(row)

    derived = derive_gex_from_rows(chain_rows)
    merged = _merge_derived_gex_rows(normalized, chain_rows, derived=derived)
    if merged:
        table = pa.Table.from_pylist(merged, schema=GEX_SCHEMA)
        pq.write_table(
            table,
            str(gex_path),
            compression=PARQUET_COMPRESSION,
            compression_level=PARQUET_COMPRESSION_LEVEL,
        )
    elif gex_path.exists():
        gex_path.unlink()

    content_paths: list[Path] = []
    raw_dir = day_dir / "raw"
    if raw_dir.is_dir():
        content_paths.extend(sorted(raw_dir.rglob("*.json.gz")))
    for name in ("chains.parquet", "gex.parquet"):
        candidate = day_dir / name
        if candidate.is_file():
            content_paths.append(candidate)
    stored_bytes = sum(path.stat().st_size for path in content_paths)
    file_count = len(content_paths)
    size_limit_ok = stored_bytes <= max_day_bytes

    index_path = day_dir / "index.json"
    index: dict[str, Any] | None = None
    if index_path.is_file():
        loaded = json.loads(index_path.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            raise ValueError(f"invalid day index: {index_path}")
        index = loaded
        index["stored_bytes"] = stored_bytes
        index["size_limit_bytes"] = max_day_bytes
        index["size_limit_ok"] = size_limit_ok
        index["file_count"] = file_count
        summary = index.get("summary")
        if isinstance(summary, dict):
            summary["stored_bytes"] = stored_bytes
            summary["size_limit_bytes"] = max_day_bytes
            summary["size_limit_ok"] = size_limit_ok
            summary["file_count"] = file_count
        index_path.write_text(
            json.dumps(index, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    result = {
        "status": "derived",
        "date": date_str,
        "http_calls": 0,
        "stored": 0,
        "failed": 0,
        "total": 0,
        "index_path": _display_path(index_path),
        "uncompressed_bytes": (
            int(index.get("uncompressed_bytes") or 0) if index is not None else 0
        ),
        "stored_bytes": stored_bytes,
        "size_limit_bytes": max_day_bytes,
        "size_limit_ok": size_limit_ok,
        "file_count": file_count,
        "derived": derived,
    }
    if not size_limit_ok:
        raise ArchiveSizeError(
            f"options archive size limit exceeded for {date_str}: "
            f"stored_bytes={stored_bytes} limit_bytes={max_day_bytes}",
            date=date_str,
            stored_bytes=stored_bytes,
            limit_bytes=max_day_bytes,
            result=result,
            index_path=_display_path(index_path),
        )
    return result
