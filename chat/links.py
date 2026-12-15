"""Build link data for the message component. Pure functions, no Streamlit."""
from urllib.parse import urlparse

from chat import utils
from phishing.services import normalize_url

BADGES = {
    "Low": "Looks safe",
    "Medium": "Suspicious",
    "High": "Likely phishing",
}
PATH_LIMIT = 40


def is_suspicious(level):
    """Only a known Low level is safe. Anything else, including a failed score, is suspicious."""
    return level != "Low"


def badge_level(level):
    return level if level in BADGES else "Medium"


def safe_href(url):
    """Return an http(s) URL for a link, or None for any other scheme."""
    url = url.strip()
    if "://" in url and urlparse(url).scheme.lower() not in ("http", "https"):
        return None
    full = normalize_url(url)
    return full if urlparse(full).scheme in ("http", "https") else None


def host_of(url):
    """Return the real hostname. For http://paypal.com@evil.example it is evil.example."""
    try:
        # Browsers read a backslash as a slash, so do the same before parsing.
        return urlparse(normalize_url(url.replace("\\", "/"))).hostname or url
    except ValueError:
        return url


def path_of(url):
    try:
        parts = urlparse(normalize_url(url))
    except ValueError:
        return "/"
    path = (parts.path or "/") + ("?" + parts.query if parts.query else "")
    return utils.shorten_url(path, PATH_LIMIT)


def link_target(url, level):
    """Return the click data. Only a Low link gets an href."""
    target = {"url": url}
    href = None if is_suspicious(level) else safe_href(url)
    if href:
        target["href"] = href
    return target


def build_segments(text, levels):
    """Split text into text and link segments. The text stays plain data."""
    segments = []
    last = 0
    for match in utils.URL_RE.finditer(text):
        url = match.group(0).rstrip(utils.TRAILING)
        if not url:
            continue
        if match.start() > last:
            segments.append({"kind": "text", "text": text[last:match.start()]})
        segments.append({"kind": "link", "text": url, **link_target(url, levels.get(url))})
        last = match.start() + len(url)
    if last < len(text):
        segments.append({"kind": "text", "text": text[last:]})
    return segments


def build_cards(text, levels, scores=None):
    """Return one preview card for each unique URL in the text.

    scores maps a URL to its 0-100 risk score. A card without a score shows only the badge.
    """
    scores = scores or {}
    cards = []
    for url in utils.extract_urls(text):
        level = badge_level(levels.get(url))
        card = {
            "host": host_of(url),
            "path": path_of(url),
            "level": level,
            "badge": BADGES[level],
            **link_target(url, levels.get(url)),
        }
        if isinstance(scores.get(url), int):
            card["score"] = scores[url]
        cards.append(card)
    return cards


def open_checked(text, url, show):
    """Call show(url) only if url is really in the message text. Return True if it did."""
    if url in utils.extract_urls(text):
        show(url)
        return True
    return False
