

from phishing import services as analyzer
from phishing.reasons import build_reasons

KEYS = {"score", "level", "probability", "reasons", "features", "factors"}


def test_result_shape():
    r = analyzer.analyze_url("https://www.google.com")
    assert set(r) == KEYS
    assert 0 <= r["score"] <= 100
    assert r["level"] in {"Low", "Medium", "High"}
    assert isinstance(r["reasons"], list)
    assert len(r["reasons"]) <= 4
    assert isinstance(r["features"], dict)


def test_level_matches_bands():
    _, meta = analyzer.load_model()
    bands = meta["risk_bands"]
    assert analyzer.level_for(0.0, bands) == "Low"
    assert analyzer.level_for(0.29, bands) == "Low"
    assert analyzer.level_for(0.3, bands) == "Medium"
    assert analyzer.level_for(0.69, bands) == "Medium"
    assert analyzer.level_for(0.7, bands) == "High"
    assert analyzer.level_for(1.0, bands) == "High"
    r = analyzer.analyze_url("http://192.168.0.1/login.php")
    assert r["level"] == analyzer.level_for(r["probability"], bands)


def test_missing_scheme_is_handled():
    # Browsers open a typed address over HTTPS, so a link without a scheme is scored as https://.
    assert analyzer.normalize_url("example.com/a") == "https://example.com/a"
    assert analyzer.normalize_url("https://example.com") == "https://example.com"
    assert analyzer.normalize_url("http://example.com") == "http://example.com"
    r = analyzer.analyze_url("example.com/a")
    assert r["features"]["is_https"] == 1


def test_typed_www_link_is_not_flagged_for_missing_scheme():
    # Before the fix, "www.google.com" became http://www.google.com and scored 100 (High).
    assert analyzer.analyze_url("www.google.com")["level"] == "Low"
    assert analyzer.analyze_url("www.google.com")["score"] == analyzer.analyze_url("https://www.google.com")["score"]


def test_ip_scores_higher_than_google():
    google = analyzer.analyze_url("https://www.google.com")["score"]
    ip = analyzer.analyze_url("http://185.23.44.9/verify/login.php")["score"]
    assert ip > google


def test_shortener_scores_higher_than_google():
    google = analyzer.analyze_url("https://www.google.com")["score"]
    short = analyzer.analyze_url("http://bit.ly/3xYz9Qa")["score"]
    assert short > google


def test_load_model_loads_once_when_called_concurrently(monkeypatch):
    import threading
    import time

    calls = []

    def slow_load():
        calls.append(1)
        time.sleep(0.2)
        return "model", {}

    monkeypatch.setattr(analyzer, "_cache", {})
    monkeypatch.setattr(analyzer, "_load_uncached", slow_load)
    results = []
    threads = [threading.Thread(target=lambda: results.append(analyzer.load_model())) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(calls) == 1
    assert results == [("model", {})] * 5


def test_load_failure_in_background_is_retried(monkeypatch):
    attempts = []

    def flaky_load():
        attempts.append(1)
        if len(attempts) == 1:
            raise OSError("missing")
        return "model", {}

    monkeypatch.setattr(analyzer, "_cache", {})
    monkeypatch.setattr(analyzer, "_load_uncached", flaky_load)
    analyzer._background_load()  # must not raise
    assert analyzer.load_model() == ("model", {})
    assert len(attempts) == 2


def test_start_background_load_starts_once(monkeypatch):
    monkeypatch.setattr(analyzer, "_started", False)
    monkeypatch.setattr(analyzer, "_background_load", lambda: None)
    assert analyzer.start_background_load() is True
    assert analyzer.start_background_load() is False


def test_reasons_only_when_triggered():
    r = analyzer.analyze_url("http://185.23.44.9/verify/login.php")
    text = " ".join(r["reasons"])
    assert "IP address" in text
    clean = analyzer.analyze_url("https://www.google.com")
    assert clean["reasons"] == []


def test_config_d_passes_real_sites_with_subdomains_and_paths():
    # Config C flagged all of these (Medium or High). Config D was built to pass them.
    for url in ("https://mail.google.com/mail/u/0/", "https://docs.python.org/3/library/urllib.parse.html",
                "https://scikit-learn.org/stable/modules/ensemble.html", "https://medium.com/@author/post",
                "https://en.wikipedia.org/wiki/Phishing"):
        assert analyzer.analyze_url(url)["level"] == "Low", url


def test_config_d_still_flags_lookalike_addresses():
    for url in ("https://paypal.com.secure-login-confirm.top/webscr", "login.paypal.com.account-check.example",
                "http://gcash-verify.account-update-secure.xyz/login.php", "http://192.168.1.1/login.php"):
        assert analyzer.analyze_url(url)["level"] == "High", url


def test_feature_fixes_in_version_2():
    f = analyzer.extract_features
    assert f("https://medium.com/@author/post")["num_at"] == 0  # an '@' in a path is normal
    assert f("http://paypal.com@203.0.113.5/login")["num_at"] == 1  # an '@' before the domain hides it
    assert f("https://example.org/page.html")["has_risky_extension"] == 0
    assert f("http://example.org/app.apk")["has_risky_extension"] == 1
    assert f("https://paypal.com.secure-login.top/")["tld_in_subdomain"] == 1
    assert f("https://mail.google.com/")["deep_subdomains"] == 0


def test_lookalike_reason_is_shown():
    text = " ".join(analyzer.analyze_url("https://paypal.com.secure-login-confirm.top/webscr")["reasons"])
    assert "looks like another website's address" in text


def test_explain_false_skips_factors():
    r = analyzer.analyze_url("https://www.google.com", explain=False)
    assert r["factors"] == [] and r["score"] == analyzer.analyze_url("https://www.google.com")["score"]
