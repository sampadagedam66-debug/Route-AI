"""Interactive Travel Map (with OSRM road routing) and Weather-Aware Planning component."""

from __future__ import annotations

from datetime import timedelta

import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from backend.models.schemas import ItineraryPlan, TripRequest, WeatherReport
from backend.services.gemini_service import GeminiServiceError
from backend.services.itinerary_service import regenerate_single_day
from backend.services.map_service import build_google_maps_directions_url, build_interactive_map
from backend.services.weather_service import fetch_weather_report


def render_map_and_weather_view() -> None:
    """Render the interactive Folium map (OSRM road routing) and Open-Meteo weather intelligence."""
    plan: ItineraryPlan | None = st.session_state.get("itinerary_plan")
    req: TripRequest | None = st.session_state.get("trip_request")

    if not plan or not req:
        st.info("Generate a trip first in **Plan Journey** to view the interactive map and weather forecast.")
        return

    st.markdown(f"### Interactive Route Map — {req.destination}")
    day_options = ["All Days"] + [f"Day {d.day_number}" for d in plan.days]
    selected_label = st.selectbox("Filter Map by Day", day_options)
    selected_day = None if selected_label == "All Days" else int(selected_label.split()[1])

    center = st.session_state.get("map_center") or (20.5937, 78.9629)
    travel_map, route_note = build_interactive_map(plan, req.destination, center, selected_day=selected_day)
    st_folium(travel_map, use_container_width=True, height=460, returned_objects=[])

    dir_url = build_google_maps_directions_url(req.starting_city, req.destination)
    st.caption(
        f"{route_note} · For live turn-by-turn navigation: "
        f"[Open {req.starting_city} → {req.destination} in Google Maps]({dir_url})."
    )

    st.divider()
    st.markdown(f"### Weather-Aware Planning — {req.destination}")

    weather: WeatherReport | None = st.session_state.get("weather_report")
    if st.button("Refresh Weather from Open-Meteo"):
        with st.spinner("Fetching Open-Meteo weather data..."):
            weather = fetch_weather_report(req.destination, req.departure_date, req.return_date)
            st.session_state.weather_report = weather

    if not weather:
        st.info("Weather data has not been fetched yet. Click **Refresh Weather from Open-Meteo**.")
        return

    if weather.source_type == "live_7day_forecast":
        st.success(f"**Live 7-Day Forecast ({weather.location_name}):** {weather.summary}")
    elif weather.source_type == "seasonal_climate_note":
        st.info(f"**Long-Range Trip Note ({weather.location_name}):** {weather.summary}")
    else:
        st.warning(weather.summary)

    for warn in weather.warnings:
        st.warning(warn)

    # Check if any trip day has >= 50% rain probability and offer One-Click Rainy-Day Swap
    if weather.daily:
        df = pd.DataFrame(
            [
                {
                    "Date": d.date_str,
                    "Condition": d.condition_label,
                    "Min (°C)": d.temp_min_c,
                    "Max (°C)": d.temp_max_c,
                    "Rain Prob (%)": d.precipitation_prob,
                }
                for d in weather.daily
            ]
        )
        st.dataframe(df, use_container_width=True, hide_index=True)

        forecast_by_date = {d.date_str: d.precipitation_prob for d in weather.daily}
        for day in plan.days:
            d_iso = (req.departure_date + timedelta(days=day.day_number - 1)).isoformat()
            prob = forecast_by_date.get(d_iso, 0)
            if prob >= 50:
                if st.button(
                    f"🌧️ Swap Outdoor Stops for Indoor Alternatives (Day {day.day_number} · {prob}% rain)",
                    key=f"weather_swap_{day.day_number}",
                    use_container_width=True,
                ):
                    with st.spinner(f"Swapping Day {day.day_number} for indoor stops..."):
                        try:
                            candidate = regenerate_single_day(
                                current_plan=plan,
                                req=req,
                                day_number=day.day_number,
                                custom_instruction=(
                                    "Rainy-day swap: replace outdoor stops with indoor alternatives "
                                    "(museums, galleries, covered markets, cafés) and set is_indoor=true."
                                ),
                            )
                            st.session_state.pending_day_regen = candidate
                            st.session_state.pending_page = "Itinerary & Budget"
                            st.rerun()
                        except GeminiServiceError as err:
                            st.error(err.user_message)

    w1, w2 = st.columns(2)
    with w1:
        st.markdown("**Weather-Aware Activity & Indoor Backups**")
        for item in weather.indoor_suggestions:
            st.write(f"- {item}")
    with w2:
        st.markdown("**Weather Packing Hints**")
        for hint in weather.packing_hints:
            st.write(f"- {hint}")
