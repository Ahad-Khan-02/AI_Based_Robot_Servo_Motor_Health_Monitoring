"""
==========================================================
Alerts Page
AI-Based Robot Motor Current Waveform Monitoring
==========================================================
"""

import streamlit as st
import pandas as pd

from dashboard.queries import DashboardQueries
from dashboard.components import DashboardComponents
from dashboard.charts import DashboardCharts


def show_alerts():

    query = DashboardQueries()

    DashboardComponents.page_header()

    DashboardComponents.section_header(
        "Alert Management"
    )

    # ---------------------------------------------
    # Load Alerts
    # ---------------------------------------------

    alerts = query.get_recent_alerts(500)

    if alerts.empty:

        DashboardComponents.empty_message(
            "No alerts available."
        )

        return
    
    # ---------------------------------------------
    # Alert Statistics
    # ---------------------------------------------

    critical = len(
        alerts[
            alerts["severity"] == "Critical"
        ]
    )

    warning = len(
        alerts[
            alerts["severity"] == "Warning"
        ]
    )

    info = len(
        alerts[
            alerts["severity"] == "Info"
        ]
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        DashboardComponents.industrial_card(
            "Critical",
            critical,
            "Active"
        )

    with col2:

        DashboardComponents.industrial_card(
            "Warning",
            warning,
            "Needs Attention"
        )

    with col3:

        DashboardComponents.industrial_card(
            "Information",
            info,
            "Normal"
        )

    st.divider()


        # ---------------------------------------------
    # Filters
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Filter Alerts"
    )

    col1, col2 = st.columns(2)

    with col1:

        severity = st.selectbox(

            "Severity",

            [

                "All",

                "Critical",

                "Warning",

                "Info"

            ]

        )

    with col2:

        motor = st.selectbox(

            "Motor",

            [

                "All",

                "JT1",

                "JT2",

                "JT3",

                "JT4",

                "JT5",

                "JT6"

            ]

        )

    if severity != "All":

        alerts = alerts[
            alerts["severity"] == severity
        ]

    if motor != "All":

        alerts = alerts[
            alerts["motor"] == motor
        ]

    st.divider()



        # ---------------------------------------------
    # Alert History
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Alert History"
    )

    st.dataframe(

        alerts,

        use_container_width=True,

        hide_index=True

    )

    st.divider()

        # ---------------------------------------------
    # Alert Trend
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Alert Trend"
    )

    fig = DashboardCharts.alert_distribution(
        alerts
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.divider()


    # ---------------------------------------------
    # Alerts by Motor
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Alerts by Motor"
    )

    motor_counts = (
        alerts["motor"]
        .value_counts()
        .reset_index()
    )

    motor_counts.columns = [

        "Motor",

        "Alerts"

    ]

    st.dataframe(

        motor_counts,

        use_container_width=True,

        hide_index=True

    )

    st.divider()


    # ---------------------------------------------
    # Active Critical Alerts
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Critical Alerts"
    )

    critical_alerts = alerts[
        alerts["severity"] == "Critical"
    ]

    if critical_alerts.empty:

        st.success(

            "No active critical alerts."

        )

    else:

        DashboardComponents.alert_list(

            critical_alerts

        )

    st.divider()


        # ---------------------------------------------
    # Export Alerts
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Export"
    )

    csv = alerts.to_csv(index=False)

    st.download_button(

        label="📥 Download Alert Report",

        data=csv,

        file_name="robot_alerts.csv",

        mime="text/csv"

    )

    st.divider()

    # ---------------------------------------------
    # Footer
    # ---------------------------------------------

    DashboardComponents.footer()

    query.close()