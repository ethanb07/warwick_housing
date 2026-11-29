"""Commute: straight-line distance and walk/cycle time from each LSOA to campus."""

import geopandas as gpd
import networkx as nx
import numpy as np
import osmnx as ox
import pandas as pd

from src.config import (
    CAMPUS_LAT,
    CAMPUS_LON,
    CRS_MAP,
    CRS_METRIC,
    CYCLE_SPEED_KMH,
    NETWORK_BUFFER_M,
    WALK_SPEED_KMH,
)


def campus_point() -> gpd.GeoSeries:
    """Return the campus reference point in the metric CRS (EPSG:27700)."""
    # points_from_xy takes x=longitude, y=latitude, in that order.
    point = gpd.points_from_xy([CAMPUS_LON], [CAMPUS_LAT], crs=CRS_MAP)
    return gpd.GeoSeries(point).to_crs(CRS_METRIC)


def distance_to_campus(lsoas: gpd.GeoDataFrame) -> pd.DataFrame:
    """Return lsoa_code and dist_to_campus_m (centroid to campus, in metres).

    Both geometries are reprojected to British National Grid first: its units
    are metres, whereas distances in EPSG:4326 would be in meaningless degrees.
    Centroids are also only well defined in a projected CRS.
    """
    centroids = lsoas.to_crs(CRS_METRIC).geometry.centroid
    campus = campus_point().iloc[0]
    return pd.DataFrame(
        {
            "lsoa_code": lsoas["lsoa_code"].to_numpy(),
            "dist_to_campus_m": centroids.distance(campus).round(0).to_numpy(),
        }
    )


def minutes_at(metres: pd.Series | np.ndarray, speed_kmh: float) -> np.ndarray:
    """Convert distances in metres to minutes at a constant speed."""
    return np.asarray(metres) / (speed_kmh * 1000 / 60)


def fetch_network(lsoas: gpd.GeoDataFrame, network_type: str) -> nx.MultiDiGraph:
    """Download the OSM street network ("walk" or "bike") covering the study area.

    osmnx caches the raw Overpass responses in cache/, so rebuilding is fast.
    """
    area = lsoas.to_crs(CRS_METRIC).union_all().buffer(NETWORK_BUFFER_M)
    area = gpd.GeoSeries([area], crs=CRS_METRIC).to_crs(CRS_MAP).iloc[0]
    return ox.graph_from_polygon(area, network_type=network_type)


def network_distance_to_campus(
    lsoas: gpd.GeoDataFrame, graph: nx.MultiDiGraph
) -> np.ndarray:
    """Return metres along the network from each LSOA centroid to campus.

    Each centroid (and campus) is snapped to its nearest network node, and the
    straight-line snapping distance is added, so rural LSOAs whose centroid is
    in a field aren't credited with a free walk to the road.
    """
    # Project the graph to British National Grid so snapping distances are metres.
    graph = ox.project_graph(graph, to_crs=CRS_METRIC)
    centroids = lsoas.to_crs(CRS_METRIC).geometry.centroid
    nodes, snap_m = ox.distance.nearest_nodes(
        graph, X=centroids.x, Y=centroids.y, return_dist=True
    )
    campus = campus_point().iloc[0]
    campus_node, campus_snap_m = ox.distance.nearest_nodes(
        graph, X=campus.x, Y=campus.y, return_dist=True
    )

    # One Dijkstra from campus on the reversed graph gives every node's
    # distance *to* campus, respecting one-way streets for cycling.
    lengths = nx.single_source_dijkstra_path_length(
        graph.reverse(copy=False), campus_node, weight="length"
    )
    route_m = np.array([lengths.get(n, np.nan) for n in nodes])
    if np.isnan(route_m).any():
        bad = lsoas.loc[np.isnan(route_m), "lsoa_name"].tolist()
        raise ValueError(f"No network route to campus from {bad[:3]}")
    return route_m + np.asarray(snap_m) + campus_snap_m


def travel_times(lsoas: gpd.GeoDataFrame) -> pd.DataFrame:
    """Return lsoa_code, walk_min and cycle_min to campus along the OSM network."""
    walk_m = network_distance_to_campus(lsoas, fetch_network(lsoas, "walk"))
    cycle_m = network_distance_to_campus(lsoas, fetch_network(lsoas, "bike"))
    return pd.DataFrame(
        {
            "lsoa_code": lsoas["lsoa_code"].to_numpy(),
            "walk_min": minutes_at(walk_m, WALK_SPEED_KMH).round(0),
            "cycle_min": minutes_at(cycle_m, CYCLE_SPEED_KMH).round(0),
        }
    )
