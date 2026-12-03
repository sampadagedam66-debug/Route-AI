# ✈️ Route AI — Intelligent Urban Mobility & Travel-Planning Platform

**Your Journey. Intelligently Planned.**

[![Live App](https://img.shields.io/badge/Live%20App-Streamlit%20Cloud-38bdf8?style=for-the-badge)](https://route-ai.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-0f172a?style=for-the-badge)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/Pytest-19%20Passing-2dd4bf?style=for-the-badge)](#testing)

**Route AI** is a modular Python + Streamlit + Google Gemini platform that turns natural travel preferences (typed or spoken) into spatially optimized, weather-adaptive, and budget-verified travel routes.

- **Live Deployed App:** https://route-ai.streamlit.app/
- **GitHub Repository:** https://github.com/sampadagedam66-debug/Route-AI

---

## Problem Statement & Solution

Planning city movement and multi-day trips usually forces travelers to juggle disconnected spreadsheets, weather apps, maps, and scattered notes—often resulting in cross-city backtracking and unrealistic budgets.

**Route AI** unifies the entire journey in one dark-themed SaaS workspace while maintaining a strict boundary between **estimated planning allocations** and **live verified prices**.

---

## Key Features

- **Landing Discovery & 1-Click Instant Sample Trip:** Hero experience with curated **Popular Destinations & Hidden Gems** cards and an instant sample trip loader so visitors can explore every feature immediately.
- **3-Step Trip Planner + Voice Input:** Validated origin, destination, dates, traveler count, and INR budget with quick-pick destinations and native audio recording (`st.audio_input`) for Gemini transcription and extraction.
- **AI Trip Intelligence Score (0–100) & Feasibility Checker:** Evaluates Budget, Pacing, Route Efficiency, and Weather Readiness with actionable recommendations and constraint checks (`Optimal`, `Tight`, `Needs Adjustment`).
- **Timeline Day Cards & Smart Plan Recovery:** Vertical `09:00 AM → 01:00 PM → 06:00 PM` timelines with `Outdoor`/`Indoor` badges, single-day regeneration (with Accept/Discard preview), and **Smart Plan Recovery** when an activity is unavailable.
- **OSRM Road Routing & Last-Mile Map:** Interactive Folium + OpenStreetMap map with **OSRM** road geometry, distance/drive-time estimates (with straight-line fallback), day filters, legend, and **Google Maps** turn-by-turn links.
- **Weather-Aware Adaptive Planning:** **Open-Meteo** 7-day forecasts (temperatures, rain probability, heat/rain warnings, indoor backups) plus one-click **Rainy-Day Swap** and honest long-range notes beyond 7 days.
- **Dynamic Multi-Currency Budget & Rebalancer:** Splits budgets across **Accommodation**, **Food**, **Transport**, **Activities**, and **Emergency & Miscellaneous** with an Altair donut chart, interactive sliders, and **INR / USD / EUR** display toggle.
- **AI Travel Copilot:** Context-aware Gemini chat with live quick actions (**Reduce Budget -15%**, **Optimise Route**, **Change Activities**).
- **Group Travel Matcher, Explore, Packing & Exports:** Multi-traveler preference blending, bookmarkable places, interactive packing checklist, multi-plan comparison, persistent JSON history (with `.json` export/import), and `.txt` / `.pdf` exports.

---

## Technology Stack

| Layer | Technology |
| :--- | :--- |
| Frontend UI | Streamlit (`1.65.0`), Custom Dark Glassmorphic CSS (`Plus Jakarta Sans`) |
| AI Engine | Google Gemini (`google-genai==2.28.0`, default `gemini-3.5-flash-lite`) |
| Validation & Models | Pydantic (`2.13.5`) |
| Maps & Routing | Folium (`1.0.0`), `streamlit-folium`, OpenStreetMap Nominatim, OSRM |
| Weather & Charts | Open-Meteo API, Altair (`6.3.0`) |
| Export & Testing | `fpdf2` (`2.9.0`), `pytest` (`9.2.0`) |

---

## Architecture

```text
route-ai/
├── app.py                                  # Main Streamlit entry point & pill navigation
├── requirements.txt                        # Pinned Python dependencies
├── .env.example                            # Environment variable template
├── .gitignore                              # Excludes .env, venv, and local data/*.json
├── .streamlit/config.toml                  # Dark theme configuration
├── config/settings.py                      # Secrets, destination themes, currency & logger
├── backend/
│   ├── models/schemas.py                   # Pydantic data contracts
│   ├── validators/trip_validator.py        # Input, date, traveler & INR budget validation
│   ├── utils/text_utils.py                 # Formatting, currency, theme resolver & demo builder
│   └── services/
│       ├── gemini_service.py               # Resilient Gemini client (retries, timeouts, typed errors)
│       ├── intelligence_service.py         # Feasibility checker, 0-100 score, hidden gems & group match
│       ├── budget_service.py               # Dynamic INR budget allocation, alerts & rebalancer
│       ├── weather_service.py              # Open-Meteo 7-day forecast & indoor/packing hints
│       ├── map_service.py                  # Nominatim geocoding, OSRM routing & Folium map
│       ├── optimization_service.py         # Spatial clustering & pace optimizer
│       ├── itinerary_service.py            # Generation, refinement, day regen & comparison
│       ├── storage_service.py              # Persistent JSON trips, saved places & user profile
│       └── export_service.py               # Text, share summary & PDF exporter
├── frontend/
│   ├── styles/theme.py                     # Responsive dark SaaS CSS & destination backdrops
│   └── components/
│       ├── dashboard.py                    # Hero, instant demo, discovery cards & saved trips
│       ├── planner_form.py                 # 3-step trip wizard & voice preference extractor
│       ├── itinerary_view.py               # Timeline cards, score, feasibility, donut chart & export
│       ├── map_weather_view.py             # OSRM interactive map & Open-Meteo weather panel
│       ├── packing_compare_view.py         # Interactive packing list & multi-plan comparison
│       ├── chatbot_view.py                 # AI Copilot with live quick actions
│       └── extra_pages.py                  # Explore, Group Travel Matcher & Profile preferences
└── tests/                                  # 19 automated pytest unit tests
```

---

## Windows 11 Setup & Running Locally

1. **Clone & open in VS Code**, then open a PowerShell terminal:
   ```powershell
   git clone https://github.com/sampadagedam66-debug/Route-AI.git
   cd Route-AI
   ```
2. **Create & activate a virtual environment**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```
4. **Configure environment variables**:
   ```powershell
   Copy-Item .env.example .env
   ```
   Add your key from [Google AI Studio](https://aistudio.google.com/apikey) to `.env`:
   ```env
   GEMINI_API_KEY=your_actual_api_key_here
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```
5. **Run Route AI**:
   ```powershell
   streamlit run app.py
   ```

---

## Deploying to Streamlit Community Cloud

1. Push the repository to GitHub (`.env` and `data/*.json` are gitignored).
2. Open [share.streamlit.io](https://share.streamlit.io), select `sampadagedam66-debug/Route-AI`, branch `main`, main file `app.py`.
3. Under **Advanced settings → Secrets**, add:
   ```toml
   GEMINI_API_KEY = "your_actual_api_key_here"
   GEMINI_MODEL = "gemini-3.5-flash-lite"
   GEMINI_TIMEOUT_SECONDS = "45"
   ```
4. Click **Deploy**.

---

## Testing

Run the full automated test suite (19 unit tests covering validation, budget math, spatial optimization, intelligence score/feasibility, export, and mocked Gemini error/retry handling):

```powershell
pytest -v
```

---

## Known Limitations & Data Attribution

- **Budget & Cost Estimates:** All INR/USD/EUR breakdowns are estimated planning allocations, not live hotel, flight, or ticket prices.
- **Map Routing:** OSRM provides estimated driving routes (with straight-line fallback if unreachable); use the integrated Google Maps links for live turn-by-turn navigation.
- **Weather:** Live Open-Meteo forecasts cover 7 days ahead; trips further out display planning guidance instead of fabricated forecasts.
- **Cloud Storage:** On Streamlit Community Cloud, local JSON files reset on container sleep—use the built-in **Export/Import `.json`** buttons to back up trips.
- **Attribution:** Maps & routing by OpenStreetMap / OSRM contributors; weather data by Open-Meteo.
