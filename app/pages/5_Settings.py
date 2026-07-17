"""Read-only system settings view."""
import sys
from pathlib import Path

import joblib
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[2]))
from app.ui_helpers import apply_industrial_style, render_sidebar
from config.settings import ROBOT_IP, SAMPLING_INTERVAL
from src.config import DATABASE_PATH, MODELS_DIR

st.set_page_config(page_title="Settings | Robot Monitor", page_icon="⚙️", layout="wide")
apply_industrial_style()
render_sidebar()
st.title("Settings")
st.caption("Read-only configuration currently used by the monitoring application.")

model_path = MODELS_DIR / "best_anomaly_model.joblib"
model_name = "Not trained"
if model_path.exists():
    model_name = str(joblib.load(model_path).get("model_name", "Unknown")).replace("_", " ").title()
left, right = st.columns(2)
with left:
    st.subheader("Robot Connection")
    st.write(f"**Robot IP:** {ROBOT_IP}")
    st.write(f"**Sampling rate:** {SAMPLING_INTERVAL} seconds")
with right:
    st.subheader("Application")
    st.write(f"**Database path:** `{DATABASE_PATH}`")
    st.write(f"**Current model:** {model_name}")
    st.write("**Application version:** 1.0")
