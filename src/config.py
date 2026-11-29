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
DEPRIVATION_PATH = (
    RAW_DIR / "File_7_IoD2025_All_Ranks_Scores_Deciles_Population_Denominators.csv"
)
# Not downloaded by hand: amenities.py fetches from OpenStreetMap and caches here
# so repeated builds don't hit the Overpass API again.
AMENITIES_CACHE_PATH = RAW_DIR / "osm_amenities.geojson"

# Outputs
AREAS_PATH = PROCESSED_DIR / "areas.geojson"


# Amenities: OpenStreetMap tags for each category, counted within a walking radius
AMENITY_RADIUS_M = 800  # roughly a 10-minute walk
AMENITY_TAGS = {
    "supermarket": {"shop": "supermarket"},
    "pub": {"amenity": "pub"},
    "gym": {"leisure": "fitness_centre"},
    "takeaway": {"amenity": "fast_food"},
    "cafe": {"amenity": "cafe"},
}

# Scoring: whether a higher raw value is better or worse for a student
FEATURE_DIRECTIONS = {
    "crimes_per_1000": "lower",
    "dist_to_campus_m": "lower",
    "imd_score": "lower",  # IMD score: higher means more deprived
    "amenity_count": "higher",
}

# Optional transform applied before min-max scaling (see scoring.transform).
# Crime is log-scaled because the city centre's rate (inflated by visitors,
# divided by few residents) would otherwise compress every other area.
FEATURE_TRANSFORMS = {
    "crimes_per_1000": "log",
}
