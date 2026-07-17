"""Train simple unsupervised models and pick the least noisy healthy-data model."""
from pathlib import Path
import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


def train_models(feature_matrix: np.ndarray, model_directory: Path) -> dict:
    """Train Isolation Forest and an autoencoder, then select the better fit."""
    model_directory.mkdir(parents=True, exist_ok=True)
    scaler = StandardScaler().fit(feature_matrix)
    scaled = scaler.transform(feature_matrix)
    candidates = {
        "isolation_forest": IsolationForest(contamination=0.05, random_state=42,n_estimators=200),
    }
    results = {}
    for name, model in candidates.items():
        model.fit(scaled)
        anomaly_rate = float((model.predict(scaled) == -1).mean())
        results[name] = {"model": model, "anomaly_rate": anomaly_rate}
    # A small autoencoder learns to reconstruct normal operating conditions.
    try:
        from tensorflow import keras
        autoencoder = keras.Sequential([
            keras.layers.Input(shape=(scaled.shape[1],)),
            keras.layers.Dense(8, activation="relu"),
            keras.layers.Dense(3, activation="relu"),
            keras.layers.Dense(8, activation="relu"),
            keras.layers.Dense(scaled.shape[1])
        ])
        autoencoder.compile(optimizer="adam", loss="mse")
        autoencoder.fit(scaled, scaled, epochs=30, batch_size=min(32, len(scaled)), verbose=0)
        errors = np.mean((scaled - autoencoder.predict(scaled, verbose=0)) ** 2, axis=1)
        threshold = float(np.quantile(errors, 0.95))
        autoencoder.save(model_directory / "autoencoder.keras")
        results["autoencoder"] = {
            "model": autoencoder,
            "anomaly_rate": float((errors > threshold).mean()),
            "threshold": threshold,
        }
    except (ImportError, OSError):
        # The project remains usable when TensorFlow is unavailable or cannot
        # save a model on a restricted Windows installation.
        pass
    # Healthy data should produce close to the requested 5% anomaly rate.
    best_name = min(results, key=lambda name: abs(results[name]["anomaly_rate"] - 0.05))
    bundle = {
        "model": None if best_name == "autoencoder" else results[best_name]["model"],
        "scaler": scaler,
        "model_name": best_name,
        "feature_names": list(range(feature_matrix.shape[1])),
        "comparison": {
            name: item["anomaly_rate"]
            for name, item in results.items()
        },
        "threshold": results[best_name].get("threshold"),
    }
    joblib.dump(bundle, model_directory / "best_anomaly_model.joblib")
    return bundle
