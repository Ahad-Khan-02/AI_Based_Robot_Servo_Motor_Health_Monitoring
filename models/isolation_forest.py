"""
Isolation Forest Wrapper
"""

from sklearn.ensemble import IsolationForest
import numpy as np
from models.prediction_result import PredictionResult
import numpy as np


class IsolationForestModel:

    def __init__(
        self,
        contamination=0.01,
        random_state=42
    ):

        self.model = IsolationForest(
            contamination=contamination,
            random_state=random_state
        )

    def train(self, X):

        self.model.fit(X)

    def predict(self, X):

        return self.model.predict(X)

    def anomaly_score(self, X):

        return self.model.decision_function(X)
    
    def health_score(
        self,
        X,
        reference_min,
        reference_max
    ):
        """
        Convert raw Isolation Forest score
        to a percentage.
        """

        scores = self.score_samples(X)

        health = (
            (scores - reference_min)
            /
            (reference_max - reference_min)
        )

        health = np.clip(health, 0, 1)

        return health * 100
        
    def is_anomaly(self, X):

        prediction = self.model.predict(X)

        return prediction == -1
    
    def score_samples(self, X):
        """
        Return raw Isolation Forest scores.
        Higher values indicate healthier samples.
        """
        return self.model.score_samples(X)
    
    def predict_result(
        self,
        X,
        reference_min,
        reference_max
    ):

        raw_score = self.score_samples(X)[0]

        health = self.health_score(
            X,
            reference_min,
            reference_max
        )[0]

        anomaly = bool(
            self.is_anomaly(X)[0]
        )

        confidence = abs(raw_score)

        return PredictionResult(

            health=float(health),

            anomaly=anomaly,

            raw_score=float(raw_score),

            confidence=float(confidence),

            model_name="Isolation Forest"

        )
    
    def score_samples(self, X):
        """
        Return raw Isolation Forest scores.
        Higher values indicate healthier samples.
        """
        return self.model.score_samples(X)