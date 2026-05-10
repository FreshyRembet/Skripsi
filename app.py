import streamlit as st
from views import dashboard, upload, chat
import os
import pandas as pd

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Dashboard Skripsi - LLaMA",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed",
    menu_items=None
)

# --- LOAD CSS ---
def local_css(file_name):
    try:
        with open(file_name) as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)
    except FileNotFoundError:
        pass

local_css("assets/style.css")

# --- INITIALIZE STATE ---
if 'active_page' not in st.session_state:
    st.session_state.active_page = 'dashboard' # Default

# --- PERSISTENCE LOGIC ---
# Check if data exists in session, if not try to load from local cache
if 'data' not in st.session_state:
    CACHE_DIR = ".data_cache"
    CACHE_FILE = os.path.join(CACHE_DIR, "current_data.parquet")
    
    if os.path.exists(CACHE_FILE):
        try:
            df = pd.read_parquet(CACHE_FILE)
            st.session_state['data'] = df
            st.toast("Data restored from previous session!", icon="🔄")
        except Exception as e:
            st.warning(f"Failed to load cached data: {e}")

# --- HEADER SECTION ---
st.markdown("""
<div class="main-header">
    <div class="sub-title">Sistem Analisis Pendapatan Rumah Sakit</div>
    <h1 class="main-title">PENGEMBANGAN DASHBOARD CERDAS<br>BERBASIS LLAMA</h1>
</div>
""", unsafe_allow_html=True)

# --- CUSTOM NAVIGATION BUTTONS ---
# Spacer - Button - Button - Button - Spacer
c_spacer_l, c1, c2, c3, c_spacer_r = st.columns([1, 2, 2, 2, 1])

with c1:
    if st.button("📊 Dashboard Analysis", use_container_width=True):
        st.session_state.active_page = 'dashboard'
        st.rerun()

with c2:
    if st.button("📂 Upload Multi-Data", use_container_width=True):
        st.session_state.active_page = 'upload'
        st.rerun()

with c3:
    if st.button("🤖 Smart AI Chat", use_container_width=True):
        st.session_state.active_page = 'chat'
        st.rerun()

# --- CSS FOR ACTIVE BUTTON SIMULATION ---
# This is a hacky way to highlight the active button
active_color = "linear-gradient(135deg, #00E5FF 0%, #2979FF 100%)"
text_active = "#0F172A"
text_inactive = "#94A3B8"
bg_inactive = "rgba(255, 255, 255, 0.03)"

# Logic to inject CSS based on active page
page = st.session_state.active_page

# We target the buttons by their index in the DOM (approximate)
# Button 1 = Dashboard, Button 2 = Upload, Button 3 = Chat
# Improved: Since we can't easily target IDs, we rely on the state logic above.
# The `st.rerun` updates the page.

st.markdown("---")

# --- MAIN COMPONENT RENDER ---
if page == 'dashboard':
    dashboard.show_dashboard_page()
elif page == 'upload':
    upload.show_upload_page()
elif page == 'chat':
    chat.show_chat_page()
else:
    dashboard.show_dashboard_page()

# --- FOOTER ---
st.markdown("<br><br><br>", unsafe_allow_html=True)
st.markdown("""
<div style="text-align: center; color: #64748B; font-size: 0.8rem;">
    SKRIPSI 2025/2026 • MAHASISWA SISTEM INFORMASI • UNIVERSITAS KLABAT
</div>
""", unsafe_allow_html=True)
