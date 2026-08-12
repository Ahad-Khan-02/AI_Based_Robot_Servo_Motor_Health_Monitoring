"""
==========================================================
Dashboard Queries
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Provides all data required by the Streamlit dashboard.

Responsibilities
----------------
• Robot status
• Overall health
• Motor health
• Current history
• Torque history
• Health history
• Alerts
• Statistics
• Dashboard KPIs

Author : Ahad
==========================================================
"""

import pandas as pd
import numpy as np
import re

from database.database import RobotDatabase
from config.settings import MOTOR_CURRENT_THRESHOLDS


class DashboardQueries:

    """
    Data access layer for the dashboard.

    This class hides all SQL/database operations
    from Streamlit pages.
    """

    def __init__(self):

        self.db = RobotDatabase()

    @staticmethod
    def motor_number(motor):

        if isinstance(motor, int):

            return motor

        match = re.search(r"(\d+)", str(motor))

        if not match:

            raise ValueError(f"Invalid motor label: {motor}")

        return int(match.group(1))

    # ==================================================
    # Robot Status
    # ==================================================

    def get_robot_status(self):

        return self.db.get_latest_robot_status()

    # ==================================================
    # Overall Prediction
    # ==================================================

    def get_overall_prediction(self):

        return self.db.get_latest_overall_prediction()

    # ==================================================
    # Motor Predictions
    # ==================================================

    def get_motor_predictions(self):

        return self.db.get_latest_motor_predictions()

    # ==================================================
    # Recent Alerts
    # ==================================================

    def get_recent_alerts(self, limit=20):

        return self.db.get_recent_alerts(limit)

    # ==================================================
    # Threshold Alerts
    # ==================================================

    def get_recent_threshold_alerts(
        self,
        limit=20,
        robot_id=None,
        motor=None,
        program=None,
    ):

        return self.db.get_recent_threshold_alerts(
            limit=limit,
            robot_id=robot_id,
            motor=motor,
            program=program,
        )

    def get_current_threshold(self, motor):

        return float(MOTOR_CURRENT_THRESHOLDS.get(motor, 0.0))

    def get_alert_feed(self, limit=100, ai_alerts=None, threshold_alerts=None):
        """Return model and threshold alerts aligned by timestamp, robot, and motor."""

        if ai_alerts is None:
            ai_alerts = self.get_recent_alerts(limit)
        if threshold_alerts is None:
            threshold_alerts = self.get_recent_threshold_alerts(limit)
        raw = self.db.get_all_raw_data()

        records = {}

        raw_lookup = None
        if not raw.empty:
            raw = raw.copy()
            raw["timestamp_key"] = raw["timestamp"].astype(str).str.slice(0, 19)
            raw_lookup = raw.sort_values("id").drop_duplicates(
                subset=["timestamp_key", "robot_id"],
                keep="last",
            )
            raw_lookup = raw_lookup.set_index(["timestamp_key", "robot_id"])

        if not ai_alerts.empty:
            for _, row in ai_alerts.iterrows():
                timestamp = str(row["timestamp"])
                robot_id = row.get("robot_id")
                motor = row.get("motor")
                current = None
                torque = None
                program = "-"

                if raw_lookup is not None and robot_id:
                    key = (timestamp[:19], robot_id)
                    if key in raw_lookup.index:
                        raw_row = raw_lookup.loc[key]
                        if isinstance(raw_row, pd.DataFrame):
                            raw_row = raw_row.iloc[-1]
                        try:
                            motor_no = self.motor_number(motor)
                            current = float(raw_row[f"iqarm_{motor_no}"])
                            torque = float(raw_row[f"trqnm_{motor_no}"])
                        except Exception:
                            current = None
                            torque = None
                        program = raw_row.get("program", "-")

                key = (timestamp[:19], robot_id, motor)
                records[key] = {
                        "timestamp": timestamp,
                        "robot_id": robot_id,
                        "motor": motor,
                        "model_anomaly": 1,
                        "threshold_anomaly": 0,
                        "model_alert_id": int(row["id"]),
                        "threshold_alert_id": None,
                        "current": current,
                        "torque": torque,
                        "program": program,
                        "message": row.get("message", "AI anomaly detected"),
                    }

        if not threshold_alerts.empty:
            for _, row in threshold_alerts.iterrows():
                timestamp = str(row["timestamp"])
                robot_id = row["robot_id"]
                motor = row["motor"]
                key = (timestamp[:19], robot_id, motor)
                record = records.get(key, {
                        "timestamp": timestamp,
                        "robot_id": robot_id,
                        "motor": row["motor"],
                        "model_anomaly": 0,
                        "threshold_anomaly": 0,
                        "model_alert_id": None,
                        "threshold_alert_id": None,
                        "current": float(row["current"]),
                        "torque": float(row["torque"]),
                        "program": row["program"],
                        "message": row.get("reason", f"{row['motor']} current exceeded rated value"),
                    })
                record["threshold_anomaly"] = 1
                record["threshold_alert_id"] = int(row["id"])
                records[key] = record

        if not records:
            return pd.DataFrame(
                columns=["timestamp", "motor", "model_anomaly", "threshold_anomaly", "current", "torque", "program"]
            )

        feed = pd.DataFrame.from_records(list(records.values()))
        feed["timestamp_sort"] = pd.to_datetime(feed["timestamp"], errors="coerce")
        feed = feed.sort_values(["timestamp_sort", "motor"], ascending=[False, True])
        feed = feed.drop(columns=["timestamp_sort"])
        return feed.head(limit).reset_index(drop=True)

    def get_active_alert_feed(self, limit=100, date=None, motor=None, source=None, overview_only=False, motors_only=False):
        """Only unacknowledged alerts are shown on dashboard alert views."""
        ai = self.db.get_recent_alerts(limit * 2)
        threshold = self.db.get_recent_threshold_alerts(limit * 2)
        if not ai.empty:
            ai = ai[ai["acknowledged"].fillna(0).astype(int) == 0]
        if not threshold.empty:
            threshold = threshold[threshold["acknowledged"].fillna(0).astype(int) == 0]

        feed = self.get_alert_feed(limit * 2, ai_alerts=ai, threshold_alerts=threshold)
        if date and not feed.empty:
            feed = feed[feed["timestamp"].astype(str).str.startswith(date)]
        if motor and not feed.empty:
            feed = feed[feed["motor"].astype(str) == motor]
        if source == "model" and not feed.empty:
            feed = feed[feed["model_anomaly"].astype(int) == 1]
        elif source == "threshold" and not feed.empty:
            feed = feed[feed["threshold_anomaly"].astype(int) == 1]
        if (overview_only or motors_only) and not feed.empty:
            feed = feed[feed["motor"].astype(str).str.fullmatch(r"JT[1-6]")]
        return feed.head(limit).reset_index(drop=True)

    def get_latest_threshold_motor_healths(self):
        """Return the latest existing threshold-calculated health for each JT motor."""
        history = self._threshold_health_history()
        if history.empty:
            return {}
        latest = history.sort_values("timestamp").groupby("motor", as_index=False).tail(1)
        return {
            row["motor"]: {
                "health": float(row["health"]),
                "status": "Critical" if int(row["is_anomaly"]) else "Healthy",
            }
            for _, row in latest.iterrows()
        }

    def acknowledge_alert(self, source, alert_id):
        if source == "model":
            self.db.acknowledge_alert(alert_id)
        elif source == "threshold":
            self.db.acknowledge_threshold_alert(alert_id)

    def _threshold_health_history(self, motor=None, limit=300):
        raw = self.db.get_all_raw_data()
        if raw.empty:
            return pd.DataFrame(columns=["timestamp", "health", "is_anomaly"])
        records = []
        motors = [motor] if motor else [f"JT{i}" for i in range(1, 7)]
        for label in motors:
            number = self.motor_number(label)
            values = pd.to_numeric(raw[f"iqarm_{number}"], errors="coerce")
            anomaly = (values.abs() > self.get_current_threshold(label)).astype(int)
            records.extend({"timestamp": timestamp, "motor": label, "health": 100.0 * (1 - flag), "is_anomaly": int(flag)}
                           for timestamp, flag in zip(raw["timestamp"], anomaly))
        history = pd.DataFrame(records)
        if motor:
            return history.tail(limit).reset_index(drop=True)
        return history

    def get_threshold_motor_health_history(self, motor, limit=300):
        return self._threshold_health_history(motor, limit)

    def get_threshold_overall_health_history(self, limit=300):
        history = self._threshold_health_history()
        if history.empty:
            return history
        return history.groupby("timestamp", as_index=False)["health"].mean().tail(limit).reset_index(drop=True)

    def get_threshold_kpis(self):
        history = self._threshold_health_history()
        if history.empty:
            return {"overall_health": 0, "healthy": 0, "warning": 0, "critical": 0, "alerts": 0}
        latest = history.sort_values("timestamp").groupby("motor", as_index=False).tail(1)
        anomalous = int(latest["is_anomaly"].sum())
        return {
            "overall_health": float(latest["health"].mean()),
            "healthy": int(len(latest) - anomalous),
            "warning": 0,
            "critical": anomalous,
            "alerts": int(self.get_active_alert_feed(100)["threshold_anomaly"].sum()),
        }

    def get_model_threshold_agreement(self, motor):
        predictions = self.get_motor_health_history(motor, 300).copy()
        threshold = self.get_threshold_motor_health_history(motor, 300).copy()
        if predictions.empty or threshold.empty:
            return None
        predictions["key"] = predictions["timestamp"].astype(str).str.slice(0, 19)
        threshold["key"] = threshold["timestamp"].astype(str).str.slice(0, 19)
        matched = predictions.merge(threshold[["key", "is_anomaly"]], on="key", how="inner", suffixes=("_model", "_threshold"))
        if matched.empty:
            return None
        return float((matched["is_anomaly_model"].fillna(0).astype(int) == matched["is_anomaly_threshold"].astype(int)).mean() * 100)

    def get_hourly_summary_with_thresholds(self, limit=24):
        summary = self.get_hourly_summary(limit).copy()
        if summary.empty:
            return summary
        raw = self.db.get_all_raw_data().copy()
        threshold_counts = {}
        if not raw.empty:
            raw["hour_start"] = pd.to_datetime(raw["timestamp"], errors="coerce").dt.floor("h").astype(str)
            for motor in summary["motor"].dropna().unique():
                values = pd.to_numeric(raw[f"iqarm_{self.motor_number(motor)}"], errors="coerce")
                counts = (values.abs() > self.get_current_threshold(motor)).groupby(raw["hour_start"]).sum()
                threshold_counts.update({(hour, motor): int(count) for hour, count in counts.items()})
        summary["model_anomaly"] = (pd.to_numeric(summary["anomaly_count"], errors="coerce").fillna(0) > 0).astype(int)
        summary["threshold_anomaly_count"] = [threshold_counts.get((str(row.hour_start)[:19], row.motor), 0) for row in summary.itertuples()]
        summary["threshold_anomaly"] = (summary["threshold_anomaly_count"] > 0).astype(int)
        return summary

    # ==================================================
    # Overall Health History
    # ==================================================

    def get_overall_health_history(
        self,
        limit=300
    ):

        return self.db.get_overall_health_history(limit)

    # ==================================================
    # Motor Health History
    # ==================================================

    def get_motor_health_history(
        self,
        motor,
        limit=300
    ):

        return self.db.get_motor_health_history(
            motor,
            limit
        )

    # ==================================================
    # Current History
    # ==================================================

    def get_current_history(
        self,
        motor,
        limit=300
    ):

        return self.db.get_motor_current_history(
            motor,
            limit
        )

    # ==================================================
    # Torque History
    # ==================================================

    def get_torque_history(
        self,
        motor,
        limit=300
    ):

        return self.db.get_motor_torque_history(
            motor,
            limit
        )

    # ==================================================
    # Motor Statistics
    # ==================================================

    def get_motor_statistics(
        self,
        motor,
        limit=300
    ):

        return self.db.get_motor_statistics(
            motor,
            limit
        )

    # ==================================================
    # Hourly Summary
    # ==================================================

    def get_hourly_summary(
        self,
        limit=24
    ):

        return self.db.get_hourly_summary(limit)

    # ==================================================
    # Dashboard KPIs
    # ==================================================

    def get_dashboard_kpis(self):

        overall = self.get_overall_prediction()

        motors = self.get_motor_predictions()

        alerts = self.get_recent_alerts(100)

        if overall is None:

            return {

                "overall_health": 0,

                "status": "Offline",

                "critical": 0,

                "warning": 0,

                "healthy": 0,

                "alerts": 0

            }

        critical = 0
        warning = 0
        healthy = 0

        for _, row in motors.iterrows():

            if row["status"] == "Critical":

                critical += 1

            elif row["status"] == "Warning":

                warning += 1

            else:

                healthy += 1

        return {

            "overall_health":

                overall["health"],

            "status":

                overall["status"],

            "critical":

                critical,

            "warning":

                warning,

            "healthy":

                healthy,

            "alerts":

                len(alerts)

        }

    # ==================================================
    # Robot Arm Health
    # ==================================================

    def get_robot_arm_health(self):

        motors = self.get_motor_predictions()

        robot = []

        for _, row in motors.iterrows():

            robot.append({

                "motor":

                    row["motor"],

                "health":

                    row["health"],

                "status":

                    row["status"]

            })

        return robot
    

    # ==================================================
    # Current Summary
    # ==================================================

    def get_current_summary(
        self,
        motor,
        limit=300
    ):

        df = self.get_current_history(
            motor,
            limit
        )

        if df.empty:

            return None

        current = df["current"]

        return {

            "live": current.iloc[-1],

            "average": current.mean(),

            "maximum": current.max(),

            "minimum": current.min(),

            "std": current.std(),

            "variance": current.var(),

            "rms": np.sqrt(np.mean(current**2)),

            "peak_to_peak":
                current.max() - current.min()

        }


    # ==================================================
    # Torque Summary
    # ==================================================

    def get_torque_summary(
        self,
        motor,
        limit=300
    ):

        df = self.get_torque_history(
            motor,
            limit
        )

        if df.empty:

            return None

        torque = df["torque"]

        return {

            "live": torque.iloc[-1],

            "average": torque.mean(),

            "maximum": torque.max(),

            "minimum": torque.min(),

            "std": torque.std(),

            "variance": torque.var(),

            "rms": np.sqrt(np.mean(torque**2)),

            "peak_to_peak":
                torque.max() - torque.min()

        }


    # ==================================================
    # Moving Average
    # ==================================================

    def moving_average(
        self,
        dataframe,
        column,
        window=10
    ):

        df = dataframe.copy()

        df["moving_average"] = (

            df[column]

            .rolling(window)

            .mean()

        )

        return df


    # ==================================================
    # Trend Direction
    # ==================================================

    # ==================================================
    # Trend Direction
    # ==================================================

    def get_trend(
        self,
        dataframe,
        column
    ):
        """
        Determine signal trend using linear regression.

        Returns
        -------
        str
            Increasing / Decreasing / Stable
        """

        if dataframe.empty or len(dataframe) < 5:
            return "Stable"

        values = dataframe[column].to_numpy(dtype=float)

        x = np.arange(len(values))

        # Linear regression slope
        slope, _ = np.polyfit(x, values, 1)

        # Threshold to ignore small fluctuations
        threshold = 0.01 * np.std(values)

        if slope > threshold:
            return "Increasing"

        elif slope < -threshold:
            return "Decreasing"

        return "Stable"


    # ==================================================
    # Motor Performance
    # ==================================================

    def get_motor_performance(
        self,
        motor
    ):

        try:

            motor_no = self.motor_number(motor)

        except ValueError:

            return None

        prediction = self.get_motor_predictions()

        row = prediction[

            prediction["motor"] == motor

        ]

        if row.empty:

            return None

        row = row.iloc[0]

        current = self.get_current_summary(

            motor_no

        )

        torque = self.get_torque_summary(

            motor_no

        )

        health = self.get_motor_health_history(

            motor

        )

        return {

            "motor": motor,

            "health": row["health"],

            "status": row["status"],

            "if_score": row["if_score"],

            "ae_error": row["ae_error"],

            "current": current,

            "torque": torque,

            "health_history": health,
            "current_threshold": self.get_current_threshold(motor),

        }


    # ==================================================
    # Dashboard Summary
    # ==================================================

    def get_dashboard_summary(self):

        motors = self.get_motor_predictions()

        overall = self.get_overall_prediction()

        alerts = self.get_active_alert_feed(10, overview_only=True)

        return {

            "overall":

                overall,

            "motors":

                motors,

            "alerts":

                alerts,

            "robot":

                self.get_robot_status(),

            "kpis": self.get_dashboard_kpis(),

            "threshold_kpis": self.get_threshold_kpis(),

        }


    # ==================================================
    # Latest Program
    # ==================================================

    def get_current_program(self):

        overall = self.get_overall_prediction()

        if overall is None:

            return "-"

        return overall["program"]
    
        
    # ==================================================
    # Chart Data
    # ==================================================

    def get_current_chart_data(
        self,
        motor,
        limit=300
    ):

        df = self.get_current_history(
            motor,
            limit
        )

        if df.empty:
            return df

        df = self.moving_average(
            df,
            "current",
            window=10
        )

        return df


    # ==================================================
    # Torque Chart Data
    # ==================================================

    def get_torque_chart_data(
        self,
        motor,
        limit=300
    ):

        df = self.get_torque_history(
            motor,
            limit
        )

        if df.empty:
            return df

        df = self.moving_average(
            df,
            "torque",
            window=10
        )

        return df


    # ==================================================
    # Health Chart Data
    # ==================================================

    def get_health_chart_data(
        self,
        motor,
        limit=300
    ):

        return self.get_motor_health_history(
            motor,
            limit
        )


    # ==================================================
    # Overall Health Chart
    # ==================================================

    def get_overall_chart_data(
        self,
        limit=300
    ):

        return self.get_overall_health_history(
            limit
        )


    # ==================================================
    # Robot Arm Colors
    # ==================================================

    def get_robot_arm_colors(self):

        motors = self.get_motor_predictions()

        colors = {}

        for _, row in motors.iterrows():

            if row["status"] == "Healthy":

                colors[row["motor"]] = "#2ecc71"

            elif row["status"] == "Warning":

                colors[row["motor"]] = "#f1c40f"

            else:

                colors[row["motor"]] = "#e74c3c"

        return colors


    # ==================================================
    # Alert Summary
    # ==================================================

    def get_alert_summary(self):

        alerts = self.get_recent_alerts(100)

        if alerts.empty:

            return {

                "HIGH": 0,

                "MEDIUM": 0,

                "LOW": 0

            }

        return {

            "HIGH":
                len(alerts[
                    alerts["severity"] == "HIGH"
                ]),

            "MEDIUM":
                len(alerts[
                    alerts["severity"] == "MEDIUM"
                ]),

            "LOW":
                len(alerts[
                    alerts["severity"] == "LOW"
                ])

        }


    # ==================================================
    # Motor Card Data
    # ==================================================

    def get_motor_cards(self):

        motors = self.get_motor_predictions()

        cards = []

        for _, row in motors.iterrows():

            try:

                motor_no = self.motor_number(row["motor"])

            except ValueError:

                continue

            current = self.get_current_summary(
                motor_no
            )

            torque = self.get_torque_summary(
                motor_no
            )

            cards.append({

                "motor":
                    row["motor"],

                "health":
                    row["health"],

                "status":
                    row["status"],

                "current":
                    current["live"] if current else 0,

                "torque":
                    torque["live"] if torque else 0,

                "if_score":
                    row["if_score"],

                "ae_error":
                    row["ae_error"],

                "anomaly":
                    bool(row["is_anomaly"])

            })

        return cards


    # ==================================================
    # Dashboard Refresh Data
    # ==================================================

    def get_dashboard_data(self):

        return {

            "robot":
                self.get_robot_status(),

            "overall":
                self.get_overall_prediction(),

            "motors":
                self.get_motor_cards(),

            "alerts":
                self.get_alert_feed(),

            "kpis":
                self.get_dashboard_kpis(),

            "arm":
                self.get_robot_arm_colors()

        }


    # ==================================================
    # Close
    # ==================================================

    def close(self):

        self.db.close()
