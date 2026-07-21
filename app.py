"""
==========================================================
AI-Based Robot Motor Current Waveform Monitoring
Main Streamlit Application
==========================================================
"""

import streamlit as st

from dashboard.pages.overview import show_overview
from dashboard.pages.motor_analysis import show_motor_analysis
from dashboard.pages.trends import show_trends
from dashboard.pages.alerts import show_alerts

from dashboard.queries import DashboardQueries
from dashboard.theme import load_css



# --------------------------------------------------
# Streamlit Config
# --------------------------------------------------

st.set_page_config(

    page_title="AI Robot Monitoring",

    page_icon="",

    layout="wide",

    initial_sidebar_state="expanded"

)


load_css()

# --------------------------------------------------
# Sidebar
# --------------------------------------------------

st.sidebar.title("Robot Monitoring")

page = st.sidebar.radio(

    "Navigation",

    [

        "Overview",

        "Motor Analysis",

        "Trend Analysis",

        "Alerts"

    ]

)


query = DashboardQueries()

status = query.get_robot_status()

st.sidebar.divider()

st.sidebar.subheader("Robot")

st.sidebar.write(

    f"**Status:** {status['status']}"

)

st.sidebar.write(

    f"**Program:** {status['program']}"

)

st.sidebar.write(

    f"**Health:** {status['health']:.2f}%"

)

st.sidebar.divider()

refresh = st.sidebar.checkbox(

    "Auto Refresh",

    value=True

)

interval = st.sidebar.slider(

    "Refresh Interval (sec)",

    1,

    30,

    5

)


# --------------------------------------------------
# Motor Selection
# --------------------------------------------------

selected_motor = None

if page == "Motor Analysis":

    selected_motor = st.sidebar.selectbox(

        "Select Motor",

        [

            "JT1",

            "JT2",

            "JT3",

            "JT4",

            "JT5",

            "JT6"

        ]

    )

st.sidebar.divider()


# --------------------------------------------------
# Page Routing
# --------------------------------------------------

try:

    if page == "Overview":

        show_overview()

    elif page == "Motor Analysis":

        show_motor_analysis(

            selected_motor

        )

    elif page == "Trend Analysis":

        show_trends()

    elif page == "Alerts":

        show_alerts()

except Exception as e:

    st.error(

        f"Application Error: {e}"

    )


st.sidebar.divider()

st.sidebar.caption(

    "AI-Based Robot Motor Current Waveform Monitoring"

)

st.sidebar.caption(

    "Version 1.0"

)

query.close()