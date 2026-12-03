"""Export service for clean text, shareable summaries, and fpdf2 PDF itineraries."""

from __future__ import annotations

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from backend.models.schemas import BudgetBreakdown, ItineraryPlan, TripRequest
from backend.utils.text_utils import format_inr, sanitize_filename


def _pdf_safe(text: str) -> str:
    """Convert Unicode characters unsupported by built-in PDF Helvetica font to clean ASCII."""
    replacements = {
        "₹": "Rs. ",
        "—": "-",
        "–": "-",
        "•": "-",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "…": "...",
        "→": "->",
        "↗": "",
    }
    out = text or ""
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    return out.encode("latin-1", errors="ignore").decode("latin-1")


def build_export_filename(destination: str, ext: str) -> str:
    """Build a sanitized export filename."""
    slug = sanitize_filename(destination, default="journey")
    return f"route_ai_{slug}_itinerary.{ext.lstrip('.')}"


def format_itinerary_text(
    plan: ItineraryPlan,
    req: TripRequest,
    budget: BudgetBreakdown,
) -> str:
    """Render a structured itinerary into clean readable plain text."""
    lines = [
        "============================================================",
        f"ROUTE AI — {plan.trip_title}",
        "============================================================",
        f"Route: {req.starting_city} -> {req.destination}",
        f"Dates: {req.departure_date} to {req.return_date} ({req.duration_days} days)",
        f"Travelers: {req.traveler_count} ({req.group_type})",
        f"Budget: {format_inr(req.total_budget_inr)} ({req.budget_tier}) | Pace: {req.pace_mode}",
        "",
        "OVERVIEW",
        "--------",
        plan.overview,
        "",
        "ESTIMATED BUDGET ALLOCATION (NOT LIVE PRICES)",
        "---------------------------------------------",
    ]
    for cat in budget.categories:
        lines.append(
            f"- {cat.category}: {cat.percentage}% | {format_inr(cat.amount_inr)} "
            f"({format_inr(cat.per_day_inr)}/day)"
        )

    lines.append("")
    lines.append("DAY-BY-DAY ITINERARY")
    lines.append("--------------------")
    for day in plan.days:
        lines.append(f"\nDay {day.day_number} ({day.date_label}) — {day.theme}")
        lines.append(f"Area: {day.location_area} | Est. Day Cost: {format_inr(day.estimated_day_cost_inr)}")
        lines.append(f"  Morning:   {day.morning}")
        lines.append(f"  Afternoon: {day.afternoon}")
        lines.append(f"  Evening:   {day.evening}")
        if day.meal_break_note:
            lines.append(f"  Meals:     {day.meal_break_note}")
        if day.travel_notes:
            lines.append(f"  Transit:   {day.travel_notes}")

    if plan.accommodation_suggestions:
        lines.extend(["", "ACCOMMODATION SUGGESTIONS", "-------------------------"])
        lines.extend(f"- {item}" for item in plan.accommodation_suggestions)

    if plan.transport_plan:
        lines.extend(["", "TRANSPORT PLANNER", "-----------------"])
        lines.extend(f"- {item}" for item in plan.transport_plan)

    if plan.food_recommendations:
        lines.extend(["", "FOOD RECOMMENDATIONS", "--------------------"])
        lines.extend(f"- {item}" for item in plan.food_recommendations)

    if plan.packing_list:
        lines.extend(["", "PACKING CHECKLIST", "-----------------"])
        for cat in plan.packing_list:
            lines.append(f"[{cat.category}]")
            lines.extend(f"  [ ] {item}" for item in cat.items)

    if plan.travel_tips:
        lines.extend(["", "TRAVEL TIPS", "-----------"])
        lines.extend(f"- {tip}" for tip in plan.travel_tips)

    if plan.hidden_gem:
        lines.extend(["", f"HIDDEN GEM: {plan.hidden_gem}"])

    lines.extend([
        "",
        "DISCLAIMER: All budgets and costs are estimated planning allocations, not verified live prices.",
    ])
    return "\n".join(lines)


def build_shareable_summary(plan: ItineraryPlan, req: TripRequest) -> str:
    """Create a concise shareable summary for messaging apps or clipboard."""
    bullets = "\n".join(f"• {b}" for b in plan.summary_bullets[:5])
    return (
        f"Route AI Trip Plan: {req.starting_city} -> {req.destination}\n"
        f"{req.departure_date.strftime('%d %b')} - {req.return_date.strftime('%d %b %Y')} "
        f"({req.duration_days} days, {req.traveler_count} traveler(s))\n"
        f"Est. Budget: {format_inr(req.total_budget_inr)} ({req.budget_tier})\n\n"
        f"{bullets}"
    )


def generate_itinerary_pdf(
    plan: ItineraryPlan,
    req: TripRequest,
    budget: BudgetBreakdown,
) -> bytes:
    """Generate a clean formatted PDF document of the trip plan using fpdf2."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    w = pdf.epw

    def write_heading(text: str, size: int = 12, color: tuple[int, int, int] = (20, 30, 45)) -> None:
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "B", size)
        pdf.set_text_color(*color)
        pdf.cell(w, 8, _pdf_safe(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def write_body(text: str, size: int = 10, style: str = "", color: tuple[int, int, int] = (30, 35, 45), line_h: float = 5.5) -> None:
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", style, size)
        pdf.set_text_color(*color)
        pdf.multi_cell(w, line_h, _pdf_safe(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    write_heading(f"Route AI — {plan.trip_title}", size=16, color=(18, 68, 114))
    meta = (
        f"{req.starting_city} to {req.destination} | "
        f"{req.departure_date} to {req.return_date} ({req.duration_days} days) | "
        f"{req.traveler_count} Traveler(s) ({req.group_type}) | "
        f"Budget: {format_inr(req.total_budget_inr)}"
    )
    write_body(meta, size=9.5, color=(80, 90, 105))
    pdf.ln(3)

    write_heading("Trip Overview")
    write_body(plan.overview)
    pdf.ln(3)

    write_heading("Estimated Budget Allocation (Planning Guide)")
    for cat in budget.categories:
        line = (
            f"- {cat.category}: {cat.percentage}% | "
            f"{format_inr(cat.amount_inr)} total ({format_inr(cat.per_day_inr)}/day)"
        )
        write_body(line)
    pdf.ln(3)

    write_heading("Day-by-Day Itinerary")
    for day in plan.days:
        write_heading(
            f"Day {day.day_number} ({day.date_label}) - {day.theme}",
            size=11,
            color=(18, 68, 114),
        )
        write_body(f"Morning: {day.morning}")
        write_body(f"Afternoon: {day.afternoon}")
        write_body(f"Evening: {day.evening}")
        if day.travel_notes:
            write_body(f"Transit & Notes: {day.travel_notes}", size=9.5, color=(90, 100, 115), line_h=5.0)
        pdf.ln(2)

    if plan.packing_list:
        write_heading("Smart Packing Checklist")
        for cat in plan.packing_list:
            write_body(f"{cat.category}: " + ", ".join(cat.items))
        pdf.ln(2)

    write_body(budget.disclaimer, size=8.5, style="I", color=(110, 115, 125), line_h=5.0)

    return bytes(pdf.output())
