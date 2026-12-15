import pytest

from core.backends.firestore import FirestoreStore


def test_firestore_store_is_blocked_in_tests():
    with pytest.raises(RuntimeError, match="tests must not connect to Firestore"):
        FirestoreStore({})
