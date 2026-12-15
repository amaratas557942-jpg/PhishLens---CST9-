"""Which URL features pushed one link's score up or down. No Streamlit dependency.

For a tree ensemble such as the Random Forest, each tree's prediction can be split
exactly into a starting value plus one change per split on the path the URL takes
(the "Saabas" or tree-interpreter method). Averaged over all trees:

    probability = bias + sum(contribution of each feature)

So the bars in the app add up to the real model output. The code reads the feature
list from the model metadata, so a retrained model with other features still works.
Models that are not tree ensembles get no bars (contributions returns None).
"""
import numpy as np

# Short labels and value formats for the deployed features. A feature not listed here
# (for example after retraining) falls back to its column name.
LABELS = {
    "hostname_length": ("Domain length", "{:.0f} characters"),
    "num_subdomains": ("Subdomains", "{:.0f}"),
    "tld_length": ("Domain ending length", "{:.0f} letters"),
    "is_ip": ("IP address instead of a name", "yesno"),
    "has_port": ("Explicit port number", "yesno"),
    "hostname_hyphens": ("Hyphens in the domain", "{:.0f}"),
    "hostname_digits": ("Digits in the domain", "{:.0f}"),
    "has_punycode": ("Look-alike characters", "yesno"),
    "is_shortener": ("Link shortener", "yesno"),
    "hostname_entropy": ("Domain randomness", "{:.2f}"),
    "is_https": ("Uses HTTPS", "yesno"),
    "suspicious_word_count": ("Scam words (login, verify, ...)", "{:.0f}"),
    "brand_outside_domain": ("Brand name outside the real domain", "yesno"),
    "num_at": ("'@' before the domain", "{:.0f}"),
    "double_slash_in_path": ("'//' inside the path", "yesno"),
    "has_risky_extension": ("File that installs or runs (.exe, .apk, ...)", "yesno"),
    # Added in feature extractor version 2 (Config D)
    "deep_subdomains": ("Two or more subdomains", "yesno"),
    "tld_in_subdomain": ("Subdomain looks like another site's address", "yesno"),
    "subdomain_length": ("Subdomain length", "{:.0f} characters"),
    "brand_in_host_outside_domain": ("Brand name on another site's address", "yesno"),
}


def label_for(feature, value):
    """Return (label, value text) for a feature. Only fixed strings and numbers."""
    label, fmt = LABELS.get(feature, (feature.replace("_", " ").capitalize(), "{:g}"))
    if fmt == "yesno":
        return label, "yes" if value else "no"
    return label, fmt.format(float(value))


def _positive_index(model):
    classes = list(getattr(model, "classes_", [0, 1]))
    return classes.index(1) if 1 in classes else len(classes) - 1


def contributions(model, row):
    """Return (bias, {feature: change in probability}) for one row, or None.

    row is a one-row DataFrame with the model's feature columns in order.
    """
    trees = getattr(model, "estimators_", None)
    if not trees or not hasattr(trees[0], "tree_"):
        return None
    X = row.to_numpy(dtype=np.float32)
    pos = _positive_index(model)
    totals = np.zeros(X.shape[1])
    bias = 0.0
    for tree in trees:
        t = tree.tree_
        values = t.value[:, 0, :]
        p = values[:, pos] / values.sum(axis=1)  # share of phishing samples at each node
        path = tree.decision_path(X).indices  # node ids from the root down
        bias += p[path[0]]
        for parent, child in zip(path[:-1], path[1:]):
            totals[t.feature[parent]] += p[child] - p[parent]
    n = len(trees)
    return bias / n, dict(zip(row.columns, totals / n))


def top_factors(model, row, limit=5):
    """The features that moved this link's score the most, biggest first.

    Each item: feature, label, value (text), points (change in the 0-100 score, signed).
    Returns [] when the model cannot be explained this way.
    """
    try:
        found = contributions(model, row)
    except Exception:
        return []
    if found is None:
        return []
    _, changes = found
    ranked = sorted(changes.items(), key=lambda kv: abs(kv[1]), reverse=True)
    factors = []
    for feature, change in ranked[:limit]:
        points = round(float(change) * 100, 1)
        if points == 0:
            continue
        label, value = label_for(feature, row.iloc[0][feature])
        factors.append({"feature": feature, "label": label, "value": value, "points": points})
    return factors
