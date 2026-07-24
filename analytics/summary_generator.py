"""
==========================================================
Hourly Summary Generator
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Generates hourly summary statistics from:

- raw_data
- predictions

and stores them in hourly_summary.

Author : Ahad
"""

from datetime import datetime, timedelta
import pandas as pd

from config.settings import (
    SUMMARY_INTERVAL_HOURS,
    ROBOT_ID,
    MOTOR_NAMES
)


class SummaryGenerator:

    def __init__(self, database):

        self.db = database

        self.last_summary_hour = None

    # --------------------------------------------------
    # Called continuously from run_monitor.py
    # --------------------------------------------------

    def update_if_needed(self):

        now = datetime.now()

        current_hour = now.replace(
            minute=0,
            second=0,
            microsecond=0
        )

        # Already generated this hour
        if self.last_summary_hour == current_hour:
            return

        # Generate summary for PREVIOUS hour
        previous_hour = current_hour - timedelta(
            hours=SUMMARY_INTERVAL_HOURS
        )

        self.generate_summary(
            previous_hour,
            current_hour
        )

        self.last_summary_hour = current_hour

    def generate_latest_hour(self):

        from datetime import datetime, timedelta

        now = datetime.now().replace(
            minute=0,
            second=0,
            microsecond=0
        )

        start = now - timedelta(hours=1)

        self.generate_summary(start, now)

    # --------------------------------------------------
    # Generate Hourly Summary
    # --------------------------------------------------

    def generate_summary(
        self,
        start_time,
        end_time
    ):

        raw = self.load_raw_data(
            start_time,
            end_time
        )

        predictions = self.load_predictions(
            start_time,
            end_time
        )

        if raw.empty:
            return

        for i, motor in enumerate(MOTOR_NAMES, start=1):

            current_col = f"iqarm_{i}"
            torque_col = f"trqnm_{i}"

            motor_predictions = predictions[
                predictions["motor"] == motor
            ]

            average_health = (
                motor_predictions["health"].mean()
                if not motor_predictions.empty
                else 100
            )

            anomaly_count = (
                motor_predictions["is_anomaly"].sum()
                if not motor_predictions.empty
                else 0
            )

            program = (
                raw["program"].mode().iloc[0]
                if not raw.empty
                else "-"
            )

            hour_start_str = start_time.strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            if self.db.hourly_summary_exists(
                    motor,
                    hour_start_str
            ):
                continue

            self.db.insert_hourly_summary(

                robot_id=ROBOT_ID,

                program=program,

                motor=motor,

                hour_start=hour_start_str,

                hour_end=end_time.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),

                average_current=float(
                    raw[current_col].mean()
                ),

                maximum_current=float(
                    raw[current_col].max()
                ),

                average_torque=float(
                    raw[torque_col].mean()
                ),

                maximum_torque=float(
                    raw[torque_col].max()
                ),

                anomaly_count=int(
                    anomaly_count
                ),

                average_health=float(
                    average_health
                )

            )

        self.db.commit()

    # --------------------------------------------------
    # Load Raw Data
    # --------------------------------------------------

    def load_raw_data(
        self,
        start_time,
        end_time
    ):

        query = """
        SELECT *
        FROM raw_data
        WHERE timestamp >= ?
        AND timestamp < ?
        """

        return self.db.execute_query(

            query,

            (
                start_time.strftime("%Y-%m-%d %H:%M:%S"),
                end_time.strftime("%Y-%m-%d %H:%M:%S")
            )

        )

    # --------------------------------------------------
    # Load Predictions
    # --------------------------------------------------

    def load_predictions(
        self,
        start_time,
        end_time
    ):

        query = """
        SELECT *
        FROM predictions
        WHERE timestamp >= ?
        AND timestamp < ?
        AND prediction_type='Motor'
        """

        return self.db.execute_query(

            query,

            (
                start_time.strftime("%Y-%m-%d %H:%M:%S"),
                end_time.strftime("%Y-%m-%d %H:%M:%S")
            )

        )