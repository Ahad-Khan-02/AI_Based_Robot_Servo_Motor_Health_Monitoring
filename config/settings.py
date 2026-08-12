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

# A model is evaluated only on a complete, homogeneous active window.  These
# values describe telemetry state; they are not fault thresholds.
MIN_VALID_WINDOW_SAMPLES = WINDOW_SIZE
STATE_CONSTANT_STD_THRESHOLD = 0.05
UNKNOWN_PROGRAM_POLICY = "skip"

# Health is an index derived from model-reference distributions, not a
# probability.  Status limits are learned during training and saved in
# health_calibration.json.  These legacy values are only a safe compatibility
# fallback for the existing, versioned model artifacts (historic P5/median).
LEGACY_MOTOR_STATUS_THRESHOLDS = {"critical": 13.97, "warning": 76.01}
LEGACY_OVERALL_STATUS_THRESHOLDS = {"critical": 21.51, "warning": 60.98}
IF_HEALTH_WEIGHT = 0.40
AE_HEALTH_WEIGHT = 0.60
ALERT_PERSISTENCE_WINDOWS = 3

# ==========================================================
# ENGINEERING THRESHOLD SETTINGS
# ==========================================================

# Independent engineering/reference current limits used for
# absolute-value threshold monitoring.  These were derived from
# the stored robot telemetry as reference percentiles, while the
# observed peaks are preserved separately for transparency.
THRESHOLD_ALERT_ENABLED = True
THRESHOLD_ALERT_CONSECUTIVE_SAMPLES = 3
THRESHOLD_ALERT_RESET_SAMPLES = 1
CURRENT_THRESHOLD_PERCENTILE = 99.5
CURRENT_THRESHOLD_SOURCE = "REFERENCE_PERCENTILE"

MOTOR_CURRENT_THRESHOLDS = {
    "JT1": 9.07,
    "JT2": 17.61,
    "JT3": 4.53,
    "JT4": 1.51,
    "JT5": 2.01,
    "JT6": 0.59,
}

MOTOR_CURRENT_REFERENCE_PEAKS = {
    "JT1": 12.22984,
    "JT2": 22.98366,
    "JT3": 5.96703,
    "JT4": 2.26515,
    "JT5": 2.35382,
    "JT6": 1.06405,
}

MOTOR_CURRENT_THRESHOLD_METADATA = {
    motor: {
        "source": CURRENT_THRESHOLD_SOURCE,
        "percentile": CURRENT_THRESHOLD_PERCENTILE,
        "threshold": threshold,
        "reference_peak": MOTOR_CURRENT_REFERENCE_PEAKS[motor],
    }
    for motor, threshold in MOTOR_CURRENT_THRESHOLDS.items()
}

# Isolation Forest

ISOLATION_FOREST_CONTAMINATION = 0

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
