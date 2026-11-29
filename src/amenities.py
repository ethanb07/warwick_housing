"""Count OpenStreetMap amenities within walking distance of each LSOA."""

from pathlib import Path

import geopandas as gpd
import osmnx as ox
import pandas as pd

from src.config import (
    AMENITIES_CACHE_PATH,
    AMENITY_DEFAULT_CATEGORIES,
    AMENITY_MAX_RADIUS_M,
    AMENITY_RADIUS_M,
    AMENITY_TAGS,
    CRS_MAP,
    CRS_METRIC,
)


def _combined_tags(tags: dict[str, dict[str, str]]) -> dict[str, list[str]]:
    """Merge per-category tags into one Overpass query, e.g. {"amenity": [...]}."""
    combined: dict[str, list[str]] = {}
    for tag in tags.values():
        for key, value in tag.items():
            combined.setdefault(key, []).append(value)
    return combined


def classify_amenities(
    features: gpd.GeoDataFrame, tags: dict[str, dict[str, str]] = AMENITY_TAGS
) -> gpd.GeoDataFrame:
    """Return one point per amenity with a category column.

    OSM maps some amenities as points and others as building outlines, so
    polygons are reduced to centroids (computed in metres, EPSG:27700).
    A feature matching several categories is kept under the first one.
    """
    category = pd.Series(pd.NA, index=features.index, dtype="object")
    for name, tag in tags.items():
        for key, value in tag.items():
            if key in features.columns:
                match = (features[key] == value) & category.isna()
                category[match] = name
    points = features.to_crs(CRS_METRIC).geometry.centroid
    out = gpd.GeoDataFrame({"category": category}, geometry=points, crs=CRS_METRIC)
    return out.dropna(subset=["category"]).to_crs(CRS_MAP).reset_index(drop=True)


def fetch_amenities(
    lsoas: gpd.GeoDataFrame,
    radius_m: float = AMENITY_MAX_RADIUS_M,
    cache_path: Path = AMENITIES_CACHE_PATH,
) -> gpd.GeoDataFrame:
    """Download amenities covering the study area, using a cached copy if present.

    The query area is the study area grown by radius_m, so LSOAs near the
    edge still count amenities just over the border at any radius up to it.
    Parks and other mapped outlines are reduced to their centroid, so a big
    park counts only if its middle is within the radius.
    """
    if cache_path.exists():
        return gpd.read_file(cache_path)
    area = lsoas.to_crs(CRS_METRIC).union_all().buffer(radius_m)
    area = gpd.GeoSeries([area], crs=CRS_METRIC).to_crs(CRS_MAP).iloc[0]
    features = ox.features_from_polygon(area, tags=_combined_tags(AMENITY_TAGS))
    amenities = classify_amenities(features)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    amenities.to_file(cache_path, driver="GeoJSON")
    return amenities


def count_amenities(
    lsoas: gpd.GeoDataFrame,
    amenities: gpd.GeoDataFrame,
    radius_m: float = AMENITY_RADIUS_M,
    categories: list[str] = AMENITY_DEFAULT_CATEGORIES,
) -> pd.DataFrame:
    """Return lsoa_code, n_<category> for each category, and amenity_count.

    Counts are within radius_m of each LSOA centroid rather than inside the
    polygon, so large rural LSOAs aren't favoured just for covering more land.
    """
    # Circles of radius_m metres around each centroid; buffering needs a
    # metric CRS, since a buffer in EPSG:4326 would be in degrees.
    circles = lsoas[["lsoa_code", "geometry"]].to_crs(CRS_METRIC)
    circles["geometry"] = circles.geometry.centroid.buffer(radius_m)

    # Spatial join: one row per (circle, amenity inside it) pair. An amenity
    # near several centroids counts for each of them, which is intended.
    joined = gpd.sjoin(
        amenities.to_crs(CRS_METRIC), circles, predicate="within", how="inner"
    )
    counts = (
        joined.groupby(["lsoa_code", "category"])
        .size()
        .unstack(fill_value=0)
        .reindex(index=lsoas["lsoa_code"], columns=categories, fill_value=0)
        .add_prefix("n_")
    )
    counts["amenity_count"] = counts.sum(axis=1)
    return counts.reset_index()
