# pages/settings.py
"""Settings Page for SmartScreen AI — Stub Implementation."""

import streamlit as st

st.set_page_config(
    page_title="Settings | SmartScreen AI",
    page_icon=":material/settings:",
    layout="wide",
)

st.title("Settings", icon=":material/settings:")
st.caption("Configure your SmartScreen AI preferences")

st.divider()

# ─── Appearance ──────────────────────────────────────────────────────────────

st.subheader("Appearance", icon=":material/palette:")
st.caption("Customize the look and feel of SmartScreen AI")

theme_col1, theme_col2 = st.columns(2)
with theme_col1:
    st.toggle("Dark theme", value=True, disabled=True, help="Dark theme is currently the only supported theme")
with theme_col2:
    st.toggle("Compact mode", value=False, help="Reduce spacing for dense layouts")

st.divider()

# ─── Model ────────────────────────────────────────────────────────────────────

st.subheader("Model", icon=":material/psychology:")
st.caption("Configure the AI model settings")

model_col1, model_col2 = st.columns(2)
with model_col1:
    st.text_input("Current model", value="SBERT + Logistic Regression", disabled=True)
    st.text_input("Embedding model", value="all-MiniLM-L6-v2", disabled=True)
with model_col2:
    st.selectbox("Device", ["CUDA (GPU)", "CPU"], index=0, disabled=True, help="Inference device")
    st.number_input("Batch size", value=64, min_value=1, max_value=256, disabled=True, help="Inference batch size")

st.divider()

# ─── Processing ───────────────────────────────────────────────────────────────

st.subheader("Processing", icon=":material/speed:")
st.caption("Configure resume processing limits")

proc_col1, proc_col2 = st.columns(2)
with proc_col1:
    st.number_input("Max file size (MB)", value=16, min_value=1, max_value=100, help="Maximum upload size per file")
with proc_col2:
    st.number_input("Batch limit", value=50, min_value=1, max_value=200, help="Maximum files per batch")

st.divider()

# ─── About ────────────────────────────────────────────────────────────────────

st.subheader("About", icon=":material/info:")
st.caption("SmartScreen AI v1.0.0")
st.caption("Built with Streamlit, PyTorch, and Sentence Transformers")
st.caption("© 2024 SmartScreen AI — Smarter Hiring, Brighter Teams.")