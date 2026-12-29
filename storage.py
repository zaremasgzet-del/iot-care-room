"""SQLite storage and alert rules."""
import os
import sqlite3
from datetime import datetime

import config as c

SCHEMA = """
CREATE TABLE IF NOT EXISTS readings(
  device TEXT NOT NULL, ts INTEGER NOT NULL,          -- Unix time, seconds
  temp_c REAL NOT NULL, humidity REAL NOT NULL,
  lux REAL NOT NULL, motion INTEGER NOT NULL,
  PRIMARY KEY(device, ts));
CREATE TABLE IF NOT EXISTS alerts(
  id INTEGER PRIMARY KEY, device TEXT NOT NULL, kind TEXT NOT NULL,
  started INTEGER NOT NULL, ended INTEGER, value REAL);
"""
LIMITS = {"temp_c": (-40, 80), "humidity": (0, 100), "lux": (0, 200000), "motion": (0, 1)}


def connect(path=None):
    path = path or c.DB_PATH
    if os.path.dirname(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
    db = sqlite3.connect(path, check_same_thread=False)
    db.executescript(SCHEMA)
    return db


def validate(msg):
    """Return a clean reading or raise ValueError."""
    out = {}
    for key, (lo, hi) in LIMITS.items():
        try:
            v = float(msg[key])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"missing or bad field: {key}")
        if not lo <= v <= hi:
            raise ValueError(f"{key} out of sensor range: {v}")
        out[key] = v
    return out


def active_kinds(r, minutes_still, hour):
    """Which alert conditions are true for this reading."""
    kinds = {}
    if r["temp_c"] < c.TEMP_MIN:
        kinds["Too cold"] = r["temp_c"]
    if r["temp_c"] > c.TEMP_MAX:
        kinds["Too warm"] = r["temp_c"]
    if r["humidity"] < c.HUM_MIN:
        kinds["Air too dry"] = r["humidity"]
    if r["humidity"] > c.HUM_MAX:
        kinds["Air too humid"] = r["humidity"]
    if c.DAY_START <= hour < c.DAY_END and minutes_still > c.NO_MOTION_MIN:
        kinds["No motion"] = minutes_still
    return kinds


def save(db, device, ts, msg):
    """Store one reading and open or close alerts. Returns the changes."""
    r = validate(msg)
    cur = db.execute("INSERT OR IGNORE INTO readings VALUES(?,?,?,?,?,?)",
                     (device, ts, r["temp_c"], r["humidity"], r["lux"], int(r["motion"])))
    if cur.rowcount == 0:
        return []                                      # duplicate message
    local = datetime.fromtimestamp(ts, c.TZ)
    day_start = int(local.replace(hour=c.DAY_START, minute=0, second=0, microsecond=0).timestamp())
    last = db.execute("SELECT MAX(ts) FROM readings WHERE device=? AND motion=1 AND ts<=?",
                      (device, ts)).fetchone()[0]
    first = db.execute("SELECT MIN(ts) FROM readings WHERE device=?", (device,)).fetchone()[0]
    still = (ts - max(last or first, day_start)) / 60  # night hours are not counted
    now = active_kinds(r, still, local.hour)
    open_ = {k: i for i, k in db.execute(
        "SELECT id, kind FROM alerts WHERE device=? AND ended IS NULL", (device,))}
    changes = []
    for kind, value in now.items():
        if kind in open_:                              # keep the worst value
            f = "MIN" if kind in ("Too cold", "Air too dry") else "MAX"
            db.execute(f"UPDATE alerts SET value={f}(value,?) WHERE id=?", (value, open_[kind]))
        else:
            db.execute("INSERT INTO alerts(device,kind,started,value) VALUES(?,?,?,?)",
                       (device, kind, ts, value))
            changes.append(("OPEN", kind, value))
    for kind, id_ in open_.items():
        if kind not in now:
            db.execute("UPDATE alerts SET ended=? WHERE id=?", (ts, id_))
            changes.append(("CLOSED", kind, None))
    db.commit()
    return changes
