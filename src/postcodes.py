"""Postcode district (e.g. "CV4") for each LSOA, via postcodes.io reverse geocoding."""

from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests

from src.config import (
    CRS_MAP,
    CRS_METRIC,
    POSTCODE_SEARCH_RADIUS_M,
    POSTCODES_API_URL,
    POSTCODES_CACHE_PATH,
)

BATCH_SIZE = 100  # postcodes.io accepts at most 100 points per bulk request


def representative_points(lsoas: gpd.GeoDataFrame) -> gpd.GeoSeries:
    """One lat/lon point guaranteed to lie inside each LSOA.

    A centroid can fall outside an oddly shaped polygon (and so in another
    postcode district); representative_point never does. Computed in metres,
    then returned in EPSG:4326 because postcodes.io takes lat/lon.
    """
    return lsoas.to_crs(CRS_METRIC).representative_point().to_crs(CRS_MAP)


def _lookup(points: gpd.GeoSeries) -> list[str | None]:
    """Nearest postcode district for each point (None if none within the radius)."""
    districts: list[str | None] = []
    for start in range(0, len(points), BATCH_SIZE):
        batch = points.iloc[start : start + BATCH_SIZE]
        payload = {
            "geolocations": [
                {
                    "longitude": p.x,
                    "latitude": p.y,
                    "limit": 1,
                    "radius": POSTCODE_SEARCH_RADIUS_M,
                }
                for p in batch
            ]
        }
        response = requests.post(POSTCODES_API_URL, json=payload, timeout=60)
        response.raise_for_status()
        for item in response.json()["result"]:
            found = item["result"]
            districts.append(found[0]["outcode"] if found else None)
    return districts


def postcode_districts(
    lsoas: gpd.GeoDataFrame, cache_path: Path = POSTCODES_CACHE_PATH
) -> pd.DataFrame:
    """Return lsoa_code and postcode_district, using a cached copy if complete."""
    if cache_path.exists():
        cached = pd.read_csv(cache_path)
        if set(lsoas["lsoa_code"]) <= set(cached["lsoa_code"]):
            return cached[cached["lsoa_code"].isin(lsoas["lsoa_code"])]
    result = pd.DataFrame(
        {
            "lsoa_code": lsoas["lsoa_code"].to_numpy(),
            "postcode_district": _lookup(representative_points(lsoas)),
        }
    )
    missing = result.loc[result["postcode_district"].isna(), "lsoa_code"]
    if not missing.empty:
        raise ValueError(f"No postcode near {missing.tolist()[:3]}")
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(cache_path, index=False)
    return result
