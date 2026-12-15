"""Link segments, cards and the click handler. LocalStore only.

AppTest cannot click an st.components.v2 component, so the click handler
(links.open_checked) is tested as a plain function.
"""
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest
from pathlib import Path

from chat import links
from core import db as core_db
from core.backends.local import LocalStore

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(core_db, "choose_store", lambda secrets: LocalStore(tmp_path / "s.json"))
    st.cache_resource.clear()
    st.cache_data.clear()
    yield AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    st.cache_resource.clear()
    st.cache_data.clear()


def link_segments(text, levels):
    return [s for s in links.build_segments(text, levels) if s["kind"] == "link"]


def test_suspicious_segments_have_no_href():
    for level in ("Medium", "High"):
        seg = link_segments("go http://a.example/x now", {"http://a.example/x": level})[0]
        assert "href" not in seg
        assert seg["url"] == "http://a.example/x"


def test_low_segment_has_href():
    seg = link_segments("go http://a.example/x now", {"http://a.example/x": "Low"})[0]
    assert seg["href"] == "http://a.example/x"


def test_scoring_failure_counts_as_suspicious():
    text = "go http://a.example/x"
    seg = link_segments(text, {"http://a.example/x": None})[0]
    assert "href" not in seg
    card = links.build_cards(text, {"http://a.example/x": None})[0]
    assert "href" not in card
    assert card["level"] == "Medium"
    assert card["badge"] == "Suspicious"
    # A URL missing from the levels dict is also suspicious.
    assert "href" not in link_segments(text, {})[0]


def test_non_http_scheme_never_becomes_href():
    assert links.safe_href("javascript://x.example/%0aalert(1)") is None
    assert links.safe_href("ftp://x.example/a") is None
    assert links.safe_href("www.x.example") == "https://www.x.example"
    target = links.link_target("javascript://x.example/a", "Low")
    assert "href" not in target


def test_host_parsing_uses_real_host():
    assert links.host_of("http://paypal.com@evil.example") == "evil.example"
    assert links.host_of("http://paypal.com@evil.example/login") == "evil.example"
    assert links.host_of("http://evil.example\\@paypal.com") == "evil.example"
    assert links.host_of("www.b.example/x") == "www.b.example"


def test_markdown_and_html_stay_literal_data():
    text = "**bold** <b>x</b> [a](http://l.example) <script>alert(1)</script>"
    segs = links.build_segments(text, {"http://l.example": "Low"})
    joined = "".join(s["text"] for s in segs if s["kind"] == "text")
    assert "**bold**" in joined
    assert "<b>x</b>" in joined
    assert "<script>alert(1)</script>" in joined
    assert [s["text"] for s in segs if s["kind"] == "link"] == ["http://l.example"]


def test_segments_rebuild_the_text():
    text = "a http://x.example/a, then www.y.example!\nend"
    segs = links.build_segments(text, {})
    assert "".join(s["text"] for s in segs) == text


def test_cards_one_per_unique_url_with_badges():
    text = "http://a.example/p http://a.example/p http://b.example"
    levels = {"http://a.example/p": "Low", "http://b.example": "High"}
    cards = links.build_cards(text, levels)
    assert [c["host"] for c in cards] == ["a.example", "b.example"]
    assert cards[0]["badge"] == "Looks safe" and cards[0]["href"] == "http://a.example/p"
    assert cards[1]["badge"] == "Likely phishing" and "href" not in cards[1]
    assert cards[0]["path"] == "/p"


def test_url_not_in_message_cannot_open_dialog():
    shown = []
    text = "see http://a.example/x"
    assert links.open_checked(text, "http://evil.example/other", shown.append) is False
    assert shown == []
    assert links.open_checked(text, "http://a.example/x", shown.append) is True
    assert shown == ["http://a.example/x"]


def test_message_renders_without_error_and_old_buttons_are_gone(app, tmp_path):
    db = LocalStore(tmp_path / "s.json")
    db.create_user("bob", "pass1234", "Bob B", "bob@example.com")
    db.send_message("bob", "alice", "see https://evil.example/a and [click](http://e2.example)")
    at = app.run()
    at.text_input(key="signup_name").input("Alice A")
    at.text_input(key="signup_email").input("alice@example.com")
    at.text_input(key="signup_user").input("alice")
    at.text_input(key="signup_pass").input("pass1234")
    at.button(key="signup_btn").click().run()
    at.button(key="chat_bob").click().run()
    assert not at.exception
    assert not [b for b in at.button if b.key and b.key.startswith("link_")]


def test_cards_carry_the_score_only_when_known():
    text = "http://a.example/p http://b.example"
    cards = links.build_cards(text, {"http://a.example/p": "Low", "http://b.example": "High"}, {"http://b.example": 97})
    assert "score" not in cards[0]
    assert cards[1]["score"] == 97 and cards[1]["badge"] == "Likely phishing"


def test_bare_domain_in_a_message_becomes_a_checked_link():
    text = "claim here: login.paypal.com.account-check.example"
    segs = link_segments(text, {"login.paypal.com.account-check.example": "High"})
    assert [s["text"] for s in segs] == ["login.paypal.com.account-check.example"]
    assert "href" not in segs[0]  # a High link never gets an address in the page


def test_sidebar_card_escapes_the_name():
    from chat.views import me_card

    out = me_card("alice", {"alice": {"name": "<script>alert(1)</script>"}})
    assert "<script>" not in out and "&lt;script&gt;" in out


def test_gauge_clamps_the_score_and_uses_level_colour():
    from phishing.visuals import gauge_svg

    assert ">100<" in gauge_svg(250, "High") and "#EF4444" in gauge_svg(250, "High")
    assert ">0<" in gauge_svg(-5, "Low") and "#22C55E" in gauge_svg(-5, "Low")


def test_factor_bars_escape_labels_and_show_direction():
    from phishing.visuals import factors_html

    out = factors_html([
        {"label": "<b>x</b>", "value": "yes", "points": 12.5},
        {"label": "Uses HTTPS", "value": "no", "points": -4.0},
    ])
    assert "<b>x</b>" not in out and "&lt;b&gt;x&lt;/b&gt;" in out
    assert "+12.5" in out and "-4.0" in out
    assert factors_html([]) == ""
