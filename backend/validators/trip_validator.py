"""Validation and sanitization for Route AI trip inputs."""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import List, Optional, Tuple

from backend.models.schemas import TripRequest

_PLACE_PATTERN = re.compile(r"^[A-Za-z0-9\s,.\-'()]+$")
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")


def sanitize_text(value: str, max_length: int = 120) -> str:
    """Strip control characters and collapse whitespace."""
    cleaned = _CONTROL_CHARS.sub(" ", value or "")
    cleaned = " ".join(cleaned.split())
    return cleaned[:max_length].strip()


def validate_place_name(value: str, field_label: str) -> Optional[str]:
    """Return an error message if a city/destination string is invalid."""
    cleaned = sanitize_text(value, max_length=120)
    if not cleaned:
        return f"Please enter a valid {field_label.lower()}."
    if len(cleaned) < 2:
        return f"{field_label} must be at least 2 characters long."
    if len(cleaned) > 100:
        return f"{field_label} is too long (maximum 100 characters)."
    if cleaned.isdigit():
        return f"{field_label} cannot be numbers only."
    if not _PLACE_PATTERN.match(cleaned):
        return (
            f"{field_label} contains unsupported characters. "
            "Use letters, numbers, spaces, commas, hyphens, or periods."
        )
    if not any(ch.isalpha() for ch in cleaned):
        return f"{field_label} must include alphabetic characters."
    return None


def validate_trip_dates(
    departure_date: date,
    return_date: date,
    today: Optional[date] = None,
) -> Tuple[List[str], int]:
    """Validate departure and return dates and compute inclusive trip duration."""
    errors: List[str] = []
    ref_today = today or date.today()

    if departure_date < ref_today:
        errors.append("Departure date cannot be in the past.")
    if return_date < departure_date:
        errors.append("Return date cannot be earlier than departure date.")
        return errors, 1

    duration_days = (return_date - departure_date).days + 1
    if duration_days < 1:
        errors.append("Trip duration must be at least 1 day.")
    elif duration_days > 30:
        errors.append("Trip duration cannot exceed 30 days.")

    if departure_date > ref_today + timedelta(days=540):
        errors.append("Departure date cannot be more than 18 months in the future.")

    return errors, max(1, min(duration_days, 30))


def validate_budget_and_travelers(
    total_budget_inr: int,
    traveler_count: int,
    duration_days: int,
) -> Tuple[List[str], List[str]]:
    """Validate INR budget and traveler count; return (errors, warnings)."""
    errors: List[str] = []
    warnings: List[str] = []

    if traveler_count < 1 or traveler_count > 20:
        errors.append("Number of travelers must be between 1 and 20.")

    if total_budget_inr < 1000:
        errors.append("Total budget must be at least ₹1,000.")
    elif total_budget_inr > 50_000_000:
        errors.append("Total budget cannot exceed ₹5,00,00,000.")

    if not errors and duration_days > 0 and traveler_count > 0:
        per_person_per_day = total_budget_inr / (duration_days * traveler_count)
        if per_person_per_day < 800:
            warnings.append(
                f"Estimated ₹{int(per_person_per_day):,}/person/day is quite tight; "
                "consider hostel stays, public transit, and free local sights."
            )

    return errors, warnings


def validate_trip_request(
    starting_city: str,
    destination: str,
    departure_date: date,
    return_date: date,
    traveler_count: int,
    group_type: str,
    budget_tier: str,
    total_budget_inr: int,
    travel_style: str,
    pace_mode: str,
    interests: List[str],
    accommodation: str,
    transport: str,
    today: Optional[date] = None,
) -> Tuple[Optional[TripRequest], List[str], List[str]]:
    """Validate all trip inputs and return (TripRequest | None, errors, warnings)."""
    errors: List[str] = []

    origin_err = validate_place_name(starting_city, "Starting city")
    if origin_err:
        errors.append(origin_err)

    dest_err = validate_place_name(destination, "Destination")
    if dest_err:
        errors.append(dest_err)

    clean_origin = sanitize_text(starting_city, 100)
    clean_dest = sanitize_text(destination, 100)
    if clean_origin and clean_dest and clean_origin.lower() == clean_dest.lower():
        errors.append("Starting city and destination should be different.")

    date_errors, duration_days = validate_trip_dates(departure_date, return_date, today=today)
    errors.extend(date_errors)

    budget_errors, warnings = validate_budget_and_travelers(
        total_budget_inr=total_budget_inr,
        traveler_count=traveler_count,
        duration_days=duration_days,
    )
    errors.extend(budget_errors)

    if errors:
        return None, errors, warnings

    request = TripRequest(
        starting_city=clean_origin,
        destination=clean_dest,
        departure_date=departure_date,
        return_date=return_date,
        duration_days=duration_days,
        traveler_count=traveler_count,
        group_type=group_type,
        budget_tier=budget_tier,
        total_budget_inr=int(total_budget_inr),
        travel_style=travel_style,
        pace_mode="Activity-focused" if pace_mode == "Activity-focused" else "Relaxed",
        interests=list(interests),
        accommodation=accommodation,
        transport=transport,
    )
    return request, [], warnings
