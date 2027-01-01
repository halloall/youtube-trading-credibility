"""Offline hand-built tests for the forward GEX record and return filling."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from options_archive.gex_forward import (
    GEX_FORWARD_COLUMNS,
    update_gex_forward,
)

GEX_TEST_SCHEMA = pa.schema(
    [
        pa.field("symbol", pa.string()),
        pa.field("option_root", pa.string()),
        pa.field("scope", pa.string()),
        pa.field("snapshot_date", pa.string()),
        pa.field("snapshot_timestamp", pa.string()),
        pa.field("net_gex", pa.float64()),
        pa.field("call_gex", pa.float64()),
        pa.field("put_gex", pa.float64()),
        pa.field("gamma_flip_strike", pa.float64()),
        pa.field("total_open_interest", pa.int64()),
    ]
)

CHAINS_TEST_SCHEMA = pa.schema(
    [
        pa.field("symbol", pa.string()),
        pa.field("underlying_price", pa.float64()),
    ]
)

DAILY_TEST_SCHEMA = pa.schema(
    [
        pa.field("date", pa.date32()),
        pa.field("close", pa.float64()),
    ]
)


def _gex_row(
    symbol: str,
    option_root: str,
    scope: str,
    *,
    snapshot_date: str | None = None,
    snapshot_timestamp: str | None = None,
    net_gex: float | None = None,
    call_gex: float | None = None,
    put_gex: float | None = None,
    total_open_interest: int | None = None,
    gamma_flip_strike: float | None = None,
) -> dict:
    return {
        "symbol": symbol,
        "option_root": option_root,
        "scope": scope,
        "snapshot_date": snapshot_date,
        "snapshot_timestamp": snapshot_timestamp,
        "net_gex": net_gex,
        "call_gex": call_gex,
        "put_gex": put_gex,
        "gamma_flip_strike": gamma_flip_strike,
        "total_open_interest": total_open_interest,
    }


def _write_day(
    root: Path,
    day: str,
    gex_rows: list[dict],
    spots: dict[str, float],
) -> Path:
    day_dir = root / "data" / "options" / day
    day_dir.mkdir(parents=True, exist_ok=True)
    pq.write_table(
        pa.Table.from_pylist(gex_rows, schema=GEX_TEST_SCHEMA),
        day_dir / "gex.parquet",
        compression="zstd",
        compression_level=17,
    )
    chain_rows = [
        {"symbol": symbol, "underlying_price": spot}
        for symbol, spot in spots.items()
    ]
    pq.write_table(
        pa.Table.from_pylist(chain_rows, schema=CHAINS_TEST_SCHEMA),
        day_dir / "chains.parquet",
        compression="zstd",
        compression_level=17,
    )
    return day_dir


def _write_daily(root: Path, symbol: str, rows: list[tuple[date, float]]) -> None:
    path = root / "data" / "daily" / f"ticker={symbol}" / "part.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(
        [{"date": day, "close": close} for day, close in rows],
        schema=DAILY_TEST_SCHEMA,
    )
    pq.write_table(table, path, compression="zstd", compression_level=17)


def _daily_rows(
    start: date = date(2027, 1, 4),
    count: int = 70,
    *,
    base: float = 100.0,
    step: float = 1.0,
    skip_indices: set[int] | None = None,
) -> list[tuple[date, float]]:
    skipped = skip_indices or set()
    return [
        (start + timedelta(days=index), base + step * index)
        for index in range(count)
        if index not in skipped
    ]


def _by_symbol(path: Path) -> dict[str, dict]:
    rows = pq.read_table(path).to_pylist()
    return {row["symbol"]: row for row in rows}


def test_returns_fill_with_known_bars_and_wide_symbol_row(tmp_path):
    day = "2027-01-04"
    snapshot = "2027-01-04T21:00:00Z"
    _write_day(
        tmp_path,
        day,
        [
            _gex_row(
                "SPY",
                "B1SPY",
                "root",
                net_gex=-100.0,
                call_gex=-100.0,
                put_gex=0.0,
                total_open_interest=2,
            ),
            _gex_row(
                "SPY",
                "SPY",
                "root",
                snapshot_date=day,
                snapshot_timestamp=snapshot,
                net_gex=20_000.0,
                call_gex=40_000.0,
                put_gex=-20_000.0,
                total_open_interest=200,
                gamma_flip_strike=105.0,
            ),
            _gex_row(
                "SPY",
                "both_roots",
                "both_roots",
                net_gex=19_900.0,
                call_gex=39_900.0,
                put_gex=-20_000.0,
                total_open_interest=202,
                gamma_flip_strike=105.0,
            ),
            _gex_row(
                "ONLY",
                "ONLY",
                "root",
                snapshot_date=day,
                snapshot_timestamp="2027-01-04T21:00:05Z",
                net_gex=-1_000.0,
                call_gex=500.0,
                put_gex=-1_500.0,
                total_open_interest=20,
            ),
        ],
        {"SPY": 100.0, "ONLY": 50.0},
    )
    _write_daily(tmp_path, "SPY", _daily_rows())
    _write_daily(
        tmp_path, "ONLY", _daily_rows(base=50.0, step=1.0)
    )

    result = update_gex_forward(tmp_path)
    output = tmp_path / "data" / "options" / "gex_forward.parquet"
    assert output.is_file()
    table = pq.read_table(output)
    assert list(table.column_names) == list(GEX_FORWARD_COLUMNS)
    assert result["rows"] == 2
    assert pq.read_metadata(output).row_group(0).column(0).compression == "ZSTD"
    rows = _by_symbol(output)
    assert set(rows) == {"ONLY", "SPY"}

    spy = rows["SPY"]
    assert spy["date"] == day
    assert spy["option_root"] == "both_roots"
    assert spy["scope"] == "both_roots"
    assert spy["snapshot_date"] == day
    assert spy["snapshot_timestamp"] == snapshot
    assert spy["net_gex"] == pytest.approx(19_900.0)
    assert spy["call_gex"] == pytest.approx(39_900.0)
    assert spy["put_gex"] == pytest.approx(-20_000.0)
    assert spy["total_open_interest"] == 202
    assert spy["gamma_flip_strike"] == pytest.approx(105.0)
    assert spy["underlying_price"] == pytest.approx(100.0)
    assert spy["flip_distance_pct"] == pytest.approx(5.0)
    assert spy["base_close"] == pytest.approx(100.0)
    # Bar 1, 5, 21 and 63 after the base close of 100.
    assert spy["return_next_day"] == pytest.approx(0.01)
    assert spy["return_1w"] == pytest.approx(0.05)
    assert spy["return_1m"] == pytest.approx(0.21)
    assert spy["return_1q"] == pytest.approx(0.63)

    only = rows["ONLY"]
    assert only["option_root"] == "ONLY"
    assert only["scope"] == "root"
    assert only["snapshot_timestamp"] == "2027-01-04T21:00:05Z"
    assert only["net_gex"] == pytest.approx(-1_000.0)
    assert only["total_open_interest"] == 20
    assert only["gamma_flip_strike"] is None
    assert only["underlying_price"] == pytest.approx(50.0)
    assert only["flip_distance_pct"] is None
    assert only["base_close"] == pytest.approx(50.0)
    assert only["return_next_day"] == pytest.approx(0.02)
    assert only["return_1w"] == pytest.approx(0.10)
    assert only["return_1m"] == pytest.approx(0.42)
    assert only["return_1q"] == pytest.approx(1.26)


def test_open_horizon_stays_null(tmp_path):
    day = "2027-01-04"
    _write_day(
        tmp_path,
        day,
        [
            _gex_row(
                "SPY",
                "SPY",
                "root",
                snapshot_date=day,
                snapshot_timestamp="2027-01-04T21:00:00Z",
                net_gex=100.0,
                call_gex=200.0,
                put_gex=-100.0,
                total_open_interest=10,
            )
        ],
        {"SPY": 100.0},
    )
    # Base bar plus 5 later bars: next-day and 1-week exist, 1-month and
    # 1-quarter are still open.
    _write_daily(tmp_path, "SPY", _daily_rows(count=6))

    update_gex_forward(tmp_path)
    output = tmp_path / "data" / "options" / "gex_forward.parquet"
    rows = pq.read_table(output).to_pylist()
    assert len(rows) == 1
    row = rows[0]
    assert row["base_close"] == pytest.approx(100.0)
    assert row["return_next_day"] == pytest.approx(0.01)
    assert row["return_1w"] == pytest.approx(0.05)
    assert row["return_1m"] is None
    assert row["return_1q"] is None


def test_missing_base_bar_day_leaves_returns_null(tmp_path):
    day = "2027-01-04"
    _write_day(
        tmp_path,
        day,
        [
            _gex_row(
                "SPY",
                "SPY",
                "root",
                snapshot_date=day,
                snapshot_timestamp="2027-01-04T21:00:00Z",
                net_gex=100.0,
                total_open_interest=10,
            )
        ],
        {"SPY": 100.0},
    )
    # No daily bar on the snapshot date: do not use an older close.
    _write_daily(
        tmp_path,
        "SPY",
        _daily_rows(start=date(2027, 1, 5), count=70),
    )

    update_gex_forward(tmp_path)
    output = tmp_path / "data" / "options" / "gex_forward.parquet"
    row = pq.read_table(output).to_pylist()[0]
    assert row["snapshot_date"] == day
    assert row["base_close"] is None
    for field in ("return_next_day", "return_1w", "return_1m", "return_1q"):
        assert row[field] is None


def test_missing_bar_between_base_and_horizon_uses_next_stored_bar(tmp_path):
    day = "2027-01-04"
    _write_day(
        tmp_path,
        day,
        [
            _gex_row(
                "SPY",
                "SPY",
                "root",
                snapshot_date=day,
                snapshot_timestamp="2027-01-04T21:00:00Z",
                net_gex=100.0,
                total_open_interest=10,
            )
        ],
        {"SPY": 100.0},
    )
    # Drop original bar index 2 (close 102). The 5th stored bar after base
    # is original index 6 (close 106), so 1-week return is 6%, not 5%.
    _write_daily(
        tmp_path,
        "SPY",
        _daily_rows(skip_indices={2}),
    )

    update_gex_forward(tmp_path)
    output = tmp_path / "data" / "options" / "gex_forward.parquet"
    row = pq.read_table(output).to_pylist()[0]
    assert row["base_close"] == pytest.approx(100.0)
    assert row["return_next_day"] == pytest.approx(0.01)
    assert row["return_1w"] == pytest.approx(0.06)
    assert row["return_1m"] == pytest.approx(0.22)
    assert row["return_1q"] == pytest.approx(0.64)


def test_rerun_updates_returns_without_duplicate_rows_and_appends_day(tmp_path):
    day = "2027-01-04"
    _write_day(
        tmp_path,
        day,
        [
            _gex_row(
                "SPY",
                "SPY",
                "root",
                snapshot_date=day,
                snapshot_timestamp="2027-01-04T21:00:00Z",
                net_gex=100.0,
                call_gex=200.0,
                put_gex=-100.0,
                total_open_interest=10,
            )
        ],
        {"SPY": 100.0},
    )
    _write_daily(tmp_path, "SPY", _daily_rows(count=3))
    output = tmp_path / "data" / "options" / "gex_forward.parquet"

    first = update_gex_forward(tmp_path)
    assert first["rows"] == 1
    row = pq.read_table(output).to_pylist()[0]
    assert row["return_next_day"] == pytest.approx(0.01)
    assert row["return_1w"] is None
    assert row["return_1m"] is None
    assert row["return_1q"] is None

    second = update_gex_forward(tmp_path)
    assert second["rows"] == 1
    again = pq.read_table(output).to_pylist()
    assert len(again) == 1
    assert again[0]["return_next_day"] == pytest.approx(0.01)
    assert again[0]["return_1q"] is None

    # More daily bars arrive: the same row is updated, not duplicated.
    _write_daily(tmp_path, "SPY", _daily_rows(count=70))
    third = update_gex_forward(tmp_path)
    assert third["rows"] == 1
    updated = pq.read_table(output).to_pylist()
    assert len(updated) == 1
    assert updated[0]["return_1w"] == pytest.approx(0.05)
    assert updated[0]["return_1m"] == pytest.approx(0.21)
    assert updated[0]["return_1q"] == pytest.approx(0.63)

    # A later stored day is appended and a rerun still keeps one row per key.
    day2 = "2027-01-05"
    _write_day(
        tmp_path,
        day2,
        [
            _gex_row(
                "ONLY",
                "ONLY",
                "root",
                snapshot_date=day2,
                snapshot_timestamp="2027-01-05T21:00:00Z",
                net_gex=-50.0,
                call_gex=25.0,
                put_gex=-75.0,
                total_open_interest=5,
            )
        ],
        {"ONLY": 20.0},
    )
    _write_daily(
        tmp_path,
        "ONLY",
        _daily_rows(start=date(2027, 1, 5), count=70, base=20.0, step=0.5),
    )
    fourth = update_gex_forward(tmp_path)
    assert fourth["rows"] == 2
    rows = pq.read_table(output).to_pylist()
    assert [(row["date"], row["symbol"]) for row in rows] == [
        (day, "SPY"),
        (day2, "ONLY"),
    ]
    assert rows[1]["return_next_day"] == pytest.approx(0.025)
    assert rows[1]["return_1q"] == pytest.approx(0.5 * 63 / 20.0)
    fifth = update_gex_forward(tmp_path)
    assert fifth["rows"] == 2
    assert len(pq.read_table(output).to_pylist()) == 2
