"""Message links must not be clickable in the text. Only the checked link button opens them."""
import re
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from chat.utils import safe_text
from core import db as core_db
from core.backends.local import LocalStore

ROOT = Path(__file__).resolve().parent.parent
CODE_SPAN = re.compile(r"(`+).+?\1", re.DOTALL)
BARE_URL = re.compile(r"https?://|www\.", re.IGNORECASE)


def without_code(markdown):
    return CODE_SPAN.sub("", markdown)


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(core_db, "choose_store", lambda secrets: LocalStore(tmp_path / "s.json"))
    st.cache_resource.clear()
    st.cache_data.clear()
    yield AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    st.cache_resource.clear()
    st.cache_data.clear()


def test_bare_urls_are_code_spans():
    out = safe_text("see https://a.example/x and www.b.example now")
    assert "`https://a.example/x`" in out
    assert "`www.b.example`" in out
    assert not BARE_URL.search(without_code(out))


def test_markdown_link_is_escaped():
    out = safe_text("[click](http://x.example)")
    assert "\\[click\\]" in out
    assert "](" not in without_code(out)
    assert not BARE_URL.search(without_code(out))


def test_image_syntax_is_neutralised():
    out = safe_text("![i](http://x.example/a.png)")
    assert "\\!\\[i\\]" in out
    assert "](" not in without_code(out)
    assert not BARE_URL.search(without_code(out))


def test_plain_text_is_kept():
    assert safe_text("hello world") == "hello world"
    assert safe_text("a\nb") == "a  \nb"
    assert safe_text("*bold*") == "\\*bold\\*"


def test_url_with_backtick_stays_in_code_span():
    out = safe_text("go http://x.example/a`b now")
    assert "``http://x.example/a`b``" in out
    assert not BARE_URL.search(without_code(out))


def test_message_urls_never_reach_markdown(app, tmp_path):
    db = LocalStore(tmp_path / "s.json")
    db.create_user("bob", "pass1234", "Bob B", "bob@example.com")
    db.send_message(
        "bob",
        "alice",
        "see https://evil.example/a and [click here](http://evil2.example) ![i](http://evil3.example/a.png)",
    )
    at = app.run()
    at.text_input(key="signup_name").input("Alice A")
    at.text_input(key="signup_email").input("alice@example.com")
    at.text_input(key="signup_user").input("alice")
    at.text_input(key="signup_pass").input("pass1234")
    at.button(key="signup_btn").click().run()
    at.button(key="chat_bob").click().run()
    assert not at.exception
    for m in at.markdown:
        text = without_code(m.value)
        assert not BARE_URL.search(text), m.value
        assert "](" not in text, m.value
    assert not [b for b in at.button if b.key and b.key.startswith("link_")]
