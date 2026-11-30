from datetime import datetime, timedelta, timezone

import pytest

from backend.models import Channel, Video
from backend.services.analytics import analyze_channel, boom_score
from backend.services.youtube import parse_channel_input, parse_duration


@pytest.mark.parametrize("text,expected", [
    ("https://www.youtube.com/@MrBeast", ("handle", "@MrBeast")),
    ("youtube.com/@veritasium/videos", ("handle", "@veritasium")),
    ("https://www.youtube.com/channel/UCX6OQ3DkcsbYNE6H8uQQuVA", ("id", "UCX6OQ3DkcsbYNE6H8uQQuVA")),
    ("https://www.youtube.com/user/pewdiepie", ("username", "pewdiepie")),
    ("@fireship", ("handle", "@fireship")),
    ("fireship", ("handle", "@fireship")),
    ("UCX6OQ3DkcsbYNE6H8uQQuVA", ("id", "UCX6OQ3DkcsbYNE6H8uQQuVA")),
])
def test_parse_channel_input(text, expected):
    assert parse_channel_input(text) == expected


def test_parse_channel_input_rejects_video_url():
    with pytest.raises(ValueError):
        parse_channel_input("https://www.youtube.com/watch?v=abc")


def test_parse_duration():
    assert parse_duration("PT1H2M3S") == 3723
    assert parse_duration("PT45S") == 45
    assert parse_duration("P1DT1S") == 86401
    assert parse_duration("") == 0


def test_boom_score_and_outliers():
    assert boom_score(3000, 1000) == 3.0
    now = datetime.now(timezone.utc)
    ch = Channel(title="c", youtube_id="UC1", user_id=1)
    views = [1000, 1100, 900, 1000, 5000]  # last one is a 5x outlier
    ch.videos = [Video(youtube_id=f"v{i}", title=f"Video {i}", views=v, likes=v // 20, comments=v // 100,
                       duration_seconds=600 if i else 30, published_at=now - timedelta(days=i * 3))
                 for i, v in enumerate(views)]
    a = analyze_channel(ch)
    assert a["median_views"] == 1000
    assert a["outliers"][0]["title"] == "Video 4"
    assert a["outliers"][0]["boom_score"] == 5.0
    assert a["shorts"]["count"] == 1
    assert a["best_weekday"] is not None


def test_empty_channel():
    assert analyze_channel(Channel(title="c", youtube_id="UC1", user_id=1))["has_data"] is False


def test_uploads_per_week_uses_data_span_when_short():
    now = datetime.now(timezone.utc)
    ch = Channel(title="c", youtube_id="UC1", user_id=1)
    # 14 videos, one every 3.5 days → ~2 per week over ~45 days (not 14 / 12.9 weeks)
    ch.videos = [Video(youtube_id=f"v{i}", title="t", views=100, likes=1, comments=0, duration_seconds=300,
                       published_at=now - timedelta(days=i * 3.5 + 1)) for i in range(14)]
    assert 1.8 <= analyze_channel(ch)["uploads_per_week"] <= 2.3
