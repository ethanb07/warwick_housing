"""Load LSOA 2021 boundaries and filter them to the study area."""

from pathlib import Path

import geopandas as gpd

from src.config import BOUNDARIES_PATH, CRS_MAP, LA_CODES


def load_boundaries(path: Path = BOUNDARIES_PATH) -> gpd.GeoDataFrame:
    """Return study-area LSOAs with columns lsoa_code, lsoa_name, la_name, geometry.

    The ONS file has no local authority code column, so LSOAs are matched on
    their name, which is "<LA name> <3 digits><letter>" (e.g. "Coventry 001A").
    The match is on the exact LA name, so "North Warwickshire 001A" is not
    counted as Warwick.
    """
    gdf = gpd.read_file(path)

    # Split "Coventry 001A" into "Coventry" and "001A"; keep the LA part.
    gdf["la_name"] = gdf["LSOA21NM"].str.rsplit(" ", n=1).str[0]
    gdf = gdf[gdf["la_name"].isin(LA_CODES.values())]

    gdf = gdf.rename(columns={"LSOA21CD": "lsoa_code", "LSOA21NM": "lsoa_name"})
    gdf = gdf[["lsoa_code", "lsoa_name", "la_name", "geometry"]]

    # The download is already WGS84 (EPSG:4326); to_crs is a no-op then, but
    # guarantees the storage CRS if a differently projected file is swapped in.
    return gdf.to_crs(CRS_MAP).reset_index(drop=True)
