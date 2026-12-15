from chat import services
from core.backends.local import LocalStore
import pytest


@pytest.fixture
def s(tmp_path):
    return LocalStore(tmp_path / "store.json")


def add(s, username, name=None, email=None):
    return s.create_user(username, "pass1234", name or username.title(), email or f"{username}@example.com")


def test_list_conversations_order_and_strangers(s):
    for u in ["alice", "bob", "carol", "dave"]:
        add(s, u)
    s.send_message("alice", "bob", "hi")
    s.send_message("carol", "alice", "hello")
    s.send_message("bob", "dave", "psst")
    assert s.list_conversations("alice") == ["carol", "bob"]
    assert s.list_conversations("dave") == ["bob"]
    assert s.list_conversations("nobody") == []


def test_list_conversations_newest_first_after_new_message(s):
    for u in ["alice", "bob", "carol"]:
        add(s, u)
    s.send_message("alice", "bob", "1")
    s.send_message("alice", "carol", "2")
    s.send_message("bob", "alice", "3")
    assert s.list_conversations("alice") == ["bob", "carol"]


def test_search_by_username_and_name(s):
    add(s, "alice", name="Alice Smith")
    add(s, "bobby", name="Robert Jones")
    add(s, "carol", name="Carol King")
    assert s.search_users("BOBB", "alice") == ["bobby"]
    assert s.search_users("jones", "alice") == ["bobby"]
    assert s.search_users("ar", "alice") == ["carol"]


def test_search_email_exact_only(s):
    add(s, "alice")
    add(s, "bobby", name="Robert", email="secret.mail@example.com")
    assert s.search_users("Secret.Mail@example.com", "alice") == ["bobby"]
    assert s.search_users("secret.mail", "alice") == []
    assert s.search_users("example.com", "alice") == []


def test_search_excludes_me_and_short_query(s):
    add(s, "alice")
    add(s, "alina")
    assert s.search_users("ali", "alice") == ["alina"]
    assert services.search_users(s, "alice", "a") == []
    assert services.search_users(s, "alice", " a ") == []


def test_search_results_have_no_email(s):
    add(s, "alice")
    add(s, "bobby", email="bobby@example.com")
    results = services.search_users(s, "alice", "bobby")
    assert results == ["bobby"]
    assert all(isinstance(r, str) and "@" not in r for r in results)


def test_services_list_chats(s):
    add(s, "alice")
    add(s, "bobby")
    s.send_message("bobby", "alice", "hey")
    assert services.list_chats(s, "alice") == ["bobby"]
