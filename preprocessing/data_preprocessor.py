"""
==========================================================
Preprocessing Module
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Responsibilities:
- Load raw robot data
- Clean missing values
- Remove invalid rows
- Convert timestamps
- Standardize column names

Author: Ahad
"""

import sqlite3
import logging
import pandas as pd

from config.settings import DATABASE_PATH

# ---------------------------------------------------------
# Logging Configuration
# ---------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


class DataPreprocessor:
    """
    Handles loading and preprocessing of robot data.
    """

    def __init__(self):
        self.database_path = DATABASE_PATH

    # -----------------------------------------------------
    # Load data from SQLite
    # -----------------------------------------------------

    def load_data(self, limit=None):
        """
        Load raw robot data from SQLite database.

        Parameters
        ----------
        limit : int or None
            Number of latest rows to load.
            None loads the entire table.

        Returns
        -------
        pandas.DataFrame
        """

        connection = sqlite3.connect(self.database_path)

        if limit is not None:

            query = """
                SELECT *
                FROM (
                    SELECT *
                    FROM raw_data
                    ORDER BY timestamp DESC
                    LIMIT ?
                )
                ORDER BY timestamp ASC
            """

            df = pd.read_sql_query(
                query,
                connection,
                params=(limit,)
            )

        else:

            query = """
                SELECT *
                FROM raw_data
                ORDER BY timestamp ASC
            """

            df = pd.read_sql_query(query, connection)

        connection.close()

        logger.info(f"Loaded {len(df)} rows from database.")

        return df

    # -----------------------------------------------------
    # Standardize column names
    # -----------------------------------------------------

    def standardize_columns(self, df):
        """
        Convert all column names to lowercase.
        """

        df.columns = [column.lower() for column in df.columns]

        return df

    # -----------------------------------------------------
    # Convert timestamp
    # -----------------------------------------------------

    def convert_timestamp(self, df):
        """
        Convert timestamp column to datetime.
        """

        df["timestamp"] = pd.to_datetime(df["timestamp"])

        return df

    # -----------------------------------------------------
    # Remove invalid programs
    # -----------------------------------------------------

    def remove_invalid_programs(self, df):
        """
        Remove rows having UNKNOWN program.
        """

        before = len(df)

        df = df[df["program"] != "UNKNOWN"]

        after = len(df)

        logger.info(f"Removed {before-after} invalid rows.")

        return df

    # -----------------------------------------------------
    # Handle missing values
    # -----------------------------------------------------

    def handle_missing_values(self, df):
        """
        Fill missing numeric values using forward fill.
        """

        numeric_columns = df.select_dtypes(include=["number"]).columns

        df[numeric_columns] = df[numeric_columns].ffill()

        return df

    # -----------------------------------------------------
    # Remove duplicate timestamps
    # -----------------------------------------------------

    def remove_duplicates(self, df):
        """
        Remove duplicate timestamp entries.
        """

        before = len(df)

        df = df.drop_duplicates(subset=["timestamp"])

        after = len(df)

        logger.info(f"Removed {before-after} duplicate rows.")

        return df

    def clean_program_names(self, df):
        df["program"] = (
            df["program"]
            .astype(str)
            .str.strip()
            .str.upper()
        )
        return df


    def remove_idle_robot_data(self, df):
        """
        Remove rows where every motor current is zero.
        """

        current_cols = [
            f"iqarm_{i}"
            for i in range(1, 7)
        ]

        before = len(df)

        df = df[
            ~(df[current_cols] == 0).all(axis=1)
        ]

        after = len(df)

        logger.info(
            f"Removed {before-after} idle robot rows."
        )

        return df


    def validate_motor_ranges(self, df):
        """
        Remove impossible current/torque values.
        """

        current_cols = [
            f"iqarm_{i}"
            for i in range(1, 7)
        ]

        torque_cols = [
            f"trqnm_{i}"
            for i in range(1, 7)
        ]

        for column in current_cols:

            df = df[
                df[column].between(-100, 100)
            ]

        for column in torque_cols:

            df = df[
                df[column].between(-500, 500)
            ]

        logger.info(
            "Motor range validation completed."
        )

        return df


    def finalize(self, df):

        df = df.sort_values("timestamp")

        df = df.reset_index(drop=True)

        return df

    # -----------------------------------------------------
    # Complete preprocessing pipeline
    # -----------------------------------------------------

    def preprocess(self, dataframe=None, limit=None):
        """
        Run the complete preprocessing pipeline.
        """

        if dataframe is None:

            df = self.load_data(limit)

        else:

            df = dataframe.copy()


        df = self.convert_timestamp(df)

        df = self.clean_program_names(df)

        df = self.remove_invalid_programs(df)

        df = self.handle_missing_values(df)

        df = df.dropna()

        df = self.remove_duplicates(df)

        df = self.remove_idle_robot_data(df)

        df = self.validate_motor_ranges(df)

        df = self.finalize(df)

        logger.info("Preprocessing completed successfully.")

        return df


# ---------------------------------------------------------
# Example
# ---------------------------------------------------------

if __name__ == "__main__":

    processor = DataPreprocessor()

    dataframe = processor.preprocess(limit=100)

    print(dataframe.head())