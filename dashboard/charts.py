"""
==========================================================
Dashboard Charts
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Creates all Plotly charts used throughout
the dashboard.

Author : Ahad
==========================================================
"""

import plotly.graph_objects as go



class DashboardCharts:

    """
    Plotly chart generator.
    """

    # ================================================
    # Layout
    # ================================================

    @staticmethod
    def apply_layout(fig, title):

        fig.update_layout(

            title=title,

            template="plotly_dark",

            height=350,

            margin=dict(
                l=30,
                r=30,
                t=50,
                b=30
            ),

            legend=dict(
                orientation="h"
            ),

            hovermode="x unified"

        )

        return fig


    # ================================================
    # Current Waveform
    # ================================================

    @staticmethod
    def _threshold_traces(df, threshold, trace_prefix="Current"):

        traces = []

        if threshold is None:
            return traces

        threshold = float(threshold)
        threshold_line = [threshold] * len(df)
        negative_line = [-threshold] * len(df)

        traces.append(
            go.Scatter(
                x=df["timestamp"],
                y=threshold_line,
                mode="lines",
                name=f"+{trace_prefix} Threshold",
                line=dict(color="#ff6b6b", dash="dash"),
            )
        )

        traces.append(
            go.Scatter(
                x=df["timestamp"],
                y=negative_line,
                mode="lines",
                name=f"-{trace_prefix} Threshold",
                line=dict(color="#ff6b6b", dash="dash"),
                showlegend=False,
            )
        )

        if "current" in df.columns:
            exceed_mask = df["current"].abs() > threshold
            if exceed_mask.any():
                traces.append(
                    go.Scatter(
                        x=df.loc[exceed_mask, "timestamp"],
                        y=df.loc[exceed_mask, "current"],
                        mode="markers",
                        name="Threshold Exceedance",
                        marker=dict(
                            color="#ff4d4d",
                            size=9,
                            symbol="diamond",
                        ),
                    )
                )

        return traces

    @staticmethod
    def current_waveform(df, threshold=None):

        fig = go.Figure()

        fig.add_trace(

            go.Scatter(

                x=df["timestamp"],

                y=df["current"],

                mode="lines",

                name="Current"

            )

        )

        for trace in DashboardCharts._threshold_traces(df, threshold):
            fig.add_trace(trace)

        if "moving_average" in df.columns:

            fig.add_trace(

                go.Scatter(

                    x=df["timestamp"],

                    y=df["moving_average"],

                    mode="lines",

                    name="Moving Average"

                )

            )

        return DashboardCharts.apply_layout(

            fig,

            "Motor Current"

        )


    # ================================================
    # Torque Waveform
    # ================================================

    @staticmethod
    def torque_waveform(df):

        fig = go.Figure()

        fig.add_trace(

            go.Scatter(

                x=df["timestamp"],

                y=df["torque"],

                mode="lines",

                name="Torque"

            )

        )

        if "moving_average" in df.columns:

            fig.add_trace(

                go.Scatter(

                    x=df["timestamp"],

                    y=df["moving_average"],

                    mode="lines",

                    name="Moving Average"

                )

            )

        return DashboardCharts.apply_layout(

            fig,

            "Motor Torque"

        )


    # ================================================
    # Health Trend
    # ================================================

    @staticmethod
    def health_trend(df):

        fig = go.Figure()

        fig.add_trace(

            go.Scatter(

                x=df["timestamp"],

                y=df["health"],

                mode="lines",

                name="Health"

            )

        )

        fig.update_yaxes(

            range=[0,100]

        )

        return DashboardCharts.apply_layout(

            fig,

            "Motor Health"

        )
    
        # ================================================
    # Overall Health Gauge
    # ================================================

    @staticmethod
    def health_gauge(health):

        fig = go.Figure(
            go.Indicator(

                mode="gauge+number",

                value=health,

                number={
                    "suffix": "%"
                },

                title={
                    "text": "Overall Robot Health"
                },

                gauge={

                    "axis": {
                        "range": [0, 100]
                    },

                    "bar": {
                        "thickness": 0.35
                    },

                    "steps": [

                        {
                            "range": [0, 70]
                        },

                        {
                            "range": [70, 90]
                        },

                        {
                            "range": [90, 100]
                        }

                    ],

                    "threshold": {

                        "line": {
                            "width": 4
                        },

                        "value": health

                    }

                }

            )
        )

        return DashboardCharts.apply_layout(
            fig,
            "Overall Health"
        )


    # ================================================
    # Motor Comparison
    # ================================================

    @staticmethod
    def motor_health_bar(df):

        fig = go.Figure()

        fig.add_trace(

            go.Bar(

                x=df["motor"],

                y=df["health"],

                text=df["health"],

                textposition="outside",

                name="Health"

            )

        )

        fig.update_yaxes(

            range=[0, 100]

        )

        return DashboardCharts.apply_layout(

            fig,

            "Motor Health Comparison"

        )


    # ================================================
    # Current vs Moving Average
    # ================================================

    @staticmethod
    def current_with_average(df, threshold=None):

        fig = go.Figure()

        fig.add_trace(

            go.Scatter(

                x=df["timestamp"],

                y=df["current"],

                mode="lines",

                name="Current"

            )

        )

        for trace in DashboardCharts._threshold_traces(df, threshold):
            fig.add_trace(trace)

        fig.add_trace(

            go.Scatter(

                x=df["timestamp"],

                y=df["moving_average"],

                mode="lines",

                name="Moving Average"

            )

        )

        return DashboardCharts.apply_layout(

            fig,

            "Current Analysis"

        )


    # ================================================
    # Torque vs Moving Average
    # ================================================

    @staticmethod
    def torque_with_average(df):

        fig = go.Figure()

        fig.add_trace(

            go.Scatter(

                x=df["timestamp"],

                y=df["torque"],

                mode="lines",

                name="Torque"

            )

        )

        fig.add_trace(

            go.Scatter(

                x=df["timestamp"],

                y=df["moving_average"],

                mode="lines",

                name="Moving Average"

            )

        )

        return DashboardCharts.apply_layout(

            fig,

            "Torque Analysis"

        )


    # ================================================
    # Alert Distribution
    # ================================================

    @staticmethod
    def alert_distribution(summary):

        fig = go.Figure()

        fig.add_trace(

            go.Bar(

                x=list(summary.keys()),

                y=list(summary.values()),

                name="Alerts"

            )

        )

        return DashboardCharts.apply_layout(

            fig,

            "Alert Distribution"

        )
    
    # ================================================
    # Current Waveform with Anomalies
    # ================================================

    @staticmethod
    def current_anomaly_chart(df, anomaly_df=None, threshold=None):

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=df["timestamp"],
                y=df["current"],
                mode="lines",
                name="Current"
            )
        )

        for trace in DashboardCharts._threshold_traces(df, threshold):
            fig.add_trace(trace)

        if "moving_average" in df.columns:

            fig.add_trace(
                go.Scatter(
                    x=df["timestamp"],
                    y=df["moving_average"],
                    mode="lines",
                    name="Moving Average"
                )
            )

        if anomaly_df is not None and not anomaly_df.empty:

            fig.add_trace(

                go.Scatter(

                    x=anomaly_df["timestamp"],

                    y=anomaly_df["current"],

                    mode="markers",

                    marker=dict(

                        symbol="x",

                        size=10

                    ),

                    name="Anomaly"

                )

            )

        return DashboardCharts.apply_layout(
            fig,
            "Current Waveform"
        )


    # ================================================
    # Torque Waveform with Anomalies
    # ================================================

    @staticmethod
    def torque_anomaly_chart(df, anomaly_df=None):

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=df["timestamp"],
                y=df["torque"],
                mode="lines",
                name="Torque"
            )
        )

        if "moving_average" in df.columns:

            fig.add_trace(
                go.Scatter(
                    x=df["timestamp"],
                    y=df["moving_average"],
                    mode="lines",
                    name="Moving Average"
                )
            )

        if anomaly_df is not None and not anomaly_df.empty:

            fig.add_trace(

                go.Scatter(

                    x=anomaly_df["timestamp"],

                    y=anomaly_df["torque"],

                    mode="markers",

                    marker=dict(

                        symbol="x",

                        size=10

                    ),

                    name="Anomaly"

                )

            )

        return DashboardCharts.apply_layout(
            fig,
            "Torque Waveform"
        )


    # ================================================
    # Sparkline
    # ================================================

    @staticmethod
    def sparkline(df, column):

        fig = go.Figure()

        fig.add_trace(

            go.Scatter(

                x=df["timestamp"],

                y=df[column],

                mode="lines",

                fill="tozeroy",

                showlegend=False

            )

        )

        fig.update_layout(

            height=80,

            margin=dict(
                l=0,
                r=0,
                t=0,
                b=0
            ),

            xaxis=dict(
                visible=False
            ),

            yaxis=dict(
                visible=False
            ),

            template="plotly_dark"

        )

        return fig


    # ================================================
    # AI Score Timeline
    # ================================================

    @staticmethod
    def ai_score_chart(df):

        fig = go.Figure()

        fig.add_trace(

            go.Scatter(

                x=df["timestamp"],

                y=df["if_score"],

                mode="lines",

                name="Isolation Forest"

            )

        )

        fig.add_trace(

            go.Scatter(

                x=df["timestamp"],

                y=df["ae_error"],

                mode="lines",

                name="Autoencoder"

            )

        )

        return DashboardCharts.apply_layout(

            fig,

            "AI Scores"

        )


    # ================================================
    # Motor Heatmap
    # ================================================

    @staticmethod
    def motor_heatmap(df):

        fig = go.Figure(

            go.Heatmap(

                z=[df["health"].tolist()],

                x=df["motor"],

                y=["Robot"],

                text=df["health"],

                texttemplate="%{text:.1f}%"

            )

        )

        fig.update_layout(

            template="plotly_dark",

            height=180,

            title="Motor Health Heatmap"

        )

        return fig


    # ================================================
    # Trend Arrow
    # ================================================

    @staticmethod
    def trend_arrow(trend):

        if trend == "Increasing":

            return "▲ Increasing"

        elif trend == "Decreasing":

            return "▼ Decreasing"

        return "➜ Stable"


    # ================================================
    # Health Color
    # ================================================

    @staticmethod
    def health_color(health):

        if health >= 90:
            return "green"

        elif health >= 70:
            return "orange"

        return "red"


    # ================================================
    # Hourly Average Health
    # ================================================

    @staticmethod
    def hourly_health(summary):

        fig = go.Figure()

        for motor in summary["motor"].unique():

            motor_df = summary[
                summary["motor"] == motor
            ]

            fig.add_trace(

                go.Scatter(

                    x=motor_df["hour_start"],

                    y=motor_df["average_health"],

                    mode="lines+markers",

                    name=motor

                )

            )

        fig.update_yaxes(range=[0,100])

        return DashboardCharts.apply_layout(

            fig,

            "Hourly Average Health"

        )


    # ================================================
    # Hourly Average Current
    # ================================================

    @staticmethod
    def hourly_current(summary):

        fig = go.Figure()

        for motor in summary["motor"].unique():

            motor_df = summary[
                summary["motor"] == motor
            ]

            fig.add_trace(

                go.Scatter(

                    x=motor_df["hour_start"],

                    y=motor_df["average_current"],

                    mode="lines+markers",

                    name=motor

                )

            )

        return DashboardCharts.apply_layout(

            fig,

            "Hourly Average Current"

        )


    # ================================================
    # Hourly Average Torque
    # ================================================

    @staticmethod
    def hourly_torque(summary):

        fig = go.Figure()

        for motor in summary["motor"].unique():

            motor_df = summary[
                summary["motor"] == motor
            ]

            fig.add_trace(

                go.Scatter(

                    x=motor_df["hour_start"],

                    y=motor_df["average_torque"],

                    mode="lines+markers",

                    name=motor

                )

            )

        return DashboardCharts.apply_layout(

            fig,

            "Hourly Average Torque"

        )


    # ================================================
    # Hourly Anomalies
    # ================================================

    @staticmethod
    def hourly_anomalies(summary):

        fig = go.Figure()

        for motor in summary["motor"].unique():

            motor_df = summary[
                summary["motor"] == motor
            ]

            fig.add_trace(

                go.Bar(

                    x=motor_df["hour_start"],

                    y=motor_df["anomaly_count"],

                    name=motor

                )

            )

        return DashboardCharts.apply_layout(

            fig,

            "Hourly Anomaly Count"

        )


    # ================================================
    # Close Figure Helper
    # ================================================

    @staticmethod
    def finalize(fig, title):

        return DashboardCharts.apply_layout(
            fig,
            title
        )

    @staticmethod
    def hourly_threshold_anomalies(summary):
        fig = go.Figure()
        for motor in summary["motor"].unique():
            motor_df = summary[summary["motor"] == motor]
            fig.add_trace(go.Bar(x=motor_df["hour_start"], y=motor_df["threshold_anomaly_count"], name=motor))
        return DashboardCharts.apply_layout(fig, "Hourly Threshold Anomaly Count")
