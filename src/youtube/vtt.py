"""WebVTT parsing and cleaning.

YouTube captions come in two flavours: manual captions (clean cues, sometimes
with markup) and auto-generated captions (rolling two-line cues where each cue
repeats the previous line plus new words, with inline timing tags).  The cleaner
strips markup, unescapes entities and removes rolling duplicates, then returns
both timestamped segments and plain text.
"""

from __future__ import annotations

import html
import re

_TS_FULL = re.compile(r"^(?:(\d{1,3}):)?(\d{1,2}):(\d{2})[.,](\d{3})$")
_TAG_RE = re.compile(r"<[^>]*>")
_INLINE_TS_RE = re.compile(r"<\d{1,3}:\d{2}(?::\d{2})?[.,]\d{3}>")
_WS_RE = re.compile(r"\s+")


def parse_timestamp(value: str) -> float:
    """Parse 'HH:MM:SS.mmm', 'MM:SS.mmm' or 'HH:MM:SS,mmm' into seconds."""
    text = value.strip()
    match = _TS_FULL.match(text)
    if not match:
        raise ValueError(f"Invalid VTT timestamp: {value!r}")
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2))
    seconds = int(match.group(3))
    millis = int(match.group(4))
    return round(hours * 3600 + minutes * 60 + seconds + millis / 1000.0, 3)


def _clean_text(raw: str) -> str:
    text = _INLINE_TS_RE.sub("", raw)
    text = _TAG_RE.sub("", text)
    text = html.unescape(text)
    text = text.replace("\u00a0", " ").replace("\u200b", "")
    return _WS_RE.sub(" ", text).strip()


def parse_cues(vtt_text: str) -> list[dict]:
    """Return cleaned raw cues: [{'start': float, 'end': float, 'lines': [str, ...]}]."""
    text = vtt_text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    blocks = re.split(r"\n[ \t]*\n", text)
    cues: list[dict] = []
    for block in blocks:
        lines = block.split("\n")
        # Drop leading blank lines.
        while lines and not lines[0].strip():
            lines.pop(0)
        if not lines:
            continue
        first = lines[0].strip()
        if first.startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            # Header/metadata block. A WEBVTT header can share a block with the first
            # cue in malformed files; handle that case by looking for '-->' below.
            if "-->" not in block:
                continue
        timing_idx = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if timing_idx is None:
            continue
        timing_line = lines[timing_idx]
        left, right = timing_line.split("-->", 1)
        right_tokens = right.strip().split()
        if not right_tokens:
            continue
        try:
            start = parse_timestamp(left.strip().split()[-1])
            end = parse_timestamp(right_tokens[0])
        except ValueError:
            continue
        payload: list[str] = []
        for raw_line in lines[timing_idx + 1 :]:
            cleaned = _clean_text(raw_line)
            if cleaned:
                payload.append(cleaned)
        if payload:
            cues.append({"start": start, "end": end, "lines": payload})
    return cues


def dedupe_cues(cues: list[dict]) -> list[dict]:
    """Remove rolling-caption duplicates and return timestamped segments.

    A line is dropped when it already appeared in the immediately preceding cue
    (YouTube auto captions repeat the previous line in every cue).  A new line
    that merely extends the previous line ("hello" -> "hello everyone") is cut
    down to the new suffix.
    """
    segments: list[dict] = []
    prev_keys: set[str] = set()
    for cue in cues:
        lines = cue.get("lines") or []
        new_lines: list[str] = []
        seen_this: set[str] = set()
        for line in lines:
            candidate = line.strip()
            if not candidate:
                continue
            key = candidate.casefold()
            if key in prev_keys or key in seen_this:
                continue
            # Growing single-line cue: strip a previous line that is a prefix.
            for prev in sorted(prev_keys, key=len, reverse=True):
                if prev and key.startswith(prev + " "):
                    candidate = candidate[len(prev) + 1 :].strip()
                    key = candidate.casefold()
                    break
            if not candidate or key in prev_keys or key in seen_this:
                continue
            new_lines.append(candidate)
            seen_this.add(key)
        prev_keys = {line.strip().casefold() for line in lines if line.strip()}
        if new_lines:
            text = _WS_RE.sub(" ", " ".join(new_lines)).strip()
            if text:
                segments.append(
                    {
                        "start": round(float(cue["start"]), 3),
                        "end": round(float(cue["end"]), 3),
                        "text": text,
                    }
                )
    # Guard against zero-length/odd timings.
    for seg in segments:
        if seg["end"] < seg["start"]:
            seg["end"] = seg["start"]
    return segments


def clean_vtt(vtt_text: str) -> tuple[str, list[dict]]:
    """Convert VTT text into (plain_text, [{'start', 'end', 'text'}, ...])."""
    segments = dedupe_cues(parse_cues(vtt_text))
    plain = _WS_RE.sub(" ", " ".join(seg["text"] for seg in segments)).strip()
    return plain, segments
