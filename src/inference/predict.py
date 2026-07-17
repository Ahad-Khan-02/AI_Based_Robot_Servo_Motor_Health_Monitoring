from pathlib import Path
import joblib
import numpy as np
import pandas as pd


def predict(
    features: pd.DataFrame,
    model_bundle: dict,
) -> pd.DataFrame:
    """
    Run live anomaly prediction on newly engineered features.
    """

    feature_columns = [
        column
        for column in features.columns
        if column != "timestamp"
    ]

    numeric = features[feature_columns].to_numpy()

    scaler = model_bundle["scaler"]

    scaled = scaler.transform(numeric)

    if model_bundle["model_name"] == "autoencoder":

        from tensorflow import keras

        autoencoder = keras.models.load_model(
            Path(model_bundle["autoencoder_path"])
        )

        reconstructed = autoencoder.predict(
            scaled,
            verbose=0
        )

        scores = np.mean(
            (scaled - reconstructed) ** 2,
            axis=1
        )

        labels = np.where(
            scores > model_bundle["threshold"],
            -1,
            1
        )

    else:

        model = model_bundle["model"]

        labels = model.predict(scaled)

        scores = -model.decision_function(scaled)

    result = pd.DataFrame()

    result["timestamp"] = features["timestamp"]

    result["anomaly_score"] = scores

    result["is_anomaly"] = (
        labels == -1
    ).astype(int)

    result["health_status"] = np.where(
        result["is_anomaly"] == 1,
        "Warning",
        "Healthy"
    )

    result["model_name"] = model_bundle["model_name"]

    return result