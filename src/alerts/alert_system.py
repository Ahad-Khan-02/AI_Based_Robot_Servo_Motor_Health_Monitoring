"""Convert anomaly scores into easy-to-understand maintenance alerts."""
import pandas as pd

WARNING_THRESHOLD = 0.60
CRITICAL_THRESHOLD = 0.80


def motor_indicator(raw_data: pd.DataFrame, joint: int, history_size: int = 200) -> tuple[str, float]:
    """Return a simple Green/Yellow/Red light from recent joint readings.

    This is a live visual guide, not a replacement for the saved AI anomaly
    prediction. It compares the latest current and torque values to recent
    readings from the same joint.
    """
    current_column = f"IQARM_{joint}"
    torque_column = f"TRQNM_{joint}"
    history = raw_data.tail(history_size)
    latest = history.iloc[-1]
    deviations = []
    for column in (current_column, torque_column):
        standard_deviation = history[column].std(ddof=0)
        if pd.isna(standard_deviation) or standard_deviation == 0:
            deviations.append(0.0)
        else:
            deviations.append(abs(latest[column] - history[column].mean()) / standard_deviation)
    score = max(deviations)
    if score >= 3:
        return "Red", score
    if score >= 2:
        return "Yellow", score
    return "Green", score


def motor_status_history(raw_data: pd.DataFrame, joint: int, window: int = 30) -> pd.DataFrame:
    """Mark each timestamp Green, Yellow, or Red for one motor.

    A reading is compared with the previous readings in a rolling window. This
    gives the dashboard a simple motor-specific list of unusual timestamps.
    """
    current_column = f"IQARM_{joint}"
    torque_column = f"TRQNM_{joint}"
    history = raw_data.sort_values("timestamp").drop_duplicates(subset="timestamp", keep="last").copy()
    scores = []
    for column in (current_column, torque_column):
        baseline = history[column].shift(1)
        mean = baseline.rolling(window, min_periods=10).mean()
        standard_deviation = baseline.rolling(window, min_periods=10).std(ddof=0)
        score = ((history[column] - mean).abs() / standard_deviation.replace(0, float("nan"))).fillna(0)
        scores.append(score)
    history["deviation_score"] = pd.concat(scores, axis=1).max(axis=1)
    history["motor_status"] = "Green"
    history.loc[history["deviation_score"] >= 2, "motor_status"] = "Yellow"
    history.loc[history["deviation_score"] >= 3, "motor_status"] = "Red"
    return history


def create_alerts(predictions: pd.DataFrame) -> pd.DataFrame:
    """
    Convert live AI predictions into dashboard alerts.
    """

    alerts = []

    for _, row in predictions.iterrows():

        score = row["anomaly_score"]

        if score >= CRITICAL_THRESHOLD:

            severity = "Critical"

            message = (
                "Abnormal servo motor behaviour detected."
            )

        elif score >= WARNING_THRESHOLD:

            severity = "Warning"

            message = (
                "Servo motor behaviour deviates from normal."
            )

        else:

            severity = "Healthy"

            message = (
                "Servo motor operating normally."
            )

        alerts.append({

            "timestamp": row["timestamp"],

            "motor": row.get("motor", "All"),

            "alert_type": "Live",

            "severity": severity,

            "message": message,

            "anomaly_score": score,

        })

    return pd.DataFrame(alerts)
