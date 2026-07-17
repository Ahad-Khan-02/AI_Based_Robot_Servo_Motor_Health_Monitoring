# AI-Based Robot Servo Motor Health Monitoring

This project monitors one Kawasaki KJ264 industrial robot with six servo axes. It collects live `IQARM` current and `TRQNM` torque readings, keeps a CSV backup, stores readings in SQLite, builds features, detects anomalies, and displays results in Streamlit.

Only current and torque are used. Each robot sample has 13 columns:

```text
Timestamp, IQARM_1 ... IQARM_6, TRQNM_1 ... TRQNM_6
```

## Project structure

```text
app/                         Streamlit dashboard and pages
data/raw/                    Live CSV backup: robot_sensor_data.csv
data/processed/              Generated engineered_features.csv
data/database/robot_health.db SQLite database
models/                      Saved anomaly model files
notebooks/                   Exploratory analysis notebook
src/data_collection/         Kawasaki Telnet collector
src/database/                SQLite helpers
src/preprocessing/           Validation and cleaning
src/feature_engineering/     Current and torque features
src/training/                Isolation Forest and autoencoder training
src/inference/               Anomaly prediction
src/alerts/                  Alert generation
main.py                      Pipeline and collector entry point
```

## Installation

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Configure the robot connection

Set these values in the PowerShell terminal that will run the collector. Do not put real credentials in source code.

```powershell
$env:ROBOT_IP="192.168.1.10"
$env:ROBOT_PORT="23"
$env:ROBOT_USERNAME="your_as_username"
$env:SAMPLING_INTERVAL="1"
```

`SAMPLING_INTERVAL` is in seconds and defaults to `1`. The shared defaults and paths are in [config/settings.py](config/settings.py); environment variables override the robot connection values.

## Start live data collection

```powershell
python main.py --collect
```

The collector in [src/data_collection/collect_data.py](src/data_collection/collect_data.py):

- Connects to the robot over Telnet.
- Reads `IQARM(axis)` and `TRQNM(axis)` for JT1–JT6.
- Appends each row to `data/raw/robot_sensor_data.csv`.
- Inserts each row into the SQLite `raw_data` table.

Stop collection safely with `Ctrl+C`.

## Run the AI pipeline

After enough healthy data has been collected, process the CSV backup:

```powershell
python main.py data/raw/robot_sensor_data.csv
```

The pipeline validates timestamps and values, removes duplicate timestamps, fills small missing numeric gaps, creates current/torque features, compares Isolation Forest with an autoencoder, saves the better model, stores predictions, and generates `Healthy`, `Warning`, and `Critical` alerts.

## Synthetic test data

`data/raw/synthetic_robot_sensor_data.csv` contains 120 generated readings with the required 13-column format. The final four rows are deliberately unusual so anomaly and alert views can be tested.

```powershell
python main.py data/raw/synthetic_robot_sensor_data.csv
```

Use this file only to test the application flow. Train the production model with healthy readings collected from the robot.

## Launch the dashboard

```powershell
streamlit run app/streamlit_app.py
```

The dashboard includes the main live overview plus EDA, motor analytics, predictions, alerts, settings, and model-evaluation pages.
Each JT motor also has a Green/Yellow/Red live status light based on how unusual its latest current and torque are compared with recent readings.

## Database tables

| Table | Contents |
|---|---|
| `raw_data` | Timestamp and the 12 current/torque readings |
| `processed_data` | Engineered feature records |
| `predictions` | Model name, anomaly score, and health status |
| `alerts` | Healthy, Warning, and Critical alert history |

Existing databases that used the former JSON raw-data format are migrated automatically the next time the pipeline or live collector starts.

## EDA

Open `notebooks/01_exploratory_analysis.ipynb` for separate cells covering validation, summary statistics, current trends, torque trends, current versus torque, correlation heatmap, and joint-wise statistics.
