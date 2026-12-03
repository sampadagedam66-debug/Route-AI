"""Constraint-based smart itinerary optimization service."""

from __future__ import annotations

import math
from typing import List, Literal, Tuple

from backend.models.schemas import ActivityStop, DayPlan, ItineraryPlan


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two coordinates."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _nearest_neighbor_order(stops: List[ActivityStop]) -> List[ActivityStop]:
    """Order stops spatially using nearest-neighbor when coordinates exist."""
    with_coords = [s for s in stops if s.lat is not None and s.lon is not None]
    without_coords = [s for s in stops if s.lat is None or s.lon is None]
    if len(with_coords) <= 2:
        return stops

    remaining = list(with_coords)
    ordered = [remaining.pop(0)]
    while remaining:
        last = ordered[-1]
        assert last.lat is not None and last.lon is not None
        nearest_idx = min(
            range(len(remaining)),
            key=lambda i: haversine_km(
                last.lat, last.lon, remaining[i].lat or 0.0, remaining[i].lon or 0.0
            ),
        )
        ordered.append(remaining.pop(nearest_idx))

    return ordered + without_coords


def _estimate_day_distance_km(stops: List[ActivityStop]) -> float:
    """Estimate total straight-line distance across a day's stops."""
    coords = [(s.lat, s.lon) for s in stops if s.lat is not None and s.lon is not None]
    if len(coords) < 2:
        return 0.0
    total = 0.0
    for i in range(len(coords) - 1):
        total += haversine_km(coords[i][0], coords[i][1], coords[i + 1][0], coords[i + 1][1])
    return round(total, 1)


def optimize_itinerary(
    plan: ItineraryPlan,
    pace_mode: Literal["Relaxed", "Activity-focused"] = "Relaxed",
) -> Tuple[ItineraryPlan, str]:
    """
    Optimize stop order to minimize backtracking, avoid overcrowding,
    and enforce meal/rest breaks based on pace_mode.
    """
    max_stops = 3 if pace_mode == "Relaxed" else 5
    optimized_days: List[DayPlan] = []
    total_saved_km = 0.0

    for day in plan.days:
        before_km = _estimate_day_distance_km(day.stops)
        ordered_stops = _nearest_neighbor_order(day.stops)

        # Avoid overcrowding
        trimmed = ordered_stops[:max_stops]
        slots = ["Morning", "Afternoon", "Evening"]
        for idx, stop in enumerate(trimmed):
            stop.slot = slots[min(idx, 2)]  # type: ignore[assignment]

        after_km = _estimate_day_distance_km(trimmed)
        if before_km > after_km:
            total_saved_km += round(before_km - after_km, 1)

        meal_note = (
            "12:30 PM – 02:00 PM dedicated local lunch & hydration break."
            if pace_mode == "Relaxed"
            else "12:45 PM – 01:30 PM quick local lunch near your afternoon stop."
        )
        rest_note = (
            "04:00 PM – 05:15 PM café/hotel rest window before evening."
            if pace_mode == "Relaxed"
            else "15–20 min breather between afternoon and evening blocks."
        )

        updated_day = day.model_copy(
            update={
                "stops": trimmed,
                "meal_break_note": day.meal_break_note or meal_note,
                "rest_note": day.rest_note or rest_note,
                "travel_notes": (
                    f"Clustered {len(trimmed)} stops (~{after_km:.1f} km span) "
                    f"for a {pace_mode.lower()} pace."
                ),
            }
        )
        optimized_days.append(updated_day)

    optimized_plan = plan.model_copy(update={"days": optimized_days})
    summary_msg = (
        f"Optimized for {pace_mode} pace (max {max_stops} stops/day, "
        f"meal & rest breaks preserved, ~{total_saved_km:.1f} km backtracking reduced)."
    )
    return optimized_plan, summary_msg
