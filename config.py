"""Shared settings. Override the broker with environment variables."""
import os
from zoneinfo import ZoneInfo

BROKER = os.getenv("MQTT_BROKER", "broker.hivemq.com")  # public test broker, no password
PORT = int(os.getenv("MQTT_PORT", "1883"))
TOPIC = os.getenv("MQTT_TOPIC", "aitu-i40/care-room/+/telemetry")  # + = device id
DB_PATH = os.getenv("DB_PATH", "data/care_room.db")
TZ = ZoneInfo("Asia/Almaty")

TEMP_MIN, TEMP_MAX = 18.0, 26.0      # deg C
HUM_MIN, HUM_MAX = 30.0, 60.0        # % relative humidity
NO_MOTION_MIN = 120                  # minutes without motion...
DAY_START, DAY_END = 8, 22           # ...counted only between these hours


def topic_for(device):
    return TOPIC.replace("+", device)
