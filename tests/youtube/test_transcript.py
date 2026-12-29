from youtube.transcript import language_priority, normalize_language, select_track, select_track_from_metadata


def test_normalize_language_variants():
    assert normalize_language("en") == "en"
    assert normalize_language("en-US") == "en"
    assert normalize_language("en-orig") == "en"
    assert normalize_language("zh-Hans") == "zh-Hans"
    assert normalize_language("zh-CN") == "zh-Hans"
    assert normalize_language("zh") == "zh-Hans"
    assert normalize_language("zh-Hant") == "zh-Hant"
    assert normalize_language("zh-TW") == "zh-Hant"
    assert normalize_language("zh-HK") == "zh-Hant"
    assert normalize_language("ja") == "ja"
    assert normalize_language(None) == ""


def test_language_priority_puts_channel_language_first():
    assert language_priority("en") == ["en", "zh-Hans", "zh-Hant"]
    assert language_priority("zh-Hans") == ["zh-Hans", "en", "zh-Hant"]
    assert language_priority("zh-Hant") == ["zh-Hant", "en", "zh-Hans"]
    assert language_priority("ja") == ["en", "zh-Hans", "zh-Hant"]
    assert language_priority(None) == ["en", "zh-Hans", "zh-Hant"]


def test_select_track_prefers_manual_then_language_order():
    # English channel with only auto captions in en and zh-Hans -> en auto.
    track = select_track([], ["en", "en-orig", "zh-Hans", "zh-Hant"], channel_lang="en")
    assert track == {"key": "en", "language": "en", "auto": True}

    # Chinese channel: channel language first among auto captions (original ASR, not translated en).
    track = select_track([], ["en", "zh-Hans", "zh-Hant"], channel_lang="zh-Hans")
    assert track == {"key": "zh-Hans", "language": "zh-Hans", "auto": True}

    # Manual captions are preferred over auto captions, even in another supported language.
    track = select_track(["zh-Hans"], ["en", "zh-Hans"], channel_lang="en")
    assert track == {"key": "zh-Hans", "language": "zh-Hans", "auto": False}

    # Within manual captions, channel language wins.
    track = select_track(["en", "zh-Hans"], [], channel_lang="zh-Hans")
    assert track == {"key": "zh-Hans", "language": "zh-Hans", "auto": False}

    # Unsupported languages are ignored.
    assert select_track(["ja", "ko"], ["ja", "fr"], channel_lang="en") is None
    assert select_track([], [], channel_lang="en") is None


def test_select_track_handles_aliases_and_one_key_only():
    # zh-CN is normalized to zh-Hans and returned as the single exact key to request.
    track = select_track([], ["zh-CN", "en"], channel_lang="zh-Hans")
    assert track == {"key": "zh-CN", "language": "zh-Hans", "auto": True}

    # Only en-orig available -> use it.
    track = select_track([], ["en-orig", "zh-Hans"], channel_lang="en")
    assert track == {"key": "en-orig", "language": "en", "auto": True}

    # zh-Hant channel with only zh-Hant auto caption.
    track = select_track([], ["zh-Hant-TW", "en"], channel_lang="zh-Hant")
    assert track == {"key": "zh-Hant-TW", "language": "zh-Hant", "auto": True}


def test_select_track_from_metadata():
    metadata = {"subtitles": [], "automatic_captions": ["en", "zh-Hans", "zh-Hant"]}
    assert select_track_from_metadata(metadata, channel_lang="en") == {"key": "en", "language": "en", "auto": True}
    assert select_track_from_metadata({}, channel_lang="en") is None
