"""Virtual IoT device: publishes temperature, humidity, light and motion over MQTT.

  python sensor_simulator.py --day 2026-12-27   # one full day, 1 reading per minute
  python sensor_simulator.py --live             # current time, 1 reading every 5 s
The --day scenario has two built-in incidents: a heating failure at 02:00-06:30
and a period without motion at 13:05-15:50. All data is SIMULATED.
"""
import argparse
import json
import math
import random
import time
from datetime import datetime, timedelta

import paho.mqtt.client as mqtt

import config as c

rnd = random.Random(42)


class Room:
    temp, hum = 22.0, 42.0

    def step(self, t, incidents=True):
        h = t.hour + t.minute / 60
        awake = 7 <= h < 22.5
        heating_off = incidents and 2 <= h < 6.5
        still = incidents and 13 + 5 / 60 <= h < 15 + 50 / 60
        target = 13.5 if heating_off else 22.3 + 1.1 * math.sin((h - 9) / 24 * 2 * math.pi)
        self.temp += (target - self.temp) * (0.006 if heating_off else 0.02) + rnd.gauss(0, 0.03)
        cooking = 8 <= h < 8.6 or 18.5 <= h < 19.3
        self.hum += ((52 if cooking else 41) - self.hum) * 0.03 + rnd.gauss(0, 0.15)
        sun = max(0, math.sin((h - 8.6) / 8.6 * math.pi)) if 8.6 < h < 17.2 else 0
        lamp = 180 if awake and sun < 0.35 and not still else 0
        lux = max(0, 520 * sun * rnd.uniform(0.93, 1.03) + lamp + rnd.gauss(1, 0.5))
        p = 0 if still else 0.45 if awake else 0.006
        return dict(temp_c=round(self.temp, 1), humidity=round(self.hum, 1),
                    lux=round(lux), motion=int(rnd.random() < p))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--day", help="YYYY-MM-DD")
    a.add_argument("--live", action="store_true")
    a.add_argument("--device", default="room-101")
    o = a.parse_args()
    if not (o.day or o.live):
        a.error("choose --day or --live")
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.max_queued_messages_set(0)
    client.connect(c.BROKER, c.PORT)
    client.loop_start()
    room, topic = Room(), c.topic_for(o.device)
    if o.live:
        while True:
            now = datetime.now(c.TZ)
            msg = room.step(now, incidents=False) | {"ts": int(now.timestamp())}
            client.publish(topic, json.dumps(msg), qos=1)
            print(msg)
            time.sleep(5)
    t0 = datetime.fromisoformat(o.day).replace(tzinfo=c.TZ)
    for i in range(24 * 60):
        t = t0 + timedelta(minutes=i)
        msg = room.step(t) | {"ts": int(t.timestamp())}
        info = client.publish(topic, json.dumps(msg), qos=1)
        info.wait_for_publish()
    client.loop_stop()
    print("1440 readings published")


if __name__ == "__main__":
    main()
