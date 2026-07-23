"""
==========================================================
Feature Engineering
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Creates AI-ready feature vectors from sliding window data.
"""

import pandas as pd
import numpy as np

from preprocessing.waveform_features import WaveformFeatureExtractor
from config.settings import CURRENT_PREFIX, MOTOR_NAMES, TORQUE_PREFIX


class FeatureEngineer:

    def __init__(self):

        self.extractor = WaveformFeatureExtractor()

    # =====================================================
    # Motor Feature Vector
    # =====================================================

    def create_motor_feature_vector(
        self,
        window_df,
        motor_name,
        motor_id
    ):

        current_col = f"{CURRENT_PREFIX}_{motor_id}"
        torque_col = f"{TORQUE_PREFIX}_{motor_id}"

        current_signal = window_df[current_col].values
        torque_signal = window_df[torque_col].values

        current_features = self.extractor.extract_features(current_signal)
        torque_features = self.extractor.extract_features(torque_signal)

        feature_vector = {}

        # Program
        feature_vector["program_encoded"] = window_df.iloc[-1]["program_encoded"]

        # Motor
        feature_vector["motor_encoded"] = motor_id
        feature_vector["motor_name"] = motor_name

        # Current Features
        for key, value in current_features.items():
            feature_vector[f"current_{key}"] = value

        # Torque Features
        for key, value in torque_features.items():
            feature_vector[f"torque_{key}"] = value

        # Ratio Feature
        current_mean = current_features["mean"]
        torque_mean = torque_features["mean"]

        feature_vector["mean_current_torque_ratio"] = (

            current_mean / (torque_mean + 1e-6)

        )

        return feature_vector
    
    # =====================================================
    # Overall Robot Feature Vector
    # =====================================================

    def create_overall_feature_vector(
        self,
        window_df
    ):

        current_matrix = []
        torque_matrix = []

        for motor_id in range(1, len(MOTOR_NAMES) + 1):

            current_matrix.append(
                window_df[f"{CURRENT_PREFIX}_{motor_id}"].values
            )

            torque_matrix.append(
                window_df[f"{TORQUE_PREFIX}_{motor_id}"].values
            )

        current_matrix = np.concatenate(current_matrix)
        torque_matrix = np.concatenate(torque_matrix)

        current_features = self.extractor.extract_features(current_matrix)

        torque_features = self.extractor.extract_features(torque_matrix)

        feature_vector = {}

        feature_vector["program_encoded"] = (

            window_df.iloc[-1]["program_encoded"]

        )

        for key, value in current_features.items():

            feature_vector[f"robot_current_{key}"] = value

        for key, value in torque_features.items():

            feature_vector[f"robot_torque_{key}"] = value

        return feature_vector
    
    # =====================================================
    # Generate AI Datasets
    # =====================================================

    def generate_features(
        self,
        window_df
    ):

        motor_rows = []

        for motor_id, motor_name in enumerate(
            MOTOR_NAMES,
            start=1
        ):

            row = self.create_motor_feature_vector(

                window_df,

                motor_name,
                motor_id

            )

            motor_rows.append(row)

        overall_row = self.create_overall_feature_vector(
            window_df
        )

        motor_dataset = pd.DataFrame(motor_rows)

        overall_dataset = pd.DataFrame([overall_row])

        return motor_dataset, overall_dataset