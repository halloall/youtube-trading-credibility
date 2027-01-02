"""Offline tests for the 2027-01-02 target data-gap fill (GLD 5m, PEOPLE)."""

from __future__ import annotations

import pandas as pd
import pytest

from marketdb.fetch_data_block import intraday_market_class
from marketdb.fetch_target_gap_fill import (
    filter_closed_binance,
    merge_derived_and_recent,
    people_daily_from_intraday,
)


def _intraday(rows: list[tuple[str, float, float]], symbol: str = "GLD") -> pd.DataFrame:
    return pd.DataFrame(
        {
            "timestamp": pd.to_datetime([r[0] for r in rows], utc=True).astype("datetime64[ms, UTC]"),
            "open": [r[1] for r in rows],
            "high": [r[1] + 0.5 for r in rows],
            "low": [r[1] - 0.5 for r in rows],
            "close": [r[2] for r in rows],
            "volume": [10.0 for _ in rows],
            "symbol": [symbol for _ in rows],
        }
    )


def test_gld_merge_prefers_recent_on_overlap_and_never_fills():
    older = _intraday(
        [
            ("2026-10-05T13:30:00Z", 100.0, 100.2),
            ("2026-10-05T13:35:00Z", 100.2, 100.4),
            ("2026-10-07T14:30:00Z", 200.0, 200.1),
            ("2026-10-07T14:35:00Z", 200.1, 200.2),
        ]
    )
    recent = _intraday(
        [
            ("2026-10-07T14:30:00Z", 201.0, 201.2),
            ("2026-10-07T14:35:00Z", 201.2, 201.4),
            ("2026-10-07T14:40:00Z", 201.4, 201.6),
        ]
    )
    merged, stats = merge_derived_and_recent(older, recent, "GLD")
    assert [str(t) for t in merged["timestamp"]] == [
        "2026-10-05 13:30:00+00:00",
        "2026-10-05 13:35:00+00:00",
        "2026-10-07 14:30:00+00:00",
        "2026-10-07 14:35:00+00:00",
        "2026-10-07 14:40:00+00:00",
    ]
    assert merged["close"].iloc[2] == pytest.approx(201.2)
    assert merged["close"].iloc[3] == pytest.approx(201.4)
    assert merged["symbol"].unique().tolist() == ["GLD"]
    assert str(merged["volume"].dtype) == "int64"
    assert str(merged["timestamp"].dtype) == "datetime64[ms, UTC]"
    assert len(merged) == 5
    assert stats["older_rows_used"] == 2
    assert stats["recent_rows"] == 3
    assert stats["overlap_timestamps_dropped"] == 2
    assert stats["row_count_check"] == {
        "older_rows_used": 2,
        "recent_rows": 3,
        "merged_rows": 5,
        "sum_matches": True,
    }


def test_gld_merge_rejects_empty_recent_and_missing_overlap_boundary():
    older = _intraday([("2026-10-05T13:30:00Z", 1.0, 1.0)])
    recent = pd.DataFrame()
    with pytest.raises(ValueError, match="recent"):
        merge_derived_and_recent(older, recent, "GLD")


def test_closed_binance_filters_boundary_without_filling():
    frame = _intraday(
        [
            ("2027-01-01T23:45:00Z", 1.0, 1.0),
            ("2027-01-01T23:50:00Z", 2.0, 2.0),
            ("2027-01-01T23:55:00Z", 3.0, 3.0),
            ("2027-01-02T00:00:00Z", 4.0, 4.0),
        ],
        symbol="PEOPLE",
    )
    out = filter_closed_binance(frame, "5m", "2027-01-02T00:00:00Z")
    assert [str(t) for t in out["timestamp"]] == [
        "2027-01-01 23:45:00+00:00",
        "2027-01-01 23:50:00+00:00",
        "2027-01-01 23:55:00+00:00",
    ]


def test_people_daily_schema_preserves_gaps_and_float_volume():
    intraday = (
        "2021-12-23T00:00:00Z",
        "2021-12-24T00:00:00Z",
        "2021-12-26T00:00:00Z",
    )
    frame = pd.DataFrame(
        {
            "timestamp": pd.to_datetime(intraday, utc=True).astype("datetime64[ms, UTC]"),
            "open": [0.138, 0.14, 0.145],
            "high": [0.2, 0.15, 0.16],
            "low": [0.13, 0.135, 0.14],
            "close": [0.14, 0.145, 0.155],
            "volume": [12345.5, 999.25, 42.0],
            "symbol": ["PEOPLE"] * 3,
        }
    )
    daily = people_daily_from_intraday(frame)
    assert list(daily.columns) == [
        "date",
        "open",
        "high",
        "low",
        "close",
        "adj_close",
        "volume",
        "ticker",
    ]
    assert [str(d.date()) for d in pd.to_datetime(daily["date"])] == [
        "2021-12-23",
        "2021-12-24",
        "2021-12-26",
    ]
    assert daily["volume"].tolist() == [12345.5, 999.25, 42.0]
    assert str(daily["volume"].dtype) == "float64"
    assert daily["adj_close"].tolist() == daily["close"].tolist()
    assert daily["ticker"].unique().tolist() == ["PEOPLE"]


def test_people_is_classified_as_crypto_everywhere():
    from marketdb import deepcheck, summarize

    assert intraday_market_class("PEOPLE") == "crypto"
    assert deepcheck.daily_market("PEOPLE") == "crypto"
    assert deepcheck.intraday_market("PEOPLE") == "crypto"
    assert "PEOPLE" in summarize.CRYPTO_SYMBOLS
    assert "PEOPLE" in summarize.NON_NYSE_DAILY
