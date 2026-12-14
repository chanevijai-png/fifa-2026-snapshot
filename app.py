"""Entry point: sets up the sidebar menu and the shared look, then runs the chosen page."""
import streamlit as st

import filters
import ui

st.set_page_config(page_title="FIFA 2026 Snapshot", page_icon="⚽", layout="wide")
ui.setup_page()

pages = [
    st.Page("home.py", title="Home", icon=":material/home:", default=True),
    st.Page("views/1_Overview.py", title="Overview", icon=":material/insights:"),
    st.Page("views/2_Teams.py", title="Teams", icon=":material/flag:"),
    st.Page("views/3_Players.py", title="Players", icon=":material/directions_run:"),
    st.Page("views/4_Match_Centre.py", title="Match Centre", icon=":material/stadium:"),
    st.Page("views/5_Credits.py", title="Credits", icon=":material/photo_library:"),
]

with st.sidebar:
    st.markdown(
        f'<div style="font-family:\'Space Grotesk\',sans-serif; font-weight:700; font-size:1.5rem; line-height:1;">'
        f'<span class="grad-text">WORLD CUP 26</span></div>'
        f'<div style="color:{ui.MUTED}; font-size:0.8rem; margin:4px 0 8px;">48 teams · 104 matches · 16 cities</div>',
        unsafe_allow_html=True,
    )

nav = st.navigation(pages)
filters.render_sidebar()  # drawn on every page, so the choices carry over
nav.run()
