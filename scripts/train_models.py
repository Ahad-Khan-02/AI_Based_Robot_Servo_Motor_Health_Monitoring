"""
==========================================================
Train AI Models
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Pipeline:

1. Load raw data from SQLite
2. Preprocess data
3. Encode robot programs
4. Generate features
5. Train Motor Models
6. Train Overall Models
7. Save Models

Author : Ahad
"""

import logging
import sys
from pathlib import Path
import pandas as pd

from preprocessing.sliding_window import SlidingWindow


# ----------------------------------------------------------
# Add project root to Python path
# ----------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

# ----------------------------------------------------------
# Imports
# ----------------------------------------------------------

from database.database import RobotDatabase

from preprocessing.data_preprocessor import DataPreprocessor

from preprocessing.encoder import ProgramEncoder

from preprocessing.feature_engineering import FeatureEngineer

from models.trainer import ModelTrainer

# ----------------------------------------------------------
# Logging
# ----------------------------------------------------------

logging.basicConfig(

    level=logging.INFO,

    format="%(asctime)s | %(levelname)s | %(message)s"

)

logger = logging.getLogger(__name__)


# ==========================================================
# Training Pipeline
# ==========================================================

def main():

    logger.info("=" * 70)
    logger.info("AI MODEL TRAINING PIPELINE STARTED")
    logger.info("=" * 70)

    db = None

    try:

        # --------------------------------------------------
        # Database
        # --------------------------------------------------

        logger.info("Connecting to database...")

        db = RobotDatabase()

        logger.info("Loading raw data...")

        raw_df = db.get_all_raw_data()

        if raw_df.empty:

            raise RuntimeError("No raw data available for training.")

        logger.info(f"Rows Loaded : {len(raw_df)}")

        # --------------------------------------------------
        # Preprocessing
        # --------------------------------------------------

        logger.info("Preprocessing data...")

        preprocessor = DataPreprocessor()

        clean_df = preprocessor.preprocess(raw_df)

        logger.info(
            f"Rows After Cleaning : {len(clean_df)}"
        )

        # --------------------------------------------------
        # Program Encoding
        # --------------------------------------------------

        logger.info("Encoding programs...")

        encoder = ProgramEncoder()

        encoder.fit(clean_df["program"])

        encoder.save()

        encoded_df = encoder.transform(clean_df)

        logger.info("Program encoding completed.")

        # --------------------------------------------------
        # Feature Engineering
        # --------------------------------------------------

        logger.info("Generating features...")

        engineer = FeatureEngineer()

        window = SlidingWindow(window_size=20)

        motor_frames = []
        overall_frames = []

        for _, row in encoded_df.iterrows():

            window.add_sample(row.to_dict())

            if not window.is_full():
                continue

            window_df = window.get_dataframe()

            motor_df, overall_df = engineer.generate_features(window_df)

            motor_frames.append(motor_df)

            overall_frames.append(overall_df)

        motor_dataset = pd.concat(
            motor_frames,
            ignore_index=True
        )

        overall_dataset = pd.concat(
            overall_frames,
            ignore_index=True
        )

        # --------------------------------------------------
        # Train Models
        # --------------------------------------------------

        trainer = ModelTrainer()

        trainer.train_all_models(

            motor_dataset,

            overall_dataset

        )

        logger.info("=" * 70)
        logger.info("TRAINING COMPLETED SUCCESSFULLY")
        logger.info("=" * 70)

    except Exception as e:

        logger.exception(

            "Training Pipeline Failed."

        )

        raise e
    
    finally:

        if db is not None:

            db.close()

        logger.info("Database connection closed.")
        logger.info(f"Raw Samples              : {len(raw_df)}")
        logger.info(f"Clean Samples            : {len(clean_df)}")
        logger.info(f"Sliding Windows          : {len(clean_df) - 20 + 1}")
        logger.info(f"Motor Feature Rows       : {len(motor_dataset)}")
        logger.info(f"Overall Feature Rows     : {len(overall_dataset)}")


# ==========================================================
# Entry Point
# ==========================================================

if __name__ == "__main__":

    main()