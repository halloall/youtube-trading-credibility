"""Read weekly 1m / 5m snapshots from the halloall/download fork."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable

import pandas as pd

from ..storage import normalize_intraday

FORK_URL = "https://github.com/halloall/download.git"


def default_fork_history_dir(repo_root: Path) -> Path:
    return Path(repo_root).parent / "dl-repo" / "history"


def ensure_fork_checkout(repo_root: Path, fork_dir: Path | None = None, log: Callable[[str], None] = print) -> Path:
    """Return the fork history directory, cloning the fork if it is missing."""
    history_dir = Path(fork_dir) if fork_dir else default_fork_history_dir(repo_root)
    if (history_dir / "1m").exists() or (history_dir / "5m").exists():
        return history_dir
    clone_dir = history_dir.parent
    if not clone_dir.exists():
        log(f"[fork] cloning {FORK_URL} -> {clone_dir}")
        subprocess.run(["git", "clone", "--depth", "1", FORK_URL, str(clone_dir)], check=True)
    return history_dir


def list_fork_symbols(history_dir: Path, interval: str) -> list[str]:
    folder = Path(history_dir) / interval
    if not folder.exists():
        return []
    return sorted(p.stem for p in folder.glob("*.parquet"))


def read_fork_symbol(
    history_dir: Path,
    interval: str,
    symbol: str,
    *,
    integer_volume: bool,
    log: Callable[[str], None] = print,
) -> pd.DataFrame | None:
    """Read one fork parquet and normalise to the project intraday schema (UTC)."""
    path = Path(history_dir) / interval / f"{symbol}.parquet"
    if not path.exists():
        log(f"[fork] no file {path}")
        return None
    raw = pd.read_parquet(path)
    raw.columns = [str(c).lower() for c in raw.columns]
    rename = {"datetime": "timestamp", "open": "open", "high": "high", "low": "low", "close": "close", "volume": "volume"}
    raw = raw.rename(columns=rename)
    df = normalize_intraday(raw[["timestamp", "open", "high", "low", "close", "volume"]], symbol, integer_volume=integer_volume)
    log(f"[fork] {interval} {symbol}: {len(df)} rows {df['timestamp'].min()} .. {df['timestamp'].max()}")
    return df
