
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from chat import models

from core import db as core_db
from core.backends.local import LocalStore

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def app(tmp_path, monkeypatch):
    # Always use LocalStore, whatever secrets exist on this machine.
    monkeypatch.setattr(core_db, "choose_store", lambda secrets: LocalStore(tmp_path / "s.json"))
    st.cache_resource.clear()
    st.cache_data.clear()
    yield AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    st.cache_resource.clear()
    st.cache_data.clear()


def test_starts_on_login_screen(app):
    at = app.run()
    assert not at.exception
    assert [t.value for t in at.title] == ["PhishLens Chat"]
    assert [t.label for t in at.tabs] == ["Log in", "Sign up"]
    assert not any("Storage:" in c.value for c in at.caption)


def test_wrong_login_shows_error(app):
    at = app.run()
    at.text_input(key="login_user").input("nobody")
    at.text_input(key="login_pass").input("wrong")
    at.button(key="login_btn").click().run()
    assert [e.value for e in at.error] == ["Wrong username or password."]


def test_signup_then_message_with_link_renders(app, tmp_path):
    db = LocalStore(tmp_path / "s.json")
    db.create_user("bob", "pass1234", "Bob B", "bob@example.com")
    db.send_message("bob", "alice", "check http://185.23.44.9/verify/login.php now")
    at = app.run()
    at.text_input(key="signup_name").input("Alice A")
    at.text_input(key="signup_email").input("alice@example.com")
    at.text_input(key="signup_user").input("alice")
    at.text_input(key="signup_pass").input("pass1234")
    at.button(key="signup_btn").click().run()
    assert not at.exception
    assert at.session_state["user"] == "alice"
    at.button(key="chat_bob").click().run()
    assert not at.exception
    assert not [b for b in at.button if b.key and b.key.startswith("link_")]


def signed_up(app, tmp_path, others=()):
    db = LocalStore(tmp_path / "s.json")
    for username in others:
        db.create_user(username, "pass1234", username.title() + " X", f"{username}@example.com")
    at = app.run()
    at.text_input(key="signup_name").input("Alice A")
    at.text_input(key="signup_email").input("alice@example.com")
    at.text_input(key="signup_user").input("alice")
    at.text_input(key="signup_pass").input("pass1234")
    at.button(key="signup_btn").click().run()
    assert not at.exception
    return at, db


def chat_header_shown(at, name):
    return any('class="chat-head"' in m.value and name in m.value for m in at.markdown)


def welcome_shown(at):
    return any('class="hero"' in m.value and "Welcome back" in m.value for m in at.markdown)


def test_no_chats_shows_info(app, tmp_path):
    at, _ = signed_up(app, tmp_path)
    assert "No chats yet. Search for someone above to start one." in [i.value for i in at.info]
    assert welcome_shown(at)


def test_search_click_opens_chat_and_message_adds_to_list(app, tmp_path):
    at, db = signed_up(app, tmp_path, others=["bobby"])
    at.text_input(key="search_query").input("bobby").run()
    at.button(key="found_bobby").click().run()
    assert not at.exception
    assert at.session_state["active_chat"] == "bobby"
    assert chat_header_shown(at, "Bobby X")
    at.chat_input[0].set_value("hello").run()
    assert not at.exception
    assert [m["text"] for m in db.get_conversation("alice", "bobby")] == ["hello"]
    assert at.button(key="chat_bobby").proto.type == "primary"


def test_chat_screen_has_no_title(app, tmp_path):
    at, _ = signed_up(app, tmp_path)
    assert [t.value for t in at.title] == []


def test_click_sets_chat_query_param(app, tmp_path):
    at, _ = signed_up(app, tmp_path, others=["bobby"])
    at.text_input(key="search_query").input("bobby").run()
    at.button(key="found_bobby").click().run()
    assert not at.exception
    assert at.query_params["chat"] == models.chat_uuid("alice", "bobby")


def test_url_chat_opens_after_login(app, tmp_path):
    db = LocalStore(tmp_path / "s.json")
    db.create_user("bobby", "pass1234", "Bobby X", "bobby@example.com")
    db.create_user("alice", "pass1234", "Alice A", "alice@example.com")
    app.query_params["chat"] = models.chat_uuid("alice", "bobby")
    at = app.run()
    at.text_input(key="login_user").input("alice")
    at.text_input(key="login_pass").input("pass1234")
    at.button(key="login_btn").click().run()
    assert not at.exception
    assert at.session_state["active_chat"] == "bobby"
    assert chat_header_shown(at, "Bobby X")


def test_bad_chat_value_is_cleared(app, tmp_path):
    db = LocalStore(tmp_path / "s.json")
    db.create_user("alice", "pass1234", "Alice A", "alice@example.com")
    app.query_params["chat"] = "not-a-uuid"
    at = app.run()
    at.text_input(key="login_user").input("alice")
    at.text_input(key="login_pass").input("pass1234")
    at.button(key="login_btn").click().run()
    assert not at.exception
    assert "chat" not in at.query_params
    assert welcome_shown(at)


def test_logout_clears_chat_query_param(app, tmp_path):
    at, _ = signed_up(app, tmp_path, others=["bobby"])
    at.text_input(key="search_query").input("bobby").run()
    at.button(key="found_bobby").click().run()
    assert "chat" in at.query_params
    next(b for b in at.button if b.label == "Log out").click().run()
    assert not at.exception
    assert "chat" not in at.query_params


def test_search_does_not_show_email(app, tmp_path):
    at, _ = signed_up(app, tmp_path, others=["bobby"])
    at.text_input(key="search_query").input("bobby@example.com").run()
    assert not at.exception
    shown = [b.label for b in at.button if b.key == "found_bobby"]
    assert shown and all("@example.com" not in label for label in shown)


class CountingStore:
    """Wrap a store and count list_profiles calls."""

    def __init__(self, store):
        self.store = store
        self.profile_reads = 0

    def __getattr__(self, name):
        return getattr(self.store, name)

    def list_profiles(self):
        self.profile_reads += 1
        return self.store.list_profiles()


def test_profiles_read_at_most_once_per_rerun(app, tmp_path, monkeypatch):
    proxy = CountingStore(LocalStore(tmp_path / "s.json"))
    monkeypatch.setattr(core_db, "choose_store", lambda secrets: proxy)
    at, db = signed_up(app, tmp_path, others=["bobby"])
    db.send_message("bobby", "alice", "hi")
    st.cache_data.clear()
    proxy.profile_reads = 0
    at.run()
    at.button(key="chat_bobby").click().run()
    assert not at.exception
    assert proxy.profile_reads <= 1


def test_sidebar_order_and_human_avatars(app, tmp_path):
    # "list" is a valid username, so it must not clash with the list containers.
    at, db = signed_up(app, tmp_path, others=["list"])
    db.send_message("list", "alice", "hi")
    db.send_message("alice", "list", "hello")
    st.cache_data.clear()
    at.run()
    at.button(key="chat_list").click().run()
    assert not at.exception
    nodes = list(at.sidebar)
    search = next(i for i, n in enumerate(nodes) if n.type == "text_input")
    heading = next(i for i, n in enumerate(nodes) if n.type == "subheader" and n.value == "Your chats")
    assert search < heading
    # Only the other person's message has an avatar bubble.
    assert [m.name for m in at.chat_message] == ["list"]
    assert all(m.avatar.startswith("data:image/svg+xml") for m in at.chat_message)


def test_bubbles_hide_names_and_own_avatar(app, tmp_path):
    at, db = signed_up(app, tmp_path, others=["bob"])
    db.send_message("bob", "alice", "hi")
    db.send_message("alice", "bob", "hello")
    st.cache_data.clear()
    at.run()
    at.button(key="chat_bob").click().run()
    assert not at.exception
    # The text is drawn by the message component, which AppTest cannot read.
    assert [m.name for m in at.chat_message] == ["bob"]
    assert at.chat_message[0].avatar.startswith("data:image/svg+xml")
    assert not at.chat_message[0].markdown
    # The only captions on the page are outside the bubbles.
    assert not at.chat_message[0].caption
    assert not any(name in c.value for c in at.main.caption for name in ("alice", "bob", "Bob", "Alice"))


def test_own_messages_are_marked_mine(app, tmp_path):
    at, db = signed_up(app, tmp_path, others=["bob"])
    db.send_message("bob", "alice", "hi")
    db.send_message("alice", "bob", "hello")
    st.cache_data.clear()
    at.run()
    at.button(key="chat_bob").click().run()
    assert not at.exception
    keys = [getattr(n, "key", None) or "" for n in at.main]
    assert [k for k in keys if k.startswith("msg_")] == ["msg_0_theirs", "msg_1_mine"]


def test_their_bubble_css_leaves_avatar_outside():
    from chat.views import LIST_CSS

    content_rule = LIST_CSS.split('[data-testid="stChatMessageContent"] {')[1].split("}")[0]
    wrapper_rule = LIST_CSS.split('_theirs"] [data-testid="stChatMessage"] {')[1].split("}")[0]
    assert "rgba(128, 128, 128" in content_rule
    assert "background: transparent" in wrapper_rule
    assert "rgba(" not in wrapper_rule
    assert "align-items: flex-end" in wrapper_rule
    assert "margin: 0" in content_rule


def test_login_removes_login_form(app, tmp_path):
    LocalStore(tmp_path / "s.json").create_user("bob", "pass1234", "Bob B", "bob@example.com")
    at = app.run()
    at.text_input(key="login_user").input("bob")
    at.text_input(key="login_pass").input("pass1234")
    at.button(key="login_btn").click().run()
    assert not at.exception
    assert at.session_state["user"] == "bob"
    keys = {t.key for t in at.text_input}
    assert "login_user" not in keys
    assert "signup_user" not in keys


def test_wrong_login_keeps_form_and_signup_input(app):
    at = app.run()
    at.text_input(key="signup_name").input("Typed Name")
    at.text_input(key="login_user").input("nobody")
    at.text_input(key="login_pass").input("wrong")
    at.button(key="login_btn").click().run()
    assert "user" not in at.session_state
    assert [e.value for e in at.error] == ["Wrong username or password."]
    assert at.text_input(key="login_user").value == "nobody"
    assert at.text_input(key="signup_name").value == "Typed Name"


def no_loading_text(at):
    words = ("Loading", "Signing in", "Creating account", "Checking link", "Running")
    texts = [m.value for m in at.markdown] + [i.value for i in at.info]
    return not any(w in t for t in texts for w in words)


def test_login_and_chat_show_no_loading_text(app, tmp_path, monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("st.spinner must not be used")

    monkeypatch.setattr(st, "spinner", boom)
    LocalStore(tmp_path / "s.json").create_user("bob", "pass1234", "Bob B", "bob@example.com")
    at = app.run()
    assert no_loading_text(at)
    at.text_input(key="login_user").input("bob")
    at.text_input(key="login_pass").input("pass1234")
    at.button(key="login_btn").click().run()
    assert not at.exception
    assert at.session_state["user"] == "bob"
    assert no_loading_text(at)


def test_chat_screen_does_not_call_get_model(app, tmp_path, monkeypatch):
    from phishing import services as phishing_services
    from phishing import views as phishing_views

    calls = []
    monkeypatch.setattr(phishing_services, "_started", True)  # no background thread in this test
    monkeypatch.setattr(phishing_services, "load_model", lambda: calls.append(1))
    assert not hasattr(phishing_views, "get_model")
    at, db = signed_up(app, tmp_path, others=["bobby"])
    db.send_message("bobby", "alice", "hi")
    st.cache_data.clear()
    at.run()
    at.button(key="chat_bobby").click().run()
    assert not at.exception
    assert calls == []
