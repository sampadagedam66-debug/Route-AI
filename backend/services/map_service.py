"""Geocoding and interactive Folium travel map service."""

from __future__ import annotations

import functools
import math
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote_plus

import folium
import requests

from backend.models.schemas import ActivityStop, ItineraryPlan
from config.settings import logger

_NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
_OSRM_URL = "https://router.project-osrm.org/route/v1/driving"
_HEADERS = {"User-Agent": "RouteAI-TravelPlanner/2.0 (educational-project)"}

_DAY_COLORS = [
    "#6ddcff",
    "#38ef7d",
    "#ff9f43",
    "#ff6b81",
    "#a29bfe",
    "#feca57",
    "#54a0ff",
]


@functools.lru_cache(maxsize=256)
def _geocode_nominatim_cached(normalized_query: str) -> Optional[Tuple[float, float]]:
    """Cached Nominatim lookup to respect public rate limits and speed up reruns."""
    try:
        resp = requests.get(
            _NOMINATIM_URL,
            params={"q": normalized_query, "format": "json", "limit": 1},
            headers=_HEADERS,
            timeout=6,
        )
        resp.raise_for_status()
        items = resp.json()
        if items:
            return float(items[0]["lat"]), float(items[0]["lon"])
    except Exception as exc:
        logger.debug("Nominatim lookup failed for '%s': %s", normalized_query, type(exc).__name__)
    return None


def geocode_nominatim(query: str) -> Optional[Tuple[float, float]]:
    """Geocode a place name using OpenStreetMap Nominatim (cached)."""
    cleaned = " ".join((query or "").strip().lower().split())
    if not cleaned:
        return None
    return _geocode_nominatim_cached(cleaned)


def enrich_itinerary_coordinates(
    plan: ItineraryPlan,
    destination: str,
    max_geocodes: int = 12,
) -> Tuple[Tuple[float, float], int]:
    """Geocode destination center and up to max_geocodes stops; return (center_latlon, geocoded_count)."""
    center = geocode_nominatim(destination) or (20.5937, 78.9629)
    geocoded_count = 0

    for day in plan.days:
        for idx, stop in enumerate(day.stops):
            if stop.lat is not None and stop.lon is not None:
                continue
            if geocoded_count < max_geocodes:
                query = f"{stop.title}, {destination}"
                coords = geocode_nominatim(query)
                if not coords and stop.area:
                    coords = geocode_nominatim(f"{stop.area}, {destination}")
                if coords:
                    stop.lat, stop.lon = coords
                    stop.coord_source = "geocoded"
                    geocoded_count += 1
                    continue

            # Deterministic local offset around center if geocoding limit reached or place not found
            angle = (day.day_number * 1.1 + idx * 0.85)
            radius = 0.012 + (idx * 0.005)
            stop.lat = round(center[0] + radius * math.cos(angle), 5)
            stop.lon = round(center[1] + radius * math.sin(angle), 5)
            stop.coord_source = "estimated"

    return center, geocoded_count


def build_google_maps_directions_url(origin: str, destination: str) -> str:
    """Build an external Google Maps directions link for turn-by-turn navigation."""
    return (
        "https://www.google.com/maps/dir/?api=1"
        f"&origin={quote_plus(origin)}&destination={quote_plus(destination)}"
    )


def fetch_osrm_road_route(
    points: List[List[float]],
) -> Optional[Tuple[List[List[float]], float, float]]:
    """
    Fetch real road geometry, distance (km), and drive duration (min) from OSRM.
    Returns None if OSRM is unreachable or cannot route between the points.
    """
    if len(points) < 2:
        return None
    try:
        # OSRM expects lon,lat pairs separated by semicolons
        coord_str = ";".join(f"{lon:.5f},{lat:.5f}" for lat, lon in points[:12])
        resp = requests.get(
            f"{_OSRM_URL}/{coord_str}",
            params={"overview": "full", "geometries": "geojson"},
            headers=_HEADERS,
            timeout=6,
        )
        resp.raise_for_status()
        data = resp.json()
        routes = data.get("routes") or []
        if not routes:
            return None
        route = routes[0]
        raw_coords = route.get("geometry", {}).get("coordinates") or []
        latlon_coords = [[float(lat), float(lon)] for lon, lat in raw_coords]
        dist_km = round(float(route.get("distance", 0.0)) / 1000.0, 1)
        dur_min = round(float(route.get("duration", 0.0)) / 60.0, 0)
        return latlon_coords, dist_km, dur_min
    except Exception as exc:
        logger.debug("OSRM routing unavailable: %s", type(exc).__name__)
        return None


def build_interactive_map(
    plan: ItineraryPlan,
    destination: str,
    center: Tuple[float, float],
    selected_day: Optional[int] = None,
) -> Tuple[folium.Map, str]:
    """Build a dark-themed interactive Folium map with OSRM road routing (or straight-line fallback)."""
    travel_map = folium.Map(
        location=list(center),
        zoom_start=12,
        tiles="CartoDB dark_matter",
        control_scale=True,
    )
    folium.TileLayer("OpenStreetMap", name="OpenStreetMap Standard").add_to(travel_map)

    # Destination center pin
    folium.Marker(
        location=list(center),
        popup=folium.Popup(f"<b>{destination}</b><br/>Destination Center", max_width=240),
        tooltip=f"{destination} (Center)",
        icon=folium.Icon(color="darkblue", icon="info-sign"),
    ).add_to(travel_map)

    sequence_points: List[List[float]] = []
    stop_counter = 0

    for day in plan.days:
        if selected_day and day.day_number != selected_day:
            continue
        day_color = _DAY_COLORS[(day.day_number - 1) % len(_DAY_COLORS)]

        for stop in day.stops:
            if stop.lat is None or stop.lon is None:
                continue
            stop_counter += 1
            sequence_points.append([stop.lat, stop.lon])

            coord_badge = (
                "OpenStreetMap Geocoded"
                if stop.coord_source == "geocoded"
                else "Approximate Area Pin"
            )
            dir_url = build_google_maps_directions_url(destination, f"{stop.title}, {destination}")

            popup_html = f"""
            <div style="font-family: sans-serif; min-width: 210px; color: #111;">
                <div style="font-size: 12px; font-weight: 700; color: #0b6fa4;">
                    Stop #{stop_counter} · Day {day.day_number} ({stop.slot})
                </div>
                <div style="font-size: 14px; font-weight: 700; margin: 4px 0;">
                    {stop.title}
                </div>
                <div style="font-size: 12px; color: #444; margin-bottom: 6px;">
                    {stop.description or stop.area}
                </div>
                <div style="font-size: 11px; color: #666;">
                    Area: {stop.area or destination}<br/>
                    Duration: ~{stop.estimated_duration_hours:.1f} hrs · Pin: {coord_badge}
                </div>
                <div style="margin-top: 8px;">
                    <a href="{dir_url}" target="_blank" rel="noopener noreferrer"
                       style="color: #0b6fa4; font-weight: 600; text-decoration: none;">
                        Open Directions in Google Maps ↗
                    </a>
                </div>
            </div>
            """

            folium.CircleMarker(
                location=[stop.lat, stop.lon],
                radius=10,
                color="#ffffff",
                weight=2,
                fill=True,
                fill_color=day_color,
                fill_opacity=0.92,
                popup=folium.Popup(popup_html, max_width=280),
                tooltip=f"#{stop_counter} Day {day.day_number}: {stop.title}",
            ).add_to(travel_map)

    route_note = "No multi-stop route to display."
    if len(sequence_points) >= 2:
        osrm_result = fetch_osrm_road_route(sequence_points)
        if osrm_result:
            road_coords, dist_km, dur_min = osrm_result
            folium.PolyLine(
                locations=road_coords,
                color="#6ddcff",
                weight=4,
                opacity=0.88,
                tooltip=f"OSRM Road Route (~{dist_km} km, ~{int(dur_min)} min drive)",
            ).add_to(travel_map)
            route_note = f"OSRM Road Route active: ~{dist_km} km total (~{int(dur_min)} mins driving estimate)."
        else:
            folium.PolyLine(
                locations=sequence_points,
                color="#6ddcff",
                weight=3,
                opacity=0.8,
                dash_array="6, 6",
                tooltip="Planned stop sequence (straight-line fallback; OSRM road route unavailable)",
            ).add_to(travel_map)
            route_note = "Showing planned stop sequence (straight-line fallback)."

    folium.LayerControl().add_to(travel_map)

    # Floating map legend (bottom-right to avoid overlapping bottom-left scale bar)
    legend_html = """
    <div style="
        position: fixed; bottom: 20px; right: 16px; z-index: 9999;
        background: rgba(8, 20, 36, 0.88); color: #f5f7fa;
        padding: 10px 14px; border-radius: 12px;
        border: 1px solid rgba(109, 220, 255, 0.35);
        font-family: sans-serif; font-size: 12px; line-height: 1.5;
        box-shadow: 0 8px 24px rgba(0,0,0,0.4);
    ">
        <div style="font-weight: 700; color: #8ee9ff; margin-bottom: 4px;">Route AI Map Legend</div>
        <div>● Colored circles: Itinerary stops (by day)</div>
        <div>━ Solid/Dashed line: OSRM road route / stop sequence</div>
        <div style="color: #9db0c4; font-size: 11px; margin-top: 4px;">
            Click any stop for details &amp; Google Maps directions.
        </div>
    </div>
    """
    travel_map.get_root().html.add_child(folium.Element(legend_html))
    return travel_map, route_note
