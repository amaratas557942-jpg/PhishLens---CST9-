"""PhishLens lexical URL feature extractor, version 2 (Configuration D).

Shared by the training notebook and the PhishLens Streamlit app so that features
are always computed the same way. Uses only the Python standard library.

Changes from version 1 (Lab 2, Configurations A-C), see notebook Section 17.4:
- has_risky_extension: only files that install or run something (.exe, .apk, .zip, ...).
  Normal web page endings (.html, .php, .aspx, .js) are no longer counted.
- num_at: counts only an '@' before the domain (http://paypal.com@evil.example),
  not an '@' in a path (https://medium.com/@author).
- New: deep_subdomains, tld_in_subdomain, subdomain_length, brand_in_host_outside_domain.
"""
import ipaddress
import math
import re
from collections import Counter
from urllib.parse import urlsplit

SUSPICIOUS_WORDS = (
    "login", "log-in", "signin", "sign-in", "logon", "verify", "verification", "account",
    "update", "secure", "security", "confirm", "password", "passwd", "credential", "wallet",
    "webscr", "billing", "invoice", "payment", "unlock", "suspend", "restrict", "alert",
    "support", "recover", "reset", "bonus", "reward", "claim", "prize", "free", "gift", "otp",
)
BRAND_WORDS = (
    "paypal", "apple", "icloud", "microsoft", "office365", "outlook", "onedrive", "google",
    "gmail", "facebook", "instagram", "whatsapp", "netflix", "amazon", "ebay", "dhl", "fedex",
    "usps", "chase", "wellsfargo", "citibank", "hsbc", "binance", "coinbase", "metamask",
    "gcash", "paymaya", "bdo", "bpi", "metrobank", "landbank", "unionbank", "lazada", "shopee", "lbc",
)
SHORTENERS = {
    "bit.ly", "tinyurl.com", "goo.gl", "t.co", "ow.ly", "is.gd", "buff.ly", "cutt.ly", "rebrand.ly",
    "shorturl.at", "tiny.cc", "rb.gy", "s.id", "t.ly", "bl.ink", "short.io", "v.gd", "qrco.de", "lnkd.in",
}
SECOND_LEVEL_LABELS = {"co", "com", "net", "org", "gov", "edu", "ac", "mil", "nic", "or", "ne", "go"}
# Files that install or run something. Web page endings (.html, .php, .aspx, .js) are not risky by themselves.
RISKY_EXTENSIONS = (".exe", ".apk", ".scr", ".zip", ".rar", ".7z", ".bin", ".msi", ".bat", ".cmd", ".jar",
                    ".dmg", ".iso", ".vbs", ".ps1")
# Endings that make a subdomain look like another site's address, as in paypal.com.secure-login.top
TLD_TOKENS = {"com", "net", "org", "gov", "edu", "info", "biz", "ph", "us", "uk", "co", "io"}

FEATURE_NAMES = [
    "url_length", "hostname_length", "path_length", "query_length", "longest_token_length",
    "num_dots", "num_hyphens", "num_underscores", "num_slashes", "num_at", "num_question",
    "num_equals", "num_ampersand", "num_percent", "num_digits",
    "digit_ratio", "letter_ratio", "special_char_ratio",
    "num_subdomains", "tld_length", "is_ip", "has_port", "hostname_hyphens", "hostname_digits",
    "has_punycode", "is_shortener", "double_slash_in_path", "url_entropy", "hostname_entropy",
    "suspicious_word_count", "brand_outside_domain",
    "is_https", "path_depth", "has_risky_extension",
    "deep_subdomains", "tld_in_subdomain", "subdomain_length", "brand_in_host_outside_domain",
]

FEATURE_DESCRIPTIONS = {
    "url_length": "URL length", "hostname_length": "domain name length (without www.)",
    "path_length": "path length", "query_length": "query-string length",
    "longest_token_length": "longest unbroken word/token",
    "num_dots": "number of dots", "num_hyphens": "number of hyphens",
    "num_underscores": "number of underscores", "num_slashes": "number of slashes in path",
    "num_at": "'@' before the domain (hides the real destination)", "num_question": "'?' symbols",
    "num_equals": "'=' symbols (parameters)", "num_ampersand": "'&' symbols (parameters)",
    "num_percent": "'%' encoded characters", "num_digits": "number of digits",
    "digit_ratio": "share of digits", "letter_ratio": "share of letters",
    "special_char_ratio": "share of special characters",
    "num_subdomains": "number of subdomains", "tld_length": "top-level domain length",
    "is_ip": "uses an IP address instead of a domain", "has_port": "uses an explicit port",
    "hostname_hyphens": "hyphens in the domain", "hostname_digits": "digits in the domain",
    "has_punycode": "look-alike (punycode) domain", "is_shortener": "uses a link shortener",
    "double_slash_in_path": "'//' redirect pattern in path", "url_entropy": "randomness of the URL",
    "hostname_entropy": "randomness of the domain",
    "suspicious_word_count": "suspicious words (login, verify, ...)",
    "brand_outside_domain": "brand name outside the real domain",
    "is_https": "HTTPS usage", "path_depth": "folder depth of the path",
    "has_risky_extension": "file that installs or runs something (.exe, .apk, .zip, ...)",
    "deep_subdomains": "two or more subdomains (besides www.)",
    "tld_in_subdomain": "a subdomain that looks like another site's address (paypal.com.evil.top)",
    "subdomain_length": "length of the subdomain part (without www.)",
    "brand_in_host_outside_domain": "brand name in a subdomain of another domain",
}

_IP_LIKE = re.compile(r"^(0x[0-9a-f]+|\d+)(\.(0x[0-9a-f]+|\d+)){0,3}$")
_TOKEN_SPLIT = re.compile(r"[^A-Za-z0-9]+")


def _entropy(text):
    if not text:
        return 0.0
    n = len(text)
    return -sum((c / n) * math.log2(c / n) for c in Counter(text).values())


def _is_ip(host):
    try:
        ipaddress.ip_address(host.strip("[]"))
        return 1
    except ValueError:
        return int(bool(_IP_LIKE.match(host)))   # decimal/hex-encoded IPs such as 0x7f.1


def _registered_domain(labels):
    """Approximate the registrable domain (e.g. 'bdo.com.ph', 'google.com')."""
    if len(labels) >= 3 and labels[-2] in SECOND_LEVEL_LABELS and len(labels[-1]) == 2:
        return labels[-3:]
    return labels[-2:]


def extract_features(url):
    """Return a dict of numeric lexical features for one URL string."""
    url = str(url).strip()
    has_scheme = "://" in url[:12]
    try:
        parts = urlsplit(url if has_scheme else "http://" + url)
    except ValueError:
        parts = urlsplit("http://invalid")
    lower = url.lower()
    host = (parts.hostname or "").lower().rstrip(".")
    path, query = parts.path or "", parts.query or ""
    n = max(len(url), 1)

    ip = _is_ip(host) if host else 0
    labels = [l for l in host.split(".") if l]
    if ip or not labels:
        reg, sub = [host], []
    else:
        reg = _registered_domain(labels)
        sub = labels[: len(labels) - len(reg)]
    sub_no_www = sub[1:] if sub[:1] == ["www"] else sub
    host_core = host[4:] if host.startswith("www.") else host   # 'www.' is ignored (see Section 3.6)
    reg_str = ".".join(reg)
    reg_name = reg[0] if reg else ""
    outside_domain = ".".join(sub) + " " + path.lower() + " " + query.lower()

    netloc = parts.netloc.rsplit("@", 1)[-1]
    has_port = int(bool(re.search(r":\d+$", netloc)))
    digits = sum(ch.isdigit() for ch in url)
    letters = sum(ch.isalpha() for ch in url)
    tokens = [t for t in _TOKEN_SPLIT.split(url) if t]

    return {
        "url_length": len(url),
        "hostname_length": len(host_core),
        "path_length": len(path),
        "query_length": len(query),
        "longest_token_length": max((len(t) for t in tokens), default=0),
        "num_dots": url.count("."),
        "num_hyphens": url.count("-"),
        "num_underscores": url.count("_"),
        "num_slashes": path.count("/"),
        "num_at": parts.netloc.count("@"),
        "num_question": url.count("?"),
        "num_equals": url.count("="),
        "num_ampersand": url.count("&"),
        "num_percent": url.count("%"),
        "num_digits": digits,
        "digit_ratio": digits / n,
        "letter_ratio": letters / n,
        "special_char_ratio": (n - digits - letters) / n,
        "num_subdomains": len(sub_no_www),
        "tld_length": 0 if ip or not labels else len(labels[-1]),
        "is_ip": ip,
        "has_port": has_port,
        "hostname_hyphens": host.count("-"),
        "hostname_digits": sum(ch.isdigit() for ch in host),
        "has_punycode": int("xn--" in host),
        "is_shortener": int(reg_str in SHORTENERS or host in SHORTENERS),
        "double_slash_in_path": int("//" in path),
        "url_entropy": _entropy(lower),
        "hostname_entropy": _entropy(host_core),
        "suspicious_word_count": sum(w in lower for w in SUSPICIOUS_WORDS),
        "brand_outside_domain": int(any(b in outside_domain and b not in reg_name for b in BRAND_WORDS)),
        "is_https": int(parts.scheme.lower() == "https"),
        "deep_subdomains": int(len(sub_no_www) >= 2),
        "tld_in_subdomain": int(any(label in TLD_TOKENS for label in sub_no_www)),
        "subdomain_length": len(".".join(sub_no_www)),
        "brand_in_host_outside_domain": int(any(b in ".".join(sub) and b not in reg_name for b in BRAND_WORDS)),
        "path_depth": len([seg for seg in path.split("/") if seg]),
        "has_risky_extension": int(path.lower().endswith(RISKY_EXTENSIONS)),
    }


def extract_features_batch(urls):
    """List of URLs -> list of feature dicts (use pandas.DataFrame(...) on the result)."""
    return [extract_features(u) for u in urls]
