"""
==========================================================
Prediction Result
==========================================================
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class PredictionResult:
    """
    Standard prediction result returned by all AI models.
    """

    health: float

    anomaly: bool

    raw_score: float

    confidence: float

    threshold: Optional[float] = None

    model_name: str = ""

@dataclass
class MotorHealth:
    motor_id: int
    motor_name: str
    health: float
    status: str
    if_result: PredictionResult
    ae_result: PredictionResult

@dataclass
class RobotHealth:
    health: float
    status: str
    if_result: PredictionResult
    ae_result: PredictionResult

@dataclass
class Alert:
    level: str
    motor: str
    message: str