"""Calendar loaders and the dated FOMC decision table.

The Federal Reserve Board publishes the FOMC meeting calendar free at
https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm.  The decision
is the second (final) day of each scheduled meeting; the FOMC statement is
released at 14:00 US Eastern time.  This module stores those dates as a small
Parquet table with both the ET and UTC decision times and provides a loader.
The existing ``config/fomc_decision_dates.json`` stays unchanged for the
backtest engine's ``fomc_entry`` block.
"""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd

from .storage import FULL_COMPRESSION_LEVEL, write_parquet

FOMC_TABLE_RELPATH = Path("data") / "daily" / "fomc_decision_dates.parquet"
FOMC_CONFIG_RELPATH = Path("config") / "fomc_decision_dates.json"
FOMC_SOURCE = "Federal Reserve Board, FOMC meeting calendars (2021-2026 schedule tables)"
FOMC_SOURCE_URL = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
FOMC_TIME_ET = "14:00"
FOMC_TIME_SOURCE = (
    "FOMC statement release time 14:00 ET (Federal Reserve Board FOMC statement schedule); "
    "date is the second (final) day of each scheduled meeting"
)
FOMC_COLUMNS = [
    "decision_date",
    "decision_time_et",
    "decision_time_utc",
    "decision_datetime_utc",
    "year",
    "source",
    "source_url",
]
NY_TZ = ZoneInfo("America/New_York")


def _load_config(repo_root: str | Path) -> dict[str, Any]:
    path = Path(repo_root) / FOMC_CONFIG_RELPATH
    if not path.exists():
        raise FileNotFoundError(f"FOMC calendar config not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _rows_from_config(config: dict[str, Any]) -> list[dict[str, Any]]:
    source = str(config.get("source") or FOMC_SOURCE)
    source_url = str(config.get("source_url") or FOMC_SOURCE_URL)
    rows: list[dict[str, Any]] = []
    for text in config.get("dates") or []:
        day = date.fromisoformat(str(text))
        local = datetime(day.year, day.month, day.day, 14, 0, tzinfo=NY_TZ)
        utc = local.astimezone(ZoneInfo("UTC"))
        rows.append(
            {
                "decision_date": day,
                "decision_time_et": FOMC_TIME_ET,
                "decision_time_utc": utc.strftime("%H:%M"),
                "decision_datetime_utc": utc,
                "year": day.year,
                "source": source,
                "source_url": source_url,
            }
        )
    return sorted(rows, key=lambda row: row["decision_date"])


def build_fomc_calendar_table(repo_root: str | Path = ".") -> pd.DataFrame:
    """Build the dated FOMC Parquet table from the checked-in published calendar."""
    root = Path(repo_root)
    config = _load_config(root)
    rows = _rows_from_config(config)
    if not rows:
        raise ValueError("FOMC calendar config has no dates")
    df = pd.DataFrame(rows, columns=FOMC_COLUMNS)
    df["decision_datetime_utc"] = pd.to_datetime(df["decision_datetime_utc"], utc=True).dt.as_unit("ms")
    write_parquet(df, root / FOMC_TABLE_RELPATH, FULL_COMPRESSION_LEVEL)
    return df


def load_fomc_calendar(repo_root: str | Path = ".") -> pd.DataFrame:
    """Return the FOMC decision-date table with decision date and time.

    Reads ``data/daily/fomc_decision_dates.parquet``; if the table is not
    present, derives the same table from ``config/fomc_decision_dates.json``
    without writing anything.  ``decision_date`` is a normalized date,
    ``decision_time_et`` is the 14:00 ET statement time and
    ``decision_time_utc`` is the same time in UTC (19:00 EST / 18:00 EDT).
    """
    root = Path(repo_root)
    path = root / FOMC_TABLE_RELPATH
    if path.exists():
        df = pd.read_parquet(path)
        if "decision_date" in df.columns:
            df["decision_date"] = pd.to_datetime(df["decision_date"]).dt.normalize()
        return df
    config = _load_config(root)
    df = pd.DataFrame(_rows_from_config(config), columns=FOMC_COLUMNS)
    df["decision_date"] = pd.to_datetime(df["decision_date"]).dt.normalize()
    df["decision_datetime_utc"] = pd.to_datetime(df["decision_datetime_utc"], utc=True).dt.as_unit("ms")
    return df


def fomc_calendar_entry(repo_root: str | Path = ".") -> dict[str, Any]:
    """Manifest entry for the stored FOMC decision table."""
    root = Path(repo_root)
    path = root / FOMC_TABLE_RELPATH
    df = load_fomc_calendar(root)
    config = _load_config(root)
    return {
        "path": FOMC_TABLE_RELPATH.as_posix(),
        "layout": "data/daily/fomc_decision_dates.parquet",
        "interval": "calendar",
        "calendar": "FOMC",
        "rows": int(len(df)),
        "date_range": [
            str(df["decision_date"].min().date()) if len(df) else None,
            str(df["decision_date"].max().date()) if len(df) else None,
        ],
        "columns": list(FOMC_COLUMNS),
        "decision_time_et": FOMC_TIME_ET,
        "decision_time_utc_rule": "14:00 America/New_York converted to UTC (19:00 EST, 18:00 EDT)",
        "source": str(config.get("source") or FOMC_SOURCE),
        "source_url": str(config.get("source_url") or FOMC_SOURCE_URL),
        "time_source": FOMC_TIME_SOURCE,
        "retrieved_at": config.get("retrieved_at"),
        "years_covered": sorted({int(y) for y in df["year"].tolist()}),
        "compression": {"codec": "zstd", "level": FULL_COMPRESSION_LEVEL},
        "size_bytes": int(path.stat().st_size) if path.exists() else None,
        "loader": "marketdb.calendars.load_fomc_calendar",
        "notes": [
            "Published free Federal Reserve Board FOMC calendar; decision date is the second (final) day "
            "of each scheduled meeting; decision time is the standard 14:00 ET statement release.",
            "The existing config/fomc_decision_dates.json is unchanged and remains the engine input.",
        ],
    }
