from pathlib import Path

import pytest

from youtube.vtt import clean_vtt, dedupe_cues, parse_cues, parse_timestamp

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_timestamp_formats():
    assert parse_timestamp("00:00:01.000") == 1.0
    assert parse_timestamp("01:02:03.250") == 3723.25
    assert parse_timestamp("02:03.500") == 123.5
    assert parse_timestamp("00:00:01,250") == 1.25
    with pytest.raises(ValueError):
        parse_timestamp("not-a-time")


def test_auto_captions_rolling_duplicates_and_tags_are_cleaned():
    text, segments = clean_vtt((FIXTURES / "sample_auto.vtt").read_text(encoding="utf-8"))
    assert text == "hello everyone welcome back to the show next topic"
    assert segments == [
        {"start": 0.03, "end": 2.5, "text": "hello everyone"},
        {"start": 2.5, "end": 4.0, "text": "welcome back"},
        {"start": 4.0, "end": 5.5, "text": "to the show"},
        {"start": 7.0, "end": 9.25, "text": "next topic"},
    ]


def test_manual_captions_markup_entities_and_cue_ids():
    text, segments = clean_vtt((FIXTURES / "sample_manual.vtt").read_text(encoding="utf-8"))
    assert text == "Welcome to the & channel. Line one Line two here Short timestamp > test"
    assert segments == [
        {"start": 1.0, "end": 3.5, "text": "Welcome to the & channel."},
        {"start": 3.5, "end": 6.0, "text": "Line one Line two here"},
        {"start": 62.25, "end": 64.0, "text": "Short timestamp > test"},
    ]


def test_growing_single_line_cues_keep_only_new_suffix():
    vtt = (
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:02.000\nhello\n\n"
        "00:00:02.000 --> 00:00:03.000\nhello everyone\n\n"
        "00:00:03.000 --> 00:00:04.000\nhello everyone welcome\n"
    )
    text, segments = clean_vtt(vtt)
    assert text == "hello everyone welcome"
    assert [s["text"] for s in segments] == ["hello", "everyone", "welcome"]


def test_parse_cues_handles_header_without_blank_line_and_crlf():
    vtt = "WEBVTT\r\n\r\n00:00:00.000 --> 00:00:01.500\r\nfirst <b>line</b>\r\nsecond line\r\n"
    cues = parse_cues(vtt)
    assert cues == [{"start": 0.0, "end": 1.5, "lines": ["first line", "second line"]}]


def test_empty_and_garbage_input():
    assert clean_vtt("") == ("", [])
    assert clean_vtt("WEBVTT\n\nNOTE only a note\n") == ("", [])
    assert dedupe_cues([]) == []


def test_cue_with_only_repeated_lines_is_dropped():
    cues = [
        {"start": 0.0, "end": 1.0, "lines": ["same line"]},
        {"start": 1.0, "end": 2.0, "lines": ["same line"]},
    ]
    segments = dedupe_cues(cues)
    assert segments == [{"start": 0.0, "end": 1.0, "text": "same line"}]
