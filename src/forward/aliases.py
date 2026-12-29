"""Asset alias map for forward-return scoring.

Reads config/asset_aliases.yaml and turns the asset text in a claim into a
stored daily ticker (data/daily/ticker=<ticker>/part.parquet).

Rules:
- Explicit alias names win over direct ticker tokens (for example CL -> USO,
  ES -> SPY, GOLD -> GLD).
- Direct tickers come from the stored daily ticker list, bare or with a "$".
- If claim text names more than one different ticker, or only an ambiguous word,
  the asset stays empty and the reason is recorded. No ticker is guessed.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

import yaml

DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "config" / "asset_aliases.yaml"
_TEXT_FIELDS = (
    "title",
    "quoted_text",
    "entry_rule",
    "exit_rule",
    "stop_rule",
    "target_rule",
    "risk_rule",
)
_TICKER_LIKE = re.compile(r"^[A-Za-z]{1,5}(?:-[A-Za-z]{1,3})?$")


@dataclass(frozen=True)
class AliasHit:
    ticker: str
    matched: str
    source: str = "alias"


@dataclass(frozen=True)
class AssetResolution:
    ticker: str | None
    reason: str
    detail: str
    source: str = "assets"
    matches: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class ClaimAssetResolution:
    tickers: tuple[str, ...]
    reason: str
    detail: str
    resolutions: tuple[AssetResolution, ...] = field(default_factory=tuple)

    @property
    def matched(self) -> bool:
        return bool(self.tickers)


def _normalise(value: Any) -> str:
    text = unicodedata.normalize("NFKC", str(value or "")).strip()
    return re.sub(r"\s+", " ", text)


def _key(value: Any) -> str:
    return _normalise(value).lower()


def _is_ascii_alnum(char: str) -> bool:
    return char.isascii() and char.isalnum()


def _alias_pattern(name: str) -> re.Pattern[str]:
    escaped = re.escape(name)
    parts = []
    if _TICKER_LIKE.match(name):
        parts.append(r"\$?")
    if name and _is_ascii_alnum(name[0]):
        parts.append(r"(?<![A-Za-z0-9])")
    parts.append(escaped)
    if name and _is_ascii_alnum(name[-1]):
        parts.append(r"(?![A-Za-z0-9])")
    return re.compile("".join(parts), re.IGNORECASE)


class AssetAliases:
    """Loaded alias map with claim-level resolution helpers."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.asset_classes: dict[str, str] = {}
        self.alias_targets: dict[str, str] = {}
        self._patterns: list[tuple[re.Pattern[str], str, str]] = []
        for ticker, spec in (config.get("tickers") or {}).items():
            target = str(ticker).strip().upper()
            spec = spec or {}
            self.asset_classes[target] = str(spec.get("asset_class") or "")
            for name in spec.get("names") or []:
                cleaned = _normalise(name)
                if not cleaned:
                    continue
                self.alias_targets[_key(cleaned)] = target
                self._patterns.append((_alias_pattern(cleaned), target, cleaned))
        self._ambiguous: list[tuple[re.Pattern[str], str, str]] = []
        for entry in config.get("ambiguous_terms") or []:
            reason = str(entry.get("reason") or "ambiguous asset text")
            for name in entry.get("names") or []:
                cleaned = _normalise(name)
                if not cleaned:
                    continue
                self._ambiguous.append((_alias_pattern(cleaned), cleaned, reason))
        direct = config.get("direct_tickers") or {}
        self.direct_enabled = bool(direct.get("enabled", True))
        self.direct_min_length = int(direct.get("min_length") or 2)
        self.stopwords = {str(word).upper() for word in direct.get("stopwords") or []}

    def resolve_asset(self, asset: Any, available: Iterable[str]) -> AssetResolution:
        """Map one asset string (from claim.assets) to a stored ticker."""
        available_set = {str(t).upper() for t in available}
        raw = _normalise(asset)
        if not raw:
            return AssetResolution(None, "no_asset", "asset text is empty")
        key = _key(raw).lstrip("$")
        text = raw.lstrip("$")
        if key in self.alias_targets:
            ticker = self.alias_targets[key]
            if ticker in available_set:
                return AssetResolution(
                    ticker, "mapped", f"alias '{raw}' -> {ticker}", "assets", (ticker,)
                )
            return AssetResolution(
                ticker,
                "unknown_ticker",
                f"alias '{raw}' maps to {ticker}, which has no stored daily series",
                "assets",
            )
        upper = text.upper()
        if upper in available_set:
            return AssetResolution(
                upper, "mapped", f"stored ticker '{upper}'", "assets", (upper,)
            )
        return AssetResolution(
            None,
            "unknown_ticker",
            f"asset '{raw}' has no stored daily series and no alias",
            "assets",
        )

    def scan_text(self, text: str, available: Iterable[str]) -> AssetResolution:
        """Find one stored ticker in free claim text. Ambiguity leaves it empty."""
        available_set = {str(t).upper() for t in available}
        cleaned = _normalise(text)
        if not cleaned:
            return AssetResolution(None, "no_asset", "claim has no asset text", "text")

        hits: dict[str, list[str]] = {}
        for pattern, target, name in self._patterns:
            match = pattern.search(cleaned)
            if match:
                hits.setdefault(target, []).append(match.group(0))

        if self.direct_enabled:
            # Bare tickers are matched only in uppercase form so normal words do
            # not become tickers. "$ticker" accepts any case.
            bare = re.compile(r"(?<![A-Za-z0-9$])([A-Z]{1,6}(?:-[A-Z]{1,3})?)(?![A-Za-z0-9])")
            for match in bare.finditer(cleaned):
                token = match.group(1)
                upper = token.upper()
                if len(upper) < self.direct_min_length:
                    continue
                if upper in self.stopwords or _key(upper) in self.alias_targets:
                    continue
                if upper in available_set and token == upper:
                    hits.setdefault(upper, []).append(token)
            cashed = re.compile(r"\$([A-Za-z]{1,6}(?:-[A-Za-z]{1,3})?)(?![A-Za-z0-9])")
            for match in cashed.finditer(cleaned):
                token = match.group(1).lstrip("$")
                upper = token.upper()
                if upper in self.stopwords and _key(token) not in self.alias_targets:
                    continue
                if _key(token) in self.alias_targets:
                    continue
                if upper in available_set:
                    hits.setdefault(upper, []).append("$" + token)

        if len(hits) > 1:
            names = ", ".join(sorted(hits))
            detail = f"ambiguous: claim text mentions more than one asset ({names})"
            return AssetResolution(None, "no_asset", detail, "text", tuple(sorted(hits)))
        if len(hits) == 1:
            ticker, matched = next(iter(hits.items()))
            if ticker in available_set:
                detail = f"text alias '{matched[0]}' -> {ticker}"
                return AssetResolution(ticker, "mapped", detail, "text", (ticker,))
            detail = (
                f"text alias '{matched[0]}' maps to {ticker}, "
                "which has no stored daily series"
            )
            return AssetResolution(ticker, "unknown_ticker", detail, "text", (ticker,))

        for pattern, name, reason in self._ambiguous:
            match = pattern.search(cleaned)
            if match:
                return AssetResolution(
                    None,
                    "no_asset",
                    f"ambiguous: '{match.group(0)}' could not be tied to one ticker ({reason})",
                    "text",
                )
        return AssetResolution(
            None, "no_asset", "no stored asset named in claim assets or text", "text"
        )

    def resolve_claim(
        self, claim: dict[str, Any], available: Iterable[str]
    ) -> ClaimAssetResolution:
        """Resolve every stored ticker for a claim, with the exclusion reason."""
        available_set = {str(t).upper() for t in available}
        raw_assets = [raw for raw in (claim.get("assets") or []) if str(raw or "").strip()]
        resolutions: list[AssetResolution] = []
        tickers: list[str] = []
        if raw_assets:
            for raw in raw_assets:
                resolution = self.resolve_asset(raw, available_set)
                resolutions.append(resolution)
                if (
                    resolution.ticker
                    and resolution.reason == "mapped"
                    and resolution.ticker in available_set
                    and resolution.ticker not in tickers
                ):
                    tickers.append(resolution.ticker)
            if tickers:
                detail = "; ".join(r.detail for r in resolutions if r.reason == "mapped")
                return ClaimAssetResolution(tuple(tickers), "mapped", detail, tuple(resolutions))
            unknown = [r for r in resolutions if r.reason == "unknown_ticker"]
            if unknown:
                detail = "; ".join(r.detail for r in unknown)
                return ClaimAssetResolution(
                    (), "unknown_ticker", detail, tuple(resolutions)
                )
            detail = "; ".join(r.detail for r in resolutions)
            return ClaimAssetResolution((), "no_asset", detail, tuple(resolutions))

        text = " ".join(
            _normalise(claim.get(field)) for field in _TEXT_FIELDS if claim.get(field)
        )
        resolution = self.scan_text(text, available_set)
        resolutions.append(resolution)
        if resolution.reason == "mapped" and resolution.ticker:
            return ClaimAssetResolution(
                (resolution.ticker,), "mapped", resolution.detail, tuple(resolutions)
            )
        if resolution.reason == "unknown_ticker":
            return ClaimAssetResolution(
                (), "unknown_ticker", resolution.detail, tuple(resolutions)
            )
        return ClaimAssetResolution((), "no_asset", resolution.detail, tuple(resolutions))


def load_asset_aliases(path: str | Path | None = None) -> AssetAliases:
    config_path = Path(path) if path else DEFAULT_CONFIG
    data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError(f"invalid alias config: {config_path}")
    return AssetAliases(data)


@lru_cache(maxsize=1)
def default_aliases() -> AssetAliases:
    return load_asset_aliases()


def canonical_ticker(asset: Any) -> str:
    """Backward-compatible single-asset helper using the default alias map."""
    aliases = default_aliases()
    raw = _normalise(asset).lstrip("$")
    if not raw:
        return ""
    key = _key(raw)
    if key in aliases.alias_targets:
        return aliases.alias_targets[key]
    return raw.upper()
