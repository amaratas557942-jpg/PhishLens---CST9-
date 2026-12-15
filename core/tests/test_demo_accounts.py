import tomllib
from pathlib import Path

from core.backends.local import LocalStore
from core.db import choose_store, seed_demo_accounts

ACCOUNTS = {"demo_accounts": [
    {"username": "juan", "password": "pass1234", "name": "Juan Dela Cruz", "email": "juan@example.com"},
    {"username": "maria", "password": "pass5678", "name": "Maria Santos", "email": "maria@example.com"},
]}


def test_demo_accounts_are_created_and_can_log_in(tmp_path):
    db = LocalStore(tmp_path / "s.json")
    assert seed_demo_accounts(db, ACCOUNTS) == 2
    assert db.verify_user("juan", "pass1234")
    assert db.verify_user("maria", "pass5678")


def test_seeding_twice_keeps_existing_accounts(tmp_path):
    db = LocalStore(tmp_path / "s.json")
    seed_demo_accounts(db, ACCOUNTS)
    assert seed_demo_accounts(db, ACCOUNTS) == 0
    assert db.verify_user("juan", "pass1234")


def test_bad_entries_are_skipped_not_fatal(tmp_path):
    db = LocalStore(tmp_path / "s.json")
    bad = {"demo_accounts": [{"username": "x", "password": "pass1234", "name": "Too short", "email": "x@example.com"},
                             {"username": "nopass"},
                             ACCOUNTS["demo_accounts"][0]]}
    assert seed_demo_accounts(db, bad) == 1
    assert db.verify_user("juan", "pass1234")


def test_no_demo_section_does_nothing(tmp_path):
    assert seed_demo_accounts(LocalStore(tmp_path / "s.json"), {}) == 0


def test_example_file_uses_the_local_backend_and_valid_accounts(tmp_path):
    example = tomllib.loads((Path(__file__).resolve().parents[2] / ".streamlit" / "secrets.toml.example").read_text())
    assert "firebase" not in example  # the Firestore table is commented out
    assert isinstance(choose_store(example), LocalStore)
    assert seed_demo_accounts(LocalStore(tmp_path / "s.json"), example) == len(example["demo_accounts"])
