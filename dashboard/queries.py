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

            "health_history": health

        }


    # ==================================================
    # Dashboard Summary
    # ==================================================

    def get_dashboard_summary(self):

        motors = self.get_motor_predictions()

        overall = self.get_overall_prediction()

        alerts = self.get_recent_alerts(10)

        return {

            "overall":

                overall,

            "motors":

                motors,

            "alerts":

                alerts,

            "robot":

                self.get_robot_status(),

            "kpis":

                self.get_dashboard_kpis()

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
                self.get_recent_alerts(),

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