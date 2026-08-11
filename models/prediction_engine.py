"""
==========================================================
Prediction Engine
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Loads trained AI models once and performs real-time
waveform-based anomaly detection.
"""

import logging
import numpy as np
import pandas as pd

from models.autoencoder import AutoencoderModel
from models.isolation_forest import IsolationForestModel
from preprocessing.sliding_window import SlidingWindow
from preprocessing.feature_engineering import FeatureEngineer
from preprocessing.encoder import ProgramEncoder

from models.model_manager import ModelManager

from config.settings import (
    CURRENT_ACTIVITY_THRESHOLD,
    CURRENT_PREFIX,
    MOTOR_NAMES,
    NUM_MOTORS,
    TORQUE_PREFIX,
    WINDOW_SIZE,
    MIN_VALID_WINDOW_SAMPLES,
    IF_HEALTH_WEIGHT,
    AE_HEALTH_WEIGHT,
    ALERT_PERSISTENCE_WINDOWS,
    LEGACY_MOTOR_STATUS_THRESHOLDS,
    LEGACY_OVERALL_STATUS_THRESHOLDS,
)

logger = logging.getLogger(__name__)

class PredictionEngine:

    def __init__(self):

        logger.info("Initializing Prediction Engine...")

        # Sliding window
        self.window = SlidingWindow(
            window_size=WINDOW_SIZE
        )

        # Feature engineering
        self.engineer = FeatureEngineer()

        # Program encoder
        self.encoder = ProgramEncoder()
        self.encoder.load()

        # Model manager
        self.manager = ModelManager()

        # Models
        self.motor_if = None
        self.motor_ae = None

        self.overall_if = None
        self.overall_ae = None

        # Scalers
        self.motor_scaler = None
        self.overall_scaler = None

        # Thresholds
        self.motor_threshold = None
        self.overall_threshold = None

        self.load_models()

        # Reference Statistics
        self.motor_reference = None
        self.overall_reference = None

        self.load_reference_statistics()
        self.health_calibration = self._load_health_calibration()
        self._last_program = None
        self._alert_counts = {}

        logger.info("Prediction Engine Ready.")

    # ==================================================
    # Load Reference Statistics
    # ==================================================

    def load_reference_statistics(self):
        """
        Load Isolation Forest reference statistics.
        """

        logger.info("Loading reference statistics...")

        self.motor_reference = self.manager.load_json(
            "motor_if_reference.json"
        )

        self.overall_reference = self.manager.load_json(
            "overall_if_reference.json"
        )

        logger.info("Reference statistics loaded.")

    def _load_health_calibration(self):
        """Load training-only display calibration; retain legacy compatibility."""
        try:
            return self.manager.load_json("health_calibration.json")
        except FileNotFoundError:
            logger.warning("No health calibration artifact; using documented legacy training quantiles.")
            return {"motor": {"status_thresholds": LEGACY_MOTOR_STATUS_THRESHOLDS},
                    "overall": {"status_thresholds": LEGACY_OVERALL_STATUS_THRESHOLDS}}

    # ==================================================
    # Prepare Features
    # ==================================================

    def prepare_features(self, dataframe, scaler):
        """
        Remove non-feature columns and scale data.
        """

        X = dataframe.copy()

        drop_columns = [
            "timestamp",
            "program",
            "motor_name"
        ]

        X = X.drop(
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

        if hasattr(scaler, "feature_names_in_"):
            expected = list(scaler.feature_names_in_)
            missing = [name for name in expected if name not in X.columns]
            if missing:
                raise ValueError(f"Feature parity failure: missing {missing}")
            X = X.reindex(columns=expected)

        if X.shape[1] != getattr(scaler, "n_features_in_", X.shape[1]):
            raise ValueError("Feature parity failure: scaler feature count mismatch")
        if not np.isfinite(X.to_numpy(dtype=float)).all():
            raise ValueError("Feature parity failure: non-finite feature value")

        X_scaled = scaler.transform(X)

        return X_scaled


    # ==================================================
    # Load Trained Models
    # ==================================================

    def load_models(self):

        logger.info("Loading trained models...")

        # Isolation Forest

        loaded_if = self.manager.load_isolation_forest(
             "motor_if.pkl"
        )

        self.motor_if = IsolationForestModel.load(
            loaded_if
        )

        loaded_if = self.manager.load_isolation_forest(
            "overall_if.pkl"
        )

        self.overall_if = IsolationForestModel.load(
            loaded_if
        )

        # Thresholds

        self.motor_threshold = self.manager.load_threshold(
            "motor_threshold.pkl"
        )

        self.overall_threshold = self.manager.load_threshold(
            "overall_threshold.pkl"
        )

        logger.info("All models loaded successfully.")

        # Autoencoders

        loaded_ae = self.manager.load_autoencoder(
            "motor_ae.keras"
        )

        self.motor_ae = AutoencoderModel.load(
            loaded_ae,
            self.motor_threshold
        )

        loaded_ae = self.manager.load_autoencoder(
            "overall_ae.keras"
        )

        self.overall_ae = AutoencoderModel.load(
            loaded_ae,
            self.overall_threshold
        )

        # Scalers

        self.motor_scaler = self.manager.load_scaler(
            "motor_scaler.pkl"
        )

        self.overall_scaler = self.manager.load_scaler(
            "overall_scaler.pkl"
        )

        

    # ==================================================
    # Add Robot Sample
    # ==================================================

    
    def validate_sample(self, sample: dict) -> bool:
        """
        Validate an incoming robot sample.

        Returns
        -------
        bool
            True if sample is valid.
        """

        # ----------------------------
        # Required keys
        # ----------------------------
        REQUIRED_FIELDS = [
            "timestamp",
            "program",
        ]

        for field in REQUIRED_FIELDS:

            if field not in sample:

                logger.warning(
                    f"Missing field: {field}"
                )

                return False

        sample["program"] = self.encoder.normalize_program(
            sample["program"]
        )

        encoded = self.encoder.lookup(sample["program"])
        if sample["program"] == "UNKNOWN" or encoded is None:

            logger.warning(
                "Unknown program received; skipping sample."
            )

            return False

        # Inference never accepts a runtime-created category.
        sample["program_encoded"] = encoded

        # ----------------------------
        # Numeric fields
        # ----------------------------

        numeric_fields = []

        for i in range(1, NUM_MOTORS + 1):

            numeric_fields.append(f"{CURRENT_PREFIX}_{i}")

            numeric_fields.append(f"{TORQUE_PREFIX}_{i}")

        numeric_fields.append("program_encoded")

        for field in numeric_fields:

            if field not in sample:

                logger.warning(
                    f"Missing numeric field: {field}"
                )

                return False

            value = sample[field]

            try:

                sample[field] = float(value)

            except (ValueError, TypeError):

                logger.warning(
                    f"Invalid numeric value: {field}={value}"
                )

                return False

        current_values = [
            abs(float(sample[f"{CURRENT_PREFIX}_{i}"]))

            for i in range(1, NUM_MOTORS + 1)
        ]

        for i in range(1, NUM_MOTORS + 1):

            current_value = sample[f"{CURRENT_PREFIX}_{i}"]
            torque_value = sample[f"{TORQUE_PREFIX}_{i}"]

            if not (-100 <= current_value <= 100):

                logger.warning(
                    f"Out-of-range current value: {CURRENT_PREFIX}_{i}={current_value}"
                )

                return False

            if not (-500 <= torque_value <= 500):

                logger.warning(
                    f"Out-of-range torque value: {TORQUE_PREFIX}_{i}={torque_value}"
                )

                return False

        return True
    
    def add_sample(self, sample):

        if not self.validate_sample(sample):

            logger.warning("Rejected invalid sample.")

            return None

        current_values = [abs(sample[f"{CURRENT_PREFIX}_{i}"]) for i in range(1, NUM_MOTORS + 1)]
        if max(current_values) <= CURRENT_ACTIVITY_THRESHOLD:
            # An idle robot is explicitly unscored, never a six-axis failure.
            self.window.clear()
            self._last_program = None
            logger.info("Robot state IDLE; waiting for an active window.")
            return None

        if self._last_program is not None and sample["program"] != self._last_program:
            self.window.clear()
            logger.info("Robot state TRANSITION (%s -> %s); resetting window.", self._last_program, sample["program"])
        self._last_program = sample["program"]

        self.window.add_sample(sample)

        if len(self.window) < MIN_VALID_WINDOW_SAMPLES:

            return None

        return self.predict()
    
    # ==================================================
    # Main Prediction
    # ==================================================

    # ==================================================
    # Predict
    # ==================================================

    def predict(self):

        window_df = self.window.get_dataframe()

        if window_df.empty:
            logger.warning(
                "Prediction requested with empty window."
            )

            return None

        motor_dataset, overall_dataset = (

            self.engineer.generate_features(

                window_df

            )

        )

        motor_results = self.predict_motor(

            motor_dataset

        )

        overall_result = self.predict_overall(

            overall_dataset

        )

        alerts = self.generate_alert(

            motor_results,

            overall_result

        )

        return {

            "timestamp":

                window_df.iloc[-1]["timestamp"],

            "program":

                window_df.iloc[-1]["program"],

            "motor_results":

                motor_results,

            "overall":

                overall_result,

            "alerts":

                alerts

        }
    # ==================================================
    # Predict Motors
    # ==================================================

    def predict_motor(
        self,
        motor_dataset
    ):

        X = self.prepare_features(

            motor_dataset,

            self.motor_scaler

        )

        results = []

        for i in range(len(motor_dataset)):

            sample = X[i].reshape(1, -1)

            if_result = self.motor_if.predict_result(

                sample,

                self.motor_reference["score_p5"],

                self.motor_reference["score_p95"]

            )

            ae_result = self.motor_ae.predict_result(

                sample,

                self.motor_threshold

            )

            health = self.calculate_health_score(

                if_result.health,

                ae_result.health

            )

            motor_id = int(
                motor_dataset.iloc[i]["motor_encoded"]
            )

            results.append({

                "motor_id": motor_id,

                "motor_name": MOTOR_NAMES[motor_id - 1],

                "health": health,

                "status": self.get_prediction_status(health, "motor", if_result, ae_result),

                "combined_anomaly": bool(if_result.anomaly and ae_result.anomaly),

                "if_result": if_result,

                "ae_result": ae_result

            })

        return results
    
    # ==================================================
    # Final Health Score
    # ==================================================

    def calculate_health_score(
        self,
        if_health,
        ae_health
    ):

        return round(

            (IF_HEALTH_WEIGHT * if_health + AE_HEALTH_WEIGHT * ae_health) ,

            2

        )


    # ==================================================
    # Predict Overall Robot Health
    # ==================================================

    def predict_overall(self, overall_dataset):

        X = self.prepare_features(

            overall_dataset,

            self.overall_scaler

        )

        if_result = self.overall_if.predict_result(

            X,

            self.overall_reference["score_p5"],

            self.overall_reference["score_p95"]

        )

        ae_result = self.overall_ae.predict_result(

            X,

            self.overall_threshold

        )

        health = self.calculate_health_score(

            if_result.health,

            ae_result.health

        )

        return {

            "health": health,

            "if_result": if_result,

            "ae_result": ae_result,

            "status": self.get_prediction_status(health, "overall", if_result, ae_result),
            "combined_anomaly": bool(if_result.anomaly and ae_result.anomaly)

        }
    
    # ==================================================
    # Robot Status
    # ==================================================

    def get_status(self, health, level):
        """Map a health index using thresholds calibrated on reference training data."""
        limits = self.health_calibration[level]["status_thresholds"]
        if health >= limits["warning"]:
            return "Healthy"
        if health >= limits["critical"]:
            return "Warning"
        return "Critical"

    def get_prediction_status(self, health, level, if_result, ae_result):
        """Do not label a one-model disagreement as a confirmed critical fault."""
        status = self.get_status(health, level)
        if status == "Critical" and not (if_result.anomaly and ae_result.anomaly):
            return "Warning"
        return status
        

    # ==================================================
    # Alert Generator
    # ==================================================

    def generate_alert(

        self,

        motor_results,

        overall_result

    ):

        alerts = []

        for motor in motor_results:

            key = motor["motor_name"]
            self._alert_counts[key] = self._alert_counts.get(key, 0) + 1 if motor["combined_anomaly"] else 0
            if (motor["combined_anomaly"] and self._alert_counts[key] >= ALERT_PERSISTENCE_WINDOWS
                    and motor["status"] == "Critical"):

                alerts.append({

                    "level": "HIGH",

                    "motor": motor["motor_name"],

                    "message":
                        f"{motor['motor_name']} health is critical."

                })

            elif (motor["combined_anomaly"] and self._alert_counts[key] >= ALERT_PERSISTENCE_WINDOWS
                  and motor["status"] == "Warning"):

                alerts.append({

                    "level": "MEDIUM",

                    "motor": motor["motor_name"],

                    "message":
                        f"{motor['motor_name']} requires inspection."

                })

        key = "Robot"
        self._alert_counts[key] = self._alert_counts.get(key, 0) + 1 if overall_result["combined_anomaly"] else 0
        if (overall_result["combined_anomaly"] and self._alert_counts[key] >= ALERT_PERSISTENCE_WINDOWS
                and overall_result["status"] == "Critical"):

            alerts.append({

                "level": "HIGH",

                "motor": "Robot",

                "message":
                    "Overall robot health is critical."

            })

        return alerts
