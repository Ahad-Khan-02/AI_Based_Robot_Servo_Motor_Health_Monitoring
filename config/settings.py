"""
==========================================================
Project : AI-Based Robot Motor Current Waveform Monitoring
Company : IMC
Author  : Ahad
==========================================================

This file contains all configurable settings used throughout
the project.

Changing values here automatically updates the entire project.
"""

from pathlib import Path

# ==========================================================
# PROJECT PATHS
# ==========================================================

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Storage folder
STORAGE_FOLDER = PROJECT_ROOT / "storage"

# CSV backup folder
CSV_FOLDER = STORAGE_FOLDER / "csv"

# SQLite database
DATABASE_PATH = STORAGE_FOLDER / "database.db"

# Machine Learning models
MODEL_FOLDER = PROJECT_ROOT / "storage" / "saved_models"
MODELS_DIR = MODEL_FOLDER

# ==========================================================
# ROBOT SETTINGS
# ==========================================================

ROBOT_ID = "Robot_01"

ROBOT_IP = "192.168.0.2"

ROBOT_PORT = 23

USERNAME = "as"

NUM_MOTORS = 6

MOTOR_NAMES = [
    "JT1",
    "JT2",
    "JT3",
    "JT4",
    "JT5",
    "JT6",
]

CURRENT_PREFIX = "iqarm"
TORQUE_PREFIX = "trqnm"

# ==========================================================
# DATA COLLECTION SETTINGS
# ==========================================================

READ_TIMEOUT = 2          # seconds

LOOP_INTERVAL = 1.0       # seconds
SAMPLING_INTERVAL = LOOP_INTERVAL

# ==========================================================
# AI SETTINGS
# ==========================================================

# Current threshold used to determine whether robot
# is actually moving or simply waiting.

CURRENT_ACTIVITY_THRESHOLD = 0.5
WINDOW_SIZE = 20

# Isolation Forest

ISOLATION_FOREST_CONTAMINATION = 0.001

ISOLATION_FOREST_TREES = 200

RANDOM_STATE = 42

IF_CONTAMINATION = ISOLATION_FOREST_CONTAMINATION


# Autoencoder
AE_LEARNING_RATE = 0.001
AE_EPOCHS = 50
AE_BATCH_SIZE = 32
AE_VALIDATION_SPLIT = 0.2
AE_THRESHOLD_PERCENTILE = 95
AE_PATIENCE = 8


# ==========================================================
# HOURLY SUMMARY
# ==========================================================

SUMMARY_INTERVAL_HOURS = 1

# ==========================================================
# DASHBOARD
# ==========================================================

DASHBOARD_REFRESH_SECONDS = 1

# ==========================================================
# CREATE REQUIRED FOLDERS
# ==========================================================

CSV_FOLDER.mkdir(parents=True, exist_ok=True)

MODEL_FOLDER.mkdir(parents=True, exist_ok=True)

STORAGE_FOLDER.mkdir(parents=True, exist_ok=True)

# ==========================================================
# PROGRAM SETTINGS
# ==========================================================

# Minimum samples required before a newly discovered
# program is considered ready for model retraining.

MIN_PROGRAM_SAMPLES = 300