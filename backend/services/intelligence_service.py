"""Trip Intelligence Score, Feasibility Checker, Hidden Gems, and Group Travel Matcher."""

from __future__ import annotations

from typing import Dict, List, Tuple

from pydantic import BaseModel, Field

from backend.models.schemas import BudgetBreakdown, ItineraryPlan, TripRequest, WeatherReport
from backend.utils.text_utils import format_inr


class FeasibilityResult(BaseModel):
    """Deterministic feasibility check across time, budget, and pace."""

    status: str  # "Optimal", "Tight", "Needs Adjustment"
    checks: List[Tuple[str, str, str]] = Field(default_factory=list)  # (label, level, detail)


class IntelligenceScoreResult(BaseModel):
    """0-100 Trip Intelligence Score with sub-scores and actionable tips."""

    overall_score: int
    budget_score: int
    pacing_score: int
    route_score: int
    weather_score: int
    recommendations: List[str] = Field(default_factory=list)


CURATED_DESTINATIONS: List[Dict[str, str]] = [
    {
        "name": "Goa",
        "region": "India · Coast",
        "tag": "Popular",
        "highlight": "Golden beaches, Portuguese heritage in Fontainhas, and coastal cafés.",
        "best_for": "Beaches, Local food, Nightlife",
    },
    {
        "name": "Manali",
        "region": "India · Himalayas",
        "tag": "Popular",
        "highlight": "Pine valleys, Solang viewpoints, and cozy mountain cafés.",
        "best_for": "Mountains, Adventure, Photography",
    },
    {
        "name": "Jaipur",
        "region": "India · Rajasthan",
        "tag": "Popular",
        "highlight": "Amber Fort, Hawa Mahal, block-print markets, and royal heritage.",
        "best_for": "Historical places, Shopping, Local food",
    },
    {
        "name": "Hampi",
        "region": "India · Karnataka",
        "tag": "Hidden Gem",
        "highlight": "UNESCO boulder-strewn temple ruins, coracle river rides, and sunrise hills.",
        "best_for": "Historical places, Photography, Nature",
    },
    {
        "name": "Ziro Valley",
        "region": "India · Arunachal",
        "tag": "Hidden Gem",
        "highlight": "Misty pine hills, Apatani bamboo villages, and tranquil rice terraces.",
        "best_for": "Nature, Local experiences, Mountains",
    },
    {
        "name": "Gokarna",
        "region": "India · Karnataka",
        "tag": "Hidden Gem",
        "highlight": "Quiet cliffside beach trails, Om Beach coves, and laid-back stays.",
        "best_for": "Beaches, Nature, Photography",
    },
]


def evaluate_trip_feasibility(
    req: TripRequest,
    plan: ItineraryPlan,
    budget: BudgetBreakdown,
) -> FeasibilityResult:
    """Check time, daily budget, and pace constraints deterministically."""
    checks: List[Tuple[str, str, str]] = []
    tight_count = 0
    warn_count = 0

    ppd = budget.per_person_per_day_inr
    if ppd < 1000:
        checks.append(("Budget Allowance", "warn", f"{format_inr(ppd)}/person/day is very tight; stick to hostels & public transit."))
        warn_count += 1
    elif ppd < 1800 and req.budget_tier == "Premium":
        checks.append(("Budget Tier Match", "tight", f"{format_inr(ppd)}/person/day is below typical Premium expectations."))
        tight_count += 1
    else:
        checks.append(("Budget Allowance", "ok", f"{format_inr(ppd)}/person/day aligns well with {req.budget_tier} tier."))

    avg_stops = sum(len(d.stops) for d in plan.days) / max(1, len(plan.days))
    if req.pace_mode == "Relaxed" and avg_stops > 3.5:
        checks.append(("Daily Pace", "tight", f"Averaging {avg_stops:.1f} stops/day may feel rushed for Relaxed pace."))
        tight_count += 1
    elif avg_stops > 5:
        checks.append(("Daily Pace", "warn", f"Averaging {avg_stops:.1f} stops/day risks fatigue; consider trimming stops."))
        warn_count += 1
    else:
        checks.append(("Daily Pace", "ok", f"Averaging {avg_stops:.1f} stops/day fits a {req.pace_mode} schedule."))

    if req.duration_days == 1 and len(plan.days) == 1:
        checks.append(("Trip Window", "tight", "1-day trip leaves minimal buffer for intercity transit."))
        tight_count += 1
    else:
        checks.append(("Trip Window", "ok", f"{req.duration_days}-day window gives balanced exploration time."))

    status = "Needs Adjustment" if warn_count > 0 else ("Tight" if tight_count > 0 else "Optimal")
    return FeasibilityResult(status=status, checks=checks)


def compute_intelligence_score(
    req: TripRequest,
    plan: ItineraryPlan,
    budget: BudgetBreakdown,
    weather: WeatherReport | None = None,
) -> IntelligenceScoreResult:
    """Compute a transparent 0-100 Trip Intelligence Score with improvement tips."""
    recs: List[str] = []

    # 1. Budget score (0-100)
    ppd = budget.per_person_per_day_inr
    if ppd >= 2500:
        budget_score = 92
    elif ppd >= 1200:
        budget_score = 80
    else:
        budget_score = 62
        recs.append("Consider increasing your budget slightly or switching to Budget-friendly stays for extra buffer.")

    # 2. Pacing score (0-100)
    has_breaks = all(bool(d.meal_break_note and d.rest_note) for d in plan.days) if plan.days else False
    avg_stops = sum(len(d.stops) for d in plan.days) / max(1, len(plan.days))
    pacing_score = 88 if (has_breaks and 2 <= avg_stops <= 4) else 74
    if not has_breaks:
        recs.append("Add explicit lunch and afternoon rest breaks to avoid mid-trip fatigue.")

    # 3. Route efficiency score (0-100)
    geocoded = sum(1 for d in plan.days for s in d.stops if s.coord_source == "geocoded")
    total_stops = sum(len(d.stops) for d in plan.days)
    route_score = 90 if (total_stops > 0 and geocoded >= total_stops * 0.5) else 76
    if route_score < 85:
        recs.append("Use the Map & Weather tab to verify exact pin locations and OSRM drive times.")

    # 4. Weather readiness score (0-100)
    if weather and weather.source_type == "live_7day_forecast":
        rainy_days = sum(1 for d in weather.daily if d.is_rainy)
        weather_score = 82 if rainy_days > 0 else 95
        if rainy_days > 0:
            recs.append("Rain is forecast on at least one day — use One-Click Rainy-Day Swap or pack waterproof gear.")
    else:
        weather_score = 84
        recs.append("Check the live 7-day Open-Meteo forecast within 7 days of departure.")

    overall = round((budget_score + pacing_score + route_score + weather_score) / 4)
    if not recs:
        recs.append("Your trip is well-balanced across budget, pacing, routing, and weather readiness!")

    return IntelligenceScoreResult(
        overall_score=overall,
        budget_score=budget_score,
        pacing_score=pacing_score,
        route_score=route_score,
        weather_score=weather_score,
        recommendations=recs,
    )


def blend_group_preferences(member_profiles: List[Dict[str, object]]) -> Dict[str, object]:
    """Match & blend preferences from multiple group travelers."""
    interest_counts: Dict[str, int] = {}
    styles: List[str] = []
    paces: List[str] = []

    for member in member_profiles:
        for item in member.get("interests", []):  # type: ignore[union-attr]
            interest_counts[str(item)] = interest_counts.get(str(item), 0) + 1
        if member.get("style"):
            styles.append(str(member["style"]))
        if member.get("pace"):
            paces.append(str(member["pace"]))

    ranked_interests = [k for k, _ in sorted(interest_counts.items(), key=lambda kv: (-kv[1], kv[0]))]
    top_style = max(set(styles), key=styles.count) if styles else "Balanced"
    blended_pace = "Relaxed" if paces.count("Relaxed") >= paces.count("Activity-focused") else "Activity-focused"

    return {
        "shared_interests": ranked_interests[:5],
        "recommended_style": top_style,
        "recommended_pace": blended_pace,
    }
