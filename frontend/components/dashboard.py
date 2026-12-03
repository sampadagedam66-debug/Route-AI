"""Dashboard view: top utility bar, hero, persistent saved trips (JSON), and readiness checklist."""

from __future__ import annotations

from datetime import date, timedelta

import streamlit as st

from backend.models.schemas import TripRequest
from backend.services.budget_service import calculate_budget_breakdown
from backend.services.gemini_service import is_api_key_configured
from backend.services.intelligence_service import CURATED_DESTINATIONS
from backend.services.map_service import enrich_itinerary_coordinates
from backend.services.optimization_service import optimize_itinerary
from backend.services.storage_service import (
    SAVED_PLACES_PATH,
    export_trips_json,
    import_trips_json,
    load_json_state,
    load_saved_trips,
    save_json_state,
    save_trips_to_disk,
)
from backend.services.weather_service import fetch_weather_report
from backend.utils.text_utils import build_demo_itinerary, format_currency
from config.settings import CURRENCY_RATES_FROM_INR, READINESS_ITEMS


def render_top_utility_bar() -> None:
    """Render Minimal Dark Mode toggle, Multi-Currency selector, and active-trip summary strip."""
    c1, c2, c3 = st.columns([2.2, 1, 1])
    with c1:
        req: TripRequest | None = st.session_state.get("trip_request")
        currency = st.session_state.get("currency", "INR")
        if req:
            budget_disp = format_currency(req.total_budget_inr, currency)
            st.markdown(
                f"""
                <div class="active-trip-bar">
                    <span class="active-trip-route">✈️ {req.starting_city} → {req.destination}</span>
                    <span class="active-trip-meta">{req.duration_days} Days · {req.traveler_count} Traveler(s) · {budget_disp} ({req.pace_mode})</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
    with c2:
        st.toggle("Minimal Dark Mode", key="minimal_dark_mode", help="Hide background photo for distraction-free reading.")
    with c3:
        st.selectbox(
            "Display Currency",
            list(CURRENCY_RATES_FROM_INR.keys()),
            key="currency",
            label_visibility="collapsed",
            help="Indicative display conversion from INR (not live FX rates).",
        )


def render_hero() -> None:
    """Render the Route AI hero header with live vs demo status."""
    live_ai = is_api_key_configured()
    badge_text = (
        "AI-Powered Travel Platform · Live Gemini Connected"
        if live_ai
        else "AI-Powered Travel Platform · Demo Preview Mode"
    )
    st.markdown(
        f"""
        <div class="hero">
            <div class="hero-badge">{badge_text}</div>
            <div class="hero-title">Your Journey. Intelligently Planned.</div>
            <div class="hero-subtitle">
                Route AI blends Gemini intelligence, live Open-Meteo weather, OSRM road routing,
                and dynamic INR budgeting into one seamless travel companion.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not live_ai:
        st.info(
            "Running in **Demo Preview Mode** because `GEMINI_API_KEY` is not configured. "
            "You can explore the full UI, map, weather, and budget engine with sample previews."
        )


def render_dashboard_overview() -> None:
    """Render CTA, interactive destination discovery cards, persistent trips, and readiness checklist."""
    cta_left, cta_mid1, cta_mid2, cta_right = st.columns([0.8, 1.1, 1.1, 0.8])
    with cta_mid1:
        if st.button("Plan My Trip →", type="primary", use_container_width=True, key="hero_plan_cta"):
            st.session_state.pending_page = "Plan Journey"
            st.rerun()
    with cta_mid2:
        if st.button("Try Instant Sample Trip ✨", use_container_width=True, key="hero_sample_cta"):
            dep = date.today() + timedelta(days=3)
            sample_req = TripRequest(
                starting_city="Pune",
                destination="Goa",
                departure_date=dep,
                return_date=dep + timedelta(days=3),
                duration_days=4,
                traveler_count=2,
                group_type="Friends",
                budget_tier="Moderate",
                total_budget_inr=35000,
                travel_style="Balanced",
                pace_mode="Relaxed",
                interests=["Beaches", "Local food"],
                accommodation="Mid-range hotel",
                transport="Rental vehicle",
            )
            sample_plan = build_demo_itinerary(sample_req)
            center, _ = enrich_itinerary_coordinates(sample_plan, "Goa", max_geocodes=6)
            sample_plan, _ = optimize_itinerary(sample_plan, pace_mode="Relaxed")
            st.session_state.trip_request = sample_req
            st.session_state.budget_breakdown = calculate_budget_breakdown(sample_req)
            st.session_state.weather_report = fetch_weather_report("Goa", dep, dep + timedelta(days=3))
            st.session_state.itinerary_plan = sample_plan
            st.session_state.map_center = center
            st.session_state.pending_day_regen = None
            st.session_state.pending_page = "Itinerary & Budget"
            st.toast("Loaded instant Goa sample trip!", icon="✨")
            st.rerun()

    st.write("")
    c1, c2, c3, c4 = st.columns(4)
    cards = [
        ("Trip Intelligence Score", "Evaluates budget balance, pacing, route efficiency, and weather readiness out of 100."),
        ("Feasibility & Recovery", "Checks time/budget constraints and recovers plans instantly if an activity is unavailable."),
        ("OSRM Map & Rainy-Day AI", "Real OpenStreetMap road routing paired with Open-Meteo forecasts and indoor swaps."),
        ("AI Copilot & Group Match", "Conversational itinerary edits, quick actions, and multi-traveler preference blending."),
    ]
    for col, (title, text) in zip((c1, c2, c3, c4), cards):
        with col:
            st.markdown(
                f"""
                <div class="glass-card">
                    <div class="card-title">{title}</div>
                    <div class="card-text">{text}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("### Discover Popular Destinations & Hidden Gems")
    saved_places: list[str] = st.session_state.setdefault(
        "saved_places", load_json_state(SAVED_PLACES_PATH, [])
    )
    d_cols = st.columns(3)
    for idx, dest in enumerate(CURATED_DESTINATIONS[:6]):
        with d_cols[idx % 3]:
            with st.container(border=True):
                badge = "💎 Hidden Gem" if dest["tag"] == "Hidden Gem" else "✨ Popular"
                st.markdown(f"**{dest['name']}** · `{badge}`")
                st.caption(f"{dest['region']} · Best for: {dest['best_for']}")
                st.write(dest["highlight"])
                b_plan, b_save = st.columns(2)
                if b_plan.button("Plan This", key=f"disc_plan_{dest['name']}", use_container_width=True):
                    st.session_state.form_dest = dest["name"]
                    st.session_state.pending_page = "Plan Journey"
                    st.rerun()
                is_saved = dest["name"] in saved_places
                if b_save.button(
                    "Saved ✓" if is_saved else "Save Place",
                    key=f"disc_save_{dest['name']}",
                    use_container_width=True,
                ):
                    if is_saved:
                        saved_places.remove(dest["name"])
                    else:
                        saved_places.append(dest["name"])
                    save_json_state(SAVED_PLACES_PATH, saved_places)
                    st.rerun()

    st.write("")
    left, right = st.columns([1.25, 1])

    with left:
        st.markdown("### Saved & Recent Trips (Persistent)")
        st.caption("Saved locally to `data/saved_trips.json`; use Export/Import `.json` to back up across Streamlit Cloud restarts.")
        if "saved_trips" not in st.session_state:
            st.session_state.saved_trips = load_saved_trips()

        saved = st.session_state.saved_trips
        currency = st.session_state.get("currency", "INR")

        # Export / Import JSON row
        ex_col, im_col = st.columns(2)
        with ex_col:
            if saved:
                st.download_button(
                    "Export History (.json)",
                    data=export_trips_json(saved),
                    file_name="route_ai_saved_trips.json",
                    mime="application/json",
                    use_container_width=True,
                )
        with im_col:
            uploaded = st.file_uploader("Import History (.json)", type=["json"], label_visibility="collapsed")
            if uploaded is not None:
                try:
                    imported = import_trips_json(uploaded.getvalue().decode("utf-8"))
                    st.session_state.saved_trips = imported
                    save_trips_to_disk(imported)
                    st.success(f"Imported {len(imported)} trip(s)!")
                    st.rerun()
                except Exception:
                    st.error("Invalid Route AI JSON file.")

        if not saved:
            st.info(
                "No saved trips yet. Create a journey in **Plan Journey** and click **Save Trip to History** "
                "— saved trips persist locally across refreshes."
            )
        else:
            for idx, entry in enumerate(reversed(saved)):
                req = entry["request"]
                plan = entry["plan"]
                real_idx = len(saved) - 1 - idx
                with st.container(border=True):
                    st.markdown(f"**{plan.trip_title}**")
                    st.caption(
                        f"{req.starting_city} → {req.destination} · {req.duration_days} days · "
                        f"{req.traveler_count} traveler(s) · {format_currency(req.total_budget_inr, currency)}"
                    )
                    b1, b2 = st.columns(2)
                    if b1.button("Load Trip", key=f"load_saved_{real_idx}", use_container_width=True):
                        st.session_state.trip_request = req
                        st.session_state.itinerary_plan = plan
                        st.session_state.budget_breakdown = entry["budget"]
                        st.session_state.weather_report = entry.get("weather")
                        st.session_state.map_center = entry.get("map_center")
                        st.session_state.pending_day_regen = None
                        st.session_state.pending_page = "Itinerary & Budget"
                        st.rerun()
                    if b2.button("Remove", key=f"del_saved_{real_idx}", use_container_width=True):
                        st.session_state.saved_trips.pop(real_idx)
                        save_trips_to_disk(st.session_state.saved_trips)
                        st.rerun()

    with right:
        st.markdown("### Trip Readiness Checklist")
        readiness = st.session_state.setdefault("readiness_checked", {})
        completed = 0
        for i, item in enumerate(READINESS_ITEMS):
            checked = st.checkbox(item, value=readiness.get(item, False), key=f"ready_{i}")
            readiness[item] = checked
            if checked:
                completed += 1
        st.progress(completed / len(READINESS_ITEMS))
        st.caption(f"{completed}/{len(READINESS_ITEMS)} readiness checks completed.")

    with st.expander("First-Time User Guide — How Route AI Works"):
        st.markdown(
            """
            1. **Plan Journey**: Enter your starting city, destination, dates, traveler count, and INR budget (or record a voice note).
            2. **Itinerary & Budget**: Inspect timeline Day Cards, use the **How to Reach** guide, rebalance your budget donut chart, or swap rainy days.
            3. **Map & Weather**: Explore OSRM road routes on the interactive map and check 7-day Open-Meteo weather warnings.
            4. **Packing, Compare & AI Companion**: Tick off packing items, compare travel styles, and chat with full trip context.
            """
        )
