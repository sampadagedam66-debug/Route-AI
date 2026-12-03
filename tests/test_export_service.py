"""Tests for text and PDF export services."""

from datetime import date

from backend.models.schemas import TripRequest
from backend.services.budget_service import calculate_budget_breakdown
from backend.services.export_service import (
    build_export_filename,
    format_itinerary_text,
    generate_itinerary_pdf,
)
from backend.utils.text_utils import build_demo_itinerary


def test_export_filename_sanitized():
    assert build_export_filename("Goa / North: Beach*", "pdf") == "route_ai_goa_north_beach_itinerary.pdf"


def test_text_and_pdf_export_succeed():
    req = TripRequest(
        starting_city="Delhi",
        destination="Manali",
        departure_date=date(2026, 12, 20),
        return_date=date(2026, 12, 22),
        duration_days=3,
        traveler_count=2,
        group_type="Friends",
        budget_tier="Moderate",
        total_budget_inr=24000,
        travel_style="Adventure",
        pace_mode="Relaxed",
        interests=["Mountains"],
        accommodation="Mid-range hotel",
        transport="Taxi / cab",
    )
    plan = build_demo_itinerary(req)
    budget = calculate_budget_breakdown(req)

    txt = format_itinerary_text(plan, req, budget)
    assert "Manali" in txt
    assert "₹24,000" in txt

    pdf_bytes = generate_itinerary_pdf(plan, req, budget)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000
