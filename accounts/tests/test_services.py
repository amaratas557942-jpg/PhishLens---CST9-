import pytest

from accounts import models, services


def test_hash_and_verify():
    salt, pw_hash = services.hash_password("correct horse")
    assert services.verify_password("correct horse", salt, pw_hash) is True
    assert services.verify_password("wrong", salt, pw_hash) is False


def test_salt_is_random():
    salt1, hash1 = services.hash_password("same password")
    salt2, hash2 = services.hash_password("same password")
    assert salt1 != salt2
    assert hash1 != hash2


def test_plain_password_is_not_stored():
    salt, pw_hash = services.hash_password("secret123")
    assert "secret123" not in salt
    assert "secret123" not in pw_hash


def test_bad_stored_values_do_not_verify():
    assert services.verify_password("x", "not-hex", "not-hex") is False


def test_normalize_username():
    assert models.normalize_username("  AliCE ") == "alice"


def test_normalize_email():
    assert models.normalize_email("  Alice@Example.COM ") == "alice@example.com"


def test_build_user_stores_name_and_email():
    user = services.build_user("alice", "pass1234", "  Alice A ", " Alice@Example.com ")
    assert user["name"] == "Alice A"
    assert user["email"] == "alice@example.com"
    assert "pass1234" not in str(user)


def test_build_user_rejects_bad_email_and_name():
    for name, email in [("Alice", "nope"), ("Alice", "a@b"), ("", "a@b.com"), ("x" * 51, "a@b.com")]:
        with pytest.raises(ValueError):
            services.build_user("alice", "pass1234", name, email)


def test_display_name_falls_back_to_username():
    assert models.display_name("alice", {"name": "Alice A", "email": None}) == "Alice A"
    assert models.display_name("alice", {"name": None, "email": None}) == "alice"
    assert models.display_name("alice") == "alice"
    assert models.label("alice", {"name": "Alice A"}) == "Alice A (@alice)"
    assert models.label("alice") == "@alice"
