"""Premium dark travel-tech SaaS styling with dynamic backgrounds, frosted glass, and timeline cards."""

from __future__ import annotations

import streamlit as st

from backend.utils.text_utils import resolve_destination_theme

_CSS_TEMPLATE = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
    :root {
        --route-accent: __ACCENT__;
        --route-teal: #2dd4bf;
        --route-glow: __GLOW__;
    }

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }

    .stApp {
        background-color: #050d1a;
        __BG_CSS__
        color: #f8fafc;
    }

    #MainMenu, footer, [data-testid="stDecoration"], [data-testid="stToolbar"] {
        visibility: hidden;
        height: 0;
    }
    header { background: transparent !important; }

    .block-container {
        max-width: 1220px;
        padding-top: 1.4rem;
        padding-bottom: 4rem;
    }

    /* Compact Active Trip Top Bar */
    .active-trip-bar {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.6rem;
        background: rgba(6, 15, 28, 0.82);
        border: 1px solid var(--route-glow);
        border-radius: 14px;
        padding: 0.65rem 1.1rem;
        margin-bottom: 0.9rem;
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
        box-shadow: 0 8px 28px rgba(0, 0, 0, 0.35);
        font-size: 0.9rem;
    }
    .active-trip-route {
        font-weight: 700;
        color: var(--route-accent);
    }
    .active-trip-meta {
        color: #cbd8e6;
        font-size: 0.85rem;
    }

    /* Hero */
    .hero {
        padding: 1.2rem 1rem 1rem 1rem;
        text-align: center;
    }
    .hero-badge {
        display: inline-block;
        padding: 0.36rem 0.95rem;
        border-radius: 999px;
        background: rgba(6, 15, 28, 0.72);
        border: 1px solid var(--route-glow);
        color: var(--route-accent);
        font-size: 0.8rem;
        font-weight: 600;
        margin-bottom: 0.65rem;
        backdrop-filter: blur(14px);
    }
    .hero-title {
        font-size: clamp(2.2rem, 4.5vw, 3.4rem);
        font-weight: 800;
        letter-spacing: -1.5px;
        margin: 0;
        background: linear-gradient(90deg, #ffffff, var(--route-accent));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .hero-subtitle {
        font-size: clamp(0.95rem, 1.8vw, 1.06rem);
        color: #d3deea;
        margin-top: 0.45rem;
        max-width: 680px;
        margin-left: auto;
        margin-right: auto;
    }

    /* High-Contrast Frosted Glass Cards */
    .glass-card {
        background: rgba(6, 15, 28, 0.78);
        border: 1px solid rgba(255, 255, 255, 0.14);
        border-radius: 18px;
        padding: 1.25rem;
        min-height: 156px;
        height: 100%;
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
        transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
        margin-bottom: 0.75rem;
    }
    .glass-card:hover {
        transform: translateY(-3px);
        border-color: var(--route-accent);
        box-shadow: 0 12px 30px var(--route-glow);
    }
    .card-title {
        font-size: 1.02rem;
        font-weight: 700;
        color: #ffffff;
        margin-bottom: 0.35rem;
    }
    .card-text {
        color: #c9d6e4;
        font-size: 0.88rem;
        line-height: 1.48;
    }

    /* Timeline Day Cards */
    .day-card {
        background: rgba(6, 15, 28, 0.82);
        border: 1px solid rgba(255, 255, 255, 0.14);
        border-left: 4px solid var(--route-accent);
        border-radius: 16px;
        padding: 1.2rem 1.35rem;
        margin-bottom: 0.75rem;
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
        box-shadow: 0 14px 36px rgba(0, 0, 0, 0.36);
    }
    .day-header {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.5rem;
        margin-bottom: 0.9rem;
        border-bottom: 1px solid rgba(255, 255, 255, 0.10);
        padding-bottom: 0.55rem;
    }
    .day-title {
        font-size: 1.12rem;
        font-weight: 700;
        color: var(--route-accent);
    }
    .day-meta {
        font-size: 0.82rem;
        color: #c7d5e4;
        background: rgba(255, 255, 255, 0.08);
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
    }
    .timeline {
        border-left: 2px solid rgba(255, 255, 255, 0.16);
        margin-left: 0.45rem;
        padding-left: 1.1rem;
    }
    .timeline-item {
        position: relative;
        margin-bottom: 0.85rem;
        line-height: 1.5;
        font-size: 0.94rem;
        color: #eef4fb;
    }
    .timeline-item:last-child { margin-bottom: 0.15rem; }
    .timeline-dot {
        position: absolute;
        left: -1.48rem;
        top: 0.25rem;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        background: var(--route-accent);
        box-shadow: 0 0 8px var(--route-glow);
    }
    .timeline-head {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.4rem;
        margin-bottom: 0.2rem;
    }
    .slot-badge {
        display: inline-block;
        font-weight: 700;
        font-size: 0.78rem;
        padding: 0.15rem 0.55rem;
        border-radius: 8px;
    }
    .slot-morning { background: rgba(255, 193, 7, 0.20); color: #ffd666; }
    .slot-afternoon { background: rgba(56, 239, 125, 0.18); color: #7ef7b0; }
    .slot-evening { background: rgba(162, 155, 254, 0.22); color: #c7c2ff; }
    .env-badge {
        font-size: 0.74rem;
        font-weight: 600;
        padding: 0.12rem 0.5rem;
        border-radius: 999px;
        border: 1px solid rgba(255, 255, 255, 0.16);
    }
    .env-outdoor { background: rgba(56, 189, 248, 0.14); color: #7dd3fc; }
    .env-indoor { background: rgba(244, 114, 182, 0.14); color: #f9a8d4; }

    /* Summary Strip & Section Containers */
    .summary-strip {
        background: rgba(6, 15, 28, 0.80);
        border: 1px solid var(--route-glow);
        border-radius: 16px;
        padding: 1rem 1.25rem;
        margin-bottom: 1rem;
        backdrop-filter: blur(18px);
    }
    .st-key-planner,
    .st-key-voice_box,
    .st-key-budget_box,
    .st-key-refine_box,
    .st-key-reach_box {
        background: rgba(6, 15, 28, 0.78);
        border: 1px solid rgba(255, 255, 255, 0.14);
        border-radius: 20px;
        padding: 1.35rem;
        margin-bottom: 1rem;
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
    }

    /* Form Controls */
    [data-testid="stWidgetLabel"] p, label p { color: #dbe7f3 !important; }
    .stTextInput input,
    .stNumberInput input,
    .stDateInput input,
    div[data-baseweb="select"] > div,
    div[data-baseweb="base-input"] {
        background: rgba(7, 17, 31, 0.78) !important;
        color: #f5f7fa !important;
        border-color: rgba(255, 255, 255, 0.22) !important;
    }

    /* Buttons */
    .stButton > button,
    .stDownloadButton > button {
        background: linear-gradient(90deg, #2563eb, #00b4be);
        color: #ffffff;
        border: 0;
        border-radius: 12px;
        font-weight: 700;
        min-height: 44px;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .stButton > button:hover,
    .stDownloadButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 8px 24px var(--route-glow);
        color: #ffffff;
    }

    [data-testid="stMetricValue"] { color: var(--route-accent); }
    [data-testid="stMetricLabel"] p { color: #dbe7f3 !important; }

    .custom-footer {
        text-align: center;
        color: #9db0c4;
        margin-top: 2.5rem;
        font-size: 0.84rem;
    }

    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.8rem;
            padding-right: 0.8rem;
            padding-top: 0.9rem;
        }
        .day-card { padding: 0.95rem; }
        .st-key-planner, .st-key-voice_box, .st-key-budget_box, .st-key-refine_box, .st-key-reach_box {
            padding: 1rem;
            border-radius: 14px;
        }
    }
</style>
"""


def inject_theme(
    destination: str = "",
    interests: list[str] | None = None,
    minimal_mode: bool = False,
) -> None:
    """Inject the Route AI dark SaaS theme CSS with destination-aware background or Minimal Dark Mode."""
    theme = resolve_destination_theme(destination, interests)
    if minimal_mode:
        bg_css = "background-image: linear-gradient(180deg, #050c17 0%, #0a1628 100%);"
    else:
        bg_css = (
            "background-image: "
            "linear-gradient(180deg, rgba(5, 14, 26, 0.56) 0%, rgba(5, 14, 26, 0.86) 50%, rgba(5, 14, 26, 0.97) 100%), "
            f"url('{theme['url']}'); "
            "background-size: cover; background-position: center; background-attachment: fixed;"
        )

    css = (
        _CSS_TEMPLATE
        .replace("__BG_CSS__", bg_css)
        .replace("__ACCENT__", theme["accent"])
        .replace("__GLOW__", theme["glow"])
    )
    st.markdown(css, unsafe_allow_html=True)
