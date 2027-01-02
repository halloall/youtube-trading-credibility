"""Build the readable non-clear claim list for manual review.

Rows are deliberately small: one row per claim with the seven fields asked
for by the owner. The same rows feed the Markdown report, the static site page
and the zstd-17 Parquet index; no frame image is stored here.
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

NON_CLEAR_COLUMNS = (
    "claim_id",
    "channel",
    "video_link",
    "timestamp",
    "what_is_missing",
    "what_frame_showed",
    "status",
)

NON_CLEAR_COMPRESSION_LEVEL = 17


def validate_non_clear_rows(rows: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Return clean string rows and fail on duplicate ids or missing fields."""
    cleaned: list[dict[str, str]] = []
    seen: set[str] = set()
    for row in rows:
        missing_keys = [key for key in NON_CLEAR_COLUMNS if key not in row]
        if missing_keys:
            raise ValueError(f"row missing columns: {missing_keys}")
        clean = {key: str(row.get(key) or "").strip() for key in NON_CLEAR_COLUMNS}
        for required in ("claim_id", "channel", "video_link", "what_is_missing", "what_frame_showed", "status"):
            if not clean[required]:
                raise ValueError(f"row {clean.get('claim_id')!r} has empty {required}")
        if clean["claim_id"] in seen:
            raise ValueError(f"duplicate claim_id: {clean['claim_id']}")
        seen.add(clean["claim_id"])
        cleaned.append(clean)
    return cleaned


def write_non_clear_parquet(
    rows: list[dict[str, Any]],
    out_path: str | Path,
    *,
    compression_level: int = NON_CLEAR_COMPRESSION_LEVEL,
) -> dict[str, Any]:
    """Write one row per claim to a small zstd-17 Parquet index."""
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("pyarrow is required for the Parquet export") from exc

    clean = validate_non_clear_rows(rows)
    schema = pa.schema([(column, pa.string()) for column in NON_CLEAR_COLUMNS])
    table = pa.table(
        {column: [row[column] for row in clean] for column in NON_CLEAR_COLUMNS},
        schema=schema,
    )
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, out, compression="zstd", compression_level=int(compression_level))
    return {
        "rows": len(clean),
        "path": str(out),
        "bytes": out.stat().st_size,
        "compression": f"zstd:{compression_level}",
    }


def _md(text: str) -> str:
    return str(text or "").replace("|", "\\|").replace("\n", " ").strip()


def _counts_note(rows: list[dict[str, str]]) -> str:
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    return ", ".join(f"`{status}` {count}" for status, count in sorted(counts.items()))


def render_non_clear_markdown(rows: list[dict[str, Any]], generated_on: str) -> str:
    """Render the readable Markdown non-clear list, one table row per claim."""
    clean = validate_non_clear_rows(rows)
    lines = [
        "# Non-clear claims for manual review",
        "",
        f"Generated {generated_on}. One row per claim. Status counts: {_counts_note(clean)}.",
        "",
        "Method: low-resolution video was fetched through the free proxy route with yt-dlp "
        "(worst video format, no audio). Frames were cut with ffmpeg at the transcript moment "
        "and read as images. A number was recorded only when the frame was clearly readable; "
        "no number was guessed or rounded. Frame images were kept outside git and only the "
        "text readings are stored in the spec notes and this list.",
        "",
        "| Claim id | Channel | Video link | Timestamp | What is missing | What the frame showed | Status |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in clean:
        link = row["video_link"]
        link_cell = f"[{_md(link)}]({link})" if link.startswith(("http://", "https://")) else _md(link)
        lines.append(
            "| "
            + " | ".join(
                [
                    f"`{_md(row['claim_id'])}`",
                    _md(row["channel"]),
                    link_cell,
                    _md(row["timestamp"]) or "—",
                    _md(row["what_is_missing"]),
                    _md(row["what_frame_showed"]),
                    f"`{_md(row['status'])}`",
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "Exact readings are in the claim/spec notes. Rows with status `frame_unreadable` "
            "need the video owner's chart or a higher-resolution frame; `frame_partly_readable` "
            "has some readable frame text but still lacks the needed rule field or number; "
            "`frame_clear_data_missing` has a clear reading but no stored bars; `no_video_source` "
            "and `video_not_downloaded` have no frame to read.",
            "",
        ]
    )
    return "\n".join(lines)


def render_non_clear_html(
    rows: list[dict[str, Any]],
    generated_on: str,
    scorecard_index: dict[str, Any] | None,
) -> str:
    """Render the static site page with the same site header and stylesheet."""
    from urllib.parse import quote

    clean = validate_non_clear_rows(rows)
    index = scorecard_index if isinstance(scorecard_index, dict) else {}
    computed = str(index.get("computed_on") or generated_on)
    tested = 0
    for channel in index.get("channels") or []:
        try:
            tested += int(channel.get("tested_claims") or 0)
        except (TypeError, ValueError, AttributeError):
            pass

    def esc(value: Any) -> str:
        return html.escape("" if value is None else str(value), quote=True)

    body = [
        "<h1>Non-clear claims for manual review</h1>",
        f'<p class="muted">Generated {esc(generated_on)}. One row per claim. Status counts: {esc(_counts_note(clean))}.</p>',
        "<p>Low-resolution video was fetched through the free proxy route with yt-dlp "
        "(worst video format, no audio). Frames were cut with ffmpeg at the transcript moment "
        "and read as images. A number was recorded only when the frame was clearly readable; "
        "no number was guessed or rounded. Frame images were kept outside git; only the text "
        "readings are stored in the spec notes and this list.</p>",
        '<div class="table-wrap"><table>',
        "<thead><tr><th>Claim id</th><th>Channel</th><th>Video link</th><th>Timestamp</th>"
        "<th>What is missing</th><th>What the frame showed</th><th>Status</th></tr></thead><tbody>",
    ]
    for row in clean:
        link = row["video_link"]
        if link.startswith(("http://", "https://")):
            link_html = f'<a href="{esc(link)}" rel="noreferrer">{esc(link)}</a>'
        else:
            link_html = esc(link)
        body.append(
            "<tr>"
            f"<td><code>{esc(row['claim_id'])}</code></td>"
            f"<td>{esc(row['channel'])}</td>"
            f"<td>{link_html}</td>"
            f"<td>{esc(row['timestamp']) or '—'}</td>"
            f"<td>{esc(row['what_is_missing'])}</td>"
            f"<td>{esc(row['what_frame_showed'])}</td>"
            f"<td><code>{esc(row['status'])}</code></td>"
            "</tr>"
        )
    body.extend(
        [
            "</tbody></table></div>",
            "<p class=\"muted\">Exact readings are in the claim/spec notes. "
            "<code>frame_unreadable</code> needs a clearer chart frame; "
            "<code>frame_partly_readable</code> has some readable frame text but still lacks the "
            "needed rule field or number; <code>frame_clear_data_missing</code> has a clear reading "
            "but no stored bars; <code>no_video_source</code> and <code>video_not_downloaded</code> "
            "have no frame to read.</p>",
        ]
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Non-clear claims for manual review</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<header class="site-header">
<a class="brand" href="index.html">Red and black list</a>
<nav aria-label="Site"><a href="index.html">Home</a><a href="creators.html">Creators</a><a href="strategies.html">Strategies and ideas</a><a href="methods.html">Methods</a><a href="non-clear-list.html">Non-clear list</a></nav>
</header>
<div class="banner" role="status" data-computed-on="{esc(computed)}" data-tested-claims="{tested}">Scorecard computed on <strong>{esc(computed)}</strong> · <strong>{tested}</strong> claims tested in total</div>
<main>
{chr(10).join(body)}
</main>
<footer>Generated from the repository scorecards and review notes. No result is investment advice.</footer>
</body>
</html>
"""


def build_non_clear_outputs(
    root: str | Path,
    rows: list[dict[str, Any]],
    *,
    generated_on: str,
    report_path: str | Path = "docs/non-clear-list.md",
    site_path: str | Path = "site/non-clear-list.html",
    parquet_path: str | Path = "data/claims/non_clear.parquet",
) -> dict[str, Any]:
    """Write Markdown, site HTML and Parquet non-clear outputs."""
    root_path = Path(root)
    clean = validate_non_clear_rows(rows)
    markdown = render_non_clear_markdown(clean, generated_on)
    report = root_path / report_path
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(markdown, encoding="utf-8")

    index_path = root_path / "data" / "scorecards" / "index.json"
    scorecard_index: dict[str, Any] | None = None
    if index_path.is_file():
        scorecard_index = json.loads(index_path.read_text(encoding="utf-8"))
    site_file = root_path / site_path
    site_file.parent.mkdir(parents=True, exist_ok=True)
    site_file.write_text(
        render_non_clear_html(clean, generated_on, scorecard_index),
        encoding="utf-8",
    )

    parquet = write_non_clear_parquet(clean, root_path / parquet_path)
    return {
        "rows": len(clean),
        "statuses": {
            status: sum(1 for row in clean if row["status"] == status)
            for status in sorted({row["status"] for row in clean})
        },
        "markdown": str(report),
        "site": str(site_file),
        "parquet": parquet,
    }
