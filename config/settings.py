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
MODEL_FOLDER = PROJECT_ROOT / "models"

# ==========================================================
# ROBOT SETTINGS
# ==========================================================

ROBOT_ID = "Robot_01"

ROBOT_IP = "192.168.0.2"

ROBOT_PORT = 23

USERNAME = "as"

# ==========================================================
# DATA COLLECTION SETTINGS
# ==========================================================

NUMBER_OF_MOTORS = 6

READ_TIMEOUT = 2          # seconds

LOOP_INTERVAL = 1.0       # seconds

# ==========================================================
# AI SETTINGS
# ==========================================================

# Current threshold used to determine whether robot
# is actually moving or simply waiting.

CURRENT_ACTIVITY_THRESHOLD = 0.5

# Isolation Forest

ISOLATION_FOREST_CONTAMINATION = 0.05

ISOLATION_FOREST_TREES = 200

RANDOM_STATE = 42

# ==========================================================
# HOURLY SUMMARY
# ==========================================================

SUMMARY_INTERVAL_HOURS = 1

# ==========================================================
# DASHBOARD
# ==========================================================

DASHBOARD_REFRESH_SECONDS = 2

# ==========================================================
# CREATE REQUIRED FOLDERS
# ==========================================================

CSV_FOLDER.mkdir(parents=True, exist_ok=True)

MODEL_FOLDER.mkdir(parents=True, exist_ok=True)

STORAGE_FOLDER.mkdir(parents=True, exist_ok=True)