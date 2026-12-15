"""Cloud Firestore backend. Same interface as the local backend."""
from accounts import models, services as auth_services
from chat import models as chat_models
from config import settings


class FirestoreStore:
    name = "Cloud Firestore"

    def __init__(self, service_account):
        import firebase_admin
        from firebase_admin import credentials, firestore

        try:
            app = firebase_admin.get_app()
        except ValueError:
            app = firebase_admin.initialize_app(credentials.Certificate(dict(service_account)))
        self.db = firestore.client(app)

    def create_user(self, username, password, name, email):
        """Return False if the username is taken. Raise ValueError on bad input or a taken email."""
        from google.api_core.exceptions import AlreadyExists
        from google.cloud.firestore_v1.base_query import FieldFilter

        username = models.normalize_username(username)
        user = auth_services.build_user(username, password, name, email)
        if self.db.collection("users").document(username).get().exists:
            return False
        # LIMIT: check then create is not atomic, two signups with one email at the same moment can both pass
        taken = self.db.collection("users").where(filter=FieldFilter("email", "==", user["email"])).limit(1).get()
        if len(taken) > 0:
            raise ValueError("That email is already used.")
        try:
            self.db.collection("users").document(username).create(user)
        except AlreadyExists:
            return False
        return True

    def verify_user(self, username, password):
        username = models.normalize_username(username)
        if not settings.USERNAME_RE.fullmatch(username):
            return False
        user = self.db.collection("users").document(username).get().to_dict()
        return bool(user) and auth_services.verify_password(password, user["salt"], user["pw_hash"])

    def list_users(self):
        return sorted(doc.id for doc in self.db.collection("users").list_documents())

    def list_profiles(self):
        """Return {username: {"name": ...}}. Never return salt, pw_hash or email."""
        return {doc.id: {"name": (doc.to_dict() or {}).get("name")} for doc in self.db.collection("users").stream()}

    def search_users(self, query, me):
        """Return matching usernames only."""
        # LIMIT: scans every user, fine for a demo
        users = ((doc.id, doc.to_dict() or {}) for doc in self.db.collection("users").stream())
        return models.search(query, me, users)

    def list_conversations(self, me):
        return chat_models.partners(me, self.list_my_messages(me))

    def list_my_messages(self, me):
        """Return every message I sent or received, in any order."""
        from google.cloud.firestore_v1.base_query import FieldFilter

        # Two single-field queries, so no composite index is needed.
        # LIMIT: reads all of my messages, store a chat list per user if it grows
        messages = self.db.collection("messages")
        found = {}
        for field in ("sender", "recipient"):
            for doc in messages.where(filter=FieldFilter(field, "==", me)).stream():
                found[doc.id] = doc.to_dict()
        return list(found.values())

    def send_message(self, sender, recipient, text):
        self.db.collection("messages").add(chat_models.new_message(sender, recipient, text))

    def get_conversation(self, a, b):
        from google.cloud.firestore_v1.base_query import FieldFilter

        # LIMIT: reads the whole conversation on every refresh, add paging for long chats
        query = self.db.collection("messages").where(
            filter=FieldFilter("conversation_id", "==", chat_models.conversation_id(a, b))
        )
        return sorted((d.to_dict() for d in query.stream()), key=lambda m: m["created_at"])
