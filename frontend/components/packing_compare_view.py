"""Smart Packing Assistant and Multi-Plan Comparison component."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from backend.models.schemas import ItineraryPlan, PlanComparisonItem, TripRequest
from backend.services.gemini_service import GeminiServiceError
from backend.services.itinerary_service import generate_plan_comparisons
from backend.utils.text_utils import format_currency
from config.settings import PLAN_PRESETS


def render_packing_and_compare_view() -> None:
    """Render interactive packing checklist and multi-plan comparison."""
    plan: ItineraryPlan | None = st.session_state.get("itinerary_plan")
    req: TripRequest | None = st.session_state.get("trip_request")

    if not plan or not req:
        st.info("Generate a trip first in **Plan Journey** to unlock your personalized packing list and plan comparison.")
        return

    st.markdown("### Smart Packing Assistant")
    st.caption(
        f"Tailored for {req.destination} ({req.duration_days} days, {req.traveler_count} traveler(s), {req.accommodation})."
    )

    checked_map = st.session_state.setdefault("packing_checked", {})
    total_items = 0
    done_items = 0

    for cat in plan.packing_list:
        with st.expander(f"{cat.category} ({len(cat.items)} items)", expanded=True):
            for idx, item in enumerate(cat.items):
                total_items += 1
                key_name = f"pack::{cat.category}::{idx}::{item}"
                is_done = st.checkbox(item, value=checked_map.get(key_name, False), key=key_name)
                checked_map[key_name] = is_done
                if is_done:
                    done_items += 1

    if total_items > 0:
        st.progress(done_items / total_items)
        st.caption(f"Packed {done_items} of {total_items} items.")

    st.divider()
    st.markdown("### Compare Multiple Travel Plans")
    st.caption("Compare different itinerary philosophies for your trip before committing.")

    selected_approaches = st.multiselect(
        "Select 2 to 4 approaches to compare",
        PLAN_PRESETS,
        default=["Budget-focused", "Comfort-focused", "Experience-focused"],
        max_selections=4,
    )

    if st.button("Compare Selected Plans", use_container_width=True):
        if len(selected_approaches) < 2:
            st.warning("Please select at least 2 approaches to compare.")
        else:
            with st.spinner("Building side-by-side plan comparison..."):
                try:
                    comparisons = generate_plan_comparisons(req, selected_approaches)
                    st.session_state.plan_comparisons = comparisons
                except GeminiServiceError as err:
                    st.error(err.user_message)

    comparisons: list[PlanComparisonItem] | None = st.session_state.get("plan_comparisons")
    currency = st.session_state.get("currency", "INR")
    if comparisons:
        cols = st.columns(len(comparisons))
        for col, item in zip(cols, comparisons):
            with col:
                st.markdown(
                    f"""
                    <div class="glass-card">
                        <div class="card-title">{item.approach}</div>
                        <div class="card-text">
                            <b>Est. Cost:</b> {format_currency(item.estimated_cost_inr, currency)}<br/>
                            <b>Pace:</b> {item.pace}<br/>
                            <b>Activities:</b> {item.activity_count}<br/>
                            <b>Transit:</b> {item.daily_travel_time}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        table_df = pd.DataFrame(
            [
                {
                    "Approach": c.approach,
                    f"Est. Cost ({currency})": format_currency(c.estimated_cost_inr, currency),
                    "Daily Transit": c.daily_travel_time,
                    "Activities": c.activity_count,
                    "Pace": c.pace,
                    "Advantages": c.advantages,
                    "Trade-offs": c.disadvantages,
                }
                for c in comparisons
            ]
        )
        st.dataframe(table_df, use_container_width=True, hide_index=True)
        st.caption("Comparison costs are estimated planning ranges, not verified live market prices.")
