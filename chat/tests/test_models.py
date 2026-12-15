import uuid

from chat import models


def test_chat_uuid_same_in_both_directions():
    assert models.chat_uuid("alice", "bobby") == models.chat_uuid("bobby", "alice")


def test_chat_uuid_differs_per_pair():
    assert models.chat_uuid("alice", "bobby") != models.chat_uuid("alice", "carol")


def test_chat_uuid_parses_as_uuid():
    value = models.chat_uuid("alice", "bobby")
    assert str(uuid.UUID(value)) == value


def test_partner_for_uuid_finds_partner():
    value = models.chat_uuid("alice", "bobby")
    assert models.partner_for_uuid(value, "alice", ["alice", "bobby", "carol"]) == "bobby"


def test_partner_for_uuid_rejects_other_peoples_chats():
    value = models.chat_uuid("bobby", "carol")
    assert models.partner_for_uuid(value, "alice", ["alice", "bobby", "carol"]) is None


def test_partner_for_uuid_rejects_bad_value():
    assert models.partner_for_uuid("not-a-uuid", "alice", ["alice", "bobby"]) is None
