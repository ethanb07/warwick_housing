"""Join all features into one row per LSOA: python -m src.build_dataset"""

import geopandas as gpd
import pandas as pd
import truststore

from src.amenities import count_amenities, fetch_amenities
from src.commute import distance_to_campus, travel_times
from src.config import AREAS_PATH
from src.crime import crime_rate, load_crimes
from src.deprivation import load_deprivation
from src.load_boundaries import load_boundaries
from src.names import load_msoa_names, neighbourhood_names
from src.population import load_population
from src.postcodes import postcode_districts


def build_dataset() -> gpd.GeoDataFrame:
    """Return the study-area LSOAs with one column per feature."""
    lsoas = load_boundaries()

    # Population and deprivation are national tables; keep the study area only.
    population = load_population()
    population = population[population["lsoa_code"].isin(lsoas["lsoa_code"])]
    _check_coverage(lsoas, population, "population")

    deprivation = load_deprivation()
    deprivation = deprivation[deprivation["lsoa_code"].isin(lsoas["lsoa_code"])]
    _check_coverage(lsoas, deprivation, "deprivation")

    crime = crime_rate(load_crimes(), population)
    names = neighbourhood_names(lsoas, load_msoa_names())
    postcodes = postcode_districts(lsoas)
    commute = distance_to_campus(lsoas)
    times = travel_times(lsoas)
    amenities = count_amenities(lsoas, fetch_amenities(lsoas))

    areas = lsoas
    features = (names, postcodes, population, crime, commute, times)
    for feature in (*features, deprivation, amenities):
        areas = areas.merge(feature, on="lsoa_code", how="left")
    assert areas["lsoa_code"].is_unique, "Join produced duplicate LSOAs"
    return areas


def _check_coverage(lsoas: gpd.GeoDataFrame, feature: pd.DataFrame, name: str) -> None:
    """Fail if a feature table is missing LSOAs (e.g. a 2011-boundary file)."""
    missing = set(lsoas["lsoa_code"]) - set(feature["lsoa_code"])
    if missing:
        raise ValueError(
            f"{len(missing)} of {len(lsoas)} LSOAs have no {name} data, "
            f"e.g. {sorted(missing)[:3]}. Check the file uses 2021 LSOAs."
        )


def main() -> None:
    # Verify HTTPS against the operating system's certificate store rather
    # than certifi's bundle, so downloads (osmnx/Overpass) work behind
    # antivirus or corporate proxies that re-sign certificates.
    truststore.inject_into_ssl()
    areas = build_dataset()
    AREAS_PATH.parent.mkdir(parents=True, exist_ok=True)
    areas.to_file(AREAS_PATH, driver="GeoJSON")
    print(f"Wrote {len(areas)} LSOAs to {AREAS_PATH}")


if __name__ == "__main__":
    main()
