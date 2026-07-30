"""
==========================================================
AI-Based Robot Servo Motor Health Monitoring
Main Application
==========================================================

Usage:

1. Collect Live Robot Data
    python main.py --collect

2. Train AI Models
    python main.py --train

3. Launch Dashboard
    python main.py --dashboard

4. Run Complete Monitoring Pipeline
    python main.py --monitor
"""

import argparse
import os
import asyncio


def launch_dashboard():
    """Launch Flask dashboard."""

    from flask_dashboard import app as flask_app

    host = os.environ.get("FLASK_HOST", "0.0.0.0")
    port = int(os.environ.get("FLASK_PORT", "5000"))

    flask_app.run(host=host, port=port, debug=False, use_reloader=False)


def collect_live_data():

    from scripts.collect_data import main as collect_main

    asyncio.run(collect_main())


def train_ai_models():
    """Train Isolation Forest and Autoencoder."""

    from scripts.train_models import main as train_main

    train_main()


def start_monitoring():
    """Run complete monitoring system."""

    from scripts.run_monitor import main as monitor_main

    asyncio.run(monitor_main())


def main():

    parser = argparse.ArgumentParser(
        description="AI-Based Robot Servo Motor Health Monitoring"
    )

    parser.add_argument(
        "--collect",
        action="store_true",
        help="Collect live data from Kawasaki robot"
    )

    parser.add_argument(
        "--train",
        action="store_true",
        help="Train AI models"
    )

    parser.add_argument(
        "--dashboard",
        action="store_true",
        help="Launch Streamlit dashboard"
    )

    parser.add_argument(
        "--monitor",
        action="store_true",
        help="Start complete monitoring system"
    )

    args = parser.parse_args()

    if args.collect:

        collect_live_data()

    elif args.train:

        train_ai_models()

    elif args.dashboard:

        launch_dashboard()

    elif args.monitor:

        start_monitoring()

    else:

        parser.print_help()



if __name__ == "__main__":
    main()