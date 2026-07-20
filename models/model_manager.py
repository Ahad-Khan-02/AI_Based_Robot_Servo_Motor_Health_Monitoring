"""
==========================================================
Model Manager
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Handles saving and loading of:

- Isolation Forest
- Autoencoder
- StandardScaler

Author : Ahad
"""

from fileinput import filename
from pathlib import Path
import joblib
from tensorflow.keras.models import load_model
import json
import os

from config.settings import MODEL_FOLDER


class ModelManager:

    def __init__(self):

        self.model_dir = MODEL_FOLDER

        self.model_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        filepath = self.model_dir / filename

    # -------------------------------------------------
    # Isolation Forest
    # -------------------------------------------------

    def save_isolation_forest(self, model, filename):

        joblib.dump(
            model,
            self.model_dir / filename
        )

    def load_isolation_forest(self, filename):

        return joblib.load(
            self.model_dir / filename
        )

    # -------------------------------------------------
    # Scaler
    # -------------------------------------------------

    def save_scaler(self, scaler, filename):

        joblib.dump(
            scaler,
            self.model_dir / filename
        )

    def load_scaler(self, filename):

        return joblib.load(
            self.model_dir / filename
        )

    # -------------------------------------------------
    # Autoencoder
    # -------------------------------------------------

    def save_autoencoder(self, model, filename):

        model.save(
            self.model_dir / filename
        )

    def load_autoencoder(self, filename):

        return load_model(
            self.model_dir / filename
        )
    

    # ==================================================
    # Save JSON
    # ==================================================

    def save_json(self, data: dict, filename: str):
        """
        Save dictionary as JSON.
        """

        filepath = self.model_dir / filename

        with open(filepath, "w") as f:
            json.dump(data, f, indent=4)


    # ==================================================
    # Load JSON
    # ==================================================

    def load_json(self, filename: str):
        """
        Load JSON file.
        """

        filepath = self.model_dir / filename

        with open(filepath, "r") as f:
            return json.load(f)
        
    def load_threshold(self, filename):
        return joblib.load(
            self.model_dir / filename
        )
    
    def save_threshold(self, threshold, filename):

        joblib.dump(
            threshold,
            self.model_dir / filename
        )