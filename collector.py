"""MQTT subscriber: receives sensor messages and writes them to SQLite."""
import json
import time
from datetime import datetime

import paho.mqtt.client as mqtt

import config as c
import storage

db = storage.connect()
count = 0


def on_connect(client, userdata, flags, reason, props):
    print(f"Connected to {c.BROKER}:{c.PORT} ({reason}), topic {c.TOPIC}", flush=True)
    client.subscribe(c.TOPIC, qos=1)


def on_message(client, userdata, m):
    global count
    device = m.topic.split("/")[-2]
    try:
        msg = json.loads(m.payload)
        ts = int(msg.get("ts") or time.time())   # ESP32 has no clock: use arrival time
        changes = storage.save(db, device, ts, msg)
    except (ValueError, AttributeError, TypeError) as e:
        print(f"Rejected message from {device}: {e}", flush=True)
        return
    count += 1
    when = datetime.fromtimestamp(ts, c.TZ).strftime("%d.%m %H:%M")
    for state, kind, value in changes:
        print(f"{when} {device} ALERT {state}: {kind}" + (f" ({value:.1f})" if value is not None else ""), flush=True)
    if count % 200 == 0:
        print(f"{count} readings stored", flush=True)


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect, client.on_message = on_connect, on_message
client.connect(c.BROKER, c.PORT)
try:
    client.loop_forever()
except KeyboardInterrupt:
    print(f"Stopped, {count} readings stored")
