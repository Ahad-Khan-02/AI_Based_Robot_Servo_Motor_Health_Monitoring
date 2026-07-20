"""Build compact current and torque trend features."""
import json
import numpy as np
import pandas as pd
from src.config import CURRENT_COLUMNS, TORQUE_COLUMNS


import numpy as np
import pandas as pd
from src.config import CURRENT_COLUMNS, TORQUE_COLUMNS

def create_features(data: pd.DataFrame, window: int = 5) -> pd.DataFrame:
    """
    Create features for live anomaly detection and long-term monitoring.
    """

    features = pd.DataFrame()
    features["timestamp"] = data["timestamp"]

    # ---------------------------------------------------
    # Keep raw joint values (important for motor analysis)
    # ---------------------------------------------------

    for column in CURRENT_COLUMNS:
        features[column] = data[column]

    for column in TORQUE_COLUMNS:
        features[column] = data[column]

    # ---------------------------------------------------
    # Overall Current Statistics
    # ---------------------------------------------------

    features["mean_current"] = data[CURRENT_COLUMNS].mean(axis=1)
    features["std_current"] = data[CURRENT_COLUMNS].std(axis=1).fillna(0)
    features["max_current"] = data[CURRENT_COLUMNS].max(axis=1)
    features["min_current"] = data[CURRENT_COLUMNS].min(axis=1)

    # ---------------------------------------------------
    # Overall Torque Statistics
    # ---------------------------------------------------

    features["mean_torque"] = data[TORQUE_COLUMNS].mean(axis=1)
    features["std_torque"] = data[TORQUE_COLUMNS].std(axis=1).fillna(0)
    features["max_torque"] = data[TORQUE_COLUMNS].max(axis=1)
    features["min_torque"] = data[TORQUE_COLUMNS].min(axis=1)

    # ---------------------------------------------------
    # Current Change Per Motor
    # ---------------------------------------------------

    for column in CURRENT_COLUMNS:
        features[f"{column}_change"] = data[column].diff().fillna(0)

    # ---------------------------------------------------
    # Torque Change Per Motor
    # ---------------------------------------------------

    for column in TORQUE_COLUMNS:
        features[f"{column}_change"] = data[column].diff().fillna(0)

    # ---------------------------------------------------
    # Rolling Statistics
    # ---------------------------------------------------

    features["current_moving_average"] = (
        features["mean_current"]
        .rolling(window, min_periods=1)
        .mean()
    )

    features["current_rolling_std"] = (
        features["mean_current"]
        .rolling(window, min_periods=1)
        .std()
        .fillna(0)
    )

    features["torque_moving_average"] = (
        features["mean_torque"]
        .rolling(window, min_periods=1)
        .mean()
    )

    features["torque_rolling_std"] = (
        features["mean_torque"]
        .rolling(window, min_periods=1)
        .std()
        .fillna(0)
    )

    # ---------------------------------------------------
    # Current / Torque Ratio
    # ---------------------------------------------------

    features["current_torque_ratio"] = (
        features["mean_current"].abs() /
        features["mean_torque"].abs().replace(0, np.nan)
    )

    features["current_torque_ratio"] = (
        features["current_torque_ratio"]
        .fillna(0)
    )

    return features


def store_processed_data(features: pd.DataFrame, connection) -> None:
    """Store engineered rows as JSON in SQLite for later dashboard use."""
    records = [(row["timestamp"].isoformat(), json.dumps(row.drop("timestamp").to_dict()))
               for _, row in features.iterrows()]
    connection.executemany("INSERT INTO processed_data (timestamp, payload) VALUES (?, ?)", records)


def numeric_feature_columns(features: pd.DataFrame) -> list[str]:
    """Return model input columns, excluding the timestamp."""
    return [column for column in features.columns if column != "timestamp"]
