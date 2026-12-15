"""Local JSON file backend. Same interface as the Firestore backend."""
import json
import os
import threading
from pathlib import Path

from accounts import models, services as auth_services
from chat import models as chat_models
from config import settings


class LocalStore:
    name = "Local JSON file"
    # LIMIT: lock covers one process only, use Firestore for more than one server
    _lock = threading.Lock()

    def __init__(self, path=settings.LOCAL_STORE_PATH):
        self.path = Path(path)

    def _read(self):
        if not self.path.exists():
            return {"users": {}, "messages": []}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, data):
        tmp = self.path.with_name(self.path.name + ".tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        os.replace(tmp, self.path)

    def create_user(self, username, password, name, email):
        """Return False if the username is taken. Raise ValueError on bad input or a taken email."""
        username = models.normalize_username(username)
        user = auth_services.build_user(username, password, name, email)
        with self._lock:
            data = self._read()
            if username in data["users"]:
                return False
            # LIMIT: scans every user, fine for a class demo
            if any(u.get("email") == user["email"] for u in data["users"].values()):
                raise ValueError("That email is already used.")
            data["users"][username] = user
            self._write(data)
        return True

    def verify_user(self, username, password):
        user = self._read()["users"].get(models.normalize_username(username))
        return bool(user) and auth_services.verify_password(password, user["salt"], user["pw_hash"])

    def list_users(self):
        return sorted(self._read()["users"])

    def list_profiles(self):
        """Return {username: {"name": ...}}. Never return salt, pw_hash or email."""
        return {username: {"name": u.get("name")} for username, u in self._read()["users"].items()}

    def search_users(self, query, me):
        """Return matching usernames only."""
        return models.search(query, me, self._read()["users"].items())

    def list_conversations(self, me):
        return chat_models.partners(me, self.list_my_messages(me))

    def list_my_messages(self, me):
        """Return every message I sent or received, in any order."""
        return [m for m in self._read()["messages"] if me in (m["sender"], m["recipient"])]

    def send_message(self, sender, recipient, text):
        with self._lock:
            data = self._read()
            data["messages"].append(chat_models.new_message(sender, recipient, text))
            self._write(data)

    def get_conversation(self, a, b):
        cid = chat_models.conversation_id(a, b)
        found = [m for m in self._read()["messages"] if m["conversation_id"] == cid]
        return sorted(found, key=lambda m: m["created_at"])
