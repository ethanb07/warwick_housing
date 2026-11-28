"""Load ONS mid-year population estimates by LSOA (2021 boundaries)."""

from pathlib import Path

import pandas as pd

from src.config import POPULATION_PATH, POPULATION_SHEET

# Expected ONS column names. Not yet checked against the downloaded file:
# confirm them after download (load_population raises if they are missing).
CODE_COL = "LSOA 2021 Code"
TOTAL_COL = "Total"


def _find_header_row(raw: pd.DataFrame, marker: str) -> int:
    """Return the index of the first row that contains `marker`.

    ONS spreadsheets put a few title/notes rows above the real header, and
    their number varies between releases, so search rather than hard-code it.
    """
    for i, row in raw.iterrows():
        if (row.astype(str).str.strip() == marker).any():
            return int(i)
    raise ValueError(f"No header row containing {marker!r} found in sheet.")


def tidy_population(table: pd.DataFrame) -> pd.DataFrame:
    """Reduce an ONS table to columns lsoa_code and population."""
    missing = {CODE_COL, TOTAL_COL} - set(table.columns)
    if missing:
        raise KeyError(f"Missing columns {missing}; found {list(table.columns)}")
    out = table[[CODE_COL, TOTAL_COL]].rename(
        columns={CODE_COL: "lsoa_code", TOTAL_COL: "population"}
    )
    out = out.dropna(subset=["lsoa_code"])
    out["population"] = out["population"].astype(int)
    return out.reset_index(drop=True)


def load_population(
    path: Path = POPULATION_PATH, sheet: str = POPULATION_SHEET
) -> pd.DataFrame:
    """Return lsoa_code and population for every LSOA in England and Wales."""
    raw = pd.read_excel(path, sheet_name=sheet, header=None)
    header = _find_header_row(raw, CODE_COL)
    table = raw.iloc[header + 1 :].set_axis(raw.iloc[header].str.strip(), axis=1)
    return tidy_population(table)
