import pytest

from core.backends.firestore import FirestoreStore


@pytest.fixture(autouse=True)
def block_firestore(monkeypatch):
    """Fail loudly if any test tries to connect to the real Firestore."""

    def refuse(self, *args, **kwargs):
        raise RuntimeError("tests must not connect to Firestore")

    monkeypatch.setattr(FirestoreStore, "__init__", refuse)
