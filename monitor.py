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
