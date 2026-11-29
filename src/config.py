from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

# Study area: every LSOA in the core local authorities, plus LSOAs in the
# neighbouring authorities whose centroid is within NEIGHBOUR_RADIUS_M of
# campus (e.g. Balsall Common to the west, Ryton and Wolston to the east).
# Matching is on LA name (see load_boundaries); codes are for reference.
CORE_LAS = {
    "E08000026": "Coventry",
    "E07000222": "Warwick",
}
NEIGHBOUR_LAS = {
    "E08000029": "Solihull",
    "E07000220": "Rugby",
    "E07000221": "Stratford-on-Avon",
    "E07000219": "Nuneaton and Bedworth",
}
NEIGHBOUR_RADIUS_M = 12_000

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
# House of Commons Library MSOA names (2021 MSOAs), e.g. "Coventry 042" ->
# "Cannon Park & University": houseofcommonslibrary.github.io/msoanames
MSOA_NAMES_PATH = RAW_DIR / "msoa_names.csv"
# Not downloaded by hand: amenities.py fetches from OpenStreetMap and caches here
# so repeated builds don't hit the Overpass API again. Delete it to re-fetch
# (e.g. after changing AMENITY_TAGS or the study area).
AMENITIES_CACHE_PATH = RAW_DIR / "osm_amenities.geojson"

# Not downloaded by hand: postcodes.py looks up each LSOA's postcode district
# (e.g. "CV4") from postcodes.io and caches the result here.
POSTCODES_CACHE_PATH = RAW_DIR / "lsoa_postcode_districts.csv"
POSTCODES_API_URL = "https://api.postcodes.io/postcodes"
POSTCODE_SEARCH_RADIUS_M = 2000  # postcodes.io maximum; rural LSOAs need it

# Outputs
AREAS_PATH = PROCESSED_DIR / "areas.geojson"


# Amenities: OpenStreetMap tags for each category, counted within a walking radius.
# The app lets users pick the radius (up to AMENITY_MAX_RADIUS_M) and categories.
AMENITY_RADIUS_M = 800  # default, roughly a 10-minute walk
AMENITY_MAX_RADIUS_M = 1600  # amenities are fetched this far beyond the study area
AMENITY_TAGS = {
    "supermarket": {"shop": "supermarket"},
    "convenience": {"shop": "convenience"},
    "pub": {"amenity": "pub"},
    "bar": {"amenity": "bar"},
    "restaurant": {"amenity": "restaurant"},
    "cafe": {"amenity": "cafe"},
    "takeaway": {"amenity": "fast_food"},
    "gym": {"leisure": "fitness_centre"},
    "park": {"leisure": "park"},
    "library": {"amenity": "library"},
    "bus_stop": {"highway": "bus_stop"},
}
# Counted in the processed dataset's amenity_count and ticked by default in the app.
AMENITY_DEFAULT_CATEGORIES = [
    "supermarket",
    "convenience",
    "pub",
    "bar",
    "restaurant",
    "cafe",
    "takeaway",
    "gym",
]

# Commute v1.5: travel time along the OpenStreetMap network (osmnx).
# Flat speeds; hills, junction waits and traffic lights are ignored.
WALK_SPEED_KMH = 4.8
CYCLE_SPEED_KMH = 15.0
# The street network is downloaded this far beyond the study area, so routes
# that briefly leave it (e.g. round the edge of campus) are still found.
NETWORK_BUFFER_M = 2_000

# Scoring: whether a higher raw value is better or worse for a student
FEATURE_DIRECTIONS = {
    "crimes_per_1000": "lower",
    "dist_to_campus_m": "lower",
    "walk_min": "lower",
    "cycle_min": "lower",
    "imd_score": "lower",  # IMD score: higher means more deprived
    "amenity_count": "higher",
}

# Optional transform applied before min-max scaling (see scoring.transform).
# Crime is log-scaled because the city centre's rate (inflated by visitors,
# divided by few residents) would otherwise compress every other area.
# Distance and travel times are log-scaled so differences near campus matter
# more: 1 km vs 3 km is a bigger change to daily life than 11 km vs 13 km.
FEATURE_TRANSFORMS = {
    "crimes_per_1000": "log",
    "dist_to_campus_m": "log",
    "walk_min": "log",
    "cycle_min": "log",
}

# Links out to listings sites, searched by postcode district. Linking only:
# never scrape these sites (it breaks their terms). Formats checked 2026-11-29.
LISTING_URLS = {
    "SpareRoom": (
        "https://www.spareroom.co.uk/flatshare/"
        "?search={district}&flatshare_type=offered"
    ),
    "Rightmove": "https://www.rightmove.co.uk/property-to-rent/{district}.html",
}

# Deployment: the app's two data files are published as assets on a GitHub
# Release, because data is never committed. A deployed app with no local copy
# downloads them on startup (src/data_files.py) and checks each SHA-256, so a
# swapped or corrupted file is refused. After rebuilding the data, publish a
# new release tag and update the tag and hashes here.
DATA_RELEASE_TAG = "data-v1"
DATA_RELEASE_URL = (
    "https://github.com/ethanb07/warwick_housing/releases/download/"
    f"{DATA_RELEASE_TAG}/"
)
DATA_RELEASE_FILES = {
    "areas.geojson": (
        AREAS_PATH,
        "102c279395a5bd191d328577411dea83fefc7ef2b010384689058c9257de8f99",
    ),
    "osm_amenities.geojson": (
        AMENITIES_CACHE_PATH,
        "ab172136c008c3699ed76a2d4c5524717aa9004c3e70cf181eb2f2ad0b06c17a",
    ),
}
