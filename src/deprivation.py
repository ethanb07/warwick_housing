"""Load the English Indices of Deprivation 2025 (File 7) by LSOA."""

from pathlib import Path

import pandas as pd

from src.config import DEPRIVATION_PATH

# Expected File 7 column names. Not yet checked against the downloaded file:
# confirm them after download (load_deprivation raises if they are missing).
CODE_COL = "LSOA code (2021)"
SCORE_COL = "Index of Multiple Deprivation (IMD) Score"
DECILE_COL = (
    "Index of Multiple Deprivation (IMD) Decile "
    "(where 1 is most deprived 10% of LSOAs)"
)


def load_deprivation(path: Path = DEPRIVATION_PATH) -> pd.DataFrame:
    """Return lsoa_code, imd_score and imd_decile for every LSOA in England.

    imd_score is used for scoring because it is continuous; imd_decile
    (1 = most deprived 10% nationally) is kept as an easy-to-read label.
    """
    table = pd.read_csv(path)
    missing = {CODE_COL, SCORE_COL, DECILE_COL} - set(table.columns)
    if missing:
        raise KeyError(f"Missing columns {missing}; found {list(table.columns)}")
    return table[[CODE_COL, SCORE_COL, DECILE_COL]].rename(
        columns={
            CODE_COL: "lsoa_code",
            SCORE_COL: "imd_score",
            DECILE_COL: "imd_decile",
        }
    )
