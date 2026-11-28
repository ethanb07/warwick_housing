"""Join all features into one row per LSOA: python -m src.build_dataset"""

import geopandas as gpd
import pandas as pd

from src.commute import distance_to_campus
from src.config import AREAS_PATH
from src.crime import crime_rate, load_crimes
from src.load_boundaries import load_boundaries
from src.population import load_population


def build_dataset() -> gpd.GeoDataFrame:
    """Return the study-area LSOAs with population, crime and commute features."""
    lsoas = load_boundaries()

    # Population covers all of England and Wales; keep the study area only.
    population = load_population()
    population = population[population["lsoa_code"].isin(lsoas["lsoa_code"])]
    _check_coverage(lsoas, population, "population")

    crime = crime_rate(load_crimes(), population)
    commute = distance_to_campus(lsoas)

    areas = (
        lsoas.merge(population, on="lsoa_code", how="left")
        .merge(crime, on="lsoa_code", how="left")
        .merge(commute, on="lsoa_code", how="left")
    )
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
    areas = build_dataset()
    AREAS_PATH.parent.mkdir(parents=True, exist_ok=True)
    areas.to_file(AREAS_PATH, driver="GeoJSON")
    print(f"Wrote {len(areas)} LSOAs to {AREAS_PATH}")


if __name__ == "__main__":
    main()
