# AI-Based Robot Servo Motor Health Monitoring

A Python monitoring system for a Kawasaki KJ264 robot with six servo axes: `JT1` through `JT6`.

The project collects live servo current (`IQARM`) and torque (`TRQNM`) data from the robot controller, stores it in SQLite, trains anomaly-detection models from collected data, and displays health and alert information in a Flask dashboard.

## What the project does

- Collects live current and torque readings from all six robot joints.
- Stores raw telemetry, predictions, and alerts in SQLite.
- Trains the existing Isolation Forest and Autoencoder models using collected data.
- Runs live model predictions and current-threshold monitoring independently.
- Shows model health, threshold health, trends, and active alerts in a browser dashboard.
- Retains acknowledged alerts in the database while hiding them from active dashboard views.

## System flow

```text
Kawasaki Robot Controller
        |
        v
Live Data Collection (IQARM, TRQNM, program)
        |
        v
SQLite Database
        |
        +--> Model System --> Model health and model anomalies
        |
        +--> Threshold System --> Threshold health and threshold anomalies
        |
        v
Flask Dashboard
```

## Requirements

- Windows, Linux, or macOS
- Python 3.10 or newer
- Network access to the Kawasaki robot controller for live collection/monitoring
- A Kawasaki controller account that can access the AS shell

## Installation

Open PowerShell in the project folder and create a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, run the following once for the current terminal and then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Configure the robot connection

Before collecting data or running monitoring, update the robot settings in [config/settings.py](config/settings.py):

```python
ROBOT_IP = "192.168.0.2"
ROBOT_PORT = 23
USERNAME = "as"
LOOP_INTERVAL = 1.0
```

Set `ROBOT_IP`, `ROBOT_PORT`, and `USERNAME` to the values for your robot controller. The configured motor current limits are also kept in this file under `MOTOR_CURRENT_THRESHOLDS`.

## Quick start

Use the steps below in order when setting up the system for the first time.

### 1. Collect healthy operating data

Run the collector while the robot is operating normally. This saves live readings to `storage/database.db`.

```powershell
python main.py --collect
```

Press `Ctrl+C` to stop collection safely.

Collect representative data for the programs and normal operating conditions you plan to monitor. The models can only learn from data that has been collected.

### 2. Train the models

After you have collected sufficient healthy data, train the existing motor-level and overall models:

```powershell
python main.py --train
```

The trained model files and program encoder are saved in `storage/saved_models/`.

### 3. Run live monitoring

Start the complete live pipeline:

```powershell
python main.py --monitor
```

This command continuously:

- reads live robot data;
- stores raw samples;
- runs the existing model prediction process;
- records model anomalies and threshold crossings; and
- updates hourly summaries.

Keep this terminal running while monitoring is required. Press `Ctrl+C` to stop it safely.

### 4. Run the dashboard

Open a second terminal, activate the virtual environment, and start the Flask dashboard:

```powershell
.\.venv\Scripts\Activate.ps1
python main.py --dashboard
```

Open the dashboard at:

```text
http://localhost:5000
```

To view it from another device on the same network, use:

```text
http://<computer-ip-address>:5000
```

You can choose a different host or port before starting the dashboard:

```powershell
$env:FLASK_HOST = "0.0.0.0"
$env:FLASK_PORT = "5000"
python main.py --dashboard
```

## Dashboard pages

| Page | Purpose |
|---|---|
| Overview | Shows model and threshold overall health, plus model and threshold health for JT1–JT6. |
| Trends | Shows overall and selected-motor health trends, waveform trends, and hourly summaries. |
| Alerts | Shows active JT alerts, separate model/threshold anomaly counts, JT distribution, and date/motor/source filters. |
| Motor Analysis | Shows detailed data, health history, and current/torque trends for one motor. |

An active alert has `acknowledged = 0`. Acknowledging it changes the value to `1`, hides it from active dashboard lists, and keeps the record in SQLite.

## Commands reference

```powershell
# Collect raw live telemetry only
python main.py --collect

# Train models from stored raw data
python main.py --train

# Run live collection, prediction, alerting, and summaries
python main.py --monitor

# Start the Flask dashboard
python main.py --dashboard
```

## Project structure

```text
config/settings.py              Robot connection, sampling, and threshold settings
data/robot_collector.py         Kawasaki controller communication and telemetry reads
scripts/collect_data.py         Raw-data collection pipeline
scripts/train_models.py         Offline model training pipeline
scripts/run_monitor.py          Live data, prediction, and alerting pipeline
models/                         Existing Isolation Forest, Autoencoder, and prediction code
monitoring/threshold_monitor.py Current-threshold monitoring
database/database.py            SQLite persistence
flask_dashboard.py              Flask routes and dashboard server
templates/                      Dashboard page templates
static/style.css                Dashboard styling
storage/database.db             SQLite database
storage/saved_models/           Saved trained models and encoder files
tests/                          Automated tests
```

## Database tables

| Table | Purpose |
|---|---|
| `raw_data` | Timestamped current and torque readings from JT1–JT6. |
| `predictions` | Model health, status, and anomaly results. |
| `alerts` | Model anomaly alerts and acknowledgement state. |
| `threshold_alerts` | Current-limit alert history and acknowledgement state. |
| `hourly_summary` | Hourly aggregated monitoring data. |

## Run tests

With the virtual environment activated, run:

```powershell
python -m unittest discover -s tests -v
```

## Notes

- Train models only after collecting representative healthy operating data.
- The dashboard can run without a live robot connection when existing database data and saved models are available.
- Do not delete `storage/database.db` or files in `storage/saved_models/` unless you intend to remove the saved data or retrain the system.
