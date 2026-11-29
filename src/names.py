"""Readable neighbourhood names for LSOAs, from House of Commons Library MSOA names."""

from pathlib import Path

import pandas as pd

from src.config import MSOA_NAMES_PATH


def load_msoa_names(path: Path = MSOA_NAMES_PATH) -> pd.DataFrame:
    """Return msoa_name (ONS, e.g. "Coventry 042") and neighbourhood columns."""
    # utf-8-sig drops the byte-order mark the file starts with.
    names = pd.read_csv(
        path, encoding="utf-8-sig", usecols=["msoa21nm", "msoa21hclnm"]
    )
    return names.rename(
        columns={"msoa21nm": "msoa_name", "msoa21hclnm": "neighbourhood"}
    )


def neighbourhood_names(lsoas: pd.DataFrame, msoa_names: pd.DataFrame) -> pd.DataFrame:
    """Return lsoa_code and neighbourhood (e.g. "Cannon Park & University").

    An LSOA's ONS name is its MSOA's name plus one letter ("Coventry 042C"
    sits in "Coventry 042"), so the MSOA is found by dropping the last letter.
    Several LSOAs share each neighbourhood name.
    """
    msoa = lsoas["lsoa_name"].str[:-1]
    names = msoa.map(msoa_names.set_index("msoa_name")["neighbourhood"])
    missing = lsoas.loc[names.isna(), "lsoa_name"]
    if not missing.empty:
        raise ValueError(f"No neighbourhood name for {missing.tolist()[:3]}")
    return pd.DataFrame(
        {"lsoa_code": lsoas["lsoa_code"].to_numpy(), "neighbourhood": names.to_numpy()}
    )
