"""Save a snapshot of the dashboard as one web page: python export_html.py docs/dashboard.html"""
import sys

import plotly.io as pio

import charts
import storage

NAMES = {"room-101": "Room 101, virtual sensor, 24 h", "room-102": "Room 102, ESP32 in Wokwi, 2 min"}
db = storage.connect()
tabs, views = "", ""
for i, (device,) in enumerate(db.execute("SELECT DISTINCT device FROM readings ORDER BY device").fetchall()):
    df, al = charts.load(db, device)
    s = charts.summary(df)
    tiles = [("Average temperature", f"{s['t_mean']:.1f} °C"), ("Lowest / highest", f"{s['t_min']:.1f} / {s['t_max']:.1f} °C"),
             ("Average humidity", f"{s['h_mean']:.0f} %"), ("Readings in comfort range", f"{s['comfort']:.0f} %"),
             ("Alerts", str(len(al)))]
    fig = pio.to_html(charts.figure(df, al), full_html=False, include_plotlyjs=False,
                      config={"displayModeBar": False, "responsive": True})
    tabs += f'<button data-i="{i}" aria-pressed="{str(i == 0).lower()}">{NAMES.get(device, device)}</button>'
    views += (f'<section data-v="{i}"{"" if i == 0 else " hidden"}><p class="sub">{s["readings"]} readings, '
              f'{df.time.iloc[0]:%d %b %Y %H:%M} to {df.time.iloc[-1]:%d %b %H:%M}, Almaty time</p><div class="tiles">'
              + "".join(f"<div><span>{a}</span><b>{b}</b></div>" for a, b in tiles)
              + f'</div>{fig}<h2>Alert log</h2><div class="scroll">'
              + charts.alert_table(al).to_html(index=False, border=0) + "</div></section>")
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Care room monitor</title>
<meta name="claude:search" content="IoT sensor dashboard for two simulated care rooms. Switch between rooms to see temperature, humidity, light and motion charts, key figures and an alert log. Also: room monitoring, MQTT dashboard.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script src="https://cdn.jsdelivr.net/npm/plotly.js-dist-min@VERSION/plotly.min.js"></script><style>
:root{{color-scheme:light}}body{{margin:0;background:#f7f6f2;color:#1f1f1d;font:16px/1.5 Inter,"Segoe UI",Arial,sans-serif}}
main{{max-width:1100px;margin:auto;padding:28px 20px 48px}}h1{{margin:0;font-size:28px}}h2{{font-size:18px;margin:20px 0 8px}}
.sub{{color:#6b6a64;margin:4px 0 16px}}nav{{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}}
button{{font:inherit;font-size:14px;min-height:44px;padding:0 16px;border:1px solid #cfcdc4;border-radius:8px;background:#fff;color:inherit;cursor:pointer}}
button[aria-pressed=true]{{background:#1f1f1d;color:#fff}}button:focus-visible{{outline:3px solid #2a78d6;outline-offset:2px}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-bottom:16px}}
.tiles div{{background:#fff;border:1px solid #e4e2da;border-radius:8px;padding:12px 14px}}.tiles span{{display:block;color:#6b6a64;font-size:13px}}
.tiles b{{font-size:22px;font-weight:600}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;background:#fff}}
th,td{{text-align:left;padding:9px 12px;border-bottom:1px solid #e4e2da}}th{{color:#6b6a64;font-weight:500;font-size:14px}}
</style></head><body><main><h1>Care room monitor</h1>
<p class="sub">Temperature, humidity, light and motion, collected over MQTT into SQLite. All sensors are simulated.</p>
<nav>{tabs}</nav>{views}</main><script>
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{{
document.querySelectorAll('nav button').forEach(x=>x.setAttribute('aria-pressed',x===b));
document.querySelectorAll('section').forEach(s=>{{s.hidden=s.dataset.v!==b.dataset.i;
if(!s.hidden)s.querySelectorAll('.js-plotly-plot').forEach(p=>Plotly.Plots.resize(p))}})}});
</script></body></html>"""
from plotly.offline import get_plotlyjs_version
out = sys.argv[1] if len(sys.argv) > 1 else "docs/dashboard.html"
open(out, "w", encoding="utf-8").write(page.replace("VERSION", get_plotlyjs_version()))
print("Saved", out)
