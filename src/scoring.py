"""Min-max normalisation and weighted scoring of LSOA features."""

import numpy as np
import pandas as pd

from src.config import FEATURE_DIRECTIONS, FEATURE_TRANSFORMS


def transform(values: pd.Series, kind: str | None) -> pd.Series:
    """Apply an optional transform before normalising: None or "log".

    "log" uses log(1 + x), so 0 stays 0. It compresses extreme values: a
    city-centre crime rate 10x the median no longer squashes every other
    area into the top tenth of the 0-1 range. The order of areas is unchanged.
    """
    if kind is None:
        return values
    if kind == "log":
        if (values < 0).any():
            raise ValueError(f"Log transform needs non-negative {values.name!r}")
        return np.log1p(values)
    raise ValueError(f"Unknown transform {kind!r}; use None or 'log'")


def min_max(values: pd.Series) -> pd.Series:
    """Rescale values to 0-1. A constant series maps to all zeros."""
    if values.isna().any():
        raise ValueError(f"{values.name!r} has missing values; fix before scoring")
    spread = values.max() - values.min()
    if spread == 0:
        # No variation, so the feature can't separate areas; zeros keep it neutral.
        return pd.Series(0.0, index=values.index, name=values.name)
    return (values - values.min()) / spread


def normalise(
    features: pd.DataFrame,
    directions: dict[str, str] = FEATURE_DIRECTIONS,
    transforms: dict[str, str] = FEATURE_TRANSFORMS,
) -> pd.DataFrame:
    """Return one 0-1 column per feature, where 1 is always best for a student.

    Each feature is transformed (if listed in transforms), min-max scaled,
    and flipped with 1 - x where lower is better (e.g. crime).
    """
    out = pd.DataFrame(index=features.index)
    for col, direction in directions.items():
        if direction not in ("higher", "lower"):
            raise ValueError(f"Direction for {col!r} must be 'higher' or 'lower'")
        scaled = min_max(transform(features[col], transforms.get(col)))
        out[col] = scaled if direction == "higher" else 1 - scaled
    return out


def weighted_score(normalised: pd.DataFrame, weights: dict[str, float]) -> pd.Series:
    """Combine normalised features into a 0-100 score using relative weights.

    Weights are relative: {"a": 2, "b": 1} means a counts twice as much as b.
    Features left out of weights are ignored.
    """
    unknown = set(weights) - set(normalised.columns)
    if unknown:
        raise KeyError(f"Weights for unknown features: {sorted(unknown)}")
    w = pd.Series(weights, dtype=float)
    if (w < 0).any():
        raise ValueError("Weights must not be negative")
    if w.sum() == 0:
        raise ValueError("At least one weight must be positive")
    w = w / w.sum()
    return (normalised[w.index] * w).sum(axis=1) * 100


def score_areas(
    areas: pd.DataFrame,
    weights: dict[str, float],
    directions: dict[str, str] = FEATURE_DIRECTIONS,
    transforms: dict[str, str] = FEATURE_TRANSFORMS,
) -> pd.DataFrame:
    """Return a copy of areas with score (0-100) and rank (1 = best) columns."""
    scored = areas.copy()
    normalised = normalise(areas, directions, transforms)
    scored["score"] = weighted_score(normalised, weights).round(1)
    scored["rank"] = scored["score"].rank(ascending=False, method="min").astype(int)
    return scored.sort_values("rank")
