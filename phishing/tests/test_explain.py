import pandas as pd
import pytest

from phishing import explain, services


@pytest.mark.parametrize("url", [
    "https://www.google.com",
    "login.paypal.com.account-check.example",
    "http://192.168.1.1/login.php",
])
def test_contributions_add_up_to_the_model_probability(url):
    model, meta = services.load_model()
    features = services.extract_features(services.normalize_url(url))
    row = pd.DataFrame([{k: features[k] for k in meta["selected_features"]}])
    bias, changes = explain.contributions(model, row)
    assert set(changes) == set(meta["selected_features"])
    assert bias + sum(changes.values()) == pytest.approx(model.predict_proba(row)[0, 1], abs=1e-9)


def test_analyze_url_returns_signed_factors_biggest_first():
    result = services.analyze_url("login.paypal.com.account-check.example")
    points = [f["points"] for f in result["factors"]]
    assert points and all(isinstance(p, float) for p in points)
    assert [abs(p) for p in points] == sorted((abs(p) for p in points), reverse=True)
    assert any(p > 0 for p in points)


def test_model_without_trees_gets_no_factors():
    class Plain:
        pass

    row = pd.DataFrame([{"is_https": 1}])
    assert explain.contributions(Plain(), row) is None
    assert explain.top_factors(Plain(), row) == []


def test_unknown_feature_label_falls_back_to_its_name():
    assert explain.label_for("new_feature_x", 3) == ("New feature x", "3")
    assert explain.label_for("is_https", 0) == ("Uses HTTPS", "no")
