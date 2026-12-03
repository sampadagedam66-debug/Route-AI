"""Tests for Trip Feasibility, AI Trip Intelligence Score, and Group Travel Matcher."""

from datetime import date

from backend.models.schemas import TripRequest
from backend.services.budget_service import calculate_budget_breakdown
from backend.services.intelligence_service import (
    blend_group_preferences,
    compute_intelligence_score,
    evaluate_trip_feasibility,
)
from backend.utils.text_utils import build_demo_itinerary


def _sample_req(budget: int = 36000) -> TripRequest:
    return TripRequest(
        starting_city="Pune",
        destination="Goa",
        departure_date=date(2026, 12, 15),
        return_date=date(2026, 12, 17),
        duration_days=3,
        traveler_count=2,
        group_type="Friends",
        budget_tier="Moderate",
        total_budget_inr=budget,
        travel_style="Balanced",
        pace_mode="Relaxed",
        interests=["Beaches"],
        accommodation="Mid-range hotel",
        transport="Rental vehicle",
    )


def test_feasibility_optimal_vs_tight():
    req_ok = _sample_req(36000)
    plan_ok = build_demo_itinerary(req_ok)
    bd_ok = calculate_budget_breakdown(req_ok)
    res_ok = evaluate_trip_feasibility(req_ok, plan_ok, bd_ok)
    assert res_ok.status == "Optimal"

    req_low = _sample_req(3000)
    plan_low = build_demo_itinerary(req_low)
    bd_low = calculate_budget_breakdown(req_low)
    res_low = evaluate_trip_feasibility(req_low, plan_low, bd_low)
    assert res_low.status == "Needs Adjustment"


def test_intelligence_score_bounds():
    req = _sample_req(36000)
    plan = build_demo_itinerary(req)
    bd = calculate_budget_breakdown(req)
    score = compute_intelligence_score(req, plan, bd)
    assert 0 <= score.overall_score <= 100
    assert len(score.recommendations) >= 1


def test_blend_group_preferences():
    members = [
        {"style": "Adventure", "pace": "Relaxed", "interests": ["Beaches", "Local food"]},
        {"style": "Balanced", "pace": "Relaxed", "interests": ["Local food", "Nature"]},
        {"style": "Adventure", "pace": "Activity-focused", "interests": ["Beaches", "Local food"]},
    ]
    blended = blend_group_preferences(members)
    assert blended["recommended_style"] == "Adventure"
    assert blended["recommended_pace"] == "Relaxed"
    assert blended["shared_interests"][0] == "Local food"
