"""Paths and Kawasaki robot settings shared by collection and analysis code."""
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
DATABASE_DIR = DATA_DIR / "database"
MODEL_DIR = PROJECT_ROOT / "models"
LOG_DIR = PROJECT_ROOT / "logs"

CSV_PATH = RAW_DATA_DIR / "robot_sensor_data.csv"
DATABASE_PATH = DATABASE_DIR / "robot_health.db"

# Environment variables override these supplied local-network defaults.
ROBOT_IP = os.getenv("ROBOT_IP", "192.168.0.2")
ROBOT_PORT = int(os.getenv("ROBOT_PORT", "23"))
USERNAME = os.getenv("ROBOT_USERNAME", "as")
NUM_AXES = int(os.getenv("NUM_AXES", "6"))
SAMPLING_INTERVAL = float(os.getenv("SAMPLING_INTERVAL", "1.0"))


SHORT_TERM_WINDOW = 30
LONG_TERM_WINDOW = 500
TREND_ANALYSIS_INTERVAL = 3600

GREEN_THRESHOLD = 0.3
YELLOW_THRESHOLD = 0.6
RED_THRESHOLD = 0.8

GREEN_THRESHOLD = 0.3
YELLOW_THRESHOLD = 0.6
RED_THRESHOLD = 0.8

FEATURE_WINDOW = 5

for folder in (RAW_DATA_DIR, PROCESSED_DATA_DIR, DATABASE_DIR, MODEL_DIR, LOG_DIR):
    folder.mkdir(parents=True, exist_ok=True)
