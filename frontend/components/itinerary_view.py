"""Itinerary view: Timeline Day Cards, How to Reach, Rainy-Day Swap, Donut Chart, Rebalancer & Export."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from backend.models.schemas import (
    BudgetBreakdown,
    DayPlan,
    ItineraryPlan,
    TripRequest,
    WeatherReport,
)
from backend.services.budget_service import rebalance_budget_breakdown
from backend.services.export_service import (
    build_export_filename,
    build_shareable_summary,
    format_itinerary_text,
    generate_itinerary_pdf,
)
from backend.services.gemini_service import GeminiServiceError
from backend.services.intelligence_service import (
    compute_intelligence_score,
    evaluate_trip_feasibility,
)
from backend.services.itinerary_service import refine_itinerary, regenerate_single_day
from backend.services.map_service import enrich_itinerary_coordinates
from backend.services.optimization_service import optimize_itinerary
from backend.services.storage_service import load_saved_trips, save_trips_to_disk
from backend.utils.text_utils import format_currency


def _get_day_rain_prob(day_number: int, req: TripRequest, weather: WeatherReport | None) -> int:
    """Return rain probability (%) if Open-Meteo has a forecast matching this trip day."""
    if not weather or not weather.daily:
        return 0
    from datetime import timedelta

    target_date = (req.departure_date + timedelta(days=day_number - 1)).isoformat()
    for d in weather.daily:
        if d.date_str == target_date:
            return d.precipitation_prob
    return 0


def _slot_env_badge(day: DayPlan, slot_name: str) -> str:
    """Return HTML Indoor/Outdoor badge based on matching stops for the slot."""
    matching = [s for s in day.stops if s.slot == slot_name]
    if matching and all(s.is_indoor for s in matching):
        return '<span class="env-badge env-indoor">🏛️ Indoor</span>'
    return '<span class="env-badge env-outdoor">☀️ Outdoor</span>'


def _render_day_card(
    day: DayPlan,
    req: TripRequest,
    plan: ItineraryPlan,
    currency: str,
    weather: WeatherReport | None,
) -> None:
    """Render a vertical-timeline Day Card with Indoor/Outdoor badges and Rainy-Day Swap."""
    m_env = _slot_env_badge(day, "Morning")
    a_env = _slot_env_badge(day, "Afternoon")
    e_env = _slot_env_badge(day, "Evening")
    rain_prob = _get_day_rain_prob(day.day_number, req, weather)
    rain_tag = f" · 🌧️ {rain_prob}% rain" if rain_prob >= 50 else ""

    st.markdown(
        f"""
        <div class="day-card">
            <div class="day-header">
                <div class="day-title">Day {day.day_number} · {day.theme}</div>
                <div class="day-meta">{day.date_label} · {day.location_area} · Est. {format_currency(day.estimated_day_cost_inr, currency)}{rain_tag}</div>
            </div>
            <div class="timeline">
                <div class="timeline-item">
                    <span class="timeline-dot"></span>
                    <div class="timeline-head">
                        <span class="slot-badge slot-morning">🌅 09:00 AM · Morning</span>
                        {m_env}
                    </div>
                    <div>{day.morning}</div>
                </div>
                <div class="timeline-item">
                    <span class="timeline-dot"></span>
                    <div class="timeline-head">
                        <span class="slot-badge slot-afternoon">☀️ 01:00 PM · Afternoon</span>
                        {a_env}
                    </div>
                    <div>{day.afternoon}</div>
                </div>
                <div class="timeline-item">
                    <span class="timeline-dot"></span>
                    <div class="timeline-head">
                        <span class="slot-badge slot-evening">🌙 06:00 PM · Evening</span>
                        {e_env}
                    </div>
                    <div>{day.evening}</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_count = 4 if rain_prob >= 50 else 3
    cols = st.columns([1.7, 1, 1, 1] if col_count == 4 else [1.8, 1, 1])

    with cols[0]:
        with st.expander(f"Day {day.day_number} Breaks, Transit & Notes"):
            if day.meal_break_note:
                st.write(f"**Meal Break:** {day.meal_break_note}")
            if day.rest_note:
                st.write(f"**Rest Period:** {day.rest_note}")
            if day.travel_notes:
                st.write(f"**Local Transit:** {day.travel_notes}")
            if day.tips:
                st.write(f"**Tips:** {day.tips}")

    with cols[1]:
        with st.popover(f"Regenerate Day {day.day_number}", use_container_width=True):
            custom_note = st.text_input(
                "Optional change for this day",
                placeholder="e.g. More cafés, lighter walking...",
                key=f"regen_note_{day.day_number}",
            )
            if st.button("Generate Alternative", key=f"regen_go_{day.day_number}", use_container_width=True):
                with st.spinner(f"Re-imagining Day {day.day_number}..."):
                    try:
                        candidate = regenerate_single_day(
                            current_plan=plan,
                            req=req,
                            day_number=day.day_number,
                            custom_instruction=custom_note,
                        )
                        st.session_state.pending_day_regen = candidate
                        st.rerun()
                    except GeminiServiceError as err:
                        st.error(err.user_message)

    with cols[2]:
        if st.button(
            f"Smart Recovery (Day {day.day_number})",
            key=f"recover_day_{day.day_number}",
            use_container_width=True,
            help="Use when an attraction is closed or unavailable — generates a safe backup plan.",
        ):
            with st.spinner(f"Recovering Day {day.day_number} with backup activities..."):
                try:
                    candidate = regenerate_single_day(
                        current_plan=plan,
                        req=req,
                        day_number=day.day_number,
                        custom_instruction=(
                            "Smart Plan Recovery: assume a main attraction is unexpectedly closed/unavailable. "
                            "Provide reliable open-access backup spots in the same area within budget."
                        ),
                    )
                    st.session_state.pending_day_regen = candidate
                    st.rerun()
                except GeminiServiceError as err:
                    st.error(err.user_message)

    if col_count == 4:
        with cols[3]:
            if st.button(
                f"🌧️ Swap Rainy Day {day.day_number}",
                key=f"rain_swap_{day.day_number}",
                use_container_width=True,
                help=f"Open-Meteo forecasts {rain_prob}% rain. Swap outdoor stops for indoor alternatives.",
            ):
                with st.spinner(f"Swapping Day {day.day_number} for indoor-friendly stops..."):
                    try:
                        candidate = regenerate_single_day(
                            current_plan=plan,
                            req=req,
                            day_number=day.day_number,
                            custom_instruction=(
                                "Rainy-day swap: replace outdoor stops with cozy indoor alternatives "
                                "(museums, galleries, covered markets, cafés, cultural shows) and mark stops is_indoor=true."
                            ),
                        )
                        st.session_state.pending_day_regen = candidate
                        st.rerun()
                    except GeminiServiceError as err:
                        st.error(err.user_message)


def _render_budget_donut(budget: BudgetBreakdown, currency: str) -> None:
    """Render an interactive dark-themed Altair donut chart for the 5 budget categories."""
    df = pd.DataFrame(
        [
            {
                "Category": c.category,
                "Share (%)": c.percentage,
                "Amount": format_currency(c.amount_inr, currency),
            }
            for c in budget.categories
        ]
    )
    chart = (
        alt.Chart(df)
        .mark_arc(innerRadius=55, outerRadius=95, stroke="#060f1c", strokeWidth=2)
        .encode(
            theta=alt.Theta(field="Share (%)", type="quantitative"),
            color=alt.Color(
                field="Category",
                type="nominal",
                scale=alt.Scale(range=["#38bdf8", "#34d399", "#fbbf24", "#a78bfa", "#f472b6"]),
                legend=alt.Legend(labelColor="#dbe7f3", titleColor="#8ee9ff", orient="bottom"),
            ),
            tooltip=["Category", "Share (%)", "Amount"],
        )
        .properties(height=270, background="transparent")
        .configure_view(strokeWidth=0)
    )
    st.altair_chart(chart, use_container_width=True)


def render_itinerary_view() -> None:
    """Render the full generated itinerary, How to Reach, budget donut + rebalancer, and exports."""
    plan: ItineraryPlan | None = st.session_state.get("itinerary_plan")
    req: TripRequest | None = st.session_state.get("trip_request")
    budget: BudgetBreakdown | None = st.session_state.get("budget_breakdown")
    weather: WeatherReport | None = st.session_state.get("weather_report")
    currency: str = st.session_state.get("currency", "INR")

    if not plan or not req or not budget:
        st.info("No itinerary generated yet. Go to **Plan Journey** to design your trip.")
        return

    if plan.is_demo:
        st.warning(
            "**Demo Preview Itinerary** — Generated locally without Gemini API. "
            "Configure `GEMINI_API_KEY` for live AI-tailored recommendations."
        )

    st.markdown(f"## {plan.trip_title}")
    st.markdown(f'<div class="summary-strip">{plan.overview}</div>', unsafe_allow_html=True)

    m1, m2, m3 = st.columns(3)
    m1.metric("Route", f"{req.starting_city} → {req.destination}")
    m2.metric("Dates", f"{req.departure_date.strftime('%d %b')} - {req.return_date.strftime('%d %b %Y')}")
    m3.metric("Duration", f"{req.duration_days} Day(s)")

    m4, m5, m6 = st.columns(3)
    m4.metric("Travelers", f"{req.traveler_count} ({req.group_type})")
    m5.metric("Est. Budget", format_currency(req.total_budget_inr, currency))
    m6.metric("Style / Pace", f"{req.travel_style} · {req.pace_mode}")

    # AI Trip Intelligence Score & Feasibility Checker
    intel = compute_intelligence_score(req, plan, budget, weather=weather)
    feasibility = evaluate_trip_feasibility(req, plan, budget)
    ic1, ic2 = st.columns(2)
    with ic1:
        with st.container(border=True):
            st.markdown(f"### AI Trip Intelligence Score: **{intel.overall_score}/100**")
            s1, s2, s3, s4 = st.columns(4)
            s1.metric("Budget", f"{intel.budget_score}")
            s2.metric("Pacing", f"{intel.pacing_score}")
            s3.metric("Route", f"{intel.route_score}")
            s4.metric("Weather", f"{intel.weather_score}")
            for rec in intel.recommendations[:2]:
                st.caption(f"• {rec}")
    with ic2:
        with st.container(border=True):
            st.markdown(f"### Trip Feasibility: **{feasibility.status}**")
            for label, level, detail in feasibility.checks:
                icon = "✅" if level == "ok" else ("⚠️" if level == "tight" else "🛑")
                st.write(f"{icon} **{label}:** {detail}")

    # Save / Optimize Toolbar
    t1, t2, t3 = st.columns(3)
    with t1:
        switch_pace = "Activity-focused" if req.pace_mode == "Relaxed" else "Relaxed"
        if st.button(f"Optimize for {switch_pace} Pace", use_container_width=True):
            req.pace_mode = switch_pace  # type: ignore[assignment]
            opt_plan, msg = optimize_itinerary(plan, pace_mode=switch_pace)  # type: ignore[arg-type]
            st.session_state.itinerary_plan = opt_plan
            st.session_state.trip_request = req
            st.toast(msg, icon="✨")
            st.rerun()
    with t2:
        if st.button("Save Trip to History", use_container_width=True):
            if "saved_trips" not in st.session_state:
                st.session_state.saved_trips = load_saved_trips()
            st.session_state.saved_trips.append(
                {
                    "request": req,
                    "plan": plan,
                    "budget": budget,
                    "weather": weather,
                    "map_center": st.session_state.get("map_center"),
                }
            )
            save_trips_to_disk(st.session_state.saved_trips)
            st.toast("Trip saved persistently to Dashboard history!", icon="💾")
    with t3:
        if st.button("Start a New Journey", use_container_width=True):
            for key in (
                "itinerary_plan",
                "trip_request",
                "budget_breakdown",
                "weather_report",
                "map_center",
                "pending_day_regen",
                "chat_history",
                "plan_comparisons",
                "packing_checked",
                "tweak_input",
            ):
                st.session_state.pop(key, None)
            st.session_state.pending_page = "Plan Journey"
            st.rerun()

    # How to Reach Card
    with st.container(key="reach_box"):
        st.markdown(f"### How to Reach: {req.starting_city} → {req.destination}")
        reach_items = plan.how_to_reach or [
            f"Flight: Check direct/connecting flights from {req.starting_city} to the nearest airport serving {req.destination}.",
            f"Train: Compare overnight or express rail options between {req.starting_city} and {req.destination}.",
            f"Road / Bus: Highway drive or intercity coaches offer flexible schedules.",
        ]
        for item in reach_items:
            st.write(f"- {item}")
        st.caption("General transit overview only — verify live schedules and fares directly with carriers.")

    # Pending single-day regeneration Accept/Reject preview
    pending: DayPlan | None = st.session_state.get("pending_day_regen")
    if pending:
        with st.container(border=True):
            st.markdown(f"### Proposed Update for Day {pending.day_number} ({pending.date_label})")
            st.write(f"**Theme:** {pending.theme}")
            st.write(f"**Morning:** {pending.morning}")
            st.write(f"**Afternoon:** {pending.afternoon}")
            st.write(f"**Evening:** {pending.evening}")
            a1, a2 = st.columns(2)
            if a1.button("Accept Day Update", type="primary", use_container_width=True):
                for idx, d in enumerate(plan.days):
                    if d.day_number == pending.day_number:
                        plan.days[idx] = pending
                        break
                center, _ = enrich_itinerary_coordinates(plan, req.destination, max_geocodes=4)
                st.session_state.map_center = center
                st.session_state.itinerary_plan = plan
                st.session_state.pending_day_regen = None
                st.toast(f"Day {pending.day_number} updated!", icon="✅")
                st.rerun()
            if a2.button("Discard Update", use_container_width=True):
                st.session_state.pending_day_regen = None
                st.rerun()

    st.divider()
    st.markdown("### Day-by-Day Timeline")
    for day in plan.days:
        _render_day_card(day, req, plan, currency, weather)

    # Dynamic Budget + Donut Chart + Interactive Rebalancer
    with st.container(key="budget_box"):
        st.markdown(f"### Estimated Budget Allocation ({currency})")
        st.caption(
            f"{budget.disclaimer} · Per Day: **{format_currency(budget.per_day_inr, currency)}** · "
            f"Per Person: **{format_currency(budget.per_person_inr, currency)}** · "
            f"Per Person/Day: **{format_currency(budget.per_person_per_day_inr, currency)}**"
        )
        for alert in budget.alerts:
            st.warning(alert)

        chart_col, metrics_col = st.columns([1.05, 1.5])
        with chart_col:
            _render_budget_donut(budget, currency)
        with metrics_col:
            for cat in budget.categories:
                st.metric(
                    cat.category,
                    format_currency(cat.amount_inr, currency),
                    f"{cat.percentage}% · {format_currency(cat.per_day_inr, currency)}/day",
                )
                st.progress(cat.percentage / 100)

        with st.expander("Interactive Budget Rebalancer — Adjust Category Shares"):
            st.caption("Adjust the sliders below and click Apply to rebalance your estimated allocation (auto-normalized to 100%).")
            s_cols = st.columns(len(budget.categories))
            new_weights = []
            for idx, (sc, cat) in enumerate(zip(s_cols, budget.categories)):
                val = sc.slider(cat.category, 5, 70, int(cat.percentage), key=f"rebal_{idx}")
                new_weights.append(val)
            if st.button("Apply Rebalanced Budget", use_container_width=True):
                st.session_state.budget_breakdown = rebalance_budget_breakdown(req, new_weights)
                st.toast("Budget rebalanced!", icon="💰")
                st.rerun()

    # Expandable Detail Sections
    st.markdown("### Travel Essentials & Recommendations")
    e1, e2 = st.columns(2)
    with e1:
        with st.expander("Accommodation Suggestions"):
            for item in plan.accommodation_suggestions:
                st.write(f"- {item}")
        with st.expander("Transport Planner"):
            for item in plan.transport_plan:
                st.write(f"- {item}")
        with st.expander("Food Recommendations"):
            for item in plan.food_recommendations:
                st.write(f"- {item}")
    with e2:
        with st.expander("Travel Tips & Hidden Gem"):
            if plan.hidden_gem:
                st.info(f"**Hidden Gem:** {plan.hidden_gem}")
            for tip in plan.travel_tips:
                st.write(f"- {tip}")
        with st.expander("Alternative Destination Suggestions"):
            for alt in plan.alternative_destinations:
                st.write(f"- {alt}")
        with st.expander("Important Notes & Verification"):
            st.write("- Verify attraction hours, transit fares, and hotel tariffs directly before booking.")
            for note in plan.important_notes:
                st.write(f"- {note}")

    # Refine Whole Journey
    with st.container(key="refine_box"):
        st.markdown("### Refine Your Journey")
        tweak = st.text_input(
            "What would you like to adjust across the trip?",
            placeholder="e.g. Add more vegetarian food spots, shift museum to Day 1...",
            key="tweak_input",
        )
        if st.button("Update Full Itinerary", use_container_width=True):
            if not tweak.strip():
                st.warning("Enter your requested change first.")
            else:
                with st.spinner("Refining itinerary while preserving your trip constraints..."):
                    try:
                        updated = refine_itinerary(plan, req, tweak.strip())
                        center, _ = enrich_itinerary_coordinates(updated, req.destination, max_geocodes=8)
                        st.session_state.itinerary_plan = updated
                        st.session_state.map_center = center
                        st.toast("Itinerary updated!", icon="✨")
                        st.rerun()
                    except GeminiServiceError as err:
                        st.error(err.user_message)

    # Export & Share
    st.markdown("### Export & Share")
    txt_data = format_itinerary_text(plan, req, budget)
    pdf_data = generate_itinerary_pdf(plan, req, budget)
    share_text = build_shareable_summary(plan, req)

    ex1, ex2 = st.columns(2)
    with ex1:
        st.download_button(
            "Download Text (.txt)",
            data=txt_data,
            file_name=build_export_filename(req.destination, "txt"),
            mime="text/plain",
            use_container_width=True,
        )
    with ex2:
        st.download_button(
            "Download PDF (.pdf)",
            data=pdf_data,
            file_name=build_export_filename(req.destination, "pdf"),
            mime="application/pdf",
            use_container_width=True,
        )

    with st.expander("Shareable Trip Summary (Copy & Paste)"):
        st.code(share_text, language="text")
