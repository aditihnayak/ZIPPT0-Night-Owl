"""Minimal Streamlit wrapper embedding the self-contained ZIPPT0 dashboard.

Preserves dashboard/index.html verbatim — zero changes to calculations,
visual design, tabs, filters, SVG charts, Break-Even Simulator, or Ask-the-Data.

Run locally:
    streamlit run dashboard/streamlit_app.py
"""

from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

DASHBOARD_HTML_PATH = Path(__file__).resolve().parent / "index.html"

st.set_page_config(
    page_title="ZIPPT0 — Night Owl Intelligence",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Match dashboard background and remove default Streamlit outer padding
st.markdown(
    """
    <style>
      .stApp { background-color: #0b1020; }
      header[data-testid="stHeader"] { background: transparent; height: 0; min-height: 0; }
      .block-container { padding: 0 !important; max-width: 100% !important; }
      iframe { border: none !important; display: block; width: 100%; }
      footer { visibility: hidden; height: 0; }
    </style>
    """,
    unsafe_allow_html=True,
)

if not DASHBOARD_HTML_PATH.exists():
    st.error(f"Dashboard file not found at: {DASHBOARD_HTML_PATH}")
    st.stop()

dashboard_html = DASHBOARD_HTML_PATH.read_text(encoding="utf-8")
components.html(dashboard_html, height=1350, scrolling=True)
