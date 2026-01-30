"""
app.py — Flask + Socket.IO server for the automated greenhouse.

This module:
- Serves the web UI from the /web directory
- Subscribes to Redis for soil moisture readings
- Emits live updates to connected browsers via Socket.IO
- Runs a background thread to handle Redis pub/sub
"""

import json
import logging
import time
import redis
import sqlite3
from pathlib import Path
from flask import Flask, send_from_directory, request, jsonify
from flask_socketio import SocketIO

# Define paths
BASE_DIR = Path(__file__).resolve().parents[2]
STATIC_DIR = BASE_DIR / "web"
DB_PATH = BASE_DIR / "data" / "moisture.db"

# Configuration
REDIS_URL = "redis://127.0.0.1:6379/0"
CHANNEL = "soil:reading"

app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path='')
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')

def _redis_subscriber_loop(redis_url=REDIS_URL, channel=CHANNEL):
    try:
        r = redis.from_url(redis_url, decode_responses=True)
        pubsub = r.pubsub(ignore_subscribe_messages=True)
        pubsub.subscribe(channel)
        print("Subscribed to Redis channel:", channel)
    except Exception:
        while True:
            try:
                time.sleep(2.0)
                r = redis.from_url(redis_url, decode_responses=True)
                pubsub = r.pubsub(ignore_subscribe_messages=True)
                pubsub.subscribe(channel)
                break
            except Exception:
                continue

    while True:
        try:
            message = pubsub.get_message(timeout=1.0)
            if message:
                data = message.get('data')
                if isinstance(data, str):
                    try:
                        payload = json.loads(data)
                    except Exception:
                        payload = {"value": data}
                else:
                    payload = {"value": data}

                print(f"Received from Redis: {payload}")
                socketio.emit('soil:reading', payload)

            time.sleep(0.01)
        except Exception:
            time.sleep(0.01)

@app.route('/history')
def history():
    """Return historical moisture readings from SQLite."""
    days = float(request.args.get('days', 365))
    now = time.time()
    start_ts = now - days * 86400  # seconds

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        "SELECT ts, value FROM moisture_readings WHERE ts >= ? ORDER BY ts ASC",
        (start_ts,)
    )
    rows = cur.fetchall()
    conn.close()

    history = [{"ts": ts, "value": value} for ts, value in rows]
    return jsonify(history)

def start_redis_listener():
    socketio.start_background_task(_redis_subscriber_loop)

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    start_redis_listener()
    socketio.run(app, host='0.0.0.0', port=5050, debug=False)
