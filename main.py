"""Command-line pipeline for robot servo motor health monitoring."""
import argparse
import sqlite3
import socket
import subprocess
import sys
from pathlib import Path
from src.config import DATABASE_PATH, MODELS_DIR, PROCESSED_DIR
from src.database.database import initialize_database
from src.preprocessing.preprocessor import load_csv, clean_data, store_raw_data
from src.feature_engineering.features import create_features, store_processed_data, numeric_feature_columns
from src.training.train_models import train_models
from src.inference.predict import predict
from src.alerts.alert_system import create_alerts


def run_pipeline(csv_file: str) -> None:
    """Load CSV, build features, train models, predict, and save all local outputs."""
    initialize_database(DATABASE_PATH)
    raw = load_csv(csv_file)
    cleaned = clean_data(raw)
    features = create_features(cleaned)
    features.to_csv(PROCESSED_DIR / "engineered_features.csv", index=False)
    with sqlite3.connect(DATABASE_PATH) as connection:
        store_raw_data(cleaned, connection)
        store_processed_data(features, connection)
    columns = numeric_feature_columns(features)
    train_models(features[columns].values, MODELS_DIR)
    predictions = predict(features, MODELS_DIR / "best_anomaly_model.joblib")
    alerts = create_alerts(predictions)
    with sqlite3.connect(DATABASE_PATH) as connection:
        predictions.to_sql("predictions", connection, if_exists="append", index=False)
        alerts.to_sql("alerts", connection, if_exists="append", index=False)
    print(f"Processed {len(cleaned)} samples. Model and database records were saved.")


def local_ip_address() -> str:
    """Return the LAN address other devices can use to reach this computer."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as connection:
        try:
            connection.connect(("8.8.8.8", 80))
            return connection.getsockname()[0]
        except OSError:
            return socket.gethostbyname(socket.gethostname())


def launch_dashboard(port: int) -> None:
    """Start the Streamlit dashboard so it is reachable on the local network."""
    dashboard = Path(__file__).resolve().parent / "app" / "streamlit_app.py"
    address = local_ip_address()
    print(f"Dashboard link for this computer: http://localhost:{port}")
    print(f"Dashboard link for other devices on this network: http://{address}:{port}")
    print("If the network link does not open, allow Python/Streamlit through Windows Firewall.")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(dashboard),
            "--server.address",
            "0.0.0.0",
            "--server.port",
            str(port),
        ],
        check=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run robot motor health pipeline")
    parser.add_argument("csv_file", nargs="?", help="Path to a robot CSV backup file")
    parser.add_argument("--collect", action="store_true", help="Start continuous live Kawasaki Telnet collection")
    parser.add_argument("--dashboard", action="store_true", help="Start the dashboard for this computer and other devices on the network")
    parser.add_argument("--port", type=int, default=8501, help="Dashboard port (default: 8501)")
    arguments = parser.parse_args()
    if arguments.collect:
        from src.data_collection.collect_data import main as collect_data
        collect_data()
    elif arguments.dashboard:
        launch_dashboard(arguments.port)
    elif arguments.csv_file:
        run_pipeline(arguments.csv_file)
    else:
        parser.error("provide a CSV file or use --collect or --dashboard")
