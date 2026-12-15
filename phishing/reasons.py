"""Plain-language reasons for a link warning. No Streamlit dependency.

Works with feature extractor version 2 (Config D) and, for older models, version 1:
features that a version 1 file does not have are skipped.
"""


def build_reasons(f):
    """Plain-language reasons, only for rules that are triggered."""
    reasons = []
    if f["is_ip"]:
        reasons.append("The link uses an IP address instead of a website name.")
    if f["has_punycode"]:
        reasons.append("The domain uses look-alike characters (punycode).")
    if f.get("tld_in_subdomain"):
        reasons.append("Part of the address looks like another website's address (like paypal.com.something).")
    if f["is_shortener"]:
        reasons.append("The link is shortened, so the real destination is hidden.")
    if f.get("brand_in_host_outside_domain", f["brand_outside_domain"]):
        reasons.append("A well-known brand name is used on a website that is not the brand's own.")
    if f["suspicious_word_count"] > 0:
        reasons.append("The link has words often used in scams (like login or verify).")
    if f["num_subdomains"] >= 3:
        reasons.append("The link has many subdomains.")
    if not f["is_https"]:
        reasons.append("The link does not use HTTPS.")
    if f["has_risky_extension"]:
        reasons.append("The link points to a file that installs or runs something (like .exe or .apk).")
    if f["num_at"] > 0:
        reasons.append("The link has an '@' before the website name, which can hide the real address.")
    if f["hostname_digits"] >= 4 or f["hostname_hyphens"] >= 3:
        reasons.append("The domain name has many digits or hyphens.")
    return reasons[:4]
