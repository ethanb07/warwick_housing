"""Crime counts and rates per LSOA from police.uk bulk street-crime CSVs."""

from pathlib import Path

import pandas as pd

from src.config import CRIME_DIR

# police.uk street-crime CSV columns. Not yet checked against the downloaded
# files: confirm them after download.
USECOLS = ["Month", "LSOA code", "Crime type"]


def load_crimes(crime_dir: Path = CRIME_DIR) -> pd.DataFrame:
    """Concatenate every *-street.csv under crime_dir (one row per crime).

    The bulk download has one folder per month (e.g. 2025-10/) with one file
    per force, such as 2025-10-west-midlands-street.csv.
    """
    files = sorted(crime_dir.rglob("*-street.csv"))
    if not files:
        raise FileNotFoundError(f"No *-street.csv files under {crime_dir}")
    crimes = pd.concat(
        (pd.read_csv(f, usecols=USECOLS) for f in files), ignore_index=True
    )
    return crimes.rename(
        columns={"Month": "month", "LSOA code": "lsoa_code", "Crime type": "crime_type"}
    )


def crime_rate(crimes: pd.DataFrame, population: pd.DataFrame) -> pd.DataFrame:
    """Return lsoa_code, crime_count and crimes_per_1000 for each LSOA in population.

    Crimes without an LSOA code (location not geocoded) are dropped. An LSOA
    with no recorded crimes gets a count of 0 instead of disappearing.
    """
    counts = crimes.dropna(subset=["lsoa_code"]).groupby("lsoa_code").size()
    out = population[["lsoa_code", "population"]].copy()
    out["crime_count"] = out["lsoa_code"].map(counts).fillna(0).astype(int)
    out["crimes_per_1000"] = (1000 * out["crime_count"] / out["population"]).round(1)
    return out[["lsoa_code", "crime_count", "crimes_per_1000"]]
