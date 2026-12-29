"""Live dashboard: streamlit run dashboard.py"""
import streamlit as st

import charts
import storage

st.set_page_config(page_title="Care room monitor", layout="wide")
db = storage.connect()
devices = [r[0] for r in db.execute("SELECT DISTINCT device FROM readings ORDER BY device")]
st.title("Care room monitor")
st.caption("Data from simulated sensors: room-101 is a Python virtual sensor, room-102 is an ESP32 in Wokwi.")
if not devices:
    st.info("No data yet. Start collector.py and a sensor.")
    st.stop()
left, right = st.columns([1, 3])
device = left.selectbox("Room sensor", devices)
hours = right.segmented_control("Period", [1, 6, 24], default=24, format_func=lambda h: f"Last {h} h") or 24


@st.fragment(run_every="5s")
def view():
    df, al = charts.load(db, device)
    start = df.ts.iloc[-1] - hours * 3600
    df = df[df.ts > start]
    al = al[al.ended.isna() | (al.ended > start)]
    s = charts.summary(df)
    open_ = al[al.ended.isna()].kind.tolist()
    if open_:
        st.error("Active alert: " + ", ".join(open_), icon="⚠️")
    else:
        st.success(f"No active alerts. Last reading {s['last'].time:%d %b %Y, %H:%M:%S}", icon="✅")
    k = st.columns(5)
    k[0].metric("Temperature now", f"{s['last'].temp_c:.1f} °C")
    k[1].metric("Humidity now", f"{s['last'].humidity:.1f} %")
    k[2].metric("Light now", f"{s['last'].lux:.0f} lux")
    k[3].metric("Time in comfort range", f"{s['comfort']:.0f} %")
    k[4].metric("Alerts in period", len(al))
    st.plotly_chart(charts.figure(df, al), config={"displayModeBar": False})
    st.subheader("Alert log")
    st.dataframe(charts.alert_table(al), hide_index=True)


view()
