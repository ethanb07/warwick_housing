"""Commute v1: straight-line distance from each LSOA to campus."""

import geopandas as gpd
import pandas as pd

from src.config import CAMPUS_LAT, CAMPUS_LON, CRS_MAP, CRS_METRIC


def campus_point() -> gpd.GeoSeries:
    """Return the campus reference point in the metric CRS (EPSG:27700)."""
    # points_from_xy takes x=longitude, y=latitude, in that order.
    point = gpd.points_from_xy([CAMPUS_LON], [CAMPUS_LAT], crs=CRS_MAP)
    return gpd.GeoSeries(point).to_crs(CRS_METRIC)


def distance_to_campus(lsoas: gpd.GeoDataFrame) -> pd.DataFrame:
    """Return lsoa_code and dist_to_campus_m (centroid to campus, in metres).

    Both geometries are reprojected to British National Grid first: its units
    are metres, whereas distances in EPSG:4326 would be in meaningless degrees.
    Centroids are also only well defined in a projected CRS.
    """
    centroids = lsoas.to_crs(CRS_METRIC).geometry.centroid
    campus = campus_point().iloc[0]
    return pd.DataFrame(
        {
            "lsoa_code": lsoas["lsoa_code"].to_numpy(),
            "dist_to_campus_m": centroids.distance(campus).round(0).to_numpy(),
        }
    )
