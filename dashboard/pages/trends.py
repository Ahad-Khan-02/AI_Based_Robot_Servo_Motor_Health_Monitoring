"""
==========================================================
Trend Analysis Page
AI-Based Robot Motor Current Waveform Monitoring
==========================================================
"""

import streamlit as st

from dashboard.queries import DashboardQueries
from dashboard.components import DashboardComponents
from dashboard.charts import DashboardCharts


def show_trends():

    query = DashboardQueries()

    DashboardComponents.page_header()

    DashboardComponents.section_header(
        "Trend Analysis"
    )

    # ---------------------------------------------
    # Load Data
    # ---------------------------------------------

    overall_history = query.get_overall_health_history()

    motors = {}

    for motor in ["JT1", "JT2", "JT3", "JT4", "JT5", "JT6"]:

        motors[motor] = query.get_motor_health_history(
            motor
        )

    
        # ---------------------------------------------
    # Overall Robot Health Trend
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Overall Robot Health"
    )

    fig = DashboardCharts.health_trend(
        overall_history
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.divider()



    # ---------------------------------------------
    # Motor Health Trends
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Motor Health Trends"
    )

    col1, col2 = st.columns(2)

    with col1:

        fig = DashboardCharts.health_trend(
            motors["JT1"]
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        fig = DashboardCharts.health_trend(
            motors["JT3"]
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        fig = DashboardCharts.health_trend(
            motors["JT5"]
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        fig = DashboardCharts.health_trend(
            motors["JT2"]
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        fig = DashboardCharts.health_trend(
            motors["JT4"]
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        fig = DashboardCharts.health_trend(
            motors["JT6"]
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.divider()


    # ---------------------------------------------
    # Current Trends
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Current Trends"
    )

    motor_current = {}

    for i in range(1, 7):

        motor_current[f"J{i}"] = query.get_current_chart_data(i)

    fig = DashboardCharts.multi_motor_current(
        motor_current
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.divider()


    # ---------------------------------------------
    # Torque Trends
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Torque Trends"
    )

    motor_torque = {}

    for i in range(1, 7):

        motor_torque[f"J{i}"] = query.get_torque_chart_data(i)

    fig = DashboardCharts.multi_motor_torque(
        motor_torque
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.divider()


    # ---------------------------------------------
    # Hourly Summary
    # ---------------------------------------------

    summary = query.get_hourly_summary()

    DashboardComponents.section_header(
        "Hourly Average Health"
    )

    fig = DashboardCharts.line_chart(

        dataframe=summary,

        x="hour_start",

        y="average_health",

        title="Average Health"

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    DashboardComponents.section_header(
        "Hourly Average Current"
    )

    fig = DashboardCharts.line_chart(

        dataframe=summary,

        x="hour_start",

        y="average_current",

        title="Average Current"

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


    DashboardComponents.section_header(
        "Hourly Average Torque"
    )

    fig = DashboardCharts.line_chart(

        dataframe=summary,

        x="hour_start",

        y="average_torque",

        title="Average Torque"

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


    DashboardComponents.section_header(
        "Hourly Anomaly Count"
    )

    fig = DashboardCharts.bar_chart(

        dataframe=summary,

        x="hour_start",

        y="anomaly_count",

        title="Hourly Anomalies"

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    DashboardComponents.section_header(
        "Hourly Robot Summary"
    )

    if summary.empty:

        DashboardComponents.empty_message(
            "No hourly summary available."
        )

    else:

        DashboardComponents.section_header(
            "Hourly Average Health"
        )

        st.plotly_chart(

            DashboardCharts.hourly_health(summary),

            use_container_width=True

        )

        DashboardComponents.section_header(
            "Hourly Average Current"
        )

        st.plotly_chart(

            DashboardCharts.hourly_current(summary),

            use_container_width=True

        )

        DashboardComponents.section_header(
            "Hourly Average Torque"
        )

        st.plotly_chart(

            DashboardCharts.hourly_torque(summary),

            use_container_width=True

        )

        DashboardComponents.section_header(
            "Hourly Anomaly Count"
        )

        st.plotly_chart(

            DashboardCharts.hourly_anomalies(summary),

            use_container_width=True

        )

        DashboardComponents.statistics_table(
            summary
        )

    st.divider()



    # ---------------------------------------------
    # AI Health Analysis
    # ---------------------------------------------

    DashboardComponents.section_header(
        "AI Health Analysis"
    )

    kpis = query.get_dashboard_kpis()

    col1, col2, col3 = st.columns(3)

    with col1:

        DashboardComponents.industrial_card(

            "Healthy Motors",

            str(kpis["healthy"])

        )

    with col2:

        DashboardComponents.industrial_card(

            "Warning Motors",

            str(kpis["warning"])

        )

    with col3:

        DashboardComponents.industrial_card(

            "Critical Motors",

            str(kpis["critical"])

        )

    st.divider()



    # ---------------------------------------------
    # Robot Performance
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Robot Performance Summary"
    )

    status = query.get_robot_status()

    DashboardComponents.health_banner(
        status
    )

    DashboardComponents.footer()

    query.close()