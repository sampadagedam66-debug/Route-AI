"""Core itinerary orchestration: generation, refinement, day regeneration, and comparisons."""

from __future__ import annotations

from datetime import timedelta
from typing import List, Optional

from backend.models.schemas import (
    DayPlan,
    ItineraryPlan,
    PlanComparisonItem,
    TripRequest,
    WeatherReport,
)
from backend.services.gemini_service import generate_structured, is_api_key_configured
from backend.utils.text_utils import build_demo_itinerary, format_inr


def _build_generation_prompt(
    req: TripRequest,
    weather: Optional[WeatherReport] = None,
) -> str:
    """Build a detailed structured prompt for Gemini itinerary generation."""
    interests_str = ", ".join(req.interests) if req.interests else "General exploration"
    weather_note = "No live weather data available."
    if weather:
        weather_note = f"{weather.summary} Warnings: {'; '.join(weather.warnings) or 'None'}."

    date_list = [
        f"Day {i + 1}: {(req.departure_date + timedelta(days=i)).strftime('%a, %d %b %Y')}"
        for i in range(req.duration_days)
    ]

    return f"""
You are Route AI, an expert practical travel planner.
Generate a structured JSON travel plan matching the exact schema.

Trip Parameters:
- Starting City: {req.starting_city}
- Destination: {req.destination}
- Dates: {req.departure_date.isoformat()} to {req.return_date.isoformat()} ({req.duration_days} days)
- Day labels: {', '.join(date_list)}
- Travelers: {req.traveler_count} traveler(s) ({req.group_type})
- Budget Tier: {req.budget_tier}
- Total Planned Budget: {format_inr(req.total_budget_inr)} (INR)
- Travel Style: {req.travel_style}
- Pace Mode: {req.pace_mode}
- Interests: {interests_str}
- Accommodation Preference: {req.accommodation}
- Local Transport Preference: {req.transport}
- Weather Context: {weather_note}

Strict Grounding & Quality Rules:
1. Return EXACTLY {req.duration_days} DayPlan items in `days`, numbered 1..{req.duration_days}, with the exact `date_label` above.
2. Each DayPlan must include 2 to 4 realistic `stops` grouped geographically in the same area to minimize travel time.
3. Include realistic `meal_break_note` and `rest_note` in every day.
4. For `Relaxed` pace, keep days lighter (2-3 stops); for `Activity-focused`, include 3-4 stops.
5. Never claim live hotel availability, live ticket prices, or live transit schedules. Label all costs as approximate planning estimates in INR.
6. Include practical `how_to_reach` entries (3 concise bullets for Flight, Train, and Road/Bus from {req.starting_city} to {req.destination} with typical duration ranges; never invent live fares or schedules).
7. Include practical `packing_list` categories: Documents & Essentials, Clothing, Toiletries, Electronics, Destination-Specific.
8. Include 2-3 `alternative_destinations` that fit a similar vibe and budget.
9. Keep `is_demo` set to false.
"""


def generate_itinerary(
    req: TripRequest,
    weather: Optional[WeatherReport] = None,
) -> ItineraryPlan:
    """Generate a full structured itinerary using Gemini, or Demo Preview if no API key."""
    if not is_api_key_configured():
        return build_demo_itinerary(req)

    prompt = _build_generation_prompt(req, weather)
    plan = generate_structured(prompt=prompt, schema=ItineraryPlan, temperature=0.55)
    plan.is_demo = False
    return plan


def refine_itinerary(
    current_plan: ItineraryPlan,
    req: TripRequest,
    tweak_request: str,
) -> ItineraryPlan:
    """Refine the full itinerary while preserving original trip constraints."""
    if not is_api_key_configured():
        updated = current_plan.model_copy(deep=True)
        updated.important_notes.append(f"Demo note: Requested refinement '{tweak_request}' requires GEMINI_API_KEY.")
        return updated

    prompt = f"""
You are Route AI. Update the existing JSON itinerary based on the traveler's request.
Preserve all original trip constraints unless the request explicitly changes them:
- Starting City: {req.starting_city}
- Destination: {req.destination}
- Duration: {req.duration_days} days ({req.departure_date} to {req.return_date})
- Travelers: {req.traveler_count} ({req.group_type})
- Total Budget: {format_inr(req.total_budget_inr)} ({req.budget_tier})
- Style & Pace: {req.travel_style}, {req.pace_mode}
- Accommodation: {req.accommodation} | Transport: {req.transport}

Traveler's Refinement Request:
{tweak_request}

Current Itinerary JSON:
{current_plan.model_dump_json()}

Return the complete updated ItineraryPlan JSON keeping unaffected days intact.
"""
    updated = generate_structured(prompt=prompt, schema=ItineraryPlan, temperature=0.5)
    updated.is_demo = False
    return updated


def regenerate_single_day(
    current_plan: ItineraryPlan,
    req: TripRequest,
    day_number: int,
    custom_instruction: str = "",
) -> DayPlan:
    """Regenerate a single DayPlan while preserving neighboring days and avoiding duplicates."""
    target_day = next((d for d in current_plan.days if d.day_number == day_number), None)
    date_label = target_day.date_label if target_day else f"Day {day_number}"

    other_stops = [
        stop.title
        for d in current_plan.days
        if d.day_number != day_number
        for stop in d.stops
    ]

    if not is_api_key_configured():
        return DayPlan(
            day_number=day_number,
            date_label=date_label,
            theme=f"Day {day_number}: Refreshed {req.destination} Alternative (Demo)",
            location_area=f"Alternative Quarter, {req.destination}",
            morning=f"Morning heritage & café walk in {req.destination} ({custom_instruction or 'fresh pace'}).",
            afternoon="Relaxed local lunch and artisan market visit.",
            evening="Sunset viewpoint and dinner at a neighborhood spot.",
            stops=target_day.stops if target_day else [],
            estimated_day_cost_inr=target_day.estimated_day_cost_inr if target_day else int(req.total_budget_inr / req.duration_days),
            travel_notes="Demo regeneration preview — add GEMINI_API_KEY for live AI day swaps.",
            meal_break_note="12:30 PM - 01:45 PM lunch break.",
            rest_note="04:30 PM - 05:30 PM rest break.",
            tips="Demo preview day.",
        )

    per_day_budget = int(req.total_budget_inr / req.duration_days)
    prompt = f"""
You are Route AI. Regenerate ONLY Day {day_number} ({date_label}) of a {req.duration_days}-day trip to {req.destination}.
Constraints:
- Travelers: {req.traveler_count} ({req.group_type})
- Daily target budget: ~{format_inr(per_day_budget)}
- Travel style: {req.travel_style} | Pace: {req.pace_mode}
- User request for this day: {custom_instruction or 'Give a fresh, non-overlapping alternative for this day.'}
- DO NOT repeat any of these places already scheduled on other days: {', '.join(other_stops) or 'None'}
- Keep day_number={day_number} and date_label="{date_label}".
Return a valid DayPlan JSON object.
"""
    return generate_structured(prompt=prompt, schema=DayPlan, temperature=0.65)


def generate_plan_comparisons(
    req: TripRequest,
    approaches: List[str],
) -> List[PlanComparisonItem]:
    """Generate structured comparison metrics across multiple itinerary approaches."""
    base_cost = req.total_budget_inr
    days = req.duration_days

    if not is_api_key_configured():
        presets = {
            "Budget-focused": (0.78, "1.5 - 2 hrs/day", 3, "Balanced", "Hostels, street food, free heritage walks", "Maximizes savings & local immersion", "More transit time, simpler stays"),
            "Comfort-focused": (1.15, "45 - 60 mins/day", 2, "Relaxed", "Boutique hotels, private cabs, curated dining", "Minimal fatigue & high comfort", "Higher accommodation & transport cost"),
            "Experience-focused": (1.02, "1 - 1.5 hrs/day", 4, "Moderate-High", "Workshops, guided tours, signature local sights", "Rich memorable activities", "Tighter daily schedule"),
            "Relaxed": (0.95, "45 mins/day", 2, "Slow", "Late mornings, cafés, sunset viewpoints", "Zero burnout, flexible hours", "Covers fewer landmarks"),
            "Adventure-oriented": (1.05, "1.5 - 2.5 hrs/day", 4, "Active", "Trails, water/mountain activities, early starts", "High energy & outdoor thrills", "Weather-dependent, physically demanding"),
            "Culture-oriented": (0.96, "1 hr/day", 3, "Moderate", "Museums, old quarters, local performances", "Deep historical & cultural context", "Less nightlife or leisure downtime"),
        }
        items = []
        for name in approaches:
            mult, transit, per_day_acts, pace, hi, adv, dis = presets.get(
                name, (1.0, "1 hr/day", 3, "Balanced", "Balanced sights", "Good variety", "Standard trade-offs")
            )
            items.append(
                PlanComparisonItem(
                    approach=name,
                    estimated_cost_inr=int(round(base_cost * mult)),
                    daily_travel_time=transit,
                    activity_count=per_day_acts * days,
                    pace=pace,
                    highlights=f"{req.destination}: {hi}",
                    advantages=adv,
                    disadvantages=dis,
                )
            )
        return items

    class _ComparisonList(BaseModel):
        plans: List[PlanComparisonItem]

    prompt = f"""
Compare these {len(approaches)} travel approaches for a {days}-day trip to {req.destination}
for {req.traveler_count} traveler(s) with a reference budget of {format_inr(base_cost)}:
Approaches: {', '.join(approaches)}

For each approach provide realistic estimated_cost_inr (around {base_cost}, adjusted by style),
daily_travel_time, total activity_count across {days} days, pace, highlights, advantages, and disadvantages.
Do not pretend numbers are live market prices.
"""
    result = generate_structured(prompt=prompt, schema=_ComparisonList, temperature=0.45)
    return result.plans


from pydantic import BaseModel  # noqa: E402
