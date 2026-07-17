"""Data loading and beginner-friendly cleaning functions."""
from pathlib import Path
import pandas as pd
from src.config import RAW_COLUMNS


def load_csv(csv_path: Path) -> pd.DataFrame:
    """Load robot CSV data and validate its 13 current/torque columns."""
    data = pd.read_csv(csv_path)
    data.columns = [str(column).strip() for column in data.columns]
    lower_names = {column.lower(): column for column in data.columns}
    if "timestamp" not in data.columns and "timestamp" in lower_names:
        data = data.rename(columns={lower_names["timestamp"]: "timestamp"})
    missing = set(RAW_COLUMNS) - set(data.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {sorted(missing)}")
    return data[RAW_COLUMNS].copy()


def clean_data(data: pd.DataFrame) -> pd.DataFrame:
    """Parse timestamps, remove duplicates, fill small gaps and sort readings."""
    cleaned = data.copy()
    cleaned["timestamp"] = pd.to_datetime(cleaned["timestamp"], errors="coerce")
    cleaned = cleaned.dropna(subset=["timestamp"]).drop_duplicates(subset=["timestamp"])
    numeric_columns = [column for column in cleaned.columns if column != "timestamp"]
    cleaned[numeric_columns] = cleaned[numeric_columns].apply(pd.to_numeric, errors="coerce")
    cleaned[numeric_columns] = cleaned[numeric_columns].interpolate(limit_direction="both")
    cleaned = cleaned.dropna().sort_values("timestamp").reset_index(drop=True)
    return cleaned


def store_raw_data(data: pd.DataFrame, connection) -> None:
    """Store validated current and torque readings in explicit SQLite columns."""
    records = []
    for _, row in data.iterrows():
        records.append([row["timestamp"].isoformat(), *[row[column] for column in RAW_COLUMNS[1:]]])
    placeholders = ", ".join(["?"] * len(RAW_COLUMNS))
    connection.executemany(
        f"INSERT INTO raw_data ({', '.join(RAW_COLUMNS)}) VALUES ({placeholders})", records
    )
