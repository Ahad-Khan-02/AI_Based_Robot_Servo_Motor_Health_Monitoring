"""Long-term maintenance history for one selected motor."""
import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[2]))
from app.ui_helpers import apply_industrial_style, maintenance_advisory, monthly_motor_history, prepare_readings, render_sidebar
from src.config import DATABASE_PATH
from src.database.database import read_table

st.set_page_config(page_title="Motor History | KJ264", page_icon="📈", layout="wide")
apply_industrial_style()
render_sidebar()
st.title("Motor History")
st.caption("Review long-term current and torque behavior for preventive maintenance.")

data = read_table("raw_data", DATABASE_PATH)
if data.empty:
    st.info("No stored readings are available yet.")
    st.stop()
data = prepare_readings(data)
joint = st.selectbox("Select motor", range(1, 7), format_func=lambda item: f"JT{item}")
current, torque = f"IQARM_{joint}", f"TRQNM_{joint}"

summary = st.columns(2)
summary[0].metric("Average Current", f"{data[current].mean():.2f} A")
summary[1].metric("Average Torque", f"{data[torque].mean():.2f} Nm")

recent = data.tail(500)
left, right = st.columns(2)
with left:
    chart = px.line(recent, x="timestamp", y=current, title=f"JT{joint} Current History")
    chart.update_layout(xaxis_title="Time", yaxis_title="Current (A)", hovermode="x unified")
    st.plotly_chart(chart, use_container_width=True)
with right:
    chart = px.line(recent, x="timestamp", y=torque, title=f"JT{joint} Torque History")
    chart.update_layout(xaxis_title="Time", yaxis_title="Torque (Nm)", hovermode="x unified")
    st.plotly_chart(chart, use_container_width=True)

st.subheader("Month-by-Month Current Trend")
monthly = monthly_motor_history(data, joint)
direction, increase, status, recommendation = maintenance_advisory(monthly)
trend, change, maintenance = st.columns(3)
trend.metric("Trend Direction", direction)
change.metric("Current Increase", f"{increase:+.1f}%")
maintenance.metric("Maintenance Status", status)

if len(monthly) < 2:
    st.info("Month-by-month analysis will appear after readings are available in at least two calendar months.")
else:
    chart = px.line(monthly, x="Month", y=["Average Current", "Average Torque"], markers=True, title=f"JT{joint} Monthly Average Readings")
    chart.update_layout(xaxis_title="Month", yaxis_title="Average reading")
    st.plotly_chart(chart, use_container_width=True)
    st.dataframe(monthly, use_container_width=True, hide_index=True)

st.subheader("Maintenance Recommendation")
if status == "Normal":
    st.success(recommendation)
elif status == "Maintenance Advisory":
    st.info(recommendation)
else:
    st.warning(recommendation)
