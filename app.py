import json
import logging
from flask import Flask, send_from_directory
from flask_socketio import SocketIO
import redis
from pathlib import Path 

# Define paths
BASE_DIR = Path(__file__).resolve().parents[2] # project root 
STATIC_DIR = BASE_DIR / "web"

# Configuration
REDIS_URL = "redis://127.0.0.1:6379/0"
CHANNEL = "soil:reading"

app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path='')
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# simple route to serve the static page
@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')

def _redis_subscriber_loop(redis_url=REDIS_URL, channel=CHANNEL):
    """
    Non-blocking Redis subscriber that polls with get_message() and yields
    to the SocketIO event loop using socketio.sleep().
    """
    try:
        r = redis.from_url(redis_url, decode_responses=True)
        pubsub = r.pubsub(ignore_subscribe_messages=True)
        pubsub.subscribe(channel)
        app.logger.info("Subscribed to Redis channel: %s", channel)
        print("Subscribed to Redis channel:", channel)
    except Exception:
        app.logger.exception("Failed to connect to Redis; retrying in background")
        # retry until Redis is available
        while True:
            try:
                time.sleep(2.0)
                r = redis.from_url(redis_url, decode_responses=True)
                pubsub = r.pubsub(ignore_subscribe_messages=True)
                pubsub.subscribe(channel)
                app.logger.info("Connected to Redis on retry")
                break
            except Exception:
                app.logger.info("Retrying Redis connection...")
                continue

    # Poll loop: use get_message() so we don't block the event loop
    while True:
        try:
            message = pubsub.get_message(timeout=1.0)  # non-blocking with timeout
            if message:
                data = message.get('data')
                if isinstance(data, str):
                    try:
                        payload = json.loads(data)
                    except Exception:
                        payload = {"value": data}
                else:
                    payload = {"value": data}
                app.logger.debug("Received from Redis: %s", payload)
                print(f"Received from Redis: {payload}")
                socketio.emit('soil:reading', payload)
            # yield to the SocketIO/eventlet loop
            socketio.sleep(0.01)
        except Exception:
            app.logger.exception("Error handling Redis message; continuing")
            socketio.sleep(1.0)


def start_redis_listener():
    # start the subscriber as a background task
    socketio.start_background_task(_redis_subscriber_loop)

if __name__ == '__main__':
    # configure logging
    logging.basicConfig(level=logging.INFO)
    start_redis_listener()
    socketio.run(app, host='0.0.0.0', port=5000)
