"""SQLite storage for raw readings, engineered records, predictions and alerts."""
import json
import sqlite3
from pathlib import Path
import pandas as pd
from src.config import CURRENT_COLUMNS, DATABASE_PATH, TORQUE_COLUMNS, RAW_COLUMNS


def get_connection(database_path: Path) -> sqlite3.Connection:
    """Open a connection to the project SQLite database."""
    return sqlite3.connect(database_path)


def initialize_database(database_path: Path) -> None:
    """Create project tables and migrate older JSON raw-data tables when needed."""
    with get_connection(database_path) as connection:
        existing_columns = [row[1] for row in connection.execute("PRAGMA table_info(raw_data)")]
        if existing_columns and existing_columns != RAW_COLUMNS:
            legacy_rows = connection.execute("SELECT timestamp, payload FROM raw_data").fetchall()
            connection.execute("DROP TABLE raw_data")
        else:
            legacy_rows = []
        connection.execute("""CREATE TABLE IF NOT EXISTS raw_data
            (timestamp TEXT, IQARM_1 REAL, IQARM_2 REAL, IQARM_3 REAL,
             IQARM_4 REAL, IQARM_5 REAL, IQARM_6 REAL,
             TRQNM_1 REAL, TRQNM_2 REAL, TRQNM_3 REAL,
             TRQNM_4 REAL, TRQNM_5 REAL, TRQNM_6 REAL)""")
        for timestamp, payload in legacy_rows:
            values = json.loads(payload) if payload else {}
            record = [timestamp, *[values.get(column) for column in CURRENT_COLUMNS + TORQUE_COLUMNS]]
            connection.execute(
                f"INSERT INTO raw_data ({', '.join(RAW_COLUMNS)}) VALUES ({', '.join(['?'] * len(RAW_COLUMNS))})",
                record,
            )
        connection.execute("""CREATE TABLE IF NOT EXISTS processed_data
            (timestamp TEXT, payload TEXT)""")
        connection.execute("""CREATE TABLE IF NOT EXISTS predictions
            (timestamp TEXT, model_name TEXT, anomaly_score REAL, is_anomaly INTEGER, health_status TEXT)""")
        connection.execute("""CREATE TABLE IF NOT EXISTS alerts
            (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, severity TEXT, message TEXT, anomaly_score REAL)""")


def create_database() -> None:
    """Compatibility entry point for the live Telnet collector."""
    initialize_database(DATABASE_PATH)


def insert_sensor_data(row: list) -> None:
    """Insert one collector row: timestamp, six currents, then six torques."""
    if len(row) != len(RAW_COLUMNS):
        raise ValueError(f"Expected {len(RAW_COLUMNS)} values, received {len(row)}")
    with get_connection(DATABASE_PATH) as connection:
        placeholders = ", ".join(["?"] * len(RAW_COLUMNS))
        connection.execute(
            f"INSERT INTO raw_data ({', '.join(RAW_COLUMNS)}) VALUES ({placeholders})", row
        )


def save_dataframe(dataframe: pd.DataFrame, table_name: str, database_path: Path) -> None:
    """Append a dataframe to a table; used for simple report tables when needed."""
    with get_connection(database_path) as connection:
        dataframe.to_sql(table_name, connection, if_exists="append", index=False)


def read_table(table_name: str, database_path: Path) -> pd.DataFrame:
    """Read a complete database table, returning an empty dataframe if unavailable."""
    with get_connection(database_path) as connection:
        try:
            return pd.read_sql_query(f"SELECT * FROM {table_name}", connection)
        except Exception:
            return pd.DataFrame()
