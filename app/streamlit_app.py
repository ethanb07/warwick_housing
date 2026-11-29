"""Streamlit app: rank LSOAs around Warwick by user-weighted score.

Run from the project root: streamlit run app/streamlit_app.py

All scoring happens in src.scoring.score_areas and amenity counting in
src.amenities.count_amenities; this file is interface only.
"""

import html
import sys
from pathlib import Path

# Streamlit puts app/ on sys.path, not the project root, so `src` isn't
# importable without this.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import branca.colormap as cm  # noqa: E402
import folium  # noqa: E402
import geopandas as gpd  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
from streamlit_folium import st_folium  # noqa: E402

from src.amenities import count_amenities  # noqa: E402
from src.config import (  # noqa: E402
    AMENITIES_CACHE_PATH,
    AMENITY_DEFAULT_CATEGORIES,
    AMENITY_MAX_RADIUS_M,
    AMENITY_RADIUS_M,
    AMENITY_TAGS,
    AREAS_PATH,
    CAMPUS_LAT,
    CAMPUS_LON,
    CRS_METRIC,
    CYCLE_SPEED_KMH,
    WALK_SPEED_KMH,
)
from src.data_files import ensure_data_files  # noqa: E402
from src.listings import listing_links  # noqa: E402
from src.scoring import score_areas  # noqa: E402

# Commute options: label -> (scored column, column shown in the table, its label)
COMMUTE_MODES = {
    "Cycling time": ("cycle_min", "cycle_min", "Cycle (min)"),
    "Walking time": ("walk_min", "walk_min", "Walk (min)"),
    "Straight-line distance": ("dist_to_campus_m", "dist_km", "Distance (km)"),
}
AMENITY_LABELS = {
    "supermarket": "Supermarkets",
    "convenience": "Convenience shops",
    "pub": "Pubs",
    "bar": "Bars",
    "restaurant": "Restaurants",
    "cafe": "Cafes",
    "takeaway": "Takeaways",
    "gym": "Gyms",
    "park": "Parks",
    "library": "Libraries",
    "bus_stop": "Bus stops",
}
DEFAULT_WEIGHT = 5
MAX_WEIGHT = 10
# Short enough that a phone user can scroll the page past the map.
MAP_HEIGHT = 450

HOW_IT_WORKS = """
Each area gets a 0-1 mark per factor, **relative to the other areas on the
map**: the best area for that factor gets 1, the worst gets 0. Marks are then
averaged using your weights and shown as a score out of 100.

- **Weights are relative.** Safety 10 and amenities 5 means safety counts
  twice as much. Setting a slider to 0 ignores that factor.
- **Crime, distance and travel time use a log scale**, so differences close to
  the best matter more: 5 vs 15 minutes changes the mark much more than 45 vs
  55 minutes, and one extreme city-centre crime rate doesn't flatten the rest.
- **A score is a comparison, not a grade.** 100 means "best here for your
  weights", not "perfect".
"""


DATA_CREDITS = """
- Crime: [police.uk](https://data.police.uk), Open Government Licence (OGL).
- Boundaries and population: Office for National Statistics, OGL. Contains OS
  data © Crown copyright and database right.
- Deprivation: English Indices of Deprivation 2025, MHCLG, OGL.
- Neighbourhood names: House of Commons Library MSOA Names, OGL.
- Amenities, streets and paths: © OpenStreetMap contributors, ODbL.
- Postcode districts: [postcodes.io](https://postcodes.io); contains Royal Mail
  and OS data © Crown copyright and database right.
"""


@st.cache_resource(show_spinner="Fetching data...")
def data_ready() -> None:
    """On a fresh deployment, download the data files once per server process."""
    ensure_data_files()


@st.cache_data
def load_areas() -> gpd.GeoDataFrame:
    """Read the processed dataset once per session (built by src.build_dataset)."""
    return gpd.read_file(AREAS_PATH)


# max_entries bounds memory: there are thousands of radius/category
# combinations, and without a limit every one a visitor tries stays cached.
@st.cache_data(max_entries=64)
def amenity_counts(radius_m: int, categories: tuple[str, ...]) -> pd.Series:
    """Amenity count per LSOA for the chosen radius and categories, by lsoa_code."""
    points = gpd.read_file(AMENITIES_CACHE_PATH)
    counts = count_amenities(load_areas(), points, radius_m, list(categories))
    return counts.set_index("lsoa_code")["amenity_count"]


def weight_slider(label: str, key: str, explanation: str) -> int:
    """A 0-10 weight slider with its explanation shown underneath."""
    weight = st.sidebar.slider(label, 0, MAX_WEIGHT, DEFAULT_WEIGHT, key=key)
    st.sidebar.caption(explanation)
    return weight


def sidebar() -> tuple[dict[str, int], str, int, list[str]]:
    """Draw the sidebar; return weights, commute mode, amenity radius and types."""
    st.sidebar.header("What matters to you?")
    st.sidebar.caption("Drag right to make a factor count more; 0 ignores it.")

    safety = weight_slider(
        "Safety",
        "w_safety",
        "Fewer recorded street crimes per 1,000 residents over the last 12 "
        "months (police.uk). City-centre rates are inflated by visitors.",
    )

    mode = st.sidebar.radio("Commute measured by", list(COMMUTE_MODES), key="mode")
    commute = weight_slider(
        "Short commute",
        "w_commute",
        f"{mode} to central campus. Times follow real OpenStreetMap roads and "
        f"paths at {CYCLE_SPEED_KMH:g} km/h cycling or {WALK_SPEED_KMH:g} km/h "
        "walking; hills and traffic lights are ignored. Buses come later.",
    )

    deprivation = weight_slider(
        "Low deprivation",
        "w_deprivation",
        "Index of Multiple Deprivation 2025: combines income, employment, "
        "health, education, crime, housing and living environment. More "
        "deprived areas are often cheaper to rent.",
    )

    amenities = weight_slider(
        "Amenities nearby",
        "w_amenities",
        "How many of the chosen places are within walking distance of the "
        "area's centre (OpenStreetMap). Choose them under Amenity settings.",
    )
    with st.sidebar.expander("Amenity settings"):
        radius = st.slider(
            "Walking distance (m)",
            200,
            AMENITY_MAX_RADIUS_M,
            AMENITY_RADIUS_M,
            step=100,
            help="800 m is roughly a 10-minute walk.",
        )
        categories = st.multiselect(
            "Places that count",
            list(AMENITY_TAGS),
            default=AMENITY_DEFAULT_CATEGORIES,
            format_func=AMENITY_LABELS.get,
        )

    with st.sidebar.expander("How the score works"):
        st.markdown(HOW_IT_WORKS)
    with st.sidebar.expander("Data sources"):
        st.markdown(DATA_CREDITS)

    weights = {
        "crimes_per_1000": safety,
        COMMUTE_MODES[mode][0]: commute,
        "imd_score": deprivation,
        "amenity_count": amenities,
    }
    return weights, mode, radius, categories


def raw_columns(mode: str) -> dict[str, str]:
    """Raw values shown beside the score, with display labels."""
    _, column, label = COMMUTE_MODES[mode]
    return {
        column: label,
        "crimes_per_1000": "Crimes / 1,000",
        "amenity_count": "Amenities",
        "imd_score": "IMD score",
    }


def score_map(
    scored: gpd.GeoDataFrame, columns: dict[str, str], selected: str | None
) -> folium.Map:
    """Choropleth of score with popups and a campus marker; outline the selection."""
    if selected is None:
        location, zoom = [CAMPUS_LAT, CAMPUS_LON], 11
    else:
        # Centroids are computed in metres (EPSG:27700), then converted back
        # to lat/lon for folium.
        area = scored[scored["lsoa_code"] == selected]
        centre = area.to_crs(CRS_METRIC).geometry.centroid.to_crs(scored.crs).iloc[0]
        location, zoom = [centre.y, centre.x], 14
    # Scroll-wheel zoom off so scrolling the page doesn't get stuck on the map;
    # the +/- buttons and pinch-zoom still work.
    m = folium.Map(location=location, zoom_start=zoom, scrollWheelZoom=False)

    colormap = cm.linear.YlGnBu_09.scale(scored["score"].min(), scored["score"].max())
    colormap.caption = "Score (0-100, higher is better)"

    fields = ["neighbourhood", "lsoa_name", "rank", "score", *columns]
    data = scored[[*fields, "geometry"]].copy()
    # Folium's popup and tooltip insert values as raw HTML, so escape text
    # fields; a stray "<" in source data could otherwise inject markup.
    for col in ("neighbourhood", "lsoa_name"):
        data[col] = data[col].map(html.escape)

    folium.GeoJson(
        data,
        style_function=lambda f: {
            "fillColor": colormap(f["properties"]["score"]),
            "color": "#555",
            "weight": 0.5,
            "fillOpacity": 0.7,
        },
        highlight_function=lambda f: {"weight": 2, "color": "#000"},
        tooltip=folium.GeoJsonTooltip(fields=["neighbourhood"], labels=False),
        popup=folium.GeoJsonPopup(
            fields=fields,
            aliases=["Neighbourhood", "LSOA", "Rank", "Score", *columns.values()],
        ),
    ).add_to(m)

    if selected is not None:
        folium.GeoJson(
            data[data.index.isin(area.index)][["geometry"]],
            style_function=lambda f: {"fill": False, "color": "#d62728", "weight": 4},
        ).add_to(m)

    colormap.add_to(m)
    folium.Marker(
        [CAMPUS_LAT, CAMPUS_LON],
        tooltip="University of Warwick",
        icon=folium.Icon(color="red"),
    ).add_to(m)
    return m


def ranked_table(table: pd.DataFrame, columns: dict[str, str], key: str) -> list[int]:
    """Show the ranked areas; return the positions of any selected rows."""
    # IMD stays out of the table to keep it narrow on phones; it's in the
    # details card and the map popup.
    shown = [c for c in columns if c != "imd_score"]
    event = st.dataframe(
        table[["rank", "neighbourhood", "score", *shown]],
        hide_index=True,
        width="stretch",
        on_select="rerun",
        selection_mode="single-row",
        key=key,
        column_config={
            "rank": st.column_config.NumberColumn("#", width="small"),
            "neighbourhood": "Neighbourhood",
            "score": st.column_config.ProgressColumn(
                "Score", min_value=0, max_value=100, format="%.0f"
            ),
            **{
                col: st.column_config.NumberColumn(columns[col], format="%.0f")
                for col in shown
                if col != "amenity_count"
            },
            "amenity_count": "Amenities",
        },
    )
    return event.selection.rows


def area_card(area: pd.Series, columns: dict[str, str]) -> None:
    """Details of one area, with links to rental listings in its postcode district."""
    with st.container(border=True):
        district = area["postcode_district"]
        st.markdown(
            f"**#{area['rank']} {area['neighbourhood']}** · score {area['score']:.0f}"
        )
        st.caption(f"{area['lsoa_name']} · postcode district {district}")
        values = [f"{label}: **{area[col]:,.0f}**" for col, label in columns.items()]
        st.markdown(" · ".join(values))
        st.caption(f"Rooms and houses to rent in {district}:")
        links = listing_links(district)
        for site_col, (site, url) in zip(st.columns(len(links)), links.items()):
            site_col.link_button(site, url, width="stretch")


def main() -> None:
    st.set_page_config(page_title="Warwick Housing Finder", layout="wide")
    st.title("Warwick Housing Finder")
    st.caption(
        "Ranking neighbourhoods around the University of Warwick for "
        "2nd-year students. Set what matters to you in the sidebar "
        "(the > arrow, top left, on a phone)."
    )

    data_ready()
    weights, mode, radius, categories = sidebar()
    if sum(weights.values()) == 0:
        st.warning("Set at least one weight above zero to rank areas.")
        st.stop()

    areas = load_areas()
    areas["amenity_count"] = (
        areas["lsoa_code"].map(amenity_counts(radius, tuple(categories))).to_numpy()
    )
    scored = score_areas(areas, weights)
    scored["dist_km"] = scored["dist_to_campus_m"] / 1000
    columns = raw_columns(mode)

    # Tabs rather than side-by-side columns, so phones get a full-width map
    # and a full-width list instead of one squeezed under the other.
    map_tab, list_tab = st.tabs(["Map", "Ranked list"])

    # The list is drawn first so the map can outline the selected row.
    with list_tab:
        top_n = st.slider("Areas to show", 5, 50, 15, step=5)
        table = scored.head(top_n)
        # A new key whenever the ranking inputs change clears a stale selection.
        settings = (tuple(weights.items()), radius, tuple(categories), top_n)
        rows = ranked_table(table, columns, key=f"table-{hash(settings)}")
        if rows:
            selected = table.iloc[rows[0]]
            area_card(selected, columns)
            st.caption("This area is outlined in red on the Map tab.")
        else:
            selected = None
            st.caption("Tap a row for details, listings and its place on the map.")

    with map_tab:
        if selected is not None:
            area_card(selected, columns)
        selected_code = None if selected is None else selected["lsoa_code"]
        st_folium(
            score_map(scored, columns, selected_code),
            key="map",
            height=MAP_HEIGHT,
            use_container_width=True,
            # Panning/zooming shouldn't re-run the script.
            returned_objects=[],
        )
        st.caption("Tap an area for details. Scores are relative to the areas shown.")


main()
