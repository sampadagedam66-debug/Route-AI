"""Text formatting, filename sanitization, INR formatting, and sample demo data."""

from __future__ import annotations

import re
from datetime import timedelta

from backend.models.schemas import (
    ActivityStop,
    DayPlan,
    ItineraryPlan,
    PackingCategory,
    TripRequest,
)
from config.settings import (
    COASTAL_KEYWORDS,
    COLD_PLACES,
    CURRENCY_RATES_FROM_INR,
    DESTINATION_THEMES,
    HERITAGE_KEYWORDS,
    URBAN_KEYWORDS,
)

_SAFE_FILE_RE = re.compile(r"[^a-z0-9_-]+")


def sanitize_filename(name: str, default: str = "trip") -> str:
    """Create an OS-safe lowercase filename slug."""
    slug = _SAFE_FILE_RE.sub("_", (name or "").strip().lower()).strip("_")
    return slug or default


def format_inr(amount: int | float) -> str:
    """Format an integer/float amount in Indian Rupee notation (e.g. ₹25,000)."""
    value = int(round(amount))
    negative = value < 0
    s = str(abs(value))
    if len(s) <= 3:
        formatted = s
    else:
        last3 = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        formatted = ",".join(reversed(groups)) + "," + last3
    return f"-₹{formatted}" if negative else f"₹{formatted}"


def format_currency(amount_inr: int | float, currency: str = "INR") -> str:
    """Convert an INR amount to INR, USD, or EUR using indicative rates."""
    if currency == "INR" or currency not in CURRENCY_RATES_FROM_INR:
        return format_inr(amount_inr)
    info = CURRENCY_RATES_FROM_INR[currency]
    converted = amount_inr * info["rate"]
    return f"{info['symbol']}{converted:,.0f}"


def resolve_destination_theme(destination: str = "", interests: list[str] | None = None) -> dict[str, str]:
    """Select background image and accent glow based on destination and interests."""
    text = (destination or "").lower()
    interest_set = {i.lower() for i in (interests or [])}
    if any(k in text for k in COLD_PLACES) or "mountains" in interest_set:
        return DESTINATION_THEMES["mountain"]
    if any(k in text for k in COASTAL_KEYWORDS) or "beaches" in interest_set:
        return DESTINATION_THEMES["coastal"]
    if any(k in text for k in HERITAGE_KEYWORDS) or "historical places" in interest_set:
        return DESTINATION_THEMES["heritage"]
    if any(k in text for k in URBAN_KEYWORDS) or "nightlife" in interest_set or "shopping" in interest_set:
        return DESTINATION_THEMES["urban"]
    return DESTINATION_THEMES["default"]


def build_demo_itinerary(req: TripRequest) -> ItineraryPlan:
    """Build a clearly labelled offline/demo itinerary when no API key is configured."""
    dest = req.destination
    days = []
    slot_templates = [
        ("Old Quarter & Heritage Walk", "Local Market & Street Food Trail", "Sunset Viewpoint & Waterfront Stroll"),
        ("Scenic Nature Park & Museum", "Artisan Quarter & Café Break", "Cultural Square & Night Bazaar"),
        ("Botanical Gardens & Fort", "Riverside Promenade", "Regional Dinner & Music Spot"),
    ]
    for idx in range(req.duration_days):
        day_num = idx + 1
        d_date = (req.departure_date + timedelta(days=idx)).strftime("%a, %d %b %Y")
        m_title, a_title, e_title = slot_templates[idx % len(slot_templates)]
        per_day_est = max(1200, int(req.total_budget_inr / req.duration_days))
        days.append(
            DayPlan(
                day_number=day_num,
                date_label=d_date,
                theme=f"Day {day_num}: {dest} Exploration ({req.pace_mode})",
                location_area=f"Central {dest}",
                morning=f"Start around 09:00 AM exploring {m_title} in {dest}.",
                afternoon=f"Enjoy a relaxed lunch break followed by {a_title}.",
                evening=f"Unwind at {e_title} before returning to your stay.",
                stops=[
                    ActivityStop(
                        slot="Morning",
                        title=f"{dest} {m_title}",
                        area=f"Central {dest}",
                        description="Sample morning cultural stop (Demo Preview).",
                        estimated_duration_hours=2.5,
                        estimated_cost_inr=int(per_day_est * 0.2),
                        is_indoor=False,
                    ),
                    ActivityStop(
                        slot="Afternoon",
                        title=f"{dest} {a_title}",
                        area=f"Old Town {dest}",
                        description="Sample afternoon food and indoor market stop (Demo Preview).",
                        estimated_duration_hours=2.5,
                        estimated_cost_inr=int(per_day_est * 0.35),
                        is_indoor=True,
                    ),
                    ActivityStop(
                        slot="Evening",
                        title=f"{dest} {e_title}",
                        area=f"Promenade {dest}",
                        description="Sample evening scenic walk (Demo Preview).",
                        estimated_duration_hours=2.0,
                        estimated_cost_inr=int(per_day_est * 0.25),
                        is_indoor=False,
                    ),
                ],
                estimated_day_cost_inr=per_day_est,
                travel_notes=f"Prefer {req.transport.lower()} between nearby stops.",
                meal_break_note="12:30 PM - 01:45 PM local lunch & hydration break.",
                rest_note="04:30 PM - 05:30 PM downtime before evening walk.",
                tips="Demo preview item — add GEMINI_API_KEY in .env for live AI-tailored places.",
            )
        )

    return ItineraryPlan(
        trip_title=f"{req.duration_days}-Day {dest} Demo Journey from {req.starting_city}",
        overview=(
            f"Demo preview itinerary for {req.traveler_count} traveler(s) ({req.group_type}) "
            f"traveling from {req.starting_city} to {dest} with an estimated budget of "
            f"{format_inr(req.total_budget_inr)}. Configure GEMINI_API_KEY to unlock live Gemini planning."
        ),
        how_to_reach=[
            f"Flight: Direct or 1-stop flights between {req.starting_city} and nearest airport to {dest} (typically 1.5–4 hrs; verify live schedules).",
            f"Train: Express/overnight rail routes connect major hubs toward {dest} (typically 6–14 hrs depending on distance).",
            f"Road / Bus: Intercity highways and AC sleeper/seater coaches offer flexible departure windows.",
        ],
        days=days,
        accommodation_suggestions=[
            f"Central {dest} — convenient access to transit and dining ({req.accommodation}).",
            f"Quiet residential neighborhood — calmer nights for {req.group_type.lower()} travelers.",
        ],
        transport_plan=[
            f"Primary local mode: {req.transport}.",
            "Group nearby attractions within the same zone to minimize transit time.",
        ],
        food_recommendations=[
            f"Regional breakfast specialties near Central {dest}.",
            "Verified busy local eateries during peak lunch hours.",
        ],
        travel_tips=[
            "Configure GEMINI_API_KEY in .env for live Gemini-personalized attractions.",
            "Verify attraction opening hours and transit schedules directly before travel.",
            "Keep digital and offline copies of IDs and bookings.",
        ],
        hidden_gem=f"Morning walk through a quieter neighborhood market in {dest}.",
        packing_list=[
            PackingCategory(category="Documents & Essentials", items=["Government ID / Passport", "Booking confirmations", "UPI + emergency cash"]),
            PackingCategory(category="Clothing", items=["Comfortable walking shoes", "Breathable layers", "Light rain jacket"]),
            PackingCategory(category="Toiletries", items=["Sunscreen", "Personal first-aid kit", "Hand sanitizer"]),
            PackingCategory(category="Electronics", items=["Phone + fast charger", "Power bank (10,000mAh+)", "Universal adapter"]),
            PackingCategory(category="Destination-Specific", items=["Reusable water bottle", "Daypack for excursions"]),
        ],
        summary_bullets=[
            f"Route: {req.starting_city} -> {dest} ({req.duration_days} days)",
            f"Travelers: {req.traveler_count} ({req.group_type}) | Pace: {req.pace_mode}",
            f"Planned budget: {format_inr(req.total_budget_inr)} (estimated planning allocation)",
            "Status: Demo Preview (live Gemini API key not active)",
        ],
        alternative_destinations=[
            "Jaipur (heritage & architecture)",
            "Pondicherry (coastal calm & cafés)",
            "Udaipur (lakes & culture)",
        ],
        important_notes=[
            "This is a Demo Preview generated locally without calling Gemini.",
            "All costs shown are estimated planning allocations, not live market prices.",
        ],
        is_demo=True,
    )
