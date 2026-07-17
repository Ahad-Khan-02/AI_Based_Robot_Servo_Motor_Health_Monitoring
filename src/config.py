"""Application paths and data-column definitions.

Robot connection values live in :mod:`config.settings` so the Telnet collector
and the rest of the project use the same configuration.
"""
from config.settings import (
    CSV_PATH,
    DATA_DIR,
    DATABASE_PATH,
    MODEL_DIR as MODELS_DIR,
    NUM_AXES,
    PROJECT_ROOT as ROOT_DIR,
    PROCESSED_DATA_DIR as PROCESSED_DIR,
    RAW_DATA_DIR as RAW_DIR,
    ROBOT_IP,
    ROBOT_PORT,
    SAMPLING_INTERVAL,
    USERNAME,
)

REPORTS_DIR = ROOT_DIR / "reports"
JOINTS = range(1, NUM_AXES + 1)
CURRENT_COLUMNS = [f"IQARM_{joint}" for joint in JOINTS]
TORQUE_COLUMNS = [f"TRQNM_{joint}" for joint in JOINTS]
RAW_COLUMNS = ["timestamp", *CURRENT_COLUMNS, *TORQUE_COLUMNS]

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
