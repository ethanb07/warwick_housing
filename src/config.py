from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

# Local Authority Codes
LA_CODES = {
    "E08000026": "Coventry",
    "E07000222": "Warwick"
}

CAMPUS_LAT = 52.379
CAMPUS_LON = -1.562

CRS_MAP = "EPSG:4326"
CRS_METRIC = "EPSG:27700"

# Input files (downloaded manually into data/raw/, see README)
BOUNDARIES_PATH = RAW_DIR / "LSOA_boundaries.geojson"
POPULATION_PATH = RAW_DIR / "sapelsoabroadage20222024.xlsx"
POPULATION_SHEET = "Mid-2024 LSOA 2021"
CRIME_DIR = RAW_DIR / "crime"  # unzipped police.uk download: one folder per month

# Outputs
AREAS_PATH = PROCESSED_DIR / "areas.geojson"
