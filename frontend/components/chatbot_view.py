"""AI Copilot chatbot component with quick itinerary-modifying actions."""

from __future__ import annotations

import streamlit as st

from backend.models.schemas import BudgetBreakdown, ItineraryPlan, TripRequest
from backend.services.budget_service import calculate_budget_breakdown
from backend.services.gemini_service import (
    GeminiServiceError,
    generate_chat_reply,
    is_api_key_configured,
)
from backend.services.itinerary_service import refine_itinerary
from backend.services.map_service import enrich_itinerary_coordinates
from backend.services.optimization_service import optimize_itinerary
from backend.utils.text_utils import format_currency
from config.settings import SUGGESTED_CHAT_QUESTIONS


def _build_chat_context(
    req: TripRequest,
    plan: ItineraryPlan,
    budget: BudgetBreakdown,
    currency: str,
) -> str:
    """Build compact trip context for the AI Copilot."""
    day_summary = "; ".join(
        f"Day {d.day_number} ({d.theme}): {d.morning} / {d.afternoon} / {d.evening}"
        for d in plan.days
    )
    return (
        "You are Route AI Copilot. Help the traveler with questions, swaps, budget-saving alternatives, "
        "and nearby ideas based on their active trip. Clearly note when opening hours, fares, or "
        "live availability require direct verification.\n"
        f"Trip: {req.starting_city} -> {req.destination}, {req.duration_days} days "
        f"({req.departure_date} to {req.return_date}), {req.traveler_count} traveler(s) ({req.group_type}).\n"
        f"Budget: {format_currency(req.total_budget_inr, currency)} ({req.budget_tier}), Pace: {req.pace_mode}.\n"
        f"Itinerary Summary: {day_summary}"
    )


def render_chatbot_view() -> None:
    """Render the context-aware AI Copilot chat interface with quick actions."""
    plan: ItineraryPlan | None = st.session_state.get("itinerary_plan")
    req: TripRequest | None = st.session_state.get("trip_request")
    budget: BudgetBreakdown | None = st.session_state.get("budget_breakdown")
    currency: str = st.session_state.get("currency", "INR")

    st.markdown("### AI Travel Copilot")
    if not plan or not req or not budget:
        st.info("Generate a trip first in **Plan Journey** so your AI Copilot knows your itinerary, dates, and budget.")
        return

    st.caption(
        f"Context active: **{req.starting_city} → {req.destination}** ({req.duration_days} days, "
        f"{format_currency(req.total_budget_inr, currency)}). "
        "Live prices, ticket availability, and attraction hours should always be verified directly."
    )

    # Quick Actions wired to real backend modifications
    st.markdown("**Quick Copilot Actions:**")
    qa1, qa2, qa3, qa4 = st.columns([1.2, 1.2, 1.2, 0.8])
    with qa1:
        if st.button("Reduce Budget (-15%)", use_container_width=True):
            new_budget = max(1000, int(round(req.total_budget_inr * 0.85)))
            updated_req = req.model_copy(update={"total_budget_inr": new_budget})
            try:
                updated_plan = refine_itinerary(
                    plan,
                    updated_req,
                    f"Reduce estimated daily expenses by ~15% (new target {format_currency(new_budget, currency)}) using cost-saving local alternatives.",
                )
            except GeminiServiceError as err:
                st.error(err.user_message)
            else:
                st.session_state.trip_request = updated_req
                st.session_state.budget_breakdown = calculate_budget_breakdown(updated_req)
                st.session_state.itinerary_plan = updated_plan
                st.toast(f"Budget reduced to {format_currency(new_budget, currency)}!", icon="💰")
                st.rerun()

    with qa2:
        if st.button("Optimise Route", use_container_width=True):
            opt_plan, msg = optimize_itinerary(plan, pace_mode=req.pace_mode)
            center, _ = enrich_itinerary_coordinates(opt_plan, req.destination, max_geocodes=6)
            st.session_state.itinerary_plan = opt_plan
            st.session_state.map_center = center
            st.toast(msg, icon="🗺️")
            st.rerun()

    with qa3:
        if st.button("Change Activities", use_container_width=True):
            with st.spinner("Refreshing activities with hidden gems..."):
                try:
                    updated = refine_itinerary(
                        plan,
                        req,
                        "Swap main sightseeing activities for fresh local experiences and hidden gems while keeping dates and budget intact.",
                    )
                    center, _ = enrich_itinerary_coordinates(updated, req.destination, max_geocodes=6)
                    st.session_state.itinerary_plan = updated
                    st.session_state.map_center = center
                    st.toast("Activities refreshed!", icon="✨")
                    st.rerun()
                except GeminiServiceError as err:
                    st.error(err.user_message)

    with qa4:
        if st.button("Clear Chat", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()

    history = st.session_state.setdefault("chat_history", [])

    st.markdown("**Suggested Prompts:**")
    q_cols = st.columns(2)
    queued_question: str | None = None
    for idx, q in enumerate(SUGGESTED_CHAT_QUESTIONS):
        if q_cols[idx % 2].button(q, key=f"chat_suggest_{idx}", use_container_width=True):
            queued_question = q

    for msg in history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    last_user_msg = next((m["content"] for m in reversed(history) if m.get("role") == "user"), None)
    if last_user_msg:
        if st.button("Apply Last Chat Request to Itinerary ✨", use_container_width=True):
            with st.spinner("Updating your itinerary from chat request..."):
                try:
                    updated_plan = refine_itinerary(plan, req, last_user_msg)
                    center, _ = enrich_itinerary_coordinates(updated_plan, req.destination, max_geocodes=6)
                except GeminiServiceError as err:
                    st.error(err.user_message)
                else:
                    st.session_state.itinerary_plan = updated_plan
                    st.session_state.map_center = center
                    st.toast("Itinerary updated from Copilot chat!", icon="✅")
                    st.rerun()

    typed_input = st.chat_input("Ask your Copilot to adjust days, cut costs, or suggest hidden gems...")
    user_prompt = typed_input or queued_question

    if user_prompt:
        history.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)

        with st.chat_message("assistant"):
            if not is_api_key_configured():
                reply = (
                    f"**Demo Copilot Response:** For your {req.destination} trip "
                    f"({format_currency(req.total_budget_inr, currency)}), you can also use the Quick Actions above "
                    "(Reduce Budget, Optimise Route) or add `GEMINI_API_KEY` for live conversational replies."
                )
                st.markdown(reply)
                history.append({"role": "assistant", "content": reply})
            else:
                with st.spinner("Route AI Copilot is thinking..."):
                    try:
                        ctx = _build_chat_context(req, plan, budget, currency)
                        reply = generate_chat_reply(ctx, history[:-1], user_prompt)
                        st.markdown(reply)
                        history.append({"role": "assistant", "content": reply})
                    except GeminiServiceError as err:
                        st.error(err.user_message)
