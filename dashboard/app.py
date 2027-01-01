
import streamlit as st
import pandas as pd
import plotly.express as px
import requests

API_URL = "http://127.0.0.1:5001"

st.set_page_config(
    page_title="Biryaniwala Smart Inventory",
    page_icon="📦",
    layout="wide"
)

st.title("BIRYANIWALA")
st.subheader("Intelligent Inventory Management System")

st.sidebar.header("Dashboard Settings")

device_id = st.sidebar.selectbox(
    "Select shelf",
    ["shelf_001"]
)

limit = st.sidebar.slider(
    "Historical readings",
    min_value=20,
    max_value=1000,
    value=100,
    step=20
)

st.sidebar.info("Prototype V1 — Uncalibrated")


@st.fragment(run_every="5s")
def live_dashboard():

    try:
        response = requests.get(
            f"{API_URL}/sensor/history",
            params={
                "device_id": device_id,
                "limit": limit
            },
            timeout=3
        )

        response.raise_for_status()
        data = response.json()

    except (requests.RequestException, ValueError):
        st.error("Unable to connect to inventory server.")
        return

    if not data:
        st.warning("Waiting for sensor readings...")
        return

    df = pd.DataFrame(data)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"], utc=True
    )

    latest = df.iloc[-1]

    age = (
        pd.Timestamp.now(tz="UTC")
        - latest["timestamp"]
    ).total_seconds()

    # Live metrics
    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Device Status",
        "Online" if age < 15 else "Stale"
    )

    col2.metric(
        "Raw ADC",
        f"{latest['raw_adc']:,}"
    )

    col3.metric(
        "SMA",
        f"{latest['sma_adc']:,.2f}"
    )

    col4.metric(
        "EMA",
        f"{latest['ema_adc']:,.2f}"
    )

    st.caption(
        f"Last reading: {latest['timestamp']} | "
        f"Age: {age:.1f} seconds"
    )

    st.divider()

    # Live sensor graph
    st.subheader("Live Sensor Monitoring")

    fig = px.line(
        df,
        x="timestamp",
        y=["raw_adc", "sma_adc", "ema_adc"],
        labels={
            "timestamp": "Time (UTC)",
            "value": "ADC counts",
            "variable": "Signal"
        },
        color_discrete_map={
            "raw_adc": "#1685c5",
            "sma_adc": "#df791c",
            "ema_adc": "#10a37f"
        }
    )

    fig.update_layout(
        height=450,
        legend_title_text="Signal"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # Recent measurements
    st.subheader("Recent Sensor Readings")

    st.dataframe(
        df.sort_values("id", ascending=False),
        use_container_width=True,
        hide_index=True
    )

    # Export experimental data
    st.download_button(
        label="Download Sensor Data (CSV)",
        data=df.to_csv(index=False),
        file_name="sensor_readings.csv",
        mime="text/csv"
    )


live_dashboard()
