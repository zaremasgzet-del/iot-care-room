# Care room monitor: IoT sensor data collection and visualization

Zarema Sagyntay, ST-2403.

A monitoring system for an elderly person's room, inspired by the health care case of Society 5.0.
It collects temperature, humidity, light and motion over MQTT, stores them in SQLite,
raises alerts and shows everything on a dashboard.

![Dashboard](docs/dashboard.png)

```
sensor_simulator.py (room-101) --\
                                  MQTT broker --> collector.py --> SQLite --> dashboard.py (Streamlit)
ESP32 in Wokwi      (room-102) --/                (alert rules)           \-> export_html.py (web page)
```

**All data comes from simulated sensors.** No personal data is used.

## Run

```
pip install -r requirements.txt
streamlit run dashboard.py            # opens with the recorded data in data/care_room.db
```

Live data, three terminals:

```
python collector.py
python sensor_simulator.py --live
streamlit run dashboard.py
```

The default broker is the public `broker.hivemq.com`. For a local Mosquitto broker set
`MQTT_BROKER=localhost`. Anyone can read a public topic, so change `MQTT_TOPIC` for your own tests
and never send personal data there.

Rebuild the recorded data from zero: delete `data/care_room.db`, start `collector.py`, then run
`python sensor_simulator.py --day 2026-12-27` and `python replay.py data/wokwi_capture.jsonl room-102`.

## ESP32 in Wokwi

Open https://wokwi.com/projects/new/esp32, paste `firmware/sketch.ino` and `firmware/diagram.json`,
add the two libraries from `firmware/libraries.txt` in the Library Manager, and start.
DHT22: GPIO 15. Light sensor AO: GPIO 34. PIR OUT: GPIO 27.

## Message and rules

Topic `aitu-i40/care-room/<device>/telemetry`

```json
{"temp_c": 21.5, "humidity": 43.0, "lux": 50, "motion": 0}
```

`ts` (Unix time) is optional. Without it the collector uses the arrival time.

| Alert | Condition |
|---|---|
| Too cold / Too warm | below 18 °C / above 26 °C |
| Air too dry / Air too humid | below 30 % / above 60 % |
| No motion | more than 120 min without motion, 08:00 to 22:00 |

Tests: `python -m unittest discover tests`
