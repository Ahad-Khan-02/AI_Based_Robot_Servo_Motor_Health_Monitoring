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
from config.settings import DATABASE_PATH


class RobotDatabase:

    def __init__(self):
        self.connection = sqlite3.connect(
            DATABASE_PATH,
            check_same_thread=False
        )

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
        # PROCESSED DATA
        # ==========================

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS processed_data(

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            raw_data_id INTEGER,

            timestamp TEXT,

            program TEXT,

            motor TEXT,

            current REAL,

            torque REAL,

            current_change REAL,

            torque_change REAL,

            moving_average REAL,

            rolling_std REAL,

            current_torque_ratio REAL,

            FOREIGN KEY(raw_data_id)
            REFERENCES raw_data(id)

        )
        """)

        # ==========================
        # PREDICTIONS
        # ==========================

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions(

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            processed_data_id INTEGER,

            timestamp TEXT,

            motor TEXT,

            model_name TEXT,

            anomaly_score REAL,

            health_status TEXT,

            is_anomaly INTEGER,

            FOREIGN KEY(processed_data_id)
            REFERENCES processed_data(id)

        )
        """)

        # ==========================
        # ALERTS
        # ==========================

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts(

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            timestamp TEXT,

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

            health_status TEXT

        )
        """)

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

        self.connection.commit()

        return self.cursor.lastrowid

    # --------------------------------------------------
    # Insert Processed Data
    # --------------------------------------------------

    def insert_processed_data(

            self,

            raw_data_id,

            timestamp,

            program,

            motor,

            current,

            torque,

            current_change,

            torque_change,

            moving_average,

            rolling_std,

            current_torque_ratio

    ):

        self.cursor.execute("""

        INSERT INTO processed_data(

        raw_data_id,

        timestamp,

        program,

        motor,

        current,

        torque,

        current_change,

        torque_change,

        moving_average,

        rolling_std,

        current_torque_ratio

        )

        VALUES(?,?,?,?,?,?,?,?,?,?,?)

        """,

        (

            raw_data_id,

            timestamp,

            program,

            motor,

            current,

            torque,

            current_change,

            torque_change,

            moving_average,

            rolling_std,

            current_torque_ratio

        ))

        self.connection.commit()

        return self.cursor.lastrowid

    # --------------------------------------------------
    # Insert Prediction
    # --------------------------------------------------

    def insert_prediction(

            self,

            processed_data_id,

            timestamp,

            motor,

            model_name,

            anomaly_score,

            health_status,

            is_anomaly

    ):

        self.cursor.execute("""

        INSERT INTO predictions(

        processed_data_id,

        timestamp,

        motor,

        model_name,

        anomaly_score,

        health_status,

        is_anomaly

        )

        VALUES(?,?,?,?,?,?,?)

        """,

        (

            processed_data_id,

            timestamp,

            motor,

            model_name,

            anomaly_score,

            health_status,

            is_anomaly

        ))

        self.connection.commit()

    # --------------------------------------------------
    # Insert Alert
    # --------------------------------------------------

    def insert_alert(

            self,

            timestamp,

            motor,

            severity,

            message

    ):

        self.cursor.execute("""

        INSERT INTO alerts(

        timestamp,

        motor,

        severity,

        message

        )

        VALUES(?,?,?,?)

        """,

        (

            timestamp,

            motor,

            severity,

            message

        ))

        self.connection.commit()

    # --------------------------------------------------
    # Get Recent Raw Data
    # --------------------------------------------------

    def get_latest_raw_data(self, limit=100):

        self.cursor.execute("""

        SELECT *

        FROM raw_data

        ORDER BY id DESC

        LIMIT ?

        """, (limit,))

        return self.cursor.fetchall()

    # --------------------------------------------------
    # Close Database
    # --------------------------------------------------

    def close(self):

        self.connection.close()