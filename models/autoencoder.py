"""
==========================================================
Autoencoder Model
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Author : Ahad
"""

import numpy as np
import tensorflow as tf

from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input
from tensorflow.keras.layers import Dense
from tensorflow.keras.callbacks import EarlyStopping

from config.settings import AE_BATCH_SIZE, AE_EPOCHS, AE_PATIENCE, AE_THRESHOLD_PERCENTILE, AE_VALIDATION_SPLIT
from models.prediction_result import PredictionResult


class AutoencoderModel:

    def __init__(
        self,
        input_dim,
        learning_rate=0.001
    ):

        self.input_dim = input_dim

        self.learning_rate = learning_rate

        self.threshold = None

        self.history = None

        self.model = self.build_model()

    # --------------------------------------------------
    # Build Network
    # --------------------------------------------------

    def build_model(self):

        inputs = Input(shape=(self.input_dim,))

        x = Dense(32, activation="relu")(inputs)

        x = Dense(16, activation="relu")(x)

        latent = Dense(8, activation="relu")(x)

        x = Dense(16, activation="relu")(latent)

        x = Dense(32, activation="relu")(x)

        outputs = Dense(self.input_dim)(x)

        model = Model(inputs, outputs)

        model.compile(

            optimizer=tf.keras.optimizers.Adam(
                learning_rate=self.learning_rate
            ),

            loss="mse"

        )

        return model

    # --------------------------------------------------
    # Train
    # --------------------------------------------------

    def train(

        self,

        X,

        epochs=AE_EPOCHS,

        batch_size=AE_BATCH_SIZE,

        validation_split=AE_VALIDATION_SPLIT    

    ):

        callback = EarlyStopping(

            monitor="val_loss",

            patience=AE_PATIENCE,

            restore_best_weights=True

        )

        self.history = self.model.fit(

            X,

            X,

            epochs=epochs,

            batch_size=batch_size,

            validation_split=validation_split,

            callbacks=[callback],

            verbose=1

        )

    # --------------------------------------------------
    # Reconstruction
    # --------------------------------------------------

    def reconstruct(

        self,

        X

    ):

        return self.model.predict(

            X,

            verbose=0

        )

    # --------------------------------------------------
    # Reconstruction Error
    # --------------------------------------------------

    def reconstruction_error(

        self,

        X

    ):

        reconstructed = self.reconstruct(X)

        mse = np.mean(

            np.square(X - reconstructed),

            axis=1

        )

        return mse

    # --------------------------------------------------
    # Threshold
    # --------------------------------------------------

    def calculate_threshold(

        self,

        X,

        percentile=AE_THRESHOLD_PERCENTILE

    ):

        errors = self.reconstruction_error(X)

        self.threshold = np.percentile(

            errors,

            percentile

        )

        return self.threshold

    # --------------------------------------------------
    # Predict
    # --------------------------------------------------

    def predict(

        self,

        X

    ):

        errors = self.reconstruction_error(X)

        anomalies = errors > self.threshold

        return anomalies, errors

    # --------------------------------------------------
    # Summary
    # --------------------------------------------------

    def summary(self):

        self.model.summary()

    def health_score(
        self,
        X,
        threshold
    ):
        """
        Convert reconstruction error into a 0–100 health score.
        """

        error = self.reconstruction_error(X)

        health = 100 * (1 - (error / threshold))

        health = np.clip(
            health,
            0,
            100
        )

        return health
    
    def is_anomaly(
        self,
        X,
        threshold
    ):

        error = self.reconstruction_error(X)

        return error > threshold
    

    def predict_result(
        self,
        X,
        threshold
    ):

        error = self.reconstruction_error(X)[0]

        health = self.health_score(X,threshold)[0]

        anomaly = bool(

            error > threshold

        )

        confidence = abs(
                error / threshold
            )

        return PredictionResult(

            health=float(health),

            anomaly=anomaly,

            raw_score=float(error),

            confidence=float(confidence),

            threshold=float(threshold),

            model_name="Autoencoder"

        )
    

    @classmethod
    def load(cls, keras_model, threshold):

        input_dim = keras_model.input_shape[-1]

        wrapper = cls(input_dim=input_dim)

        wrapper.model = keras_model

        wrapper.threshold = threshold

        return wrapper

    def save(self, filepath):
        self.model.save(filepath)