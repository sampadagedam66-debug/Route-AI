# ✈️ Route AI — Intelligent AI Travel-Planning Platform

**Plan less. Explore more.**

Route AI is a modular Python + Streamlit + Google Gemini travel-planning platform that transforms natural travel preferences (typed or spoken) into structured day-by-day itineraries, dynamic INR budget allocations, interactive OpenStreetMap routes, Open-Meteo weather-aware advice, personalized packing checklists, plan comparisons, and PDF/text exports.

---

## Overview & Problem Statement

Planning a trip typically requires juggling spreadsheets for budgets, separate weather forecasts, maps, packing lists, and scattered notes. **Route AI** unifies these workflows in one responsive dark-themed interface while keeping a strict boundary between **estimated planning allocations** and **live verified prices**.

---

## Key Features

- **Structured Day-by-Day Itineraries**: Individual Day Cards with Morning, Afternoon, and Evening slots, meal/rest breaks, and one-click **Regenerate Day** (with Accept/Reject preview).
- **Dynamic INR Budget Engine**: Splits your custom INR budget across **Accommodation**, **Food**, **Transport**, **Activities**, and **Emergency & Miscellaneous** with per-day, per-person metrics and mismatch alerts.
- **Interactive Travel Map**: Folium + OpenStreetMap map with numbered stop markers, day filters, popups, legend, and external Google Maps directions links.
- **Weather-Aware Planning**: Open-Meteo integration showing live 7-day forecasts (temperatures, rain probability, warnings, indoor backup ideas) and honest seasonal notes for trips >7 days away.
- **Smart Itinerary Optimizer**: Nearest-neighbor spatial clustering to reduce backtracking, with **Relaxed** and **Activity-focused** pace modes.
- **AI Trip Companion**: Context-aware Gemini chatbot with suggested prompts, chat history, and clear verification reminders.
- **Smart Packing Assistant**: Interactive category checkboxes with live packing progress.
- **Multi-Plan Comparison**: Side-by-side cards and table comparing Budget-focused, Comfort-focused, Experience-focused, Relaxed, Adventure-oriented, and Culture-oriented approaches.
- **Voice-Based Planning**: Built-in audio recorder (`st.audio_input`) with Gemini transcription, preference extraction, and editable review before generation.
- **Export & Share**: Clean `.txt`, formatted `.pdf` (`fpdf2`), and copy-ready shareable trip summaries.

---

## Technology Stack

| Layer | Technology |
| :--- | :--- |
| Frontend UI | Streamlit (`1.65.0`), Custom Dark Glassmorphic CSS |
| AI Engine | Google Gemini (`google-genai==2.28.0`, default `gemini-3.5-flash-lite`) |
| Validation & Models | Pydantic (`2.13.5`) |
| Maps & Geocoding | Folium (`1.0.0`), `streamlit-folium`, OpenStreetMap Nominatim |
| Weather | Open-Meteo Geocoding & Forecast API |
| Export | `fpdf2` (`2.9.0`) |
| Testing | `pytest` (`9.2.0`) |

---

## Architecture

```text
route-ai/
├── app.py                              # Main Streamlit entry point & tab orchestration
├── requirements.txt                    # Pinned Python dependencies
├── .env.example                        # Environment variable template
├── .gitignore
├── .streamlit/config.toml              # Dark theme configuration
├── config/settings.py                  # Secrets, constants & secret-redacting logger
├── backend/
│   ├── models/schemas.py               # Pydantic data contracts
│   ├── validators/trip_validator.py    # Input, date, traveler & INR budget validation
│   ├── utils/text_utils.py             # Formatting, filename sanitization & demo builder
│   └── services/
│       ├── gemini_service.py           # Resilient Gemini client (retries, timeouts, typed errors)
│       ├── budget_service.py           # Dynamic INR budget allocation & alerts
│       ├── weather_service.py          # Open-Meteo weather & indoor/packing hints
│       ├── map_service.py              # Nominatim geocoding & Folium map builder
│       ├── optimization_service.py     # Spatial clustering & pace optimizer
│       ├── itinerary_service.py        # Generation, refinement, day regen & comparison
│       └── export_service.py           # Text, share summary & PDF exporter
├── frontend/
│   ├── styles/theme.py                 # Responsive dark SaaS CSS
│   └── components/                     # Dashboard, Form, Itinerary, Map/Weather, Packing/Compare, Chat
└── tests/                              # Unit tests (validators, budget, optimizer, export, Gemini)
```

---

## Windows 11 Setup & Running Locally

1. **Open the project in VS Code** and open a PowerShell terminal.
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
   Edit `.env` and add your key from [Google AI Studio](https://aistudio.google.com/apikey):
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

1. Push your repository to GitHub (verify `.env` is **not** committed via `git status`).
2. Sign in to [share.streamlit.io](https://share.streamlit.io) and click **New app**.
3. Select your repository, branch (`main`), and main file path (`app.py`).
4. Open **Advanced settings → Secrets** and add:
   ```toml
   GEMINI_API_KEY = "your_actual_api_key_here"
   GEMINI_MODEL = "gemini-3.5-flash-lite"
   ```
5. Click **Deploy**.

---

## Testing

Run the automated test suite:

```powershell
pytest -v
```

---

## Known Limitations & Data Attribution

- **Budget & Cost Estimates**: All INR breakdowns are planning estimates, not live hotel/flight/ticket prices.
- **Map Routing**: Dashed polylines show planned stop sequence; use the integrated Google Maps links for live turn-by-turn road navigation.
- **Weather**: Live Open-Meteo forecasts cover 7 days ahead; trips further out display planning guidance instead of fabricated forecasts.
- **Attribution**: Maps & geocoding by OpenStreetMap contributors; weather data by Open-Meteo.
