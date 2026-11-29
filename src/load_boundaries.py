"""Load LSOA 2021 boundaries and filter them to the study area."""

from pathlib import Path

import geopandas as gpd

from src.commute import campus_point
from src.config import (
    BOUNDARIES_PATH,
    CORE_LAS,
    CRS_MAP,
    CRS_METRIC,
    NEIGHBOUR_LAS,
    NEIGHBOUR_RADIUS_M,
)


def load_boundaries(path: Path = BOUNDARIES_PATH) -> gpd.GeoDataFrame:
    """Return study-area LSOAs with columns lsoa_code, lsoa_name, la_name, geometry.

    The study area is every LSOA in CORE_LAS plus NEIGHBOUR_LAS LSOAs whose
    centroid is within NEIGHBOUR_RADIUS_M of campus.

    The ONS file has no local authority code column, so LSOAs are matched on
    their name, which is "<LA name> <3 digits><letter>" (e.g. "Coventry 001A").
    The match is on the exact LA name, so "North Warwickshire 001A" is not
    counted as Warwick.
    """
    gdf = gpd.read_file(path)

    # Split "Coventry 001A" into "Coventry" and "001A"; keep the LA part.
    gdf["la_name"] = gdf["LSOA21NM"].str.rsplit(" ", n=1).str[0]
    gdf = gdf.rename(columns={"LSOA21CD": "lsoa_code", "LSOA21NM": "lsoa_name"})
    gdf = gdf[["lsoa_code", "lsoa_name", "la_name", "geometry"]]

    core = gdf["la_name"].isin(CORE_LAS.values())
    neighbour = gdf["la_name"].isin(NEIGHBOUR_LAS.values())
    # Distances need metres, so measure centroids in British National Grid.
    centroids = gdf[neighbour].to_crs(CRS_METRIC).geometry.centroid
    near = centroids.distance(campus_point().iloc[0]) <= NEIGHBOUR_RADIUS_M
    keep = core | near.reindex(gdf.index, fill_value=False)

    # The download is already WGS84 (EPSG:4326); to_crs is a no-op then, but
    # guarantees the storage CRS if a differently projected file is swapped in.
    return gdf[keep].to_crs(CRS_MAP).reset_index(drop=True)
