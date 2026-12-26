"""Route AI — Intelligent AI Travel-Planning Platform."""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="Route AI — Intelligent Travel Planner",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from backend.services.budget_service import calculate_budget_breakdown
from backend.services.gemini_service import GeminiServiceError
from backend.services.itinerary_service import generate_itinerary
from backend.services.map_service import enrich_itinerary_coordinates
from backend.services.optimization_service import optimize_itinerary
from backend.services.storage_service import USER_PROFILE_PATH, load_json_state
from backend.services.weather_service import fetch_weather_report
from config.settings import COLD_PLACES
from frontend.components.chatbot_view import render_chatbot_view
from frontend.components.dashboard import render_dashboard_overview, render_hero, render_top_utility_bar
from frontend.components.extra_pages import (
    render_explore_page,
    render_group_travel_page,
    render_profile_page,
)
from frontend.components.itinerary_view import render_itinerary_view
from frontend.components.map_weather_view import render_map_and_weather_view
from frontend.components.packing_compare_view import render_packing_and_compare_view
from frontend.components.planner_form import render_planner_form
from frontend.styles.theme import inject_theme

PAGES = [
    "Dashboard",
    "Explore",
    "Plan Journey",
    "Itinerary & Budget",
    "Map & Weather",
    "Packing & Compare",
    "Group Travel",
    "AI Copilot",
    "Profile",
]


def _wants_snow(destination: str, interests: list[str]) -> bool:
    """Show subtle snow effect only for mountain or cold-weather destinations."""
    lower = destination.lower()
    return "Mountains" in interests or any(place in lower for place in COLD_PLACES)


def main() -> None:
    """Run the Route AI Streamlit application."""
    if not st.session_state.get("profile_loaded"):
        profile = load_json_state(
            USER_PROFILE_PATH,
            {"default_origin": "Pune", "default_currency": "INR", "minimal_dark_mode": False},
        )
        st.session_state.setdefault("form_origin", profile.get("default_origin", "Pune"))
        st.session_state.setdefault("currency", profile.get("default_currency", "INR"))
        st.session_state.setdefault("minimal_dark_mode", bool(profile.get("minimal_dark_mode", False)))
        st.session_state.profile_loaded = True

    st.session_state.setdefault("active_page", "Dashboard")
    if "pending_page" in st.session_state:
        st.session_state.active_page = st.session_state.pop("pending_page")
    st.session_state.setdefault("minimal_dark_mode", False)
    st.session_state.setdefault("currency", "INR")

    active_req = st.session_state.get("trip_request")
    dest_for_theme = active_req.destination if active_req else st.session_state.get("form_dest", "")
    interests_for_theme = active_req.interests if active_req else []

    inject_theme(
        destination=dest_for_theme,
        interests=interests_for_theme,
        minimal_mode=bool(st.session_state.get("minimal_dark_mode", False)),
    )

    render_top_utility_bar()
    render_hero()

    selected = st.segmented_control(
        "Navigation",
        PAGES,
        key="active_page",
        label_visibility="collapsed",
        width="stretch",
    )
    active = selected or "Dashboard"

    if active == "Dashboard":
        render_dashboard_overview()

    elif active == "Explore":
        render_explore_page()

    elif active == "Plan Journey":
        req = render_planner_form()
        if req is not None:
            generation_ok = False
            with st.status("Route AI is crafting your journey...", expanded=True) as status:
                try:
                    st.write("1/5 · Computing dynamic INR budget allocation...")
                    budget = calculate_budget_breakdown(req)

                    st.write(f"2/5 · Checking Open-Meteo weather context for {req.destination}...")
                    weather = fetch_weather_report(req.destination, req.departure_date, req.return_date)

                    st.write("3/5 · Designing structured timeline itinerary...")
                    plan = generate_itinerary(req, weather=weather)

                    st.write(f"4/5 · Geocoding stops & mapping routes in {req.destination}...")
                    center, _ = enrich_itinerary_coordinates(plan, req.destination, max_geocodes=10)

                    st.write(f"5/5 · Optimizing stop sequence for {req.pace_mode} pace...")
                    plan, _ = optimize_itinerary(plan, pace_mode=req.pace_mode)

                    st.session_state.trip_request = req
                    st.session_state.budget_breakdown = budget
                    st.session_state.weather_report = weather
                    st.session_state.itinerary_plan = plan
                    st.session_state.map_center = center
                    st.session_state.pending_day_regen = None
                    st.session_state.chat_history = []
                    st.session_state.plan_comparisons = None
                    st.session_state.packing_checked = {}
                    st.session_state.pending_page = "Itinerary & Budget"

                    status.update(label="Your journey is ready!", state="complete")
                    if _wants_snow(req.destination, req.interests):
                        st.snow()
                    st.toast(f"{req.destination} journey crafted & optimized!", icon="✈️")
                    generation_ok = True
                except GeminiServiceError as err:
                    status.update(label="Could not complete itinerary generation.", state="error")
                    st.error(err.user_message)
                except Exception:
                    status.update(label="Unexpected error during planning.", state="error")
                    st.error("Route AI encountered an unexpected issue. Please verify your inputs and try again.")
            if generation_ok:
                st.rerun()

    elif active == "Itinerary & Budget":
        render_itinerary_view()

    elif active == "Map & Weather":
        render_map_and_weather_view()

    elif active == "Packing & Compare":
        render_packing_and_compare_view()

    elif active == "Group Travel":
        render_group_travel_page()

    elif active == "AI Copilot":
        render_chatbot_view()

    elif active == "Profile":
        render_profile_page()

    st.markdown(
        '<div class="custom-footer">Route AI · Intelligent Travel Planning · Powered by Streamlit, Gemini, Open-Meteo &amp; OpenStreetMap</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
