"""Trip planner form and voice-based planning component."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

import streamlit as st

from backend.models.schemas import TripRequest, VoiceExtraction
from backend.services.gemini_service import (
    GeminiServiceError,
    is_api_key_configured,
    transcribe_and_extract_voice,
)
from backend.validators.trip_validator import validate_trip_request
from config.settings import (
    ACCOMMODATION_OPTIONS,
    BUDGET_TIERS,
    GROUP_TYPES,
    INTEREST_OPTIONS,
    TRANSPORT_OPTIONS,
    TRAVEL_STYLES,
)


def _render_voice_planner() -> None:
    """Render voice-based trip preference extraction with review before applying."""
    with st.container(key="voice_box"):
        st.markdown("### Voice-Based Travel Planning (Optional)")
        st.caption(
            "Speak naturally (e.g., 'Planning a 4-day trip from Pune to Goa for 2 people with a ₹35,000 budget'). "
            "Route AI transcribes and extracts only what you mention so you can review before generating."
        )

        audio_val = st.audio_input("Record your trip preferences", key="voice_recorder")
        if audio_val is not None:
            if st.button("Extract Preferences from Voice", use_container_width=True):
                if not is_api_key_configured():
                    st.warning(
                        "Voice transcription via Gemini requires `GEMINI_API_KEY`. "
                        "Please fill the form below manually in Demo Preview Mode."
                    )
                else:
                    with st.spinner("Transcribing and extracting trip preferences..."):
                        try:
                            extracted = transcribe_and_extract_voice(
                                audio_bytes=audio_val.getvalue(),
                                mime_type=audio_val.type or "audio/wav",
                                schema=VoiceExtraction,
                            )
                            st.session_state.voice_extraction = extracted
                        except GeminiServiceError as err:
                            st.error(err.user_message)

        extracted: Optional[VoiceExtraction] = st.session_state.get("voice_extraction")
        if extracted:
            st.markdown("**Transcript Preview:**")
            st.info(extracted.transcript)
            if extracted.missing_fields:
                st.warning(
                    "Missing details (please fill these in the form below): "
                    + ", ".join(extracted.missing_fields)
                )
            if st.button("Apply Extracted Details to Form", key="apply_voice_btn"):
                if extracted.starting_city:
                    st.session_state.form_origin = extracted.starting_city
                if extracted.destination:
                    st.session_state.form_dest = extracted.destination
                if extracted.budget_inr and extracted.budget_inr >= 1000:
                    st.session_state.form_budget_inr = int(extracted.budget_inr)
                if extracted.traveler_count and 1 <= extracted.traveler_count <= 20:
                    st.session_state.form_travelers = int(extracted.traveler_count)
                if extracted.duration_days and 1 <= extracted.duration_days <= 30:
                    dep = st.session_state.get("form_dep_date", date.today() + timedelta(days=3))
                    st.session_state.form_ret_date = dep + timedelta(days=extracted.duration_days - 1)
                if extracted.travel_style in TRAVEL_STYLES:
                    st.session_state.form_style = extracted.travel_style
                valid_interests = [i for i in extracted.interests if i in INTEREST_OPTIONS]
                if valid_interests:
                    st.session_state.form_interests = valid_interests
                st.session_state.voice_extraction = None
                st.toast("Applied voice details to planner!", icon="🎙️")
                st.rerun()


def render_planner_form() -> Optional[TripRequest]:
    """Render the trip planning form and return a validated TripRequest on submit."""
    _render_voice_planner()

    today = date.today()
    st.session_state.setdefault("form_origin", "Pune")
    st.session_state.setdefault("form_dest", "")
    st.session_state.setdefault("form_dep_date", today + timedelta(days=3))
    st.session_state.setdefault("form_ret_date", today + timedelta(days=6))
    st.session_state.setdefault("form_travelers", 2)
    st.session_state.setdefault("form_budget_inr", 35000)
    st.session_state.setdefault("form_style", "Balanced")
    st.session_state.setdefault("form_pace", "Relaxed")
    st.session_state.setdefault("form_interests", [])

    submitted_request: Optional[TripRequest] = None

    with st.container(key="planner"):
        st.markdown("### Design Your Journey")
        st.caption("Step 1: Route & Dates  →  Step 2: Travelers & Budget  →  Step 3: Style, Stay & Transit")
        st.progress(1.0 if st.session_state.get("form_dest", "").strip() else 0.35)

        st.markdown("**Quick-Pick Popular & Hidden-Gem Destinations:**")
        q_cols = st.columns(6)
        for qc, place in zip(q_cols, ["Goa", "Manali", "Jaipur", "Hampi", "Gokarna", "Paris"]):
            if qc.button(place, key=f"qpick_{place}", use_container_width=True):
                st.session_state.form_dest = place
                st.rerun()

        st.markdown("#### 1. Route & Dates")

        c1, c2 = st.columns(2)
        with c1:
            starting_city = st.text_input(
                "Starting City",
                placeholder="e.g. Mumbai, Delhi, Bengaluru...",
                key="form_origin",
            )
        with c2:
            destination = st.text_input(
                "Destination",
                placeholder="e.g. Goa, Manali, Jaipur, Paris...",
                key="form_dest",
            )

        d1, d2, d3 = st.columns([1, 1, 0.8])
        with d1:
            departure_date = st.date_input(
                "Departure Date",
                min_value=today,
                key="form_dep_date",
            )
        with d2:
            return_date = st.date_input(
                "Return Date",
                min_value=departure_date,
                key="form_ret_date",
            )
        with d3:
            calc_days = (return_date - departure_date).days + 1 if return_date >= departure_date else 1
            st.metric("Duration", f"{calc_days} Day(s)")

        st.markdown("#### 2. Travelers & Budget")
        b1, b2, b3 = st.columns(3)
        with b1:
            traveler_count = st.number_input(
                "Number of Travelers",
                min_value=1,
                max_value=20,
                step=1,
                key="form_travelers",
            )
        with b2:
            group_type = st.selectbox("Traveling With", GROUP_TYPES)
        with b3:
            budget_tier = st.selectbox("Budget Tier", BUDGET_TIERS, index=1)

        p1, p2, p3 = st.columns(3)
        with p1:
            total_budget_inr = st.number_input(
                "Total Budget (INR ₹)",
                min_value=1000,
                max_value=50_000_000,
                step=1000,
                key="form_budget_inr",
                help="Enter your total planned trip budget in Indian Rupees.",
            )
        with p2:
            travel_style = st.selectbox("Travel Style", TRAVEL_STYLES, key="form_style")
        with p3:
            pace_mode = st.radio(
                "Itinerary Pace",
                ["Relaxed", "Activity-focused"],
                horizontal=True,
                key="form_pace",
            )

        st.markdown("#### 3. Style, Stay & Transit")
        i1, i2, i3 = st.columns(3)
        with i1:
            interests = st.multiselect("Your Interests", INTEREST_OPTIONS, key="form_interests")
        with i2:
            accommodation = st.selectbox("Accommodation Preference", ACCOMMODATION_OPTIONS)
        with i3:
            transport = st.selectbox("Local Transport Preference", TRANSPORT_OPTIONS)

        if st.button("Create My Journey", use_container_width=True, type="primary"):
            req, errors, warnings = validate_trip_request(
                starting_city=starting_city,
                destination=destination,
                departure_date=departure_date,
                return_date=return_date,
                traveler_count=int(traveler_count),
                group_type=group_type,
                budget_tier=budget_tier,
                total_budget_inr=int(total_budget_inr),
                travel_style=travel_style,
                pace_mode=pace_mode,
                interests=interests,
                accommodation=accommodation,
                transport=transport,
            )
            for warn in warnings:
                st.warning(warn)
            if errors:
                for err in errors:
                    st.error(err)
            else:
                submitted_request = req

    return submitted_request
