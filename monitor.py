"""
monitor.py — Soil moisture acquisition and Redis publisher for the automated greenhouse.

This module continuously reads moisture values from the ADC‑26 Click soil probe
(using the SoilProbe driver) and publishes each reading to a Redis pub/sub
channel. The data is formatted as a JSON payload containing:

    - sensor ID ("adc0")
    - moisture value as a percentage
    - units ("%")
    - UNIX timestamp

The `run()` loop executes at a configurable polling interval (default: 5 seconds)
and broadcasts each reading to the Redis channel defined by CHANNEL. Other
components—such as the Flask + Socket.IO web server—subscribe to this channel
to provide real‑time updates to the browser.
"""

import time
import json
import redis
from drivers.ADC_26_click.read_adc_smbus import SoilProbe

REDIS_URL = "redis://127.0.0.1:6379/0"
CHANNEL = "soil:reading"
POLL_INTERVAL = 5.0

def run(poll_interval=POLL_INTERVAL, redis_url=REDIS_URL):
    r = redis.from_url(redis_url, decode_responses=True)
    sp = SoilProbe()
    while True:
        try:
            dryness = sp.read_probe()
            payload = {
                "sensor": "adc0",
                "value": float(dryness),
                "units": "%",
                "ts": time.time()
            }
            # publish JSON string to Redis channel
            r.publish(CHANNEL, json.dumps(payload))
            print(f"Published to Redis: {payload}")
        except Exception as e:
            print("Monitor error:", e)
        time.sleep(poll_interval)

if __name__ == "__main__":
    run()
