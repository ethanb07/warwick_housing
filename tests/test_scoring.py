"""Tests for src.scoring. Run from the project root: python -m pytest"""

import pandas as pd
import pytest

from src.scoring import min_max, normalise, score_areas, transform, weighted_score

DIRECTIONS = {"crime": "lower", "shops": "higher"}


@pytest.fixture
def areas() -> pd.DataFrame:
    # A: safe but no shops; B: middling; C: lots of shops but high crime.
    return pd.DataFrame(
        {"crime": [10.0, 20.0, 30.0], "shops": [0, 5, 10]}, index=["A", "B", "C"]
    )


def test_min_max_scales_to_unit_range():
    result = min_max(pd.Series([2.0, 4.0, 6.0]))
    assert result.tolist() == [0.0, 0.5, 1.0]


def test_min_max_constant_series_is_zero_not_nan():
    assert min_max(pd.Series([3.0, 3.0])).tolist() == [0.0, 0.0]


def test_min_max_rejects_missing_values():
    with pytest.raises(ValueError):
        min_max(pd.Series([1.0, None]))


def test_normalise_flips_lower_is_better(areas):
    result = normalise(areas, DIRECTIONS)
    assert result["crime"].tolist() == [1.0, 0.5, 0.0]  # lowest crime is best
    assert result["shops"].tolist() == [0.0, 0.5, 1.0]


def test_normalise_rejects_bad_direction(areas):
    with pytest.raises(ValueError):
        normalise(areas, {"crime": "down"})


def test_log_transform_reduces_outlier_dominance():
    # One extreme value: without a log the middle area looks almost as good
    # as the best; with it, the middle area sits clearly between the two.
    crime = pd.DataFrame({"crime": [10.0, 100.0, 1000.0]})
    linear = normalise(crime, {"crime": "lower"}, transforms={})
    logged = normalise(crime, {"crime": "lower"}, transforms={"crime": "log"})
    assert linear["crime"][1] > 0.9
    assert 0.3 < logged["crime"][1] < 0.7


def test_log_transform_keeps_order():
    values = pd.Series([5.0, 1.0, 50.0, 0.0])
    assert transform(values, "log").rank().tolist() == values.rank().tolist()


def test_transform_rejects_unknown_kind_and_negative_log():
    with pytest.raises(ValueError):
        transform(pd.Series([1.0]), "sqrt")
    with pytest.raises(ValueError):
        transform(pd.Series([-1.0]), "log")


def test_weights_are_relative(areas):
    norm = normalise(areas, DIRECTIONS)
    pd.testing.assert_series_equal(
        weighted_score(norm, {"crime": 1, "shops": 1}),
        weighted_score(norm, {"crime": 5, "shops": 5}),
    )


def test_single_weight_ranks_by_that_feature(areas):
    scored = score_areas(areas, {"crime": 1, "shops": 0}, DIRECTIONS)
    assert scored.index.tolist() == ["A", "B", "C"]
    assert scored["score"].tolist() == [100.0, 50.0, 0.0]


def test_equal_weights_tie_when_features_trade_off(areas):
    scored = score_areas(areas, {"crime": 1, "shops": 1}, DIRECTIONS)
    assert scored["score"].nunique() == 1
    assert scored["rank"].tolist() == [1, 1, 1]


@pytest.mark.parametrize(
    "weights", [{"crime": -1}, {"crime": 0, "shops": 0}, {"rent": 1}]
)
def test_invalid_weights_raise(areas, weights):
    with pytest.raises((ValueError, KeyError)):
        weighted_score(normalise(areas, DIRECTIONS), weights)


def test_config_makes_distance_more_sensitive_near_campus():
    # With the configured log transform, moving from 1 km to 3 km changes the
    # normalised distance more than moving from 11 km to 13 km.
    from src.config import FEATURE_TRANSFORMS

    dist = pd.DataFrame({"d": [1000.0, 3000.0, 11000.0, 13000.0]})
    norm = normalise(
        dist, {"d": "lower"}, {"d": FEATURE_TRANSFORMS["dist_to_campus_m"]}
    )["d"]
    assert norm[0] - norm[1] > 2 * (norm[2] - norm[3])
