"""Maintenance-facing live monitoring dashboard."""
import sys
from pathlib import Path

import plotly.express as px
import pandas as pd
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[1]))
from app.ui_helpers import apply_industrial_style, live_alerts, long_term_alerts, motor_cards, prepare_readings, render_sidebar
from src.config import DATABASE_PATH
from src.database.database import read_table

st.set_page_config(page_title="KJ264 Robot Monitor", page_icon="🤖", layout="wide")
apply_industrial_style()
render_sidebar()
st.title("AI-Based Robot Servo Motor Health Monitoring")

raw_data = read_table("raw_data", DATABASE_PATH)
if raw_data.empty:
    st.info("No readings available. Start live collection with: python main.py --collect")
    st.stop()
raw_data = prepare_readings(raw_data)
cards = motor_cards(raw_data)
latest_time = raw_data.iloc[-1]["timestamp"]
overall = "Critical" if "Critical" in cards["status"].values else "Warning" if "Warning" in cards["status"].values else "Healthy"
overall_icon = {"Healthy": "🟢", "Warning": "🟡", "Critical": "🔴"}[overall]

header = st.columns(4)
header[0].metric("Robot", "Kawasaki KJ264")
header[1].metric("Robot Status", f"{overall_icon} {overall}")
header[2].metric("Connection", "Connected")
header[3].metric("Last Update", latest_time.strftime("%H:%M:%S"))

st.subheader("Live Motor Status")
for start in (0, 3):
    columns = st.columns(3)
    for column, (_, motor) in zip(columns, cards.iloc[start:start + 3].iterrows()):
        live_anomaly = "YES" if motor["status"] != "Healthy" else "NO"
        column.markdown(f"""<div class='motor-card' style='--status-color:{motor['colour']}'>
            <h4>JT{motor['joint']} &nbsp; {motor['icon']}</h4>
            <span class='badge'>{motor['status']}</span>
            <p>Current: <b>{motor['current']:.2f} A</b></p>
            <p>Torque: <b>{motor['torque']:.2f} Nm</b></p>
            <p>Live anomaly: <b>{live_anomaly}</b></p>
            </div>""", unsafe_allow_html=True)

st.subheader("Live Trends")
selected = st.multiselect("Select motors", [f"JT{i}" for i in range(1, 7)], default=["JT1", "JT2"])
joints = [int(item[2:]) for item in selected]
trend_data = raw_data.tail(300)
left, right = st.columns(2)
with left:
    current_columns = [f"IQARM_{joint}" for joint in joints]
    if current_columns:
        chart = px.line(trend_data, x="timestamp", y=current_columns, title="Current Trend")
        chart.update_layout(hovermode="x unified", xaxis_title="Time", yaxis_title="Current (A)")
        st.plotly_chart(chart, use_container_width=True)
with right:
    torque_columns = [f"TRQNM_{joint}" for joint in joints]
    if torque_columns:
        chart = px.line(trend_data, x="timestamp", y=torque_columns, title="Torque Trend")
        chart.update_layout(hovermode="x unified", xaxis_title="Time", yaxis_title="Torque (Nm)")
        st.plotly_chart(chart, use_container_width=True)

st.subheader("Recent Alerts")
alerts = pd.concat([live_alerts(raw_data), long_term_alerts(raw_data)], ignore_index=True)
if alerts.empty:
    st.success("No live anomalies or maintenance advisories at this time.")
else:
    st.dataframe(alerts.sort_values("Time", ascending=False).head(10), use_container_width=True, hide_index=True)
