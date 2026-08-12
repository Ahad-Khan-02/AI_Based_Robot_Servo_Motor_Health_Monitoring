"""
==========================================================
Overview Page
AI-Based Robot Motor Current Waveform Monitoring
==========================================================
"""

import streamlit as st

from dashboard.queries import DashboardQueries
from dashboard.components import DashboardComponents
from dashboard.charts import DashboardCharts


def show_overview():

    query = DashboardQueries()

    components = DashboardComponents()

    charts = DashboardCharts()

    # ---------------------------------------------
    # Load Dashboard Data
    # ---------------------------------------------

    data = query.get_dashboard_data()

    overall = data["overall"]

    robot = data["robot"]

    kpis = data["kpis"]

    motors = data["motors"]

    alerts = data["alerts"]

    arm = data["arm"]

    # ---------------------------------------------
    # Header
    # ---------------------------------------------

    components.page_header()

    # ---------------------------------------------
    # Robot Status
    # ---------------------------------------------

    components.section_header(
        "Robot Status"
    )

    components.robot_status_card(
        robot
    )

    st.divider()

    # ---------------------------------------------
    # KPIs
    # ---------------------------------------------

    components.section_header(
        "System KPIs"
    )

    components.kpi_cards(
        kpis
    )

    st.divider()


    # ---------------------------------------------
    # Overall Health + Robot Arm
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Overall Robot Health"
    )

    col1, col2 = st.columns([2, 1])

    with col1:

        fig = DashboardCharts.health_gauge(
            overall["health"]
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        DashboardComponents.robot_arm(
            arm
        )

    st.divider()


    # ---------------------------------------------
    # Motor Health Cards
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Motor Overview"
    )

    DashboardComponents.motor_grid(
        motors
    )

    st.divider()


    # ---------------------------------------------
    # Recent Alerts
    # ---------------------------------------------

    DashboardComponents.section_header(
        "Recent Alerts"
    )

    st.dataframe(
        alerts,
        use_container_width=True,
        hide_index=True
    )

    st.divider()


    # ---------------------------------------------
    # Footer
    # ---------------------------------------------

    DashboardComponents.footer()

    query.close()
