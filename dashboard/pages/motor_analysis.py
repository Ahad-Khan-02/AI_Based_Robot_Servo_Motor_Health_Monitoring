"""
==========================================================
Motor Analysis Page
AI-Based Robot Motor Current Waveform Monitoring
==========================================================
"""

import streamlit as st

from dashboard.queries import DashboardQueries
from dashboard.components import DashboardComponents
from dashboard.charts import DashboardCharts


def show_motor_analysis(motor):

    query = DashboardQueries()

    # ---------------------------------------------
    # Load Data
    # ---------------------------------------------

    performance = query.get_motor_performance(
        motor
    )

    if performance is None:

        st.warning("Motor data unavailable.")

        return

    try:

        motor_no = query.motor_number(motor)

    except ValueError:

        st.error(f"Invalid motor label: {motor}")

        return

    current_chart = query.get_current_chart_data(
        motor_no
    )

    torque_chart = query.get_torque_chart_data(
        motor_no
    )

    health_chart = query.get_health_chart_data(
        motor
    )

    current_stats = performance["current"]

    torque_stats = performance["torque"]
    rated_current = query.get_current_threshold(motor)
    threshold_status = "EXCEEDED" if abs(current_stats["live"]) > rated_current else "NORMAL"

    # ---------------------------------------------
    # Header
    # ---------------------------------------------

    DashboardComponents.page_header()

    DashboardComponents.section_header(

        f"Motor Analysis - {motor}"

    )

    # ---------------------------------------------
    # Top KPIs
    # ---------------------------------------------

    col1, col2, col3 = st.columns(3)

    with col1:

        DashboardComponents.industrial_card(

            "Health",

            f"{performance['health']:.2f}%",

            performance["status"]

        )

    with col2:

        DashboardComponents.industrial_card(

            "Current",

            f"{current_stats['live']:.2f} A",

            query.get_trend(
                current_chart,
                "current"
            )

        )

    with col3:

        DashboardComponents.industrial_card(

            "Torque",

            f"{torque_stats['live']:.2f}",

            query.get_trend(
                torque_chart,
                "torque"
            )

        )

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        DashboardComponents.industrial_card(
            "Rated Current",
            f"{rated_current:.2f} A"
        )

    with col2:

        DashboardComponents.industrial_card(
            "Threshold Status",
            threshold_status
        )

    st.divider()

    # ---------------------------------------------
    # Health Gauge
    # ---------------------------------------------

    fig = DashboardCharts.health_gauge(

        performance["health"]

    )

    st.plotly_chart(

        fig,

        use_container_width=True

    )

    st.divider()


    # ---------------------------------------------
    # Current & Torque Waveforms
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Live Waveforms"
    )

    col1, col2 = st.columns(2)

    with col1:

        fig = DashboardCharts.current_with_average(
            current_chart,
            threshold=query.get_current_threshold(motor)
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        fig = DashboardCharts.torque_with_average(
            torque_chart
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.divider()


    # ---------------------------------------------
    # Health Trend
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Health Trend"
    )

    fig = DashboardCharts.health_trend(
        health_chart
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.divider()


    # ---------------------------------------------
    # AI Analysis
    # ---------------------------------------------

    DashboardComponents.section_header(
        "AI Analysis"
    )

    col1, col2 = st.columns(2)

    with col1:

        DashboardComponents.industrial_card(

            "Isolation Forest",

            f"{performance['if_score']:.4f}",

            "Anomaly Score"

        )

    with col2:

        DashboardComponents.industrial_card(

            "Autoencoder",

            f"{performance['ae_error']:.6f}",

            "Reconstruction Error"

        )

    fig = DashboardCharts.ai_score_chart(
        health_chart
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.divider()


    # ---------------------------------------------
    # Signal Statistics
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Signal Statistics"
    )

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Current")

        st.dataframe(
            current_stats,
            use_container_width=True
        )

    with col2:

        st.subheader("Torque")

        st.dataframe(
            torque_stats,
            use_container_width=True
        )

    st.divider()


        # ---------------------------------------------
    # Maintenance Recommendation
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Maintenance Recommendation"
    )

    health = performance["health"]

    if health >= 90:

        st.success("""
        ✅ Motor operating normally.

        • Continue normal operation.

        • No maintenance required.

        • Continue monitoring.
        """)

    elif health >= 70:

        st.warning("""
        ⚠ Performance degradation detected.

        • Inspect bearings.

        • Check motor load.

        • Inspect gearbox.

        • Monitor next production cycle.
        """)

    else:

        st.error("""
        🚨 Critical condition.

        • Stop robot if safe.

        • Inspect motor immediately.

        • Check encoder.

        • Inspect servo amplifier.

        • Replace components if necessary.
        """)

    st.divider()


    # ---------------------------------------------
    # Health Summary
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Health Summary"
    )

    col1, col2 = st.columns(2)

    with col1:

        DashboardComponents.industrial_card(

            "Status",

            performance["status"]

        )

    with col2:

        DashboardComponents.industrial_card(

            "Overall Health",

            f"{performance['health']:.2f}%"

        )

    st.divider()


    # ---------------------------------------------
    # Alert History
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Alert History"
    )

    alerts = query.get_recent_alerts(50)

    if alerts.empty:

        st.success(

            "No alerts recorded."

        )

    else:

        alerts = alerts[
            alerts["motor"] == motor
        ]

        DashboardComponents.alert_list(
            alerts
        )

    st.divider()


    # ---------------------------------------------
    # Footer
    # ---------------------------------------------

    DashboardComponents.footer()

    query.close()
