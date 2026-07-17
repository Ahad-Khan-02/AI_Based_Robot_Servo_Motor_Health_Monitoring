"""Frontend-only helpers for the maintenance dashboard."""
import pandas as pd
import streamlit as st

from src.alerts.alert_system import motor_indicator, motor_status_history


def apply_industrial_style() -> None:
    """Apply a restrained light industrial HMI style."""
    st.markdown("""<style>
        .block-container {max-width: 1440px; padding-top: 1.3rem;}
        .motor-card {border: 1px solid #d5dbe5; border-left: 5px solid var(--status-color);
            border-radius: 7px; background: #fff; padding: .85rem; min-height: 155px;}
        .motor-card h4 {margin: 0 0 .4rem; color: #1d2939;}
        .motor-card p {margin: .26rem 0; color: #475467;}
        .badge {display: inline-block; border-radius: 14px; padding: .16rem .5rem;
            font-weight: 700; color: var(--status-color); background: #f7f9fc;}
    </style>""", unsafe_allow_html=True)


def render_sidebar() -> None:
    """Render the three maintenance-facing navigation links."""
    with st.sidebar:
        st.title("Robot Monitor")
        st.caption("Kawasaki KJ264")
        st.page_link("streamlit_app.py", label="Dashboard")
        st.page_link("pages/2_Motor_History.py", label="Motor History", icon="📈")
        st.page_link("pages/5_Settings.py", label="Settings")


def status_style(light: str) -> tuple[str, str, str]:
    """Return plain-language status, colour, and icon."""
    return {
        "Green": ("Healthy", "#16803a", "🟢"),
        "Yellow": ("Warning", "#a16207", "🟡"),
        "Red": ("Critical", "#b42318", "🔴"),
    }[light]


def prepare_readings(raw_data: pd.DataFrame) -> pd.DataFrame:
    """Sort existing stored readings for frontend display."""
    data = raw_data.copy()
    data["timestamp"] = pd.to_datetime(data["timestamp"])
    return data.sort_values("timestamp").drop_duplicates(subset="timestamp", keep="last")


def motor_cards(raw_data: pd.DataFrame) -> pd.DataFrame:
    """Build display values for the six latest motor cards."""
    latest = raw_data.iloc[-1]
    rows = []
    for joint in range(1, 7):
        light, _ = motor_indicator(raw_data, joint)
        status, colour, icon = status_style(light)
        rows.append({"joint": joint, "status": status, "colour": colour, "icon": icon,
                     "current": latest[f"IQARM_{joint}"], "torque": latest[f"TRQNM_{joint}"],
                     "time": latest["timestamp"]})
    return pd.DataFrame(rows)


def live_alerts(raw_data: pd.DataFrame) -> pd.DataFrame:
    """Create transient UI alerts for current live deviations."""
    rows = []
    for joint in range(1, 7):
        history = motor_status_history(raw_data, joint)
        latest = history.iloc[-1]
        if latest["motor_status"] == "Green":
            continue
        severity = "Live Critical" if latest["motor_status"] == "Red" else "Live Warning"
        rows.append({"Time": latest["timestamp"], "Motor": f"JT{joint}", "Alert Type": severity,
                     "Message": "Current or torque changed suddenly."})
    return pd.DataFrame(rows)


def monthly_motor_history(raw_data: pd.DataFrame, joint: int) -> pd.DataFrame:
    """Aggregate existing timestamped readings into monthly motor averages."""
    current, torque = f"IQARM_{joint}", f"TRQNM_{joint}"
    data = raw_data[["timestamp", current, torque]].copy()
    data["Month"] = data["timestamp"].dt.to_period("M").dt.to_timestamp()
    return data.groupby("Month", as_index=False).agg(**{
        "Average Current": (current, "mean"), "Average Torque": (torque, "mean"),
    })


def maintenance_advisory(monthly_data: pd.DataFrame) -> tuple[str, float, str, str]:
    """Return a frontend-only long-term trend description and recommendation."""
    if len(monthly_data) < 2 or monthly_data.iloc[0]["Average Current"] == 0:
        return "Insufficient history", 0.0, "Normal", "Continue collecting readings for month-by-month trend analysis."
    first, latest = monthly_data.iloc[0], monthly_data.iloc[-1]
    current_change = (latest["Average Current"] - first["Average Current"]) / abs(first["Average Current"]) * 100
    torque_change = (latest["Average Torque"] - first["Average Torque"]) / max(abs(first["Average Torque"]), 0.001) * 100
    if current_change >= 30:
        return "Increasing", current_change, "Maintenance Due", "Current has increased substantially. Schedule preventive maintenance."
    if current_change >= 10 and torque_change >= 10:
        return "Increasing", current_change, "Maintenance Advisory", "Current and torque are increasing. Check lubrication and mechanical resistance."
    if current_change >= 10:
        return "Increasing", current_change, "Maintenance Advisory", "Current is increasing steadily. Inspect bearings and mechanical load."
    if current_change <= -10:
        return "Decreasing", current_change, "Normal", "Current is decreasing. Continue normal monitoring."
    return "Stable", current_change, "Normal", "No meaningful long-term current increase detected."


def long_term_alerts(raw_data: pd.DataFrame) -> pd.DataFrame:
    """Create frontend maintenance advisories from existing monthly history."""
    rows = []
    for joint in range(1, 7):
        monthly = monthly_motor_history(raw_data, joint)
        direction, increase, status, recommendation = maintenance_advisory(monthly)
        if status == "Normal":
            continue
        rows.append({"Time": raw_data.iloc[-1]["timestamp"], "Motor": f"JT{joint}",
                     "Alert Type": status, "Message": f"Average current {direction.lower()} {increase:.1f}% across available monthly history. {recommendation}"})
    return pd.DataFrame(rows)
