"""Explore Destinations & Saved Places, Group Travel Planner, and Profile Preferences."""

from __future__ import annotations

import streamlit as st

from backend.services.intelligence_service import (
    CURATED_DESTINATIONS,
    blend_group_preferences,
)
from backend.services.storage_service import (
    SAVED_PLACES_PATH,
    USER_PROFILE_PATH,
    load_json_state,
    save_json_state,
)
from config.settings import CURRENCY_RATES_FROM_INR, INTEREST_OPTIONS, TRAVEL_STYLES


def render_explore_page() -> None:
    """Render Explore Destinations, Hidden Gems Discovery, and Saved Places."""
    st.markdown("### Explore Destinations & Hidden Gems")
    st.caption("Discover curated popular spots and lesser-known hidden gems, or jump straight into planning.")

    saved_places: list[str] = st.session_state.setdefault(
        "saved_places", load_json_state(SAVED_PLACES_PATH, [])
    )

    f1, f2 = st.columns([1.2, 2])
    with f1:
        tag_filter = st.radio("Category", ["All", "Popular", "Hidden Gem"], horizontal=True)
    with f2:
        query = st.text_input("Search destinations or interests", placeholder="e.g. beach, ruins, mountains...")

    filtered = [
        d for d in CURATED_DESTINATIONS
        if (tag_filter == "All" or d["tag"] == tag_filter)
        and (
            not query.strip()
            or query.lower() in d["name"].lower()
            or query.lower() in d["highlight"].lower()
            or query.lower() in d["best_for"].lower()
        )
    ]

    if not filtered:
        st.info("No matching destinations found. Try clearing your search filter.")
    else:
        cols = st.columns(3)
        for idx, dest in enumerate(filtered):
            with cols[idx % 3]:
                with st.container(border=True):
                    badge = "💎 Hidden Gem" if dest["tag"] == "Hidden Gem" else "✨ Popular"
                    st.markdown(f"**{dest['name']}** · `{badge}`")
                    st.caption(f"{dest['region']} · {dest['best_for']}")
                    st.write(dest["highlight"])
                    b1, b2 = st.columns(2)
                    if b1.button("Plan This", key=f"exp_plan_{dest['name']}", use_container_width=True):
                        st.session_state.form_dest = dest["name"]
                        st.session_state.pending_page = "Plan Journey"
                        st.rerun()
                    is_saved = dest["name"] in saved_places
                    if b2.button(
                        "Saved ✓" if is_saved else "Save Place",
                        key=f"exp_save_{dest['name']}",
                        use_container_width=True,
                    ):
                        if is_saved:
                            saved_places.remove(dest["name"])
                        else:
                            saved_places.append(dest["name"])
                        save_json_state(SAVED_PLACES_PATH, saved_places)
                        st.rerun()

    st.divider()
    st.markdown("### Saved Places")
    if not saved_places:
        st.info("You haven't saved any places yet. Click **Save Place** on any destination card above.")
    else:
        s_cols = st.columns(min(4, len(saved_places)))
        for idx, place in enumerate(saved_places):
            with s_cols[idx % len(s_cols)]:
                with st.container(border=True):
                    st.markdown(f"**{place}**")
                    if st.button("Plan Trip", key=f"saved_plan_{place}", use_container_width=True):
                        st.session_state.form_dest = place
                        st.session_state.pending_page = "Plan Journey"
                        st.rerun()


def render_group_travel_page() -> None:
    """Render Group Travel Planner with multi-member preference matching."""
    st.markdown("### Group Travel Preference Matcher")
    st.caption("Align interests, style, and pace across multiple travelers before generating your itinerary.")

    group_size = st.slider("Group Size", min_value=2, max_value=5, value=3)
    members = []
    cols = st.columns(group_size)
    for idx, col in enumerate(cols):
        with col:
            with st.container(border=True):
                st.markdown(f"**Traveler {idx + 1}**")
                style = st.selectbox("Style", TRAVEL_STYLES, key=f"grp_style_{idx}")
                pace = st.radio("Pace", ["Relaxed", "Activity-focused"], key=f"grp_pace_{idx}")
                interests = st.multiselect(
                    "Top Interests",
                    INTEREST_OPTIONS,
                    default=[INTEREST_OPTIONS[idx % len(INTEREST_OPTIONS)]],
                    key=f"grp_int_{idx}",
                )
                members.append({"style": style, "pace": pace, "interests": interests})

    blended = blend_group_preferences(members)
    st.divider()
    with st.container(border=True):
        st.markdown("### Matched Group Profile")
        m1, m2, m3 = st.columns(3)
        m1.metric("Recommended Style", str(blended["recommended_style"]))
        m2.metric("Recommended Pace", str(blended["recommended_pace"]))
        m3.metric("Group Size", f"{group_size} Travelers")
        st.write("**Shared Top Interests:** " + (", ".join(blended["shared_interests"]) or "Balanced exploration"))

        if st.button("Apply Group Profile to Trip Planner →", type="primary", use_container_width=True):
            st.session_state.form_travelers = group_size
            st.session_state.form_style = blended["recommended_style"]
            st.session_state.form_pace = blended["recommended_pace"]
            st.session_state.form_interests = [
                i for i in blended["shared_interests"] if i in INTEREST_OPTIONS
            ]
            st.session_state.pending_page = "Plan Journey"
            st.toast("Group profile applied to planner!", icon="👥")
            st.rerun()


def render_profile_page() -> None:
    """Render persistent User Profile & Preferences."""
    st.markdown("### Profile & Default Preferences")
    st.caption("Save your default starting city, currency, and display preferences locally across sessions.")

    profile = load_json_state(
        USER_PROFILE_PATH,
        {"default_origin": "Pune", "default_currency": "INR", "minimal_dark_mode": False},
    )

    with st.container(border=True):
        origin = st.text_input("Default Starting City", value=profile.get("default_origin", "Pune"))
        currency = st.selectbox(
            "Default Display Currency",
            list(CURRENCY_RATES_FROM_INR.keys()),
            index=list(CURRENCY_RATES_FROM_INR.keys()).index(profile.get("default_currency", "INR"))
            if profile.get("default_currency", "INR") in CURRENCY_RATES_FROM_INR
            else 0,
        )
        minimal = st.checkbox(
            "Start in Minimal Dark Mode by default",
            value=bool(profile.get("minimal_dark_mode", False)),
        )

        if st.button("Save Preferences", type="primary", use_container_width=True):
            updated = {
                "default_origin": origin.strip() or "Pune",
                "default_currency": currency,
                "minimal_dark_mode": minimal,
            }
            save_json_state(USER_PROFILE_PATH, updated)
            st.session_state.form_origin = updated["default_origin"]
            st.session_state.currency = updated["default_currency"]
            st.session_state.minimal_dark_mode = updated["minimal_dark_mode"]
            st.toast("Preferences saved!", icon="⚙️")
            st.rerun()
