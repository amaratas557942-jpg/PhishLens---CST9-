import json

import pytest

from chat.models import conversation_id
from core.backends.local import LocalStore


@pytest.fixture
def s(tmp_path):
    return LocalStore(tmp_path / "store.json")


def add(s, username, password="pass1234", name=None, email=None):
    return s.create_user(username, password, name or username.title(), email or f"{username}@example.com")


def test_conversation_id_is_sorted():
    assert conversation_id("bob", "alice") == "alice__bob"
    assert conversation_id("alice", "bob") == "alice__bob"


def test_create_user_and_list(s):
    assert add(s, "alice") is True
    assert add(s, "bob") is True
    assert s.list_users() == ["alice", "bob"]


def test_duplicate_username_is_rejected(s):
    assert add(s, "alice") is True
    assert add(s, "alice", "other5678", email="other@example.com") is False
    assert add(s, "ALICE", "other5678", email="other2@example.com") is False
    assert s.list_users() == ["alice"]


def test_bad_username_and_password_raise(s):
    with pytest.raises(ValueError):
        add(s, "a")
    with pytest.raises(ValueError):
        add(s, "has_underscore")
    with pytest.raises(ValueError):
        add(s, "alice", "abc")


def test_bad_email_raises(s):
    for bad in ["", "nope", "a@b", "a b@c.com", "@c.com", "x" * 250 + "@a.com"]:
        with pytest.raises(ValueError):
            s.create_user("alice", "pass1234", "Alice", bad)
    assert s.list_users() == []


def test_empty_or_long_name_raises(s):
    with pytest.raises(ValueError):
        s.create_user("alice", "pass1234", "   ", "alice@example.com")
    with pytest.raises(ValueError):
        s.create_user("alice", "pass1234", "x" * 51, "alice@example.com")
    assert s.create_user("alice", "pass1234", "x" * 50, "alice@example.com") is True


def test_name_and_email_are_normalized(s):
    s.create_user("alice", "pass1234", "  Alice A  ", "  Alice@Example.COM ")
    assert s.list_profiles()["alice"] == {"name": "Alice A"}
    assert json.loads(s.path.read_text(encoding="utf-8"))["users"]["alice"]["email"] == "alice@example.com"


def test_duplicate_email_is_rejected(s):
    add(s, "alice", email="same@example.com")
    with pytest.raises(ValueError, match="email"):
        add(s, "bob", email="SAME@example.com")
    assert s.list_users() == ["alice"]


def test_old_user_without_name_and_email_still_works(tmp_path):
    path = tmp_path / "store.json"
    s = LocalStore(path)
    add(s, "bob")
    data = json.loads(path.read_text(encoding="utf-8"))
    old = data["users"]["bob"]
    data["users"]["carol"] = {"salt": old["salt"], "pw_hash": old["pw_hash"], "created_at": 1.0}
    path.write_text(json.dumps(data), encoding="utf-8")
    assert s.verify_user("carol", "pass1234") is True
    assert s.list_profiles()["carol"] == {"name": None}
    assert s.create_user("dave", "pass1234", "Dave", "dave@example.com") is True


def test_profiles_do_not_leak_secrets(s):
    add(s, "alice")
    profile = s.list_profiles()["alice"]
    assert set(profile) == {"name"}
    assert "email" not in json.dumps(s.list_profiles())
    assert "salt" not in json.dumps(s.list_profiles())
    assert "pw_hash" not in json.dumps(s.list_profiles())


def test_send_and_get_conversation(s):
    add(s, "alice")
    add(s, "bob")
    add(s, "carol")
    s.send_message("alice", "bob", "hi bob")
    s.send_message("bob", "alice", "hi alice")
    s.send_message("alice", "carol", "secret for carol")
    msgs = s.get_conversation("bob", "alice")
    assert [m["text"] for m in msgs] == ["hi bob", "hi alice"]
    assert msgs[0]["sender"] == "alice"
    assert msgs[0]["recipient"] == "bob"
    assert msgs[0]["conversation_id"] == "alice__bob"
    assert [m["text"] for m in s.get_conversation("alice", "carol")] == ["secret for carol"]


def test_empty_conversation(s):
    assert s.get_conversation("alice", "bob") == []


def test_data_is_saved_to_disk(tmp_path):
    path = tmp_path / "store.json"
    add(LocalStore(path), "alice")
    assert LocalStore(path).list_users() == ["alice"]


def test_verify_user(s):
    add(s, "alice")
    assert s.verify_user("alice", "pass1234") is True
    assert s.verify_user("Alice", "pass1234") is True
    assert s.verify_user("alice", "wrong") is False
    assert s.verify_user("nobody", "pass1234") is False
