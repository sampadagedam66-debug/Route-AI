"""Tests for smart itinerary optimization."""

from backend.models.schemas import ActivityStop, DayPlan, ItineraryPlan
from backend.services.optimization_service import optimize_itinerary


def test_optimize_clusters_stops_and_caps_relaxed_pace():
    # Zigzagging coordinates: A(0,0) -> B(0, 10) -> C(0, 1) -> D(0, 2)
    stops = [
        ActivityStop(slot="Morning", title="Stop A", lat=15.0, lon=73.0),
        ActivityStop(slot="Afternoon", title="Far Stop B", lat=15.0, lon=74.0),
        ActivityStop(slot="Evening", title="Near Stop C", lat=15.0, lon=73.05),
        ActivityStop(slot="Evening", title="Stop D", lat=15.0, lon=73.10),
    ]
    plan = ItineraryPlan(
        trip_title="Test",
        overview="Test",
        days=[DayPlan(day_number=1, date_label="Mon", theme="Day 1", stops=stops)],
    )

    opt_relaxed, msg = optimize_itinerary(plan, pace_mode="Relaxed")
    assert len(opt_relaxed.days[0].stops) == 3
    assert opt_relaxed.days[0].stops[1].title == "Near Stop C"
    assert "Relaxed" in msg

    opt_active, _ = optimize_itinerary(plan, pace_mode="Activity-focused")
    assert len(opt_active.days[0].stops) == 4
