"""Local JSON persistence for saved trips (survives browser refresh)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from backend.models.schemas import BudgetBreakdown, ItineraryPlan, TripRequest, WeatherReport
from config.settings import BASE_DIR, SAVED_TRIPS_PATH, logger

USER_PROFILE_PATH = BASE_DIR / "data" / "user_profile.json"
SAVED_PLACES_PATH = BASE_DIR / "data" / "saved_places.json"


def load_saved_trips(path: Path = SAVED_TRIPS_PATH) -> List[Dict[str, Any]]:
    """Load saved trips from disk; returns an empty list if missing or invalid."""
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        entries: List[Dict[str, Any]] = []
        for item in raw:
            entries.append(
                {
                    "request": TripRequest.model_validate(item["request"]),
                    "plan": ItineraryPlan.model_validate(item["plan"]),
                    "budget": BudgetBreakdown.model_validate(item["budget"]),
                    "weather": WeatherReport.model_validate(item["weather"]) if item.get("weather") else None,
                    "map_center": tuple(item["map_center"]) if item.get("map_center") else None,
                }
            )
        return entries
    except Exception as exc:
        logger.warning("Could not load saved trips from disk: %s", type(exc).__name__)
        return []


def save_trips_to_disk(entries: List[Dict[str, Any]], path: Path = SAVED_TRIPS_PATH) -> None:
    """Persist saved trips to local JSON."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        serializable = []
        for entry in entries:
            serializable.append(
                {
                    "request": entry["request"].model_dump(mode="json"),
                    "plan": entry["plan"].model_dump(mode="json"),
                    "budget": entry["budget"].model_dump(mode="json"),
                    "weather": entry["weather"].model_dump(mode="json") if entry.get("weather") else None,
                    "map_center": list(entry["map_center"]) if entry.get("map_center") else None,
                }
            )
        path.write_text(json.dumps(serializable, indent=2), encoding="utf-8")
    except Exception as exc:
        logger.warning("Could not write saved trips to disk: %s", type(exc).__name__)


def export_trips_json(entries: List[Dict[str, Any]]) -> str:
    """Serialize saved trips into a downloadable JSON string."""
    serializable = [
        {
            "request": e["request"].model_dump(mode="json"),
            "plan": e["plan"].model_dump(mode="json"),
            "budget": e["budget"].model_dump(mode="json"),
            "weather": e["weather"].model_dump(mode="json") if e.get("weather") else None,
            "map_center": list(e["map_center"]) if e.get("map_center") else None,
        }
        for e in entries
    ]
    return json.dumps(serializable, indent=2)


def import_trips_json(raw_json: str) -> List[Dict[str, Any]]:
    """Parse uploaded JSON string into validated trip entries."""
    raw = json.loads(raw_json)
    if not isinstance(raw, list):
        raise ValueError("JSON must contain a list of saved trips.")
    entries: List[Dict[str, Any]] = []
    for item in raw:
        entries.append(
            {
                "request": TripRequest.model_validate(item["request"]),
                "plan": ItineraryPlan.model_validate(item["plan"]),
                "budget": BudgetBreakdown.model_validate(item["budget"]),
                "weather": WeatherReport.model_validate(item["weather"]) if item.get("weather") else None,
                "map_center": tuple(item["map_center"]) if item.get("map_center") else None,
            }
        )
    return entries


def load_json_state(path: Path, default: Any) -> Any:
    """Load arbitrary JSON state (profile or saved places) safely."""
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json_state(path: Path, data: Any) -> None:
    """Persist arbitrary JSON state safely."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception as exc:
        logger.warning("Could not write JSON state %s: %s", path.name, type(exc).__name__)
