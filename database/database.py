"""
==========================================================
Database Module
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Handles:
- SQLite database creation
- Table creation
- Database connection
- Insert functions
- Query functions

Author : Ahad
"""

import sqlite3
import time
from datetime import datetime, timezone
import pandas as pd
from config.settings import DATABASE_PATH


def read_table(table_name, database_path=DATABASE_PATH):
    connection = sqlite3.connect(database_path)

    try:
        return pd.read_sql_query(
            f"SELECT * FROM {table_name}",
            connection
        )
    finally:
        connection.close()


class RobotDatabase:

    def __init__(self):
        self.connection = sqlite3.connect(
            DATABASE_PATH,
            check_same_thread=False,
            timeout=30
        )

        # Enable WAL mode
        self.connection.execute("PRAGMA journal_mode=WAL;")

        # Better performance
        self.connection.execute("PRAGMA synchronous=NORMAL;")

        # Wait 30 seconds instead of immediately failing
        self.connection.execute("PRAGMA busy_timeout=30000;")

        self.connection.row_factory = sqlite3.Row

        self.cursor = self.connection.cursor()

        self.create_tables()

    # --------------------------------------------------
    # Create Tables
    # --------------------------------------------------

    def create_tables(self):

        # ==========================
        # RAW DATA
        # ==========================

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS raw_data(

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            robot_id TEXT NOT NULL,

            timestamp TEXT NOT NULL,

            program TEXT NOT NULL,

            iqarm_1 REAL,
            iqarm_2 REAL,
            iqarm_3 REAL,
            iqarm_4 REAL,
            iqarm_5 REAL,
            iqarm_6 REAL,

            trqnm_1 REAL,
            trqnm_2 REAL,
            trqnm_3 REAL,
            trqnm_4 REAL,
            trqnm_5 REAL,
            trqnm_6 REAL

        )
        """)

        

        # ==========================
        # PREDICTIONS
        # ==========================

        self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS predictions(

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            timestamp TEXT NOT NULL,

            robot_id TEXT NOT NULL,

            program TEXT NOT NULL,

            motor TEXT NOT NULL,
                            
            prediction_type TEXT,

            health REAL,

            status TEXT,

            if_score REAL,

            ae_error REAL,

            is_anomaly INTEGER

        )
        """)

        # ==========================
        # ALERTS
        # ==========================

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts(

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            timestamp TEXT,
                            
            robot_id TEXT,

            motor TEXT,

            severity TEXT,

            message TEXT,

            acknowledged INTEGER DEFAULT 0

        )
        """)

        # ==========================
        # HOURLY SUMMARY
        # ==========================

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS hourly_summary(

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            robot_id TEXT,

            program TEXT,

            motor TEXT,

            hour_start TEXT,

            hour_end TEXT,

            average_current REAL,

            maximum_current REAL,

            average_torque REAL,

            maximum_torque REAL,

            anomaly_count INTEGER,

            average_health REAL

        )
        """)

        # ==========================
        # THRESHOLD ALERTS
        # ==========================

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS threshold_alerts(

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            timestamp TEXT NOT NULL,

            robot_id TEXT NOT NULL,

            motor TEXT NOT NULL,

            program TEXT NOT NULL,

            current REAL NOT NULL,

            absolute_current REAL NOT NULL,

            current_threshold REAL,

            torque REAL,

            alert_type TEXT,

            reason TEXT,

            acknowledged INTEGER DEFAULT 0,

            created_at TEXT NOT NULL

        )
        """)

        self.connection.commit()
        # Add diagnostic fields to existing installations without destroying
        # historical prediction rows.
        existing = {row[1] for row in self.cursor.execute("PRAGMA table_info(predictions)")}
        for name, definition in {
            "if_anomaly": "INTEGER",
            "ae_anomaly": "INTEGER",
            "combined_anomaly": "INTEGER",
            "operating_state": "TEXT",
            "reason": "TEXT",
        }.items():
            if name not in existing:
                self.cursor.execute(f"ALTER TABLE predictions ADD COLUMN {name} {definition}")
        threshold_existing = {row[1] for row in self.cursor.execute("PRAGMA table_info(threshold_alerts)")}
        if "acknowledged" not in threshold_existing:
            self.cursor.execute("ALTER TABLE threshold_alerts ADD COLUMN acknowledged INTEGER DEFAULT 0")
        self.connection.commit()

    # --------------------------------------------------
    # Insert Raw Data
    # --------------------------------------------------

    def insert_raw_data(
            self,
            robot_id,
            timestamp,
            program,
            iqarm,
            trqnm
    ):

        self.cursor.execute("""

        INSERT INTO raw_data(

        robot_id,
        timestamp,
        program,

        iqarm_1,
        iqarm_2,
        iqarm_3,
        iqarm_4,
        iqarm_5,
        iqarm_6,

        trqnm_1,
        trqnm_2,
        trqnm_3,
        trqnm_4,
        trqnm_5,
        trqnm_6

        )

        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)

        """,

        (

        robot_id,

        timestamp,

        program,

        *iqarm,

        *trqnm

        ))

        return self.cursor.lastrowid

    

    # --------------------------------------------------
    # Insert Prediction
    # --------------------------------------------------

    def insert_prediction(
        self,
        timestamp,
        robot_id,
        program,
        motor,
        prediction_type,
        health,
        status,
        if_score,
        ae_error,
        is_anomaly,
        if_anomaly=None,
        ae_anomaly=None,
        combined_anomaly=None,
        operating_state="ACTIVE",
        reason=None,
    ):

        timestamp = timestamp.strftime("%Y-%m-%d %H:%M:%S")

        self.cursor.execute("""

        INSERT INTO predictions(

            timestamp,

            robot_id,

            program,

            motor,
                            
            prediction_type,

            health,

            status,

            if_score,

            ae_error,

            is_anomaly,
            if_anomaly,
            ae_anomaly,
            combined_anomaly,
            operating_state,
            reason

            )

            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)

        """,

        (


            timestamp,

            robot_id,

            program,

            motor,

            prediction_type,

            health,

            status,

            if_score,

            ae_error,

            is_anomaly,
            if_anomaly,
            ae_anomaly,
            combined_anomaly,
            operating_state,
            reason

        ))

    # --------------------------------------------------
    # Insert Threshold Alert
    # --------------------------------------------------

    def insert_threshold_alert(
        self,
        timestamp,
        robot_id,
        motor,
        program,
        current,
        torque,
        current_threshold=None,
        alert_type="CURRENT LIMIT",
        message=None,
        created_at=None,
    ):

        if hasattr(timestamp, "to_pydatetime"):
            timestamp = timestamp.to_pydatetime()

        if created_at is None:
            created_at = datetime.now(timezone.utc)
        elif hasattr(created_at, "to_pydatetime"):
            created_at = created_at.to_pydatetime()

        timestamp = timestamp.strftime("%Y-%m-%d %H:%M:%S")
        created_at = created_at.strftime("%Y-%m-%d %H:%M:%S")

        absolute_current = abs(float(current))

        if message is None:
            message = f"{motor} current exceeded rated value"

        self.cursor.execute(
            """
            INSERT INTO threshold_alerts(
                timestamp,
                robot_id,
                motor,
                program,
                current,
                absolute_current,
                current_threshold,
                torque,
                alert_type,
                reason,
                created_at
            )
            VALUES(?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                timestamp,
                robot_id,
                motor,
                program,
                current,
                absolute_current,
                current_threshold,
                torque,
                alert_type,
                message,
                created_at,
            ),
        )


    # --------------------------------------------------
    # Insert Alert
    # --------------------------------------------------

    def insert_alert(

            self,

            timestamp,

            robot_id,

            motor,

            severity,

            message

    ):

        if hasattr(timestamp, "to_pydatetime"):

            timestamp = timestamp.to_pydatetime()

        timestamp = timestamp.strftime("%Y-%m-%d %H:%M:%S")

        self.cursor.execute("""

        INSERT INTO alerts(

        timestamp,
                            
        robot_id,

        motor,

        severity,

        message

        )

        VALUES(?,?,?,?,?)

        """,

        (

            timestamp,

            robot_id,

            motor,

            severity,

            message

        ))


    # --------------------------------------------------
    # Insert Hourly Summary
    # --------------------------------------------------

    def insert_hourly_summary(
            self,
            robot_id,
            program,
            motor,
            hour_start,
            hour_end,
            average_current,
            maximum_current,
            average_torque,
            maximum_torque,
            anomaly_count,
            average_health
    ):

        self.cursor.execute("""

        INSERT INTO hourly_summary(

            robot_id,

            program,

            motor,

            hour_start,

            hour_end,

            average_current,

            maximum_current,

            average_torque,

            maximum_torque,

            anomaly_count,

            average_health

        )

        VALUES(?,?,?,?,?,?,?,?,?,?,?)

        """,

        (

            robot_id,

            program,

            motor,

            hour_start,

            hour_end,

            average_current,

            maximum_current,

            average_torque,

            maximum_torque,

            anomaly_count,

            average_health

        ))

    # --------------------------------------------------
    # Hour Exists
    # --------------------------------------------------

    def hourly_summary_exists(
            self,
            motor,
            hour_start
    ):

        query = """
        SELECT COUNT(*) AS count
        FROM hourly_summary
        WHERE motor=?
        AND hour_start=?
        """

        df = self.execute_query(

            query,

            (
                motor,
                hour_start
            )

        )

        return df.iloc[0]["count"] > 0


    # --------------------------------------------------
    # Get Recent Raw Data
    # --------------------------------------------------

    def get_latest_raw_data(self, limit=100):

        query = """
        SELECT *
        FROM raw_data
        ORDER BY id DESC
        LIMIT ?
        """

        df = self.execute_query(
            query,
            (limit,)
        )

        return df.iloc[::-1].reset_index(drop=True)



    def get_all_raw_data(self):

        query = """
        SELECT *
        FROM raw_data
        ORDER BY id ASC
        """

        return self.execute_query(query)


    def commit(self):

        retries = 5

        while retries:

            try:

                self.connection.commit()
                return

            except sqlite3.OperationalError as e:

                if "locked" not in str(e).lower():
                    raise

                retries -= 1
                time.sleep(0.5)

        raise sqlite3.OperationalError(
            "Database remained locked after retries."
        )  

    def rollback(self):

        self.connection.rollback()

    # --------------------------------------------------
    # Close Database
    # --------------------------------------------------

    def close(self):
        self.connection.close()


    # --------------------------------------------------
    # Execute Query
    # --------------------------------------------------

    def execute_query(self, query, params=()):

        return pd.read_sql_query(
            query,
            self.connection,
            params=params
        )


    # --------------------------------------------------
    # Latest Overall Prediction
    # --------------------------------------------------

    def get_latest_overall_prediction(self):

        query = """
        SELECT *
        FROM predictions
        WHERE prediction_type='Overall'
        ORDER BY id DESC
        LIMIT 1
        """

        df = self.execute_query(query)

        if df.empty:
            return None

        return df.iloc[0]


    # --------------------------------------------------
    # Latest Motor Predictions
    # --------------------------------------------------

    def get_latest_motor_predictions(self):

        query = """
        SELECT *
        FROM predictions
        WHERE prediction_type='Motor'
        AND id IN
        (
            SELECT MAX(id)
            FROM predictions
            WHERE prediction_type='Motor'
            GROUP BY motor
        )
        ORDER BY motor
        """

        return self.execute_query(query)


    # --------------------------------------------------
    # Recent Alerts
    # --------------------------------------------------

    def get_recent_alerts(self, limit=20):

        query = """
        SELECT *
        FROM alerts
        ORDER BY id DESC
        LIMIT ?
        """

        return self.execute_query(
            query,
            (limit,)
        )

    def acknowledge_alert(self, alert_id):
        self.cursor.execute("UPDATE alerts SET acknowledged=1 WHERE id=?", (alert_id,))
        self.connection.commit()

    def acknowledge_threshold_alert(self, alert_id):
        self.cursor.execute("UPDATE threshold_alerts SET acknowledged=1 WHERE id=?", (alert_id,))
        self.connection.commit()


    # --------------------------------------------------
    # Threshold Alerts
    # --------------------------------------------------

    def get_recent_threshold_alerts(
        self,
        limit=20,
        robot_id=None,
        motor=None,
        program=None,
    ):

        query = """
        SELECT *
        FROM threshold_alerts
        WHERE 1=1
        """

        params = []

        if robot_id:
            query += " AND robot_id=?"
            params.append(robot_id)

        if motor:
            query += " AND motor=?"
            params.append(motor)

        if program:
            query += " AND program=?"
            params.append(program)

        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)

        return self.execute_query(query, tuple(params))


    # --------------------------------------------------
    # Current History
    # --------------------------------------------------

    def get_motor_current_history(
            self,
            motor,
            limit=300
    ):

        query = f"""
        SELECT
            timestamp,
            iqarm_{motor} AS current
        FROM raw_data
        ORDER BY id DESC
        LIMIT ?
        """

        df = self.execute_query(
            query,
            (limit,)
        )

        return df.iloc[::-1]


    # --------------------------------------------------
    # Torque History
    # --------------------------------------------------

    def get_motor_torque_history(
            self,
            motor,
            limit=300
    ):

        query = f"""
        SELECT
            timestamp,
            trqnm_{motor} AS torque
        FROM raw_data
        ORDER BY id DESC
        LIMIT ?
        """

        df = self.execute_query(
            query,
            (limit,)
        )

        return df.iloc[::-1]


    # --------------------------------------------------
    # Motor Health History
    # --------------------------------------------------

    def get_motor_health_history(
            self,
            motor_name,
            limit=300
    ):

        query = """
        SELECT
            timestamp,
            health,
            status,
            if_score,
            ae_error,
            is_anomaly
        FROM predictions
        WHERE prediction_type='Motor'
        AND motor=?
        ORDER BY id DESC
        LIMIT ?
        """

        df = self.execute_query(
            query,
            (motor_name, limit)
        )

        return df.iloc[::-1]


    # --------------------------------------------------
    # Overall Health History
    # --------------------------------------------------

    def get_overall_health_history(
            self,
            limit=300
    ):

        query = """
        SELECT
            timestamp,
            health,
            status,
            if_score,
            ae_error,
            is_anomaly
        FROM predictions
        WHERE prediction_type='Overall'
        ORDER BY id DESC
        LIMIT ?
        """

        df = self.execute_query(
            query,
            (limit,)
        )

        return df.iloc[::-1]


    # --------------------------------------------------
    # Robot Status
    # --------------------------------------------------

    def get_latest_robot_status(self):

        overall = self.get_latest_overall_prediction()

        if overall is None:

            return {

                "health": 0,

                "status": "Offline",

                "program": "-"

            }

        return {

            "health": overall["health"],

            "status": overall["status"],

            "program": overall["program"]

        }


    # --------------------------------------------------
    # Hourly Summary
    # --------------------------------------------------

    def get_hourly_summary(
            self,
            limit=24
    ):

        query = """
        SELECT *
        FROM hourly_summary
        ORDER BY id DESC
        LIMIT ?
        """

        df = self.execute_query(
            query,
            (limit,)
        )

        return df.iloc[::-1]


    # --------------------------------------------------
    # Dashboard Statistics
    # --------------------------------------------------

    def get_motor_statistics(
            self,
            motor,
            limit=300
    ):

        current = self.get_motor_current_history(
            motor,
            limit
        )

        torque = self.get_motor_torque_history(
            motor,
            limit
        )

        if current.empty or torque.empty:

            return None

        stats = {

            "current_avg":
                current["current"].mean(),

            "current_max":
                current["current"].max(),

            "current_min":
                current["current"].min(),

            "current_std":
                current["current"].std(),

            "current_rms":
                (current["current"]**2).mean()**0.5,

            "torque_avg":
                torque["torque"].mean(),

            "torque_max":
                torque["torque"].max(),

            "torque_min":
                torque["torque"].min(),

            "torque_std":
                torque["torque"].std(),

            "torque_rms":
                (torque["torque"]**2).mean()**0.5

        }

        return stats
