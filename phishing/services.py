"""URL risk analysis with the PhishLens model. Core logic has no Streamlit dependency."""
import functools
import json
import sys
import threading

import joblib
import pandas as pd

from config import settings
from phishing.explain import top_factors
from phishing.reasons import build_reasons

sys.path.insert(0, str(settings.ARTIFACTS_DIR))

from phishlens_features import extract_features  # noqa: E402

_cache = {}
_lock = threading.Lock()
_start_lock = threading.Lock()  # separate, so starting never waits for a load
_started = False


def _load_uncached():
    model = joblib.load(settings.ARTIFACTS_DIR / "phishlens_model.joblib")
    with open(settings.ARTIFACTS_DIR / "phishlens_metadata.json", encoding="utf-8") as f:
        meta = json.load(f)
    return model, meta


def load_model():
    """Load model and metadata once per process. Callers wait if a load is running."""
    with _lock:
        if "m" not in _cache:
            _cache["m"] = _load_uncached()
        return _cache["m"]


@functools.cache
def load_metadata():
    """Read only the metadata file. Fast, and never loads the model."""
    with open(settings.ARTIFACTS_DIR / "phishlens_metadata.json", encoding="utf-8") as f:
        return json.load(f)


def _background_load():
    try:
        load_model()
    except Exception:
        pass  # The next link click calls load_model() again and shows the error.


def start_background_load():
    """Start one daemon thread per process that loads the model. Never blocks the caller."""
    global _started
    with _start_lock:
        if _started:
            return False
        _started = True
    threading.Thread(target=_background_load, daemon=True, name="model-loader").start()
    return True


def normalize_url(url):
    """Add a scheme to a link typed without one.

    Browsers open a typed address like "www.google.com" over HTTPS, so the app assumes
    https://. Assuming http:// made the model treat every such link as risky, because
    "no HTTPS" is its strongest phishing signal ("www.google.com" scored 100).
    """
    url = url.strip()
    if "://" not in url[:12]:
        url = "https://" + url
    return url


def level_for(probability, bands):
    for band in bands:
        if band["min"] <= probability < band["max"]:
            return band["level"]
    return bands[-1]["level"]


def analyze_url(url, explain=True):
    """Score a URL. Never fetches it.

    Returns score, level, probability, reasons, features, and factors (the features
    that moved this score the most, see phishing/explain.py). With explain=False the
    factors list is empty, which is much faster for a model with many trees.
    """
    model, meta = load_model()
    url = normalize_url(url)
    features = extract_features(url)
    row = pd.DataFrame([{k: features[k] for k in meta["selected_features"]}])
    probability = float(model.predict_proba(row)[:, 1][0])
    return {
        "score": round(probability * 100),
        "level": level_for(probability, meta["risk_bands"]),
        "probability": probability,
        "reasons": build_reasons(features),
        "features": features,
        "factors": top_factors(model, row) if explain else [],
    }


def model_ready():
    """True once the model is in memory, so a call to analyze_url will not wait."""
    return "m" in _cache
