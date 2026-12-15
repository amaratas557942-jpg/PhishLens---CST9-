"""Password hashing with hashlib.scrypt, signup and login. Demo-grade auth. No Streamlit dependency."""
import hashlib
import hmac
import os

from accounts import models
from config import settings

N, R, P = 2**14, 8, 1


def _scrypt(password, salt):
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=N, r=R, p=P, dklen=32)


def hash_password(password):
    """Return (salt_hex, hash_hex) using a fresh random salt."""
    salt = os.urandom(16)
    return salt.hex(), _scrypt(password, salt).hex()


def verify_password(password, salt_hex, hash_hex):
    try:
        expected = bytes.fromhex(hash_hex)
        actual = _scrypt(password, bytes.fromhex(salt_hex))
    except ValueError:
        return False
    return hmac.compare_digest(actual, expected)


def build_user(username, password, name, email):
    """Check the rules, hash the password, return the user document. Raise ValueError on bad input."""
    name = name.strip()
    email = models.normalize_email(email)
    if not settings.USERNAME_RE.fullmatch(username):
        raise ValueError("Username must be 3-20 letters or digits.")
    if len(password) < settings.MIN_PASSWORD_LENGTH:
        raise ValueError("Password must be at least 4 characters.")
    if not 1 <= len(name) <= settings.NAME_MAX_LENGTH:
        raise ValueError(f"Name must be 1-{settings.NAME_MAX_LENGTH} characters.")
    if len(email) > settings.EMAIL_MAX_LENGTH or not settings.EMAIL_RE.fullmatch(email):
        raise ValueError("Enter a valid email address.")
    salt, pw_hash = hash_password(password)
    return models.new_user(name, email, salt, pw_hash)


def signup(db, username, password, name, email):
    """Return the normalized username, or None if it is taken.

    Raise ValueError on bad input or when the email is already used.
    """
    if db.create_user(username, password, name, email):
        return models.normalize_username(username)
    return None


def login(db, username, password):
    """Return the normalized username, or None when the login is wrong."""
    if db.verify_user(username, password):
        return models.normalize_username(username)
    return None
