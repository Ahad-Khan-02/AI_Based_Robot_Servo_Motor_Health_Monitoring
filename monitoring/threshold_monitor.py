"""
==========================================================
Simple Current Threshold Monitor
AI-Based Robot Servo Motor Health Monitoring
==========================================================

Detects a current-limit crossing with a tiny amount of state:
alert once when the absolute current crosses above the rated
value, then wait until it falls back below before allowing a
new alert.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from config.settings import MOTOR_CURRENT_THRESHOLDS, MOTOR_NAMES, THRESHOLD_ALERT_ENABLED


@dataclass
class ThresholdAlert:
    timestamp: datetime
    robot_id: str
    motor: str
    current: float
    torque: float
    program: str
    threshold: float
    message: str
    alert_type: str = "CURRENT LIMIT"


class ThresholdMonitor:
    """Edge-triggered threshold detector."""

    def __init__(self, thresholds: dict[str, float] | None = None, enabled: bool = THRESHOLD_ALERT_ENABLED):
        self.thresholds = thresholds or MOTOR_CURRENT_THRESHOLDS
        self.enabled = bool(enabled)
        self._above: dict[tuple[str, str], bool] = {}

    @staticmethod
    def _motor_key(robot_id: str, motor: str) -> tuple[str, str]:
        return str(robot_id), str(motor)

    def _is_above(self, robot_id: str, motor: str) -> bool:
        return self._above.get(self._motor_key(robot_id, motor), False)

    def _set_above(self, robot_id: str, motor: str, value: bool) -> None:
        self._above[self._motor_key(robot_id, motor)] = bool(value)

    def evaluate_sample(
        self,
        sample: dict[str, Any],
        robot_id: str,
        program: str,
        timestamp: datetime,
    ) -> list[ThresholdAlert]:
        """Return alerts only when a threshold is crossed from below."""

        if not self.enabled:
            return []

        events: list[ThresholdAlert] = []
        timestamp = timestamp.to_pydatetime() if hasattr(timestamp, "to_pydatetime") else timestamp

        for index, motor in enumerate(MOTOR_NAMES, start=1):
            current_key = f"iqarm_{index}"
            torque_key = f"trqnm_{index}"

            if current_key not in sample:
                continue

            try:
                current = float(sample[current_key])
                torque = float(sample.get(torque_key, 0.0))
            except (TypeError, ValueError):
                continue

            threshold = float(self.thresholds.get(motor, 0.0))
            if threshold <= 0:
                continue

            above = abs(current) > threshold
            was_above = self._is_above(robot_id, motor)

            if above and not was_above:
                events.append(
                    ThresholdAlert(
                        timestamp=timestamp,
                        robot_id=str(robot_id),
                        motor=motor,
                        current=current,
                        torque=torque,
                        program=str(program),
                        threshold=threshold,
                        message=f"{motor} current exceeded rated value",
                    )
                )

            self._set_above(robot_id, motor, above)

        return events

