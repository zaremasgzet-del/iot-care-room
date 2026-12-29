"""Publish recorded messages (JSON Lines) again: python replay.py data/wokwi_capture.jsonl room-102"""
import json
import sys

import paho.mqtt.client as mqtt

import config as c

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.connect(c.BROKER, c.PORT)
client.loop_start()
lines = [x for x in open(sys.argv[1]) if x.strip()]
for line in lines:
    json.loads(line)
    client.publish(c.topic_for(sys.argv[2]), line.strip(), qos=1).wait_for_publish()
client.loop_stop()
print(len(lines), "messages published")
