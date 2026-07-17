"""Reusable charts and long-term daily health statistics."""
import pandas as pd
import plotly.express as px
from src.config import CURRENT_COLUMNS, TORQUE_COLUMNS


def daily_statistics(data: pd.DataFrame) -> pd.DataFrame:
    """Calculate daily current/torque trends and a simple health score."""
    frame = data.copy()
    frame["date"] = pd.to_datetime(frame["timestamp"]).dt.date
    frame["mean_current"] = frame[CURRENT_COLUMNS].mean(axis=1)
    frame["mean_torque"] = frame[TORQUE_COLUMNS].mean(axis=1)
    daily = frame.groupby("date").agg(
        daily_average_current=("mean_current", "mean"),
        daily_average_torque=("mean_torque", "mean"),
    ).reset_index()
    daily["rolling_mean_current"] = daily["daily_average_current"].rolling(7, min_periods=1).mean()
    daily["moving_average_torque"] = daily["daily_average_torque"].rolling(7, min_periods=1).mean()
    daily["trend_slope"] = daily["daily_average_current"].diff().fillna(0)
    span = daily["daily_average_current"].max() - daily["daily_average_current"].min()
    daily["health_score"] = 100 if span == 0 else (100 - 100 * (daily["daily_average_current"] - daily["daily_average_current"].min()) / span).clip(0, 100)
    return daily


def line_chart(data: pd.DataFrame, columns: list[str], title: str):
    """Return an interactive time-series line chart for selected columns."""
    return px.line(data, x="timestamp", y=columns, title=title)
