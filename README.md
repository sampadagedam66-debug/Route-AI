# ✈️ Route AI
### Intelligent Urban Mobility & Travel-Planning Platform

**Your Journey. Intelligently Planned.**

[![Live App](https://img.shields.io/badge/Live%20App-Streamlit%20Cloud-38bdf8?style=for-the-badge&logo=streamlit&logoColor=white)](https://route-ai.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![AI](https://img.shields.io/badge/AI-Google%20Gemini-8E75B2?style=for-the-badge)](https://ai.google.dev/)
[![Tests](https://img.shields.io/badge/Tests-19%20Passing-2dd4bf?style=for-the-badge&logo=pytest&logoColor=white)](#testing)
[![Framework](https://img.shields.io/badge/Framework-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)

**Route AI** is an intelligent travel-planning platform that transforms natural-language travel preferences into personalized, spatially optimized, weather-adaptive, and budget-conscious itineraries.

Built using Python, Streamlit, Google Gemini, and real-world routing and weather APIs, Route AI brings trip planning, route visualization, budget management, and AI-powered recommendations into one unified workspace.

Instead of switching between multiple travel applications, users can plan, optimize, visualize, and manage their journeys from a single platform.

**Explore Route AI:**

- 🚀 [Live Application](https://route-ai.streamlit.app/)
- 💻 [GitHub Repository](https://github.com/sampadagedam66-debug/Route-AI)

---

## 📌 Table of Contents

- [Problem Statement](#-problem-statement)
- [Our Solution](#-our-solution)
- [Product Showcase](#-product-showcase)
- [Key Features](#-key-features)
- [How Route AI Works](#-how-route-ai-works)
- [System Architecture](#-system-architecture)
- [Engineering Highlights](#-engineering-highlights)
- [Technology Stack](#-technology-stack)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
- [Deployment](#-deployment)
- [Testing](#-testing)
- [Design Decisions](#-design-decisions)
- [Known Limitations & Data Attribution](#-known-limitations--data-attribution)
- [Future Scope](#-future-scope)
- [Contributing](#-contributing)

---

## 🎯 Problem Statement

Planning a multi-day trip or navigating an unfamiliar city often requires travelers to coordinate information across several disconnected platforms.

Travelers typically have to:

- Search for destinations and activities across multiple websites.
- Compare locations and manually organize daily schedules.
- Estimate accommodation, transportation, food, and activity expenses.
- Check weather conditions and find alternative activities.
- Plan routes while avoiding unnecessary cross-city travel.
- Keep track of saved destinations, preferences, and travel plans.

These disconnected workflows make trip planning time-consuming and can result in inefficient routes, unrealistic schedules, and poorly distributed budgets.

## 💡 Our Solution

Route AI brings these planning activities together through an intelligent travel-planning workspace.

It combines AI-powered itinerary generation with structured validation, spatial optimization, weather intelligence, budget allocation, and interactive mapping.

The platform focuses on making travel plans not just personalized, but also practical and adaptable to real-world constraints.

---

## 🖥️ Product Showcase

Route AI uses a responsive dark SaaS interface designed around a unified travel-planning experience.

Add actual screenshots captured from your deployed application in the following locations:

### 01. Home & Destination Discovery

![Route AI Home Dashboard](screenshots/home.png)

Explore popular destinations, discover hidden gems, and instantly load a sample trip to experience the platform.

### 02. Intelligent Trip Planning

![Route AI Trip Planner](screenshots/planning.png)

Configure destinations, travel dates, traveler count, and budget through a guided three-step planning workflow. Voice input makes preference entry more convenient.

### 03. AI-Generated Travel Experience

![Route AI Generated Itinerary](screenshots/result.png)

Explore daily activity timelines, trip intelligence scores, budget allocations, route visualizations, and weather-aware recommendations.

> Screenshots should represent the actual deployed application. Replace or update these image paths if your local screenshot filenames differ.

---

## 🚀 Key Features

### 1. Smart Trip Planning & Voice Input

- Three-step trip-planning wizard.
- Origin and destination selection.
- Date, traveler count, and INR budget validation.
- Quick-pick destinations.
- Native audio recording through Streamlit.
- Gemini-powered voice transcription and preference extraction.

### 2. AI Trip Intelligence & Feasibility

- Overall Trip Intelligence Score (0–100).
- Individual evaluation of budget, pacing, route efficiency, and weather readiness.
- Feasibility classifications: Optimal, Tight, and Needs Adjustment.
- Actionable recommendations based on identified constraints.

### 3. Intelligent Itinerary Generation

- Structured daily activity timelines.
- Morning, afternoon, and evening scheduling.
- Outdoor and indoor activity classification.
- Individual day regeneration.
- Accept/Discard preview before applying regenerated plans.
- Smart Plan Recovery when an activity becomes unavailable.

### 4. Spatial Route Optimization

- Location clustering to organize nearby activities.
- Pace-aware activity scheduling.
- OSRM-based road routing.
- Interactive Folium maps with OpenStreetMap.
- Route distance and estimated driving time.
- Straight-line fallback when road routing is unavailable.
- Day-wise map filtering.
- Google Maps navigation links for turn-by-turn directions.

### 5. Weather-Aware Travel Planning

- Open-Meteo weather integration.
- Seven-day weather forecasts.
- Temperature and precipitation information.
- Rain and heat warnings.
- Indoor activity alternatives.
- One-click Rainy-Day Swap.
- Long-range forecast limitations communicated to users.

### 6. Dynamic Budget Management

- Budget allocation across:
  - Accommodation
  - Food
  - Transport
  - Activities
  - Emergency & Miscellaneous
- Interactive budget rebalancer.
- Allocation alerts.
- Altair donut chart visualization.
- INR, USD, and EUR display options.

### 7. AI Travel Copilot

A context-aware Gemini-powered assistant that helps users refine their existing travel plans.

Available quick actions include:

- Reduce Budget by 15%.
- Optimize Route.
- Change Activities.

### 8. Group Travel & Personalization

- Multi-traveler preference blending.
- Group Travel Matcher.
- Bookmarkable destinations and places.
- Saved user preferences.
- Personalized travel planning.

### 9. Travel Management & Exports

- Interactive packing checklist.
- Multiple itinerary comparison.
- Persistent JSON trip history.
- JSON import and export.
- Text itinerary export.
- PDF itinerary generation.

---

## 🔄 How Route AI Works

Route AI follows a structured workflow that combines AI-generated recommendations with application-level validation and optimization.

### Example User Journey

**Sample Travel Request**

"Plan a 3-day trip to Goa for 2 people with a budget of ₹15,000. Include beaches, local food, and some indoor activities."

**Processing Workflow**

1. **Preference Collection:** The user enters travel details through the planner or voice input.
2. **Input Validation:** Trip dates, traveler count, and budget are validated using structured validation rules.
3. **AI Processing:** Gemini processes travel preferences and supports itinerary generation.
4. **Itinerary Structuring:** Travel recommendations are organized into structured daily activities.
5. **Spatial Optimization:** Nearby activities are clustered to reduce unnecessary travel between destinations.
6. **Budget Intelligence:** The budget service distributes the available budget across different expense categories.
7. **Weather Integration:** Open-Meteo provides weather information and relevant alternative suggestions.
8. **Route Visualization:** OSRM and Folium provide interactive route visualization.
9. **Final Presentation:** Users receive a structured itinerary with maps, timelines, budget information, and recommendations.

**Result:** A personalized travel plan with estimated expenses, organized daily activities, route visualization, and weather-aware alternatives.

*This is an illustrative workflow, not a claim of a verified live trip or booking.*

---

## 🏗️ System Architecture

Route AI follows a modular architecture that separates the user interface, business logic, external integrations, data validation, and storage.

### Architecture Overview

```mermaid
flowchart TD
    A["User Input"] --> B["Streamlit Frontend"]

    B --> C["Planner Form & Voice Input"]
    C --> D["Pydantic Validation"]

    D --> E["Gemini AI Service"]
    E --> F["Itinerary Service"]

    F --> G["Optimization Service"]
    G --> H["Intelligence Service"]
    G --> I["Budget Service"]

    F --> J["Weather Service"]
    F --> K["Map & Routing Service"]

    J --> L["Open-Meteo API"]
    K --> M["Nominatim / OpenStreetMap"]
    K --> N["OSRM Routing API"]

    H --> O["Interactive Dashboard"]
    I --> O
    J --> O
    K --> O

    O --> P["Storage & Export Services"]
    P --> Q["JSON History / PDF / TXT"]
```

### Architecture Layers

| Layer | Responsibility |
|---|---|
| Frontend | User interaction, navigation, and visualization |
| Validation | Structured input validation and constraints |
| AI Services | Gemini-powered itinerary generation and refinement |
| Business Logic | Budget allocation, intelligence scoring, and optimization |
| External APIs | Weather, geocoding, and road routing |
| Storage | Persistent trip history and saved preferences |
| Export | PDF, text, and JSON generation |

---

## ⚙️ Engineering Highlights

Route AI is designed around independent services and structured data contracts rather than concentrating the entire application inside one large AI prompt.

### Modular Service Architecture

The application separates major responsibilities into independent backend services, making individual components easier to understand, maintain, and test.

### Structured AI Integration

- Google Gemini integration for AI-assisted itinerary generation.
- Pydantic schemas for structured data contracts.
- Input validation before processing.
- Centralized AI service handling.

### Resilient API Handling

The Gemini service incorporates:

- Request timeouts.
- Retry handling.
- Typed error handling.
- Graceful failure management.

### Spatial Optimization

The optimization service organizes activities based on their geographical relationships and scheduling constraints, helping reduce unnecessary movement between destinations.

### Constraint-Based Planning

The intelligence service evaluates multiple planning dimensions, including budget, pacing, route efficiency, and weather readiness.

### Persistent Data Management

JSON-based storage maintains trip history, saved destinations, and user preferences.

### Automated Testing

Pytest-based tests verify core application logic, including validation, budget calculations, optimization, export functionality, and mocked Gemini failure scenarios.

---

## 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit 1.65.0 |
| Styling | Custom CSS, dark glassmorphism, Plus Jakarta Sans |
| Programming Language | Python 3.11+ |
| AI Engine | Google Gemini |
| AI SDK | google-genai 2.28.0 |
| Data Validation | Pydantic 2.13.5 |
| Maps | Folium 1.0.0 |
| Map Integration | streamlit-folium |
| Geocoding | OpenStreetMap Nominatim |
| Road Routing | OSRM |
| Weather | Open-Meteo API |
| Data Visualization | Altair 6.3.0 |
| PDF Export | fpdf2 2.9.0 |
| Testing | Pytest 9.2.0 |
| Storage | JSON-based local persistence |
| Deployment | Streamlit Community Cloud |
| Version Control | Git & GitHub |

---

## 📂 Project Structure

```text
route-ai/
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
│
├── .streamlit/
│   └── config.toml
│
├── config/
│   └── settings.py
│
├── backend/
│   ├── models/
│   │   └── schemas.py
│   │
│   ├── validators/
│   │   └── trip_validator.py
│   │
│   ├── utils/
│   │   └── text_utils.py
│   │
│   └── services/
│       ├── gemini_service.py
│       ├── intelligence_service.py
│       ├── budget_service.py
│       ├── weather_service.py
│       ├── map_service.py
│       ├── optimization_service.py
│       ├── itinerary_service.py
│       ├── storage_service.py
│       └── export_service.py
│
├── frontend/
│   ├── styles/
│   │   └── theme.py
│   │
│   └── components/
│       ├── dashboard.py
│       ├── planner_form.py
│       ├── itinerary_view.py
│       ├── map_weather_view.py
│       ├── packing_compare_view.py
│       ├── chatbot_view.py
│       └── extra_pages.py
│
├── screenshots/
│   ├── home.png
│   ├── planning.png
│   └── result.png
│
└── tests/
    └── ... automated test modules
```

---

## 💻 Getting Started

Follow these instructions to run Route AI locally on Windows 11.

### Prerequisites

- Python 3.11 or higher.
- Git.
- Visual Studio Code (recommended).
- Google Gemini API key.

### 1. Clone the Repository

```powershell
git clone https://github.com/sampadagedam66-debug/Route-AI.git

cd Route-AI
```

### 2. Create a Virtual Environment

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file using the example template:

```powershell
Copy-Item .env.example .env
```

Generate an API key from [Google AI Studio](https://aistudio.google.com/apikey).

Add your configuration:

```env
GEMINI_API_KEY=your_actual_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

Keep your actual API key private. Never commit your `.env` file to GitHub.

### 5. Run the Application

```powershell
streamlit run app.py
```

The application will start on your local Streamlit server.

---

## ☁️ Deployment

Route AI is deployed using Streamlit Community Cloud.

### Deployment Steps

1. Push your latest code to GitHub.
2. Visit [Streamlit Community Cloud](https://share.streamlit.io/).
3. Connect your GitHub repository.
4. Select the `main` branch.
5. Set `app.py` as the main application file.
6. Open Advanced Settings → Secrets.
7. Add your environment configuration:

```toml
GEMINI_API_KEY = "your_actual_api_key_here"
GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_TIMEOUT_SECONDS = "45"
```

8. Deploy the application.

**Live Application:** https://route-ai.streamlit.app/

---

## 🧪 Testing

Route AI includes an automated pytest suite with **19 unit tests** covering important application logic and service behavior.

### Test Coverage Areas

| Module | Testing Focus |
|---|---|
| Trip Validator | Input, date, traveler, and budget validation |
| Budget Service | Budget allocation calculations |
| Optimization Service | Spatial clustering and optimization |
| Intelligence Service | Intelligence scoring and feasibility |
| Export Service | Text and PDF export |
| Gemini Service | Mocked API failures, retries, and error handling |

### Run Tests

```powershell
pytest -v
```

### Expected Result

```text
========================
19 passed
========================
```

The suite validates core functionality using unit tests and mocked AI-service scenarios.

---

## 🧠 Design Decisions

| Technology | Why It Was Chosen |
|---|---|
| Python | Flexible ecosystem for application logic and API integrations |
| Streamlit | Rapid development of interactive Python-based interfaces |
| Google Gemini | Natural-language understanding and AI-assisted itinerary generation |
| Pydantic | Structured validation and reliable data contracts |
| Folium | Interactive geographical visualization |
| OSRM | Road-network-based route estimation |
| Open-Meteo | Weather forecast integration |
| Altair | Interactive budget visualizations |
| Pytest | Automated verification of core business logic |

The overall design prioritizes modularity, maintainability, API separation, and practical travel constraints.

---

## ⚠️ Known Limitations & Data Attribution

Route AI combines external data sources and estimated planning logic. The following distinctions are important:

### Budget Estimates

Budget breakdowns in INR, USD, and EUR represent estimated planning allocations. They are not live hotel rates, flight fares, restaurant prices, or ticket quotations.

### Route Estimates

OSRM provides estimated driving routes and travel times. Straight-line distance is used as a fallback when road routing is unavailable.

For actual navigation, users can follow the integrated Google Maps links.

### Weather Forecasts

Open-Meteo provides forecasts up to seven days ahead. Trips beyond this window display long-range forecast limitations rather than presenting unavailable forecasts as live data.

### External Data Sources

Route AI uses or integrates the following external technologies and services:

- [Google Gemini](https://ai.google.dev/)
- [OpenStreetMap](https://www.openstreetmap.org/)
- [Nominatim](https://nominatim.org/)
- [OSRM](https://project-osrm.org/)
- [Open-Meteo](https://open-meteo.com/)
- [Streamlit](https://streamlit.io/)

Their respective documentation and usage terms apply.

---

## 🔮 Future Scope

Potential directions for extending Route AI include:

- **Live Public Transit Integration:** Incorporate public transportation schedules and transit-aware routing.
- **Collaborative Trip Planning:** Allow multiple travelers to jointly create and modify itineraries.
- **Live Travel Pricing:** Integrate supported hotel, flight, and activity pricing providers.
- **Advanced Personalization:** Improve recommendations using travel history and individual preferences.
- **Real-Time Travel Updates:** Incorporate traffic conditions and travel disruption information.
- **Enhanced Mobile Experience:** Improve the planning and navigation experience on mobile devices.

These are potential extensions, not claims about currently implemented functionality.

---

## 🤝 Contributing

Contributions, suggestions, and bug reports are welcome.

To contribute:

1. Fork this repository.
2. Create a feature branch.
3. Make your changes.
4. Run the test suite.
5. Submit a pull request describing your changes.

```bash
git checkout -b feature/your-feature-name
```

Please keep API keys and private configuration files out of commits.

---

## 👩‍💻 Built With

Route AI was developed as a software engineering project exploring the intersection of artificial intelligence, modular backend development, geospatial optimization, external API integration, and interactive application design.

**The idea is simple: make travel planning less fragmented, more intelligent, and easier to manage.**

### ✈️ Route AI — Your Journey. Intelligently Planned.

[🚀 Try the Live Application](https://route-ai.streamlit.app/) · [⭐ Explore the GitHub Repository](https://github.com/sampadagedam66-debug/Route-AI)
