"""Centralized configuration, constants, and secret-safe logging for Route AI."""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class _SecretRedactingFilter(logging.Filter):
    """Scrub API keys or bearer tokens from log records."""

    _KEY_PATTERN = re.compile(r"(AIza[0-9A-Za-z\-_]{20,}|GEMINI_API_KEY=\S+)")

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self._KEY_PATTERN.sub("[REDACTED_KEY]", record.msg)
        if record.args:
            record.args = tuple(
                self._KEY_PATTERN.sub("[REDACTED_KEY]", arg) if isinstance(arg, str) else arg
                for arg in record.args
            )
        return True


def setup_logging() -> logging.Logger:
    """Configure application logger with secret redaction."""
    logger = logging.getLogger("route_ai")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        handler.addFilter(_SecretRedactingFilter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


logger = setup_logging()


def get_secret(key: str, default: Optional[str] = None) -> Optional[str]:
    """Read a secret from environment variables, falling back to Streamlit secrets."""
    val = os.getenv(key)
    if val and val.strip():
        return val.strip()
    try:
        import streamlit as st

        if key in st.secrets:
            secret_val = str(st.secrets[key]).strip()
            if secret_val:
                return secret_val
    except Exception:
        pass
    return default


DEFAULT_GEMINI_MODEL = get_secret("GEMINI_MODEL", "gemini-3.5-flash-lite") or "gemini-3.5-flash-lite"
GEMINI_TIMEOUT_SECONDS = int(get_secret("GEMINI_TIMEOUT_SECONDS", "45") or "45")
GEMINI_MAX_RETRIES = 3

BACKGROUND_URL = (
    "https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1"
    "?auto=format&fit=crop&w=1920&q=80"
)

DESTINATION_THEMES = {
    "coastal": {
        "url": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1920&q=80",
        "accent": "#38bdf8",
        "glow": "rgba(56, 189, 248, 0.28)",
    },
    "mountain": {
        "url": "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=1920&q=80",
        "accent": "#34d399",
        "glow": "rgba(52, 211, 153, 0.25)",
    },
    "heritage": {
        "url": "https://images.unsplash.com/photo-1477587458883-47145ed94245?auto=format&fit=crop&w=1920&q=80",
        "accent": "#fbbf24",
        "glow": "rgba(251, 191, 36, 0.24)",
    },
    "urban": {
        "url": "https://images.unsplash.com/photo-1499856871958-5b9627545d1a?auto=format&fit=crop&w=1920&q=80",
        "accent": "#a78bfa",
        "glow": "rgba(167, 139, 250, 0.26)",
    },
    "default": {
        "url": BACKGROUND_URL,
        "accent": "#6ddcff",
        "glow": "rgba(109, 220, 255, 0.25)",
    },
}

COASTAL_KEYWORDS = (
    "goa", "pondicherry", "puducherry", "andaman", "lakshadweep", "kerala",
    "varkala", "kovalam", "gokarna", "bali", "maldives", "phuket", "miami", "beach",
)
HERITAGE_KEYWORDS = (
    "jaipur", "udaipur", "jodhpur", "jaisalmer", "agra", "varanasi", "hampi",
    "mysore", "rome", "cairo", "athens", "kyoto", "khajuraho", "fort",
)
URBAN_KEYWORDS = (
    "paris", "london", "tokyo", "new york", "singapore", "dubai", "mumbai",
    "delhi", "bengaluru", "bangalore", "hyderabad", "seoul", "bangkok",
)

CURRENCY_RATES_FROM_INR = {
    "INR": {"symbol": "₹", "rate": 1.0, "label": "INR (₹)"},
    "USD": {"symbol": "$", "rate": 1 / 84.0, "label": "USD ($)"},
    "EUR": {"symbol": "€", "rate": 1 / 91.0, "label": "EUR (€)"},
}

SAVED_TRIPS_PATH = BASE_DIR / "data" / "saved_trips.json"

COLD_PLACES = (
    "manali", "shimla", "leh", "ladakh", "kashmir", "spiti", "auli",
    "switzerland", "alps", "iceland", "norway", "finland", "himalaya",
    "gulmarg", "darjeeling", "gangtok", "sikkim", "tawang",
)

BUDGET_TIERS = ["Budget-friendly", "Moderate", "Premium"]

TRAVEL_STYLES = [
    "Balanced",
    "Adventure",
    "Relaxation",
    "Culture & History",
    "Food & Cafés",
    "Nature & Wildlife",
    "Photography",
]

GROUP_TYPES = ["Solo", "Partner", "Friends", "Family"]

INTEREST_OPTIONS = [
    "Beaches",
    "Mountains",
    "Historical places",
    "Local food",
    "Shopping",
    "Nightlife",
    "Photography",
    "Nature",
    "Local experiences",
]

ACCOMMODATION_OPTIONS = [
    "No specific preference",
    "Budget hostel / guesthouse",
    "Mid-range hotel",
    "Premium hotel / resort",
    "Homestay / local stay",
]

TRANSPORT_OPTIONS = [
    "No specific preference",
    "Public transport",
    "Taxi / cab",
    "Rental vehicle",
    "Walking + public transport",
    "Mix of available options",
]

BUDGET_CATEGORY_LABELS = [
    "Accommodation",
    "Food",
    "Transport",
    "Activities",
    "Emergency & Miscellaneous",
]

PLAN_PRESETS = [
    "Budget-focused",
    "Comfort-focused",
    "Experience-focused",
    "Relaxed",
    "Adventure-oriented",
    "Culture-oriented",
]

READINESS_ITEMS = [
    "Valid government ID / passport & copies saved offline",
    "Confirm accommodation & transit bookings directly with providers",
    "Check 7-day weather forecast 48 hours before departure",
    "Download offline destination map & emergency contact numbers",
    "Keep 10-15% emergency buffer accessible (UPI + cash)",
    "Review local dress codes, permits, or attraction timings",
]

SUGGESTED_CHAT_QUESTIONS = [
    "What can I swap on Day 2 if it rains?",
    "How can I cut 15% from this budget?",
    "Suggest a quieter hidden gem nearby.",
    "Is the current pace realistic for us?",
]
