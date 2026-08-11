"""
==========================================================
Model Trainer
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Handles complete AI model training.

Responsibilities:
- Prepare features
- Scale data
- Train Isolation Forest
- Train Autoencoder
- Calculate thresholds
- Save models
- Save metadata

Author : Ahad
"""

import json
import logging
import platform
from datetime import datetime

import joblib
import numpy as np
import sklearn
import tensorflow as tf

from sklearn.preprocessing import StandardScaler

from config.settings import (
    MODEL_FOLDER,
    IF_CONTAMINATION,
    AE_EPOCHS,
    AE_BATCH_SIZE,
    AE_VALIDATION_SPLIT,
    AE_THRESHOLD_PERCENTILE,
    IF_HEALTH_WEIGHT,
    AE_HEALTH_WEIGHT,
)

from models.autoencoder import AutoencoderModel
from models.isolation_forest import IsolationForestModel
from models.model_manager import ModelManager

logger = logging.getLogger(__name__)


class ModelTrainer:

    """
    Main training engine.
    """

    def __init__(self):

        self.manager = ModelManager()

        self.summary = {}

        logger.info("ModelTrainer initialized.")

    # ==================================================
    # Feature Preparation
    # ==================================================

    def prepare_features(self, dataframe, drop_columns):
        """
        Remove non-feature columns before training.
        """

        df = dataframe.copy()

        X = df.drop(
            columns=drop_columns,
            errors="ignore"
        )

        X = X.dropna(
            axis=1,
            how="all"
        )

        X = X.select_dtypes(
            include=["number"]
        )

        return X

    # ==================================================
    # Scaling
    # ==================================================

    def scale_features(self, X):

        """
        Fit StandardScaler.
        """

        scaler = StandardScaler()

        X_scaled = scaler.fit_transform(X)

        return scaler, X_scaled

    # ==================================================
    # Isolation Forest
    # ==================================================

    def train_isolation_forest(self, X_scaled):

        logger.info("Training Isolation Forest...")

        model = IsolationForestModel(
            contamination=IF_CONTAMINATION
        )

        model.train(X_scaled)

        logger.info("Isolation Forest training completed.")

        return model

    # ==================================================
    # Autoencoder
    # ==================================================

    def train_autoencoder(self, X_scaled):

        logger.info("Training Autoencoder...")

        autoencoder = AutoencoderModel(
            input_dim=X_scaled.shape[1]
        )

        autoencoder.train(
            X_scaled,
            epochs=AE_EPOCHS,
            batch_size=AE_BATCH_SIZE,
            validation_split=AE_VALIDATION_SPLIT
        )

        logger.info("Autoencoder training completed.")

        return autoencoder

    # ==================================================
    # Threshold
    # ==================================================

    def calculate_threshold(self, autoencoder, X_scaled):

        logger.info("Calculating reconstruction threshold...")

        threshold = autoencoder.calculate_threshold(
            X_scaled,
            percentile=AE_THRESHOLD_PERCENTILE
        )

        logger.info(
            f"Threshold = {threshold:.6f}"
        )

        return threshold

    # ==================================================
    # Save Threshold
    # ==================================================

    def save_threshold(self, threshold, filename):

        joblib.dump(
            threshold,
            MODEL_FOLDER / filename
        )

    @staticmethod
    def health_calibration(if_model, autoencoder, X_scaled, reference, threshold):
        """Derive display thresholds from reference-training health indices.

        This deliberately keeps the model anomaly limits (IF predict and AE
        reconstruction threshold) separate from dashboard status labels.
        """
        if_health = if_model.health_score(X_scaled, reference["score_p5"], reference["score_p95"])
        ae_health = autoencoder.health_score(X_scaled, threshold)
        health = IF_HEALTH_WEIGHT * if_health + AE_HEALTH_WEIGHT * ae_health
        return {
            "method": "reference_training_health_quantiles",
            "samples": int(len(health)),
            "status_thresholds": {
                "critical": float(np.percentile(health, 5)),
                "warning": float(np.percentile(health, 50)),
            },
            "health_percentiles": {"p5": float(np.percentile(health, 5)),
                                   "p50": float(np.percentile(health, 50)),
                                   "p95": float(np.percentile(health, 95))},
        }

    # ==================================================
    # Save Training Information
    # ==================================================

    def save_training_info(self):

        info = {

            "trained_at":
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),

            "python":
                platform.python_version(),

            "tensorflow":
                tf.__version__,

            "sklearn":
                sklearn.__version__,

            "summary":
                self.summary

        }

        with open(
            MODEL_FOLDER / "training_info.json",
            "w"
        ) as file:

            json.dump(
                info,
                file,
                indent=4
            )

        logger.info("Training metadata saved.")

    # ==================================================
    # Print Summary
    # ==================================================

    def print_summary(self):

        print("\n")

        print("=" * 55)

        print("MODEL TRAINING SUMMARY")

        print("=" * 55)

        for key, value in self.summary.items():

            print(f"{key:<30}: {value}")

        print("=" * 55)

        print("\n")

        # ==================================================
    # Train Motor Models
    # ==================================================

    def train_motor_models(self, motor_dataset):

        """
        Train motor anomaly detection models.

        Parameters
        ----------
        motor_dataset : pandas.DataFrame

        Returns
        -------
        dict
        """

        logger.info("=" * 60)
        logger.info("TRAINING MOTOR MODELS")
        logger.info("=" * 60)

        # ------------------------------------------
        # Prepare Features
        # ------------------------------------------

        X = self.prepare_features(

            dataframe=motor_dataset,

            drop_columns=[
                "timestamp",
                "motor"
            ]

        )

        logger.info(
            f"Motor Samples : {len(X)}"
        )

        logger.info(
            f"Motor Features : {X.shape[1]}"
        )

        # ------------------------------------------
        # Scale Features
        # ------------------------------------------

        scaler, X_scaled = self.scale_features(X)

        logger.info("Scaling completed.")

        # ------------------------------------------
        # Isolation Forest
        # ------------------------------------------

        if_model = self.train_isolation_forest(
            X_scaled
        )

        logger.info(
            "Isolation Forest trained."
        )

        # ------------------------------------------
        # Calculate Reference Scores
        # ------------------------------------------

        scores = if_model.score_samples(X_scaled)

        reference = {

            "score_p5": float(np.percentile(scores, 5)),

            "score_p95": float(np.percentile(scores, 95))

        }

        self.manager.save_json(

            reference,

            "motor_if_reference.json"

        )

        # ------------------------------------------
        # Autoencoder
        # ------------------------------------------

        autoencoder = self.train_autoencoder(
            X_scaled
        )

        logger.info(
            "Autoencoder trained."
        )

        # ------------------------------------------
        # Threshold
        # ------------------------------------------

        threshold = self.calculate_threshold(

            autoencoder,

            X_scaled

        )

        self.manager.save_json(
            self.health_calibration(if_model, autoencoder, X_scaled, reference, threshold),
            "motor_health_calibration.json"
        )

        logger.info(
            f"Motor Threshold : {threshold:.6f}"
        )

        # ------------------------------------------
        # Save Models
        # ------------------------------------------

        self.manager.save_scaler(

            scaler,

            "motor_scaler.pkl"

        )

        self.manager.save_isolation_forest(

            if_model,

            "motor_if.pkl",

        )

        self.manager.save_autoencoder(

            autoencoder,

            "motor_ae.keras"

        )

        self.save_threshold(

            threshold,

            "motor_threshold.pkl"

        )

        logger.info(
            "Motor models saved."
        )

        # ------------------------------------------
        # Training Summary
        # ------------------------------------------

        self.summary.update({

            "Motor Samples":
                len(X),

            "Motor Features":
                X.shape[1],

            "Motor Threshold":
                round(
                    float(threshold),
                    6
                )

        })

        logger.info(
            "Motor model training completed."
        )

        return {

            "if_model":
                if_model,

            "autoencoder":
                autoencoder,

            "scaler":
                scaler,

            "threshold":
                threshold,

            "samples":
                len(X),

            "features":
                X.shape[1]

        }
    
    # ==================================================
    # Train Overall Models
    # ==================================================

    def train_overall_models(self, overall_dataset):
        """
        Train overall robot anomaly detection models.
        """

        logger.info("=" * 60)
        logger.info("TRAINING OVERALL ROBOT MODELS")
        logger.info("=" * 60)

        # ------------------------------------------
        # Prepare Features
        # ------------------------------------------

        X = self.prepare_features(
            dataframe=overall_dataset,
            drop_columns=["timestamp"]
        )

        logger.info(f"Overall Samples : {len(X)}")
        logger.info(f"Overall Features : {X.shape[1]}")

        # ------------------------------------------
        # Scale Features
        # ------------------------------------------

        scaler, X_scaled = self.scale_features(X)

        # ------------------------------------------
        # Train Isolation Forest
        # ------------------------------------------

        if_model = self.train_isolation_forest(X_scaled)

        scores = if_model.score_samples(X_scaled)

        reference = {

            "score_p5": float(np.percentile(scores, 5)),

            "score_p95": float(np.percentile(scores, 95))

        }

        self.manager.save_json(

            reference,

            "overall_if_reference.json"

        )

        # ------------------------------------------
        # Train Autoencoder
        # ------------------------------------------

        autoencoder = self.train_autoencoder(X_scaled)

        # ------------------------------------------
        # Threshold
        # ------------------------------------------

        threshold = self.calculate_threshold(
            autoencoder,
            X_scaled
        )

        self.manager.save_json(
            self.health_calibration(if_model, autoencoder, X_scaled, reference, threshold),
            "overall_health_calibration.json"
        )

        # ------------------------------------------
        # Save Models
        # ------------------------------------------

        self.manager.save_scaler(
            scaler,
            "overall_scaler.pkl"
        )

        self.manager.save_isolation_forest(
            if_model.model,
            "overall_if.pkl"
        )

        self.manager.save_autoencoder(
            autoencoder.model,
            "overall_ae.keras"
        )

        self.save_threshold(
            threshold,
            "overall_threshold.pkl"
        )

        # ------------------------------------------
        # Update Summary
        # ------------------------------------------

        self.summary.update({

            "Overall Samples":
                len(X),

            "Overall Features":
                X.shape[1],

            "Overall Threshold":
                round(float(threshold), 6)

        })

        logger.info("Overall model training completed.")

        return {

            "if_model": if_model,

            "autoencoder": autoencoder,

            "scaler": scaler,

            "threshold": threshold,

            "samples": len(X),

            "features": X.shape[1]

        }

    # ==================================================
    # Train Everything
    # ==================================================

    def train_all_models(
        self,
        motor_dataset,
        overall_dataset
    ):
        """
        Train all AI models.
        """

        logger.info("=" * 70)
        logger.info("STARTING COMPLETE MODEL TRAINING")
        logger.info("=" * 70)

        motor_results = self.train_motor_models(
            motor_dataset
        )

        overall_results = self.train_overall_models(
            overall_dataset
        )

        self.save_training_info()

        self.manager.save_json({
            "motor": self.manager.load_json("motor_health_calibration.json"),
            "overall": self.manager.load_json("overall_health_calibration.json"),
        }, "health_calibration.json")

        self.print_summary()

        logger.info("=" * 70)
        logger.info("ALL MODELS TRAINED SUCCESSFULLY")
        logger.info("=" * 70)

        return {

            "motor": motor_results,

            "overall": overall_results

        }
