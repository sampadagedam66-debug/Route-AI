"""Tests for trip input validation and sanitization."""

from datetime import date, timedelta

from backend.validators.trip_validator import (
    sanitize_text,
    validate_place_name,
    validate_trip_dates,
    validate_trip_request,
)


def test_sanitize_text_strips_control_chars():
    assert sanitize_text("  Goa\x00\n  Beach  ") == "Goa Beach"


def test_validate_place_name_rejects_invalid():
    assert validate_place_name("", "Destination") is not None
    assert validate_place_name("12345", "Destination") is not None
    assert validate_place_name("A", "Destination") is not None
    assert validate_place_name("Goa<script>", "Destination") is not None
    assert validate_place_name("Goa, India", "Destination") is None


def test_validate_trip_dates_rules():
    today = date(2026, 12, 10)
    errs, _ = validate_trip_dates(date(2026, 12, 9), date(2026, 12, 12), today=today)
    assert any("past" in e.lower() for e in errs)

    errs, _ = validate_trip_dates(date(2026, 12, 15), date(2026, 12, 12), today=today)
    assert any("earlier" in e.lower() for e in errs)

    errs, days = validate_trip_dates(date(2026, 12, 11), date(2026, 12, 14), today=today)
    assert errs == []
    assert days == 4

    errs, _ = validate_trip_dates(today, today + timedelta(days=35), today=today)
    assert any("30 days" in e for e in errs)


def test_validate_trip_request_full():
    today = date(2026, 12, 10)
    req, errs, _ = validate_trip_request(
        starting_city="Pune",
        destination="Goa",
        departure_date=date(2026, 12, 12),
        return_date=date(2026, 12, 15),
        traveler_count=2,
        group_type="Friends",
        budget_tier="Moderate",
        total_budget_inr=30000,
        travel_style="Balanced",
        pace_mode="Relaxed",
        interests=["Beaches"],
        accommodation="Mid-range hotel",
        transport="Rental vehicle",
        today=today,
    )
    assert errs == []
    assert req is not None
    assert req.duration_days == 4
    assert req.total_budget_inr == 30000


def test_validate_same_origin_and_destination():
    today = date(2026, 12, 10)
    req, errs, _ = validate_trip_request(
        starting_city="Jaipur",
        destination="jaipur",
        departure_date=date(2026, 12, 12),
        return_date=date(2026, 12, 14),
        traveler_count=1,
        group_type="Solo",
        budget_tier="Moderate",
        total_budget_inr=15000,
        travel_style="Balanced",
        pace_mode="Relaxed",
        interests=[],
        accommodation="No specific preference",
        transport="No specific preference",
        today=today,
    )
    assert req is None
    assert any("different" in e.lower() for e in errs)
