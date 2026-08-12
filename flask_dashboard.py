"""
==========================================================
Flask Dashboard
AI-Based Robot Servo Motor Health Monitoring
==========================================================

Replaces the Streamlit dashboard with a Flask web app that
is reachable from other devices on the local network.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import pandas as pd
import plotly.io as pio
from flask import Flask, abort, redirect, render_template, request, url_for

from dashboard.charts import DashboardCharts
from dashboard.queries import DashboardQueries

app = Flask(__name__)

MOTOR_OPTIONS = [f"JT{i}" for i in range(1, 7)]
DEFAULT_MOTOR = "JT1"


@app.template_filter("number")
def format_number(value, digits=2):
    try:
        return f"{float(value):.{int(digits)}f}"
    except (TypeError, ValueError):
        return "-"


@app.template_filter("percentage")
def format_percentage(value, digits=2):
    formatted = format_number(value, digits)

    if formatted == "-":
        return formatted

    return f"{formatted}%"


@app.template_filter("status_class")
def status_class(status):
    return {
        "Healthy": "status-healthy",
        "Warning": "status-warning",
        "Critical": "status-critical",
        "Offline": "status-offline",
    }.get(str(status), "status-offline")


@app.template_filter("severity_class")
def severity_class(severity):
    return {
        "HIGH": "severity-high",
        "MEDIUM": "severity-medium",
        "LOW": "severity-low",
    }.get(str(severity), "severity-low")


@app.template_filter("ack_class")
def ack_class(value):
    return "ack-yes" if bool(value) else "ack-no"


@contextmanager
def open_queries() -> Iterator[DashboardQueries]:
    queries = DashboardQueries()
    try:
        yield queries
    finally:
        queries.close()


def chart_html(fig) -> str:
    return pio.to_html(
        fig,
        full_html=False,
        include_plotlyjs=False,
        config={
            "responsive": True,
            "displayModeBar": False,
        },
    )


def row_to_dict(row) -> dict:
    if row is None:
        return {}

    if hasattr(row, "to_dict"):
        return row.to_dict()

    return dict(row)


def dataframe_to_records(dataframe: pd.DataFrame | None) -> list[dict]:
    if dataframe is None or dataframe.empty:
        return []

    clean = dataframe.copy()
    clean = clean.where(pd.notnull(clean), None)
    return clean.to_dict(orient="records")


def recommendation_for_health(health: float) -> dict:
    if health >= 90:
        return {
            "title": "Healthy",
            "class": "recommendation-healthy",
            "message": "Motor operating normally. Continue normal operation and monitoring.",
            "items": [
                "Continue normal operation.",
                "No maintenance required right now.",
                "Keep monitoring live trends.",
            ],
        }

    if health >= 70:
        return {
            "title": "Warning",
            "class": "recommendation-warning",
            "message": "Performance degradation detected. Inspect the motor during the next maintenance window.",
            "items": [
                "Inspect bearings and gearbox.",
                "Check motor load and alignment.",
                "Monitor the next production cycle.",
            ],
        }

    return {
        "title": "Critical",
        "class": "recommendation-critical",
        "message": "Critical condition detected. Inspect the motor immediately if it is safe to stop the robot.",
        "items": [
            "Stop the robot if safe.",
            "Inspect encoder and servo amplifier.",
            "Check wiring, load, and replacement parts.",
        ],
    }


def select_motor(value: str | None) -> str:
    motor = (value or DEFAULT_MOTOR).strip().upper()
    return motor if motor in MOTOR_OPTIONS else DEFAULT_MOTOR


def build_motor_cards(cards: list[dict], threshold_healths: dict[str, dict]) -> list[dict]:
    prepared_cards: list[dict] = []

    for card in cards:
        motor = card.get("motor", "")
        prepared_cards.append(
            {
                **card,
                "threshold_health": threshold_healths.get(motor, {}).get("health"),
                "threshold_status": threshold_healths.get(motor, {}).get("status", "Offline"),
                "current": card.get("current", 0),
                "torque": card.get("torque", 0),
                "link": url_for("motor_analysis", motor=motor),
            }
        )

    return prepared_cards


@app.route("/")
def overview():
    with open_queries() as queries:
        summary = queries.get_dashboard_summary()
        robot = row_to_dict(summary.get("robot"))
        overall = row_to_dict(summary.get("overall"))
        motors = dataframe_to_records(summary.get("motors"))
        kpis = summary.get("kpis") or {}
        threshold_kpis = summary.get("threshold_kpis") or {}
        arm = summary.get("arm") or {}

        overall_health = float(overall.get("health") or 0)
        overall_chart = chart_html(DashboardCharts.health_gauge(overall_health))
        threshold_overall_chart = chart_html(
            DashboardCharts.health_gauge(float(threshold_kpis.get("overall_health") or 0))
        )

        motor_heatmap = None
        if motors:
            motor_df = pd.DataFrame(motors)
            if not motor_df.empty:
                motor_heatmap = chart_html(DashboardCharts.motor_heatmap(motor_df))

        return render_template(
            "overview.html",
            title="Overview",
            robot={
                "health": robot.get("health", 0),
                "status": robot.get("status", "Offline"),
                "program": robot.get("program", "-"),
            },
            overall={
                "health": overall_health,
                "status": overall.get("status", "Offline"),
                "program": overall.get("program", "-"),
            },
            kpis=kpis,
            threshold_kpis=threshold_kpis,
            motors=build_motor_cards(motors, queries.get_latest_threshold_motor_healths()),
            arm_items=list(arm.items()),
            overall_chart=overall_chart,
            threshold_overall_chart=threshold_overall_chart,
            motor_heatmap=motor_heatmap,
            dashboard_url=request.url,
        )


@app.route("/overview")
def overview_alias():
    return redirect(url_for("overview"))


@app.route("/motor/<motor>")
def motor_analysis(motor: str):
    motor = select_motor(motor)

    with open_queries() as queries:
        performance = queries.get_motor_performance(motor)
        if performance is None:
            return render_template(
                "motor.html",
                title=f"Motor {motor}",
                motor=motor,
                motor_options=MOTOR_OPTIONS,
                performance=None,
                current_chart=None,
                torque_chart=None,
                health_chart=None,
                ai_score_chart=None,
                threshold_health_chart=None,
                current_stats=None,
                torque_stats=None,
                recommendation=None,
                alerts=[],
                current_threshold=queries.get_current_threshold(motor),
                current_threshold_status="NORMAL",
            )

        motor_no = int(motor.replace("JT", ""))
        current_chart_df = queries.get_current_chart_data(motor_no)
        torque_chart_df = queries.get_torque_chart_data(motor_no)
        health_chart_df = queries.get_health_chart_data(motor)
        threshold_health_chart_df = queries.get_threshold_motor_health_history(motor)
        alerts_df = queries.get_recent_alerts(100)

        if alerts_df.empty:
            motor_alerts = []
        else:
            motor_alerts = dataframe_to_records(
                alerts_df[alerts_df["motor"] == motor]
            )

        current_chart = (
            chart_html(
                DashboardCharts.current_with_average(
                    current_chart_df,
                    threshold=queries.get_current_threshold(motor),
                )
            )
            if not current_chart_df.empty
            else None
        )
        torque_chart = (
            chart_html(DashboardCharts.torque_with_average(torque_chart_df))
            if not torque_chart_df.empty
            else None
        )
        health_chart = (
            chart_html(DashboardCharts.health_trend(health_chart_df))
            if not health_chart_df.empty
            else None
        )
        ai_score_chart = (
            chart_html(DashboardCharts.ai_score_chart(health_chart_df))
            if not health_chart_df.empty
            else None
        )
        threshold_health_chart = (
            chart_html(DashboardCharts.health_trend(threshold_health_chart_df))
            if not threshold_health_chart_df.empty else None
        )

        current_stats = performance.get("current") or {}
        torque_stats = performance.get("torque") or {}
        health_value = float(performance.get("health") or 0)
        current_threshold = queries.get_current_threshold(motor)
        live_current = float(current_stats.get("live") or 0)
        current_threshold_status = "EXCEEDED" if abs(live_current) > current_threshold else "NORMAL"

        return render_template(
            "motor.html",
            title=f"Motor {motor}",
            motor=motor,
            motor_options=MOTOR_OPTIONS,
            performance={
                "motor": motor,
                "health": health_value,
                "status": performance.get("status", "Offline"),
                "if_score": performance.get("if_score", 0),
                "ae_error": performance.get("ae_error", 0),
            },
            current_chart=current_chart,
            torque_chart=torque_chart,
            health_chart=health_chart,
            ai_score_chart=ai_score_chart,
            threshold_health_chart=threshold_health_chart,
            current_stats=current_stats,
            torque_stats=torque_stats,
            recommendation=recommendation_for_health(health_value),
            alerts=motor_alerts,
            health_value=health_value,
            current_threshold=current_threshold,
            current_threshold_status=current_threshold_status,
            threshold_health=float(threshold_health_chart_df.iloc[-1]["health"]) if not threshold_health_chart_df.empty else None,
            model_accuracy=queries.get_model_threshold_agreement(motor),
        )


@app.route("/trends")
def trends():
    selected_motor = select_motor(request.args.get("motor"))

    with open_queries() as queries:
        overall_history = queries.get_overall_health_history()
        threshold_overall_history = queries.get_threshold_overall_health_history()
        motor_history = queries.get_motor_health_history(selected_motor)
        threshold_motor_history = queries.get_threshold_motor_health_history(selected_motor)
        current_chart_df = queries.get_current_chart_data(
            int(selected_motor.replace("JT", ""))
        )
        torque_chart_df = queries.get_torque_chart_data(
            int(selected_motor.replace("JT", ""))
        )
        hourly_summary = queries.get_hourly_summary_with_thresholds()
        motor_cards = dataframe_to_records(pd.DataFrame(queries.get_motor_cards()))

        overall_chart = (
            chart_html(DashboardCharts.health_trend(overall_history))
            if not overall_history.empty
            else None
        )
        motor_history_chart = (
            chart_html(DashboardCharts.health_trend(motor_history))
            if not motor_history.empty
            else None
        )
        current_chart = (
            chart_html(
                DashboardCharts.current_with_average(
                    current_chart_df,
                    threshold=queries.get_current_threshold(selected_motor),
                )
            )
            if not current_chart_df.empty
            else None
        )
        threshold_overall_chart = chart_html(DashboardCharts.health_trend(threshold_overall_history)) if not threshold_overall_history.empty else None
        threshold_motor_history_chart = chart_html(DashboardCharts.health_trend(threshold_motor_history)) if not threshold_motor_history.empty else None
        torque_chart = (
            chart_html(DashboardCharts.torque_with_average(torque_chart_df))
            if not torque_chart_df.empty
            else None
        )
        hourly_health_chart = (
            chart_html(DashboardCharts.hourly_health(hourly_summary))
            if not hourly_summary.empty
            else None
        )
        hourly_current_chart = (
            chart_html(DashboardCharts.hourly_current(hourly_summary))
            if not hourly_summary.empty
            else None
        )
        hourly_torque_chart = (
            chart_html(DashboardCharts.hourly_torque(hourly_summary))
            if not hourly_summary.empty
            else None
        )
        hourly_anomaly_chart = (
            chart_html(DashboardCharts.hourly_anomalies(hourly_summary))
            if not hourly_summary.empty
            else None
        )
        hourly_threshold_anomaly_chart = chart_html(DashboardCharts.hourly_threshold_anomalies(hourly_summary)) if not hourly_summary.empty else None
        heatmap_chart = None
        if motor_cards:
            motor_df = pd.DataFrame(motor_cards)
            if not motor_df.empty:
                heatmap_chart = chart_html(DashboardCharts.motor_heatmap(motor_df))

        return render_template(
            "trends.html",
            title="Trends",
            motor_options=MOTOR_OPTIONS,
            selected_motor=selected_motor,
            overall_chart=overall_chart,
            threshold_overall_chart=threshold_overall_chart,
            motor_history_chart=motor_history_chart,
            threshold_motor_history_chart=threshold_motor_history_chart,
            current_chart=current_chart,
            torque_chart=torque_chart,
            hourly_health_chart=hourly_health_chart,
            hourly_current_chart=hourly_current_chart,
            hourly_torque_chart=hourly_torque_chart,
            hourly_anomaly_chart=hourly_anomaly_chart,
            hourly_threshold_anomaly_chart=hourly_threshold_anomaly_chart,
            heatmap_chart=heatmap_chart,
            hourly_summary=dataframe_to_records(hourly_summary),
        )


@app.route("/alerts")
def alerts():
    with open_queries() as queries:
        date = request.args.get("date") or None
        motor = select_motor(request.args.get("motor")) if request.args.get("motor") else None
        source = request.args.get("source") if request.args.get("source") in {"model", "threshold"} else None
        alert_feed = dataframe_to_records(queries.get_active_alert_feed(
            200, date=date, motor=motor, source=source, motors_only=True
        ))
        model_anomalies = sum(int(alert["model_anomaly"]) for alert in alert_feed)
        threshold_anomalies = sum(int(alert["threshold_anomaly"]) for alert in alert_feed)
        distribution = {
            label: sum(
                int(alert["model_anomaly"]) + int(alert["threshold_anomaly"])
                for alert in alert_feed if alert["motor"] == label
            )
            for label in MOTOR_OPTIONS
        }

        return render_template(
            "alerts.html",
            title="Alerts",
            alerts=alert_feed,
            selected_date=date or "",
            selected_motor=motor or "",
            selected_source=source or "",
            motor_options=MOTOR_OPTIONS,
            model_anomalies=model_anomalies,
            threshold_anomalies=threshold_anomalies,
            distribution=distribution,
        )


@app.post("/alerts/acknowledge")
def acknowledge_alert():
    source = request.form.get("source")
    alert_id = request.form.get("alert_id", type=int)
    if source not in {"model", "threshold"} or not alert_id:
        abort(400)
    with open_queries() as queries:
        queries.acknowledge_alert(source, alert_id)
    return redirect(url_for(
        "alerts",
        date=request.form.get("date") or None,
        motor=request.form.get("motor") or None,
        source=request.form.get("filter_source") or None,
    ))


@app.route("/health")
def health():
    with open_queries() as queries:
        status = queries.get_robot_status()
        return {
            "status": status.get("status", "Offline"),
            "program": status.get("program", "-"),
            "health": status.get("health", 0),
        }


if __name__ == "__main__":
    import os

    host = os.environ.get("FLASK_HOST", "0.0.0.0")
    port = int(os.environ.get("FLASK_PORT", "5000"))

    app.run(host=host, port=port, debug=False, use_reloader=False)
