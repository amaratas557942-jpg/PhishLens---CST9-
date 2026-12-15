"""Tests for the second UI round: try-a-link, send warning, summary, chat list and grouping."""
import time
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from chat import models, utils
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


def logged_in(app, tmp_path, partner="bobby"):
    db = LocalStore(tmp_path / "s.json")
    db.create_user("alice", "pass1234", "Alice A", "alice@example.com")
    db.create_user(partner, "pass1234", "Bobby X", "bobby@example.com")
    at = app.run()
    at.text_input(key="login_user").input("alice")
    at.text_input(key="login_pass").input("pass1234")
    at.button(key="login_btn").click().run()
    assert not at.exception
    return at, db


def markdown_has(at, text):
    return any(text in m.value for m in at.markdown)


# Try a link on the login page

def test_try_example_shows_a_verdict_without_logging_in(app):
    at = app.run()
    at.button(key="try_ex_3").click().run()  # login.paypal.com.account-check.example
    assert not at.exception
    assert "user" not in at.session_state
    assert markdown_has(at, "Likely phishing")
    assert markdown_has(at, "What moved the score") or any("What moved" in m.value for m in at.markdown)


def test_try_rejects_text_that_is_not_a_link(app):
    at = app.run()
    at.text_input(key="try_url").input("hello there")
    at.button(key="try_btn").click().run()
    assert [w.value for w in at.warning][0].startswith("That doesn't look like a link")


def test_try_target():
    from accounts.views import try_target

    assert try_target("see www.google.com please") == "www.google.com"
    assert try_target("example.org/login") == "example.org/login"
    assert try_target("just words") is None
    assert try_target("") is None


# Warning before sending

def test_risky_link_is_held_until_confirmed(app, tmp_path):
    at, db = logged_in(app, tmp_path)
    at.query_params["chat"] = models.chat_uuid("alice", "bobby")
    at.run()
    at.chat_input[0].set_value("open http://192.168.1.1/login.php").run()
    assert not at.exception
    assert db.get_conversation("alice", "bobby") == []
    pending = at.session_state["pending_send"]
    assert pending["to"] == "bobby" and pending["risky"][0]["level"] == "High"
    next(b for b in at.button if b.label == "Send anyway").click().run()
    assert [m["text"] for m in db.get_conversation("alice", "bobby")] == ["open http://192.168.1.1/login.php"]
    assert "pending_send" not in at.session_state


def test_dont_send_drops_the_message(app, tmp_path):
    at, db = logged_in(app, tmp_path)
    at.query_params["chat"] = models.chat_uuid("alice", "bobby")
    at.run()
    at.chat_input[0].set_value("login.paypal.com.account-check.example").run()
    next(b for b in at.button if b.label == "Don't send").click().run()
    assert db.get_conversation("alice", "bobby") == []
    assert "pending_send" not in at.session_state


def test_safe_link_sends_right_away(app, tmp_path):
    at, db = logged_in(app, tmp_path)
    at.query_params["chat"] = models.chat_uuid("alice", "bobby")
    at.run()
    at.chat_input[0].set_value("use www.google.com").run()
    assert [m["text"] for m in db.get_conversation("alice", "bobby")] == ["use www.google.com"]
    assert "pending_send" not in at.session_state


# Safety summary

def test_summary_counts_received_links(app, tmp_path):
    at, db = logged_in(app, tmp_path)
    db.send_message("bobby", "alice", "claim http://192.168.1.1/login.php and www.google.com")
    db.send_message("alice", "bobby", "my own link http://10.0.0.1/verify.php is not counted")
    st.cache_data.clear()
    at.button(key="summary_btn").click().run()
    assert not at.exception
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Links received"] == "2"
    assert metrics["Likely phishing"] == "1"
    assert metrics["Looked safe"] == "1"
    assert len(at.dataframe) == 1


def test_summary_with_no_links_explains_itself(app, tmp_path):
    at, _ = logged_in(app, tmp_path)
    at.button(key="summary_btn").click().run()
    assert any("No one has sent you a link yet" in i.value for i in at.info)


# Chat list and conversation layout

def test_chat_row_shows_escaped_name_and_preview():
    from chat.views import row_label

    profiles = {"bob": {"name": "**Bob**"}}
    summary = {"last": {"sender": "alice", "text": "see www.google.com", "created_at": time.time()}}
    label = row_label("alice", "bob", profiles, summary, risky=2)
    assert "\\*\\*Bob\\*\\*" in label
    assert "You: see \\[link\\]" in label
    assert "2 risky links" in label


def test_summaries_group_by_partner_newest_first():
    msgs = [
        {"sender": "a", "recipient": "b", "text": "1", "created_at": 1},
        {"sender": "c", "recipient": "a", "text": "2", "created_at": 5},
        {"sender": "b", "recipient": "a", "text": "3", "created_at": 3},
        {"sender": "x", "recipient": "y", "text": "not mine", "created_at": 9},
    ]
    items = models.summaries("a", msgs)
    assert [i["partner"] for i in items] == ["c", "b"]
    assert [m["text"] for m in items[1]["messages"]] == ["1", "3"]
    assert items[1]["last"]["text"] == "3"


def test_layout_groups_messages_and_marks_new_days():
    from chat.views import layout

    day = 86400
    base = 1_700_000_000 - 1_700_000_000 % day + 3600  # 01:00 UTC
    msgs = [
        {"sender": "a", "created_at": base},
        {"sender": "a", "created_at": base + 60},     # same group
        {"sender": "b", "created_at": base + 120},    # new sender
        {"sender": "b", "created_at": base + 1000},   # more than 5 minutes later
        {"sender": "b", "created_at": base + day},    # next day
    ]
    marks = layout(msgs, "UTC")
    assert [m[0] is not None for m in marks] == [True, False, False, False, True]
    assert [m[1] for m in marks] == [True, False, True, True, True]   # starts a group
    assert [m[2] for m in marks] == [False, True, True, True, True]   # ends a group


def test_day_label_and_preview():
    from datetime import datetime, timezone

    now = datetime(2026, 12, 15, 12, tzinfo=timezone.utc)
    ts = now.timestamp()
    assert utils.day_label(ts, "UTC", now) == "Today"
    assert utils.day_label(ts - 86400, "UTC", now) == "Yesterday"
    assert utils.day_label(ts - 5 * 86400, "UTC", now) == "Thu, Dec 10"
    assert utils.day_label(datetime(2025, 3, 2, tzinfo=timezone.utc).timestamp(), "UTC", now) == "Mar 2, 2025"
    assert utils.preview_text("x" * 50).endswith("…") and len(utils.preview_text("x" * 50)) == 34
    assert utils.preview_text("a\n\nb   c") == "a b c"


def test_demo_accounts_from_secrets_can_log_in(app):
    app.secrets["demo_accounts"] = [
        {"username": "juan", "password": "pass1234", "name": "Juan Dela Cruz", "email": "juan@example.com"}]
    at = app.run()
    at.text_input(key="login_user").input("juan")
    at.text_input(key="login_pass").input("pass1234")
    at.button(key="login_btn").click().run()
    assert not at.exception
    assert at.session_state["user"] == "juan"
