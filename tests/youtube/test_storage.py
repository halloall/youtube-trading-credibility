from youtube.storage import load_all_transcripts, load_transcript_index, transcript_path, upsert_transcript
from youtube.util import read_jsonl


def _row(video_id="v1", channel_id="c1", published_at="2026-12-24T12:00:00Z", **extra):
    row = {
        "video_id": video_id,
        "channel_id": channel_id,
        "channel_name": "Chan",
        "title": "Title",
        "published_at": published_at,
        "duration": 60,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "description": "",
        "language": "en",
        "transcript_source": "auto",
        "fetched_at": "2026-12-28T00:00:00Z",
        "text": "hello world",
        "segments": [{"start": 0.0, "end": 1.0, "text": "hello world"}],
    }
    row.update(extra)
    return row


def test_upsert_transcript_partitions_by_month_and_dedupes(tmp_path):
    path = upsert_transcript(tmp_path, _row())
    assert path == transcript_path(tmp_path, "c1", "2026-12") == tmp_path / "transcripts" / "c1" / "2026-12.jsonl"
    upsert_transcript(tmp_path, _row(text="updated transcript"))
    upsert_transcript(tmp_path, _row(video_id="v2", published_at="2026-11-02T00:00:00Z"))
    upsert_transcript(tmp_path, _row(video_id="v0", published_at="2026-12-01T00:00:00Z"))

    december = read_jsonl(tmp_path / "transcripts" / "c1" / "2026-12.jsonl")
    assert [r["video_id"] for r in december] == ["v0", "v1"]
    assert december[1]["text"] == "updated transcript"
    assert len(read_jsonl(tmp_path / "transcripts" / "c1" / "2026-11.jsonl")) == 1

    index = load_transcript_index(tmp_path)
    assert set(index) == {"v0", "v1", "v2"}
    assert index["v1"]["transcript_source"] == "auto"
    assert len(load_all_transcripts(tmp_path)) == 3


def test_upsert_transcript_falls_back_to_fetched_month(tmp_path):
    path = upsert_transcript(tmp_path, _row(published_at=None, fetched_at="2026-12-28T00:00:00Z"))
    assert path.name == "2026-12.jsonl"
