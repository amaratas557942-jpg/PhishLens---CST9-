

import base64

from chat import utils as links


def test_extracts_http_and_https():
    text = "see http://a.com/x and https://b.org/y?z=1 now"
    assert links.extract_urls(text) == ["http://a.com/x", "https://b.org/y?z=1"]


def test_extracts_www_without_scheme():
    assert links.extract_urls("go to www.example.com/page") == ["www.example.com/page"]


def test_strips_trailing_punctuation():
    assert links.extract_urls("Visit https://a.com/x.") == ["https://a.com/x"]
    assert links.extract_urls("(https://a.com/x), ok") == ["https://a.com/x"]
    assert links.extract_urls("really https://a.com?") == ["https://a.com"]


def test_extracts_bare_domains():
    assert links.extract_urls("login.paypal.com.account-check.example") == ["login.paypal.com.account-check.example"]
    assert links.extract_urls("claim at gcash-promo.top/claim?id=5 now") == ["gcash-promo.top/claim?id=5"]
    assert links.extract_urls("bdo.com.ph is the real site.") == ["bdo.com.ph"]
    assert links.extract_urls("see https://a.com/x and b.org") == ["https://a.com/x", "b.org"]


def test_extracts_bare_ip_with_path():
    assert links.extract_urls("open 192.168.1.1/login.php") == ["192.168.1.1/login.php"]


def test_bare_text_that_is_not_a_link():
    for text in ("email alice@example.com", "run app.py and read readme.md", "version 1.2.3.4",
                 "pi is 3.14", "e.g. this, i.e. that", "Hello.World", "done.today", "/docs/file.com"):
        assert links.extract_urls(text) == [], text


def test_no_urls():
    assert links.extract_urls("hello there, no links") == []
    assert links.extract_urls("") == []


def test_duplicates_removed_order_kept():
    text = "https://b.com https://a.com https://b.com"
    assert links.extract_urls(text) == ["https://b.com", "https://a.com"]


def test_case_insensitive_scheme():
    assert links.extract_urls("HTTPS://A.COM/x") == ["HTTPS://A.COM/x"]


def test_shorten_url():
    assert links.shorten_url("https://a.com") == "https://a.com"
    long = "https://example.com/" + "a" * 100
    short = links.shorten_url(long, limit=30)
    assert len(short) == 30
    assert short.endswith("...")


def test_avatar_is_deterministic_with_uppercase_initial():
    first = links.avatar_for("alice", {"name": "zed"})
    assert first == links.avatar_for("alice", {"name": "zed"})
    assert first.startswith("data:image/svg+xml;base64,")
    svg = base64.b64decode(first.split(",")[1]).decode()
    assert ">Z</text>" in svg


def test_side_for_marks_own_messages_mine():
    assert links.side_for("alice", "alice") == "mine"
    assert links.side_for("bob", "alice") == "theirs"


def test_avatar_falls_back_to_username():
    svg = base64.b64decode(links.avatar_for("bobby", {}).split(",")[1]).decode()
    assert ">B</text>" in svg


def test_format_time_uses_browser_zone_and_shows_date_before_today():
    from datetime import datetime, timezone

    sent = datetime(2026, 12, 14, 18, 6, tzinfo=timezone.utc).timestamp()  # 2:06 AM on Dec 15 in Manila
    same_day = datetime(2026, 12, 15, 3, 0, tzinfo=timezone.utc)
    next_day = datetime(2026, 12, 16, 3, 0, tzinfo=timezone.utc)
    assert links.format_time(sent, "Asia/Manila", now=same_day) == "2:06 AM"
    assert links.format_time(sent, "Asia/Manila", now=next_day) == "Dec 15, 2:06 AM"


def test_format_time_falls_back_to_utc():
    from datetime import datetime, timezone

    sent = datetime(2026, 12, 14, 18, 6, tzinfo=timezone.utc).timestamp()
    now = datetime(2026, 12, 14, 20, 0, tzinfo=timezone.utc)
    assert links.format_time(sent, None, now=now) == "6:06 PM"
    assert links.format_time(sent, "Not/AZone", now=now) == "6:06 PM"
