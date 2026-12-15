"""Find URLs in message text and build avatars. No Streamlit dependency."""
import base64
import hashlib
import html
import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

# Endings that a bare domain (no "http://" and no "www.") must use to count as a link.
# Common and scam-heavy generic endings, popular country endings, and the reserved
# demo endings "example" and "test". Left out on purpose:
# - endings that are also file extensions (py, md, sh, pl, rs, in, id, at), so "app.py" is not a link;
# - everyday words (world, life, today, work, fun, news, page, web), so "Hello.World" is not a link.
BARE_TLDS = (
    "com", "net", "org", "edu", "gov", "mil", "int", "info", "biz", "io", "co", "me", "tv", "cc", "ly", "gl",
    "to", "ai", "app", "dev", "xyz", "top", "online", "site", "store", "shop", "click", "link", "live", "win",
    "club", "vip", "icu", "buzz", "cfd", "sbs", "lol", "rest", "support", "help", "services", "tech",
    "website", "cloud", "pw", "tk", "ml", "ga", "cf", "gq", "ru", "cn", "ph", "us", "uk", "ca", "au", "jp",
    "kr", "sg", "my", "de", "fr", "br", "eu", "nl", "it", "es", "mx", "hk", "tw", "vn", "th", "nz", "za", "ae",
    "sa", "example", "test",
)
_BARE_TLD_ALT = "|".join(sorted(BARE_TLDS, key=len, reverse=True))
_NOT_INSIDE = r"(?<![\w@./:-])"  # not inside an email, a path, a version number or another word
URL_RE = re.compile(
    r"(?:https?://|www\.)[^\s<>\"']+"  # 1) a link with a scheme or a www. prefix
    + r"|" + _NOT_INSIDE  # 2) a bare domain such as login.paypal.com.account-check.example
    + r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:" + _BARE_TLD_ALT + r")(?![\w-])"
    + r"(?::\d{1,5})?(?:[/?#][^\s<>\"']*)?"
    + r"|" + _NOT_INSIDE  # 3) a bare IP address with a path, such as 192.168.1.1/login.php
    + r"(?:\d{1,3}\.){3}\d{1,3}(?::\d{1,5})?[/?#][^\s<>\"']*",
    re.IGNORECASE,
)
TRAILING = ".,;:!?)]}"
AVATAR_COLORS = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#e07b00", "#17848f", "#c2185b", "#5d4037"]


def avatar_for(username, profile=None):
    """Return an initials avatar as an SVG data URI. Same user gives the same colour."""
    name = (profile or {}).get("name") or username
    initial = html.escape(name.strip()[:1].upper() or "?")
    color = AVATAR_COLORS[int(hashlib.sha256(username.encode()).hexdigest(), 16) % len(AVATAR_COLORS)]
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">'
        f'<rect width="64" height="64" rx="32" fill="{color}"/>'
        '<text x="32" y="32" font-family="Arial,sans-serif" font-size="30" fill="white" '
        f'text-anchor="middle" dominant-baseline="central">{initial}</text></svg>'
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def side_for(sender, me):
    """Return 'mine' for my own messages and 'theirs' for the other person's."""
    return "mine" if sender == me else "theirs"


def extract_urls(text):
    """Return URLs in order of appearance, without duplicates and trailing punctuation."""
    urls = []
    for match in URL_RE.finditer(text):
        url = match.group(0).rstrip(TRAILING)
        if url and url not in urls:
            urls.append(url)
    return urls


def shorten_url(url, limit=45):
    """Shorten a URL for a button label."""
    return url if len(url) <= limit else url[: limit - 3] + "..."


PUNCT_RE = re.compile(r"([!-/:-@\[-`{-~])")


def code_span(url):
    """Wrap a URL in a markdown code span. Use a longer fence if the URL has backticks."""
    longest = max((len(run) for run in re.findall(r"`+", url)), default=0)
    fence = "`" * (longest + 1)
    pad = " " if url.startswith("`") or url.endswith("`") else ""
    return f"{fence}{pad}{url}{pad}{fence}"


def plain_text(part):
    """Escape every markdown symbol, so the text shows as typed. Keep line breaks."""
    return PUNCT_RE.sub(r"\\\1", part).replace("\n", "  \n")


def safe_text(text):
    """Return markdown that shows text as plain text with no links. URLs become code spans."""
    out = []
    last = 0
    for match in URL_RE.finditer(text):
        out.append(plain_text(text[last:match.start()]))
        out.append(code_span(match.group(0)))
        last = match.end()
    out.append(plain_text(text[last:]))
    return "".join(out)


def format_time(timestamp, tz_name=None, now=None):
    """Return a short time for a message, like "2:06 AM", or "Dec 14, 2:06 AM" before today.

    tz_name is the browser's time zone (for example "Asia/Manila"). The server on Streamlit
    Community Cloud runs in UTC, so without the browser's zone the times would be hours off.
    """
    try:
        zone = ZoneInfo(tz_name) if tz_name else timezone.utc
    except Exception:
        zone = timezone.utc
    when = datetime.fromtimestamp(timestamp, zone)
    today = (now or datetime.now(zone)).astimezone(zone).date()
    clock = when.strftime("%I:%M %p").lstrip("0")
    if when.date() == today:
        return clock
    return f"{when.strftime('%b')} {when.day}, {clock}"


def _zone(tz_name):
    try:
        return ZoneInfo(tz_name) if tz_name else timezone.utc
    except Exception:
        return timezone.utc


def clock_time(timestamp, tz_name=None):
    """Return only the clock time, like "2:06 AM". The day is shown by the day divider."""
    return datetime.fromtimestamp(timestamp, _zone(tz_name)).strftime("%I:%M %p").lstrip("0")


def day_of(timestamp, tz_name=None):
    return datetime.fromtimestamp(timestamp, _zone(tz_name)).date()


def day_label(timestamp, tz_name=None, now=None):
    """Return "Today", "Yesterday", "Mon, Dec 14", or "Dec 14, 2025" for another year."""
    zone = _zone(tz_name)
    day = datetime.fromtimestamp(timestamp, zone).date()
    today = (now or datetime.now(zone)).astimezone(zone).date()
    gap = (today - day).days
    if gap == 0:
        return "Today"
    if gap == 1:
        return "Yesterday"
    if day.year == today.year:
        return f"{day.strftime('%a, %b')} {day.day}"
    return f"{day.strftime('%b')} {day.day}, {day.year}"


PREVIEW_LIMIT = 34


def preview_text(text, limit=PREVIEW_LIMIT):
    """One-line preview of a message for the chat list. Links become "[link]"."""
    flat = " ".join(URL_RE.sub("[link]", text).split())
    return flat if len(flat) <= limit else flat[: limit - 1].rstrip() + "…"


def svg_data_uri(svg_text):
    """Return an SVG file's text as a data URI for an <img> tag."""
    return "data:image/svg+xml;base64," + base64.b64encode(svg_text.encode()).decode()
