"""Offline tests for free crypto/index 1h builders (no network)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from marketdb.fetch_free_1h import build_crypto_1h, build_yahoo_index_1h
from marketdb.manifest import load_manifest, save_manifest


def _manifest(root: Path) -> None:
    save_manifest({"schema": 1, "datasets": {}, "samples": {}, "venues": {}}, root)


def _bars(times: list[str], symbol: str, volume: float | int = 10.0) -> pd.DataFrame:
    ts = pd.to_datetime(times, utc=True).astype("datetime64[ms, UTC]")
    n = len(ts)
    return pd.DataFrame(
        {
            "timestamp": ts,
            "open": [1.0 + i for i in range(n)],
            "high": [1.5 + i for i in range(n)],
            "low": [0.5 + i for i in range(n)],
            "close": [1.2 + i for i in range(n)],
            "volume": [volume for _ in range(n)],
            "symbol": [symbol for _ in range(n)],
        }
    )


def test_build_crypto_1h_writes_zstd17_manifest_and_skips_existing(tmp_path):
    _manifest(tmp_path)
    frame = _bars(
        [
            "2026-12-29 00:00:00+00:00",
            "2026-12-29 01:00:00+00:00",
            "2026-12-29 03:00:00+00:00",  # one exchange gap kept, not filled
        ],
        "DOGE-USD",
    )
    result = build_crypto_1h(tmp_path, "DOGE-USD", frame=frame, log=lambda _line: None)
    assert result["status"] == "built"
    assert result["rows"] == 3
    assert result["missing_bars"] == 1
    assert result["storage"]["release"] is False
    path = tmp_path / "data" / "intraday" / "interval=1h" / "symbol=DOGE-USD" / "part.parquet"
    assert path.exists()
    pf = pq.ParquetFile(path)
    assert pf.metadata.row_group(0).column(0).compression == "ZSTD"
    manifest = load_manifest(tmp_path)
    entry = manifest["datasets"]["intraday_1h_DOGE-USD"]
    assert entry["rows"] == 3
    assert entry["interval"] == "1h"
    assert entry["validation"]["problems"] == []
    assert entry["validation"]["missing_bars"] == 1
    assert entry["fetch"]["binance_symbol"] == "DOGEUSDT"
    assert entry["sources"][0]["interval"] == "1h"
    assert "intraday.1h.DOGE-USD" in manifest["venues"]
    assert (tmp_path / "data" / "releases" / "index.json").exists() is False
    # No duplicate series on a second run.
    again = build_crypto_1h(tmp_path, "DOGE-USD", frame=frame, log=lambda _line: None)
    assert again["status"] == "skipped_existing"
    assert len(pd.read_parquet(path)) == 3


def test_build_yahoo_index_1h_drops_incomplete_bar_and_records_fx_or_index_class(tmp_path):
    _manifest(tmp_path)
    frame = _bars(
        [
            "2026-12-30 16:00:00+00:00",
            "2026-12-30 17:00:00+00:00",
            "2099-01-01 00:00:00+00:00",  # future bar is not complete
        ],
        "DXY",
        volume=0,
    )
    result = build_yahoo_index_1h(tmp_path, "DXY", frame=frame, log=lambda _line: None)
    assert result["status"] == "built"
    assert result["rows"] == 2
    assert result["zero_volume_bars"] == 2
    path = tmp_path / "data" / "intraday" / "interval=1h" / "symbol=DXY" / "part.parquet"
    stored = pd.read_parquet(path)
    assert len(stored) == 2
    manifest = load_manifest(tmp_path)
    entry = manifest["datasets"]["intraday_1h_DXY"]
    assert entry["rows"] == 2
    assert "FX" in entry["gaps_noted"]["method"]
    assert entry["fetch"]["yahoo_symbol"] == "DX-Y.NYB"
    assert "intraday.1h.DXY" in manifest["venues"]

    vix = _bars(
        ["2026-12-30 16:30:00+00:00", "2026-12-30 17:30:00+00:00"], "VIX", volume=0
    )
    res_vix = build_yahoo_index_1h(tmp_path, "VIX", frame=vix, log=lambda _line: None)
    assert res_vix["status"] == "built"
    manifest = load_manifest(tmp_path)
    assert "index hours" in manifest["datasets"]["intraday_1h_VIX"]["gaps_noted"]["method"]
