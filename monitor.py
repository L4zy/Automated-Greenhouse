"""
monitor.py — Reads soil moisture from the ADC and publishes to Redis
while asynchronously writing readings to SQLite for long-term storage.
"""

import time
import json
import redis
from pathlib import Path
from drivers.ADC_26_click.read_adc_smbus import SoilProbe
from utils.write_behind import SQLiteWriter


REDIS_URL = "redis://127.0.0.1:6379/0"
CHANNEL = "soil:reading"
POLL_INTERVAL = 5.0

# Path to SQLite database
DB_PATH = Path(__file__).resolve().parents[2] / "data" / "moisture.db"

def run(poll_interval=POLL_INTERVAL, redis_url=REDIS_URL):
    # Redis connection
    r = redis.from_url(redis_url, decode_responses=True)

    # SQLite write-behind thread
    writer = SQLiteWriter(DB_PATH)
    writer.start()

    # Soil probe
    sp = SoilProbe()

    while True:
        try:
            dryness = sp.read_probe()
            ts = time.time()

            payload = {
                "sensor": "adc0",
                "value": float(dryness),
                "units": "%",
                "ts": ts
            }

            # Publish live reading to Redis
            r.publish(CHANNEL, json.dumps(payload))
            print(f"Published to Redis: {payload}")

            # Queue for SQLite write-behind
            writer.enqueue((ts, float(dryness), "adc0"))

        except Exception as e:
            print("Monitor error:", e)

        time.sleep(poll_interval)

if __name__ == "__main__":
    run()

