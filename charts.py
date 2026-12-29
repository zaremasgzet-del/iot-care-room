"""Data access and Plotly figures shared by the Streamlit app and the static export."""
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import config as c

BLUE, RED, INK, MUTED, GRID = "#2a78d6", "#d03b3b", "#1f1f1d", "#6b6a64", "#e8e7e1"


def load(db, device):
    df = pd.read_sql("SELECT * FROM readings WHERE device=? ORDER BY ts", db, params=(device,))
    df["time"] = pd.to_datetime(df.ts, unit="s", utc=True).dt.tz_convert(c.TZ).dt.tz_localize(None)
    al = pd.read_sql("SELECT kind, started, ended, value FROM alerts WHERE device=? ORDER BY started",
                     db, params=(device,))
    return df, al


def local(ts):
    return datetime.fromtimestamp(ts, c.TZ).replace(tzinfo=None)


def summary(df):
    in_range = df.temp_c.between(c.TEMP_MIN, c.TEMP_MAX) & df.humidity.between(c.HUM_MIN, c.HUM_MAX)
    return {"readings": len(df), "comfort": 100 * in_range.mean(), "last": df.iloc[-1],
            "t_min": df.temp_c.min(), "t_max": df.temp_c.max(), "t_mean": df.temp_c.mean(),
            "h_mean": df.humidity.mean(), "motion": int(df.motion.sum())}


def alert_table(al):
    rows = []
    for a in al.itertuples():
        open_ = pd.isna(a.ended)
        unit = {"Too cold": " °C", "Too warm": " °C", "No motion": " min"}.get(a.kind, " %")
        rows.append({"Alert": a.kind, "Started": f"{local(a.started):%d %b %H:%M}",
                     "Ended": "still open" if open_ else f"{local(a.ended):%d %b %H:%M}",
                     "Duration, min": None if open_ else round((a.ended - a.started) / 60),
                     "Worst value": (f"{a.value:.0f}" if a.kind == "No motion" else f"{a.value:.1f}") + unit})
    return pd.DataFrame(rows, columns=["Alert", "Started", "Ended", "Duration, min", "Worst value"])


def figure(df, al, height=760):
    fig = make_subplots(rows=4, cols=1, shared_xaxes=True, vertical_spacing=0.075,
                        subplot_titles=("Temperature, °C", "Relative humidity, %", "Light, lux",
                                        "Motion, active minutes per hour"))
    line = dict(color=BLUE, width=2)
    for row, col, unit in ((1, "temp_c", "°C"), (2, "humidity", "%"), (3, "lux", "lux")):
        fig.add_trace(go.Scatter(x=df.time, y=df[col], mode="lines", line=line,
                                 hovertemplate="%{y} " + unit + "<extra></extra>"), row, 1)
    span = (df.time.iloc[-1] - df.time.iloc[0]).total_seconds()
    if span > 7200:
        hourly = df.set_index("time").motion.resample("1h").sum()
        x, y, w = hourly.index + pd.Timedelta("30min"), hourly.values, 3600e3 * 0.88
        tip = "%{y} active minutes<extra></extra>"
    else:                                   # short live recording: show each message
        fig.layout.annotations[3].text = "Motion, 1 = detected"
        x, y, w = df.time, df.motion, 3000
        tip = "motion %{y}<extra></extra>"
    fig.add_trace(go.Bar(x=x, y=y, width=w, marker=dict(color=BLUE, cornerradius=3), hovertemplate=tip), 4, 1)
    fig.add_hline(y=c.TEMP_MIN, line=dict(color=RED, width=1, dash="dot"), row=1, col=1,
                  annotation_text=f"limit {c.TEMP_MIN:.0f} °C", annotation_position="top right",
                  annotation_font=dict(size=11, color=MUTED))
    for a in al.itertuples():               # shade incidents on the chart they belong to
        row = 4 if a.kind == "No motion" else 1 if a.kind.startswith("Too") else 2
        end = df.time.iloc[-1] if pd.isna(a.ended) else local(a.ended)
        fig.add_vrect(x0=local(a.started), x1=end, fillcolor=RED, opacity=0.13, line_width=0, row=row, col=1,
                      annotation_text="⚠ " + a.kind, annotation_position="top left",
                      annotation_font=dict(size=12, color=INK))
    fig.update_layout(height=height, showlegend=False, hovermode="x unified", paper_bgcolor="#fff",
                      plot_bgcolor="#fff", margin=dict(l=48, r=16, t=34, b=30),
                      font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=13, color=MUTED))
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickformat="%H:%M" if span > 7200 else "%H:%M:%S")
    fig.update_yaxes(gridcolor=GRID, zeroline=False, nticks=5)
    fig.update_yaxes(rangemode="tozero", row=3, col=1)
    fig.update_yaxes(rangemode="tozero", row=4, col=1)
    for i, a in enumerate(fig.layout.annotations[:4]):
        a.update(x=0, xanchor="left", font=dict(size=14, color=INK))
    return fig
