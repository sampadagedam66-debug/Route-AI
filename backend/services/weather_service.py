"""Weather-aware travel planning using the Open-Meteo API."""

from __future__ import annotations

import functools
from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Tuple

import requests

from backend.models.schemas import DailyForecast, WeatherReport
from backend.services.map_service import geocode_nominatim
from config.settings import logger

_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

_WMO_LABELS: Dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Light snow",
    73: "Moderate snow",
    75: "Heavy snow",
    80: "Rain showers",
    81: "Moderate showers",
    82: "Violent showers",
    95: "Thunderstorm",
    96: "Thunderstorm with hail",
    99: "Severe thunderstorm",
}


def geocode_city_open_meteo(destination: str) -> Optional[Tuple[str, float, float]]:
    """Resolve destination name to (display_name, lat, lon) using Nominatim first, then Open-Meteo."""
    nom_coords = geocode_nominatim(destination)
    if nom_coords:
        return destination.strip(), nom_coords[0], nom_coords[1]
    try:
        resp = requests.get(
            _GEOCODE_URL,
            params={"name": destination, "count": 10, "language": "en", "format": "json"},
            timeout=10,
        )
        resp.raise_for_status()
        results = resp.json().get("results") or []
        if not results:
            return None
        query_norm = destination.split(",")[0].strip().lower()
        exact_matches = [r for r in results if str(r.get("name", "")).strip().lower() == query_norm]
        pool = exact_matches or results
        top = max(pool, key=lambda r: int(r.get("population") or 0))
        label_parts = [top.get("name", destination), top.get("admin1", ""), top.get("country", "")]
        display = ", ".join(dict.fromkeys(p for p in label_parts if p))
        return display, float(top["latitude"]), float(top["longitude"])
    except Exception as exc:
        logger.warning("Open-Meteo geocoding failed for '%s': %s", destination, type(exc).__name__)
        return None


@functools.lru_cache(maxsize=64)
def _fetch_open_meteo_daily(lat_round: float, lon_round: float, day_key: str) -> Dict[str, Any]:
    """Cached Open-Meteo 7-day forecast fetch keyed by rounded coordinates and date."""
    resp = requests.get(
        _FORECAST_URL,
        params={
            "latitude": lat_round,
            "longitude": lon_round,
            "daily": "weathercode,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "auto",
            "forecast_days": 7,
        },
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json().get("daily") or {}


def fetch_weather_report(
    destination: str,
    departure_date: date,
    return_date: date,
) -> WeatherReport:
    """Fetch 7-day forecast from Open-Meteo or return honest seasonal guidance if >7 days away."""
    geo = geocode_city_open_meteo(destination)
    if not geo:
        return WeatherReport(
            location_name=destination,
            latitude=0.0,
            longitude=0.0,
            source_type="unavailable",
            summary=(
                f"Could not geocode '{destination}' via Open-Meteo right now. "
                "Check live weather forecasts 48 hours before departure."
            ),
            indoor_suggestions=[
                "Local heritage museums and art galleries",
                "Covered markets, cafés, and cultural performances",
            ],
            packing_hints=["Pack versatile layers and a compact umbrella as a precaution."],
        )

    display_name, lat, lon = geo
    today = date.today()
    days_until = (departure_date - today).days

    if days_until > 7:
        month_name = departure_date.strftime("%B")
        return WeatherReport(
            location_name=display_name,
            latitude=lat,
            longitude=lon,
            source_type="seasonal_climate_note",
            summary=(
                f"Your trip starts in {days_until} days ({month_name}). Live Open-Meteo forecasts "
                "cover the next 7 days only — check back within 7 days of departure for real-time temperatures "
                "and rain probabilities."
            ),
            indoor_suggestions=[
                f"Keep 1-2 indoor backups in {display_name} (museums, covered bazaars, cafés) in case of rain or midday heat.",
            ],
            packing_hints=[
                f"Check typical {month_name} conditions for {display_name} before finalizing heavy layers or rain gear.",
                "Include sun protection, comfortable walking shoes, and a light foldable rain shell.",
            ],
        )

    try:
        daily_raw = _fetch_open_meteo_daily(round(lat, 3), round(lon, 3), today.isoformat())
        dates = daily_raw.get("time", [])
        t_min = daily_raw.get("temperature_2m_min", [])
        t_max = daily_raw.get("temperature_2m_max", [])
        rain_probs = daily_raw.get("precipitation_probability_max", [])
        codes = daily_raw.get("weathercode", [])

        forecasts: List[DailyForecast] = []
        warnings: List[str] = []
        packing_hints: List[str] = []
        indoor_suggestions: List[str] = []

        for d_str, lo, hi, prob, code in zip(dates, t_min, t_max, rain_probs, codes):
            prob_int = int(prob or 0)
            code_int = int(code or 0)
            label = _WMO_LABELS.get(code_int, "Variable conditions")
            is_rainy = prob_int >= 50 or code_int in (51, 53, 55, 61, 63, 65, 80, 81, 82, 95, 96, 99)
            forecasts.append(
                DailyForecast(
                    date_str=d_str,
                    temp_min_c=float(lo),
                    temp_max_c=float(hi),
                    precipitation_prob=prob_int,
                    weather_code=code_int,
                    condition_label=label,
                    is_rainy=is_rainy,
                )
            )

        if any(f.is_rainy for f in forecasts):
            warnings.append("Rain expected on one or more forecast days — keep indoor alternatives ready.")
            packing_hints.append("Pack a waterproof jacket/umbrella and quick-dry footwear.")
            indoor_suggestions.extend([
                f"Prioritize museums, galleries, and covered markets in {display_name} during wet hours.",
                "Schedule outdoor viewpoints during morning windows with lower rain probability.",
            ])
        if any(f.temp_max_c >= 36 for f in forecasts):
            warnings.append("High daytime heat (36°C+) forecast — avoid strenuous midday outdoor walks.")
            packing_hints.append("Carry high-SPF sunscreen, sunglasses, breathable cotton, and electrolyte packs.")
            indoor_suggestions.append("Plan indoor café/museum breaks between 12:30 PM and 03:30 PM.")
        if any(f.temp_min_c <= 8 for f in forecasts):
            warnings.append("Cold temperatures (≤8°C) forecast — dress in warm thermal layers.")
            packing_hints.append("Pack thermal innerwear, fleece/down jacket, gloves, and lip balm.")

        if not packing_hints:
            packing_hints.append("Comfortable walking shoes, light layers, and sun protection suit the forecast.")
        if not indoor_suggestions:
            indoor_suggestions.append(f"Weather looks favorable; keep one local café or museum in {display_name} as a relaxed afternoon stop.")

        summary = (
            f"Live 7-day Open-Meteo forecast for {display_name} "
            f"(from {forecasts[0].date_str} to {forecasts[-1].date_str})."
            if forecasts
            else f"Open-Meteo returned no daily rows for {display_name}."
        )

        return WeatherReport(
            location_name=display_name,
            latitude=lat,
            longitude=lon,
            source_type="live_7day_forecast",
            summary=summary,
            daily=forecasts,
            warnings=warnings,
            indoor_suggestions=indoor_suggestions,
            packing_hints=packing_hints,
        )
    except Exception as exc:
        logger.warning("Open-Meteo forecast fetch failed: %s", type(exc).__name__)
        return WeatherReport(
            location_name=display_name,
            latitude=lat,
            longitude=lon,
            source_type="unavailable",
            summary="Live weather service is temporarily unreachable. Please retry in a moment.",
            indoor_suggestions=["Keep a mix of indoor and outdoor stops ready."],
            packing_hints=["Pack adaptable layers and rain protection."],
        )
