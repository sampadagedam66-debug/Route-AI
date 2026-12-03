"""Tests for dynamic INR budget service."""

from datetime import date

from backend.models.schemas import TripRequest
from backend.services.budget_service import calculate_budget_breakdown, rebalance_budget_breakdown
from backend.utils.text_utils import format_currency, resolve_destination_theme


def _make_req(**overrides) -> TripRequest:
    base = dict(
        starting_city="Mumbai",
        destination="Goa",
        departure_date=date(2026, 12, 15),
        return_date=date(2026, 12, 18),
        duration_days=4,
        traveler_count=2,
        group_type="Partner",
        budget_tier="Moderate",
        total_budget_inr=40000,
        travel_style="Balanced",
        pace_mode="Relaxed",
        interests=["Beaches"],
        accommodation="Mid-range hotel",
        transport="Taxi / cab",
    )
    base.update(overrides)
    return TripRequest(**base)


def test_budget_sums_to_exact_total():
    req = _make_req(total_budget_inr=37500)
    bd = calculate_budget_breakdown(req)
    assert len(bd.categories) == 5
    assert sum(c.percentage for c in bd.categories) == 100
    assert sum(c.amount_inr for c in bd.categories) == 37500
    assert bd.per_person_inr == 18750


def test_premium_resort_allocates_more_to_accommodation():
    hostel = calculate_budget_breakdown(_make_req(accommodation="Budget hostel / guesthouse"))
    resort = calculate_budget_breakdown(_make_req(accommodation="Premium hotel / resort"))
    assert resort.categories[0].amount_inr > hostel.categories[0].amount_inr


def test_tight_budget_triggers_alert():
    req = _make_req(budget_tier="Premium", total_budget_inr=6000, duration_days=4, traveler_count=2)
    bd = calculate_budget_breakdown(req)
    assert len(bd.alerts) >= 1


def test_rebalance_and_currency_and_theme():
    req = _make_req(total_budget_inr=42000)
    bd = rebalance_budget_breakdown(req, [50, 20, 10, 10, 10])
    assert sum(c.percentage for c in bd.categories) == 100
    assert sum(c.amount_inr for c in bd.categories) == 42000
    assert format_currency(8400, "USD") == "$100"
    assert resolve_destination_theme("Goa")["accent"] == "#38bdf8"
    assert resolve_destination_theme("Manali")["accent"] == "#34d399"
