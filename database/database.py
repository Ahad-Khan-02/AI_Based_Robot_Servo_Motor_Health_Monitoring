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
        is_anomaly
    ):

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

            is_anomaly

            )

            VALUES(?,?,?,?,?,?,?,?,?,?)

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

            is_anomaly

        ))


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
    
    def commit(self):
        self.connection.commit()    

    # --------------------------------------------------
    # Close Database
    # --------------------------------------------------

    def close(self):
        self.connection.close()