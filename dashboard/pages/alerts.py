"""
==========================================================
Alerts Page
AI-Based Robot Motor Current Waveform Monitoring
==========================================================
"""

import streamlit as st

from dashboard.queries import DashboardQueries
from dashboard.components import DashboardComponents


def show_alerts():

    query = DashboardQueries()

    DashboardComponents.page_header()

    DashboardComponents.section_header(
        "Alert Management"
    )

    alerts = query.get_alert_feed(500)

    if alerts.empty:

        DashboardComponents.empty_message(
            "No alerts available."
        )

        query.close()
        return

    st.dataframe(
        alerts,
        use_container_width=True,
        hide_index=True
    )

    DashboardComponents.footer()

    query.close()
