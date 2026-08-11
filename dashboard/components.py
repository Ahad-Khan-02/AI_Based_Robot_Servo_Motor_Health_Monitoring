"""
==========================================================
Dashboard Components
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Reusable Streamlit UI components.

Author : Ahad
==========================================================
"""

import streamlit as st


class DashboardComponents:

    # ==================================================
    # Page Header
    # ==================================================

    @staticmethod
    def page_header():

        st.markdown("""
        <h1 style='text-align:center;'>
        🤖 AI Robot Motor Current Monitoring System
        </h1>
        """, unsafe_allow_html=True)

        st.markdown("---")


    # ==================================================
    # Section Header
    # ==================================================

    @staticmethod
    def section_header(title):

        st.markdown(f"""
        <h3 style="margin-top:10px;">
        {title}
        </h3>
        """, unsafe_allow_html=True)


    # ==================================================
    # Robot Status Card
    # ==================================================

    @staticmethod
    def robot_status_card(status):

        health = status["health"]

        robot_status = status["status"]

        program = status["program"]

        c1, c2, c3 = st.columns(3)

        with c1:

            st.metric(

                "Robot",

                "Kawasaki"

            )

        with c2:

            st.metric(

                "Program",

                program

            )

        with c3:

            st.metric(

                "Status",

                robot_status

            )

        st.progress(

            health / 100

        )


    # ==================================================
    # Overall Health Card
    # ==================================================

    @staticmethod
    def overall_health_card(overall):

        st.metric(

            label="Overall Health Index",

            value=f"{overall['health']:.2f}%"

        )

        st.progress(

            overall["health"] / 100

        )


    # ==================================================
    # KPI Cards
    # ==================================================

    @staticmethod
    def kpi_cards(kpis):

        c1, c2, c3, c4, c5 = st.columns(5)

        with c1:

            st.metric(

                "Health",

                f"{kpis['overall_health']:.1f}%"

            )

        with c2:

            st.metric(

                "Healthy",

                kpis["healthy"]

            )

        with c3:

            st.metric(

                "Warning",

                kpis["warning"]

            )

        with c4:

            st.metric(

                "Critical",

                kpis["critical"]

            )

        with c5:

            st.metric(

                "Alerts",

                kpis["alerts"]

            )


        # ==================================================
    # Status Badge
    # ==================================================

    @staticmethod
    def status_badge(status):

        if status == "Healthy":

            color = "#2ecc71"

        elif status == "Warning":

            color = "#f1c40f"

        else:

            color = "#e74c3c"

        st.markdown(

            f"""
            <div style="
            background:{color};
            color:white;
            padding:8px;
            border-radius:8px;
            text-align:center;
            font-weight:bold;
            ">
            {status}
            </div>
            """,

            unsafe_allow_html=True

        )


    # ==================================================
    # Industrial Card
    # ==================================================

    @staticmethod
    def industrial_card(

        title,

        value,

        subtitle="",

        color="#3498db"

    ):

        st.markdown(

            f"""
            <div style="
            background:#1f1f1f;
            border-left:6px solid {color};
            padding:15px;
            border-radius:12px;
            margin-bottom:10px;
            ">

            <h5 style="
            margin:0;
            color:#BBBBBB;">
            {title}
            </h5>

            <h2 style="
            margin:5px 0;
            color:white;">
            {value}
            </h2>

            <p style="
            margin:0;
            color:#999999;">
            {subtitle}
            </p>

            </div>
            """,

            unsafe_allow_html=True

        )


    # ==================================================
    # Motor Health Card
    # ==================================================

    @staticmethod
    def motor_card(motor):

        health = motor["health"]

        status = motor["status"]

        if health >= 90:

            color = "#2ecc71"

        elif health >= 70:

            color = "#f1c40f"

        else:

            color = "#e74c3c"

        st.markdown(

            f"""
            <div style="
            background:#202020;
            padding:15px;
            border-radius:15px;
            border-left:7px solid {color};
            margin-bottom:15px;
            ">

            <h4>{motor['motor']}</h4>

            <hr>

            <b>Health Index</b><br>
            {health:.2f}%<br><br>

            <b>Current</b><br>
            {motor['current']:.2f}<br><br>

            <b>Torque</b><br>
            {motor['torque']:.2f}<br><br>

            <b>Status</b><br>
            {status}

            </div>

            """,

            unsafe_allow_html=True

        )


    # ==================================================
    # Motor Grid
    # ==================================================

    @staticmethod
    def motor_grid(motors):

        cols = st.columns(3)

        for i, motor in enumerate(motors):

            with cols[i % 3]:

                DashboardComponents.motor_card(

                    motor

                )


    # ==================================================
    # Overall Health Banner
    # ==================================================

    @staticmethod
    def health_banner(overall):

        health = overall["health"]

        status = overall["status"]

        if health >= 90:

            color = "#2ecc71"

        elif health >= 70:

            color = "#f1c40f"

        else:

            color = "#e74c3c"

        st.markdown(

            f"""
            <div style="
            background:{color};
            padding:20px;
            border-radius:15px;
            text-align:center;
            color:white;
            ">

            <h2>

            Overall Robot Health

            </h2>

            <h1>

            {health:.1f}%

            </h1>

            <h3>

            {status}

            </h3>

            </div>

            """,

            unsafe_allow_html=True

        )

    # ==================================================
    # Alert Card
    # ==================================================

    @staticmethod
    def alert_card(alert):

        severity = alert["severity"]

        if severity == "HIGH":

            color = "#e74c3c"

            icon = "🔴"

        elif severity == "MEDIUM":

            color = "#f39c12"

            icon = "🟡"

        else:

            color = "#3498db"

            icon = "🔵"

        st.markdown(

            f"""
            <div style="
            background:#242424;
            border-left:6px solid {color};
            padding:15px;
            border-radius:10px;
            margin-bottom:10px;
            ">

            <h5>{icon} {severity}</h5>

            <b>{alert['motor']}</b>

            <br><br>

            {alert['message']}

            <br><br>

            <small>

            {alert['timestamp']}

            </small>

            </div>

            """,

            unsafe_allow_html=True

        )


    # ==================================================
    # Alert List
    # ==================================================

    @staticmethod
    def alert_list(alerts):

        if alerts.empty:

            st.success("No active alerts.")

            return

        for _, alert in alerts.iterrows():

            DashboardComponents.alert_card(

                alert

            )


    # ==================================================
    # Robot Arm
    # ==================================================

    @staticmethod
    def robot_arm(colors):

        c1, c2, c3, c4, c5, c6 = st.columns(6)

        motors = [

            "JT1",

            "JT2",

            "JT3",

            "JT4",

            "JT5",

            "JT6"

        ]

        columns = [

            c1,

            c2,

            c3,

            c4,

            c5,

            c6

        ]

        for motor, column in zip(

            motors,

            columns

        ):

            color = colors.get(

                motor,

                "#888888"

            )

            with column:

                st.markdown(

                    f"""
                    <div style="
                    background:{color};
                    color:white;
                    border-radius:50%;
                    width:70px;
                    height:70px;
                    text-align:center;
                    line-height:70px;
                    font-size:24px;
                    margin:auto;
                    ">

                    {motor}

                    </div>
                    """,

                    unsafe_allow_html=True

                )


    # ==================================================
    # Statistics Table
    # ==================================================

    @staticmethod
    def statistics_table(stats):

        st.dataframe(

            stats,

            use_container_width=True,

            hide_index=True

        )


    # ==================================================
    # Footer
    # ==================================================

    @staticmethod
    def footer():

        st.markdown("---")

        st.caption(

            "AI-Based Robot Motor Current Waveform Monitoring | IMC"

        )


    # ==================================================
    # Empty Message
    # ==================================================

    @staticmethod
    def empty_message(text):

        st.info(text)


    # ==================================================
    # Divider
    # ==================================================

    @staticmethod
    def divider():

        st.markdown("---")
