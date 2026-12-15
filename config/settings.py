"""All project constants in one place, like Django settings.py."""
import re
import uuid
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = BASE_DIR / "phishing" / "artifacts"
LOCAL_STORE_PATH = BASE_DIR / ".local_store.json"

POLL_SECONDS = 3
SEARCH_MIN_LENGTH = 2

# Fixed namespace for chat URL ids. Never change it, or old chat links stop working.
CHAT_URL_NAMESPACE = uuid.UUID("6f1c2f0e-5b7a-4c8e-9d3a-2b1f0a7e4c55")

# No '_' or '/', so conversation ids stay unambiguous and document paths stay valid.
USERNAME_RE = re.compile(r"[a-z0-9]{3,20}")
MIN_PASSWORD_LENGTH = 4
NAME_MAX_LENGTH = 50
EMAIL_MAX_LENGTH = 254
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")

# Default risk bands. The model metadata file has the same values and is the one the app reads.
RISK_BANDS = [
    {"min": 0.0, "max": 0.3, "level": "Low"},
    {"min": 0.3, "max": 0.7, "level": "Medium"},
    {"min": 0.7, "max": 1.0, "level": "High"},
]

LOGO_PATH = BASE_DIR / "assets" / "logo.svg"
