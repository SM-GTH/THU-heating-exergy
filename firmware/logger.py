"""Laptop-side logger (LATER, with the sensors): MQTT -> data/raw/*.csv in the format heatex.io reads.

Setup:  install mosquitto (broker) on the laptop, connect laptop + ESP32s to the same phone hotspot,
        pip install paho-mqtt, then:   python firmware/logger.py
Each day gets its own file: data/raw/temps_YYYY-MM-DD.csv and data/raw/window_YYYY-MM-DD.csv (UTC date).
"""
import csv
import json
from pathlib import Path

import paho.mqtt.client as mqtt

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)


def append(kind, header, row, ts):
    f = RAW / f"{kind}_{ts[:10]}.csv"
    new = not f.exists()
    with f.open("a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(header)
        w.writerow(row)


def on_message(_c, _u, msg):
    m = json.loads(msg.payload)
    if msg.topic == "heat/temps":
        append("temps", ["timestamp_utc", "node", "sensor_id", "T_C"], [m["ts"], m["node"], m["sensor_id"], m["T_C"]], m["ts"])
    elif msg.topic == "heat/window":
        append("window", ["timestamp_utc", "node", "window_open"], [m["ts"], m["node"], m["window_open"]], m["ts"])
    print(msg.topic, m)


c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
c.on_message = on_message
c.connect("localhost", 1883)
c.subscribe("heat/#")
c.loop_forever()
