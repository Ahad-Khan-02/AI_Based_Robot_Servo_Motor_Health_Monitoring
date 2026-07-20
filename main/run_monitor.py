"""
==========================================================
Live Robot Monitoring
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Performs real-time robot monitoring.

Responsibilities:
- Collect live robot data
- Save raw data
- Perform AI predictions
- Store predictions
- Generate alerts

Author : Ahad
"""

import logging
import sys
import time
from pathlib import Path

from preprocessing import encoder


# ----------------------------------------------------------
# Add project root to Python path
# ----------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))


from database.database import RobotDatabase

from models.prediction_engine import PredictionEngine

from data.robot_collector import RobotCollector

logging.basicConfig(

    level=logging.INFO,

    format="%(asctime)s | %(levelname)s | %(message)s"

)

# logger = logging.getLogger(__name__)

# sample = await RobotCollector.get_sample()

# sample["program_encoded"] = encoder.encode(
#     sample["program"]
# )

# prediction = engine.add_sample(sample)