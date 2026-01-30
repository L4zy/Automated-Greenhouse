# write_behind.py
"""
A simple write-behind queue for SQLite inserts.

Usage:
    from write_behind import SQLiteWriter

    writer = SQLiteWriter("moisture.db")
    writer.start()

    writer.enqueue((ts, value, sensor))
"""

import sqlite3
import threading
from queue import Queue, Empty
import time

class SQLiteWriter:
    def __init__(self, db_path):
        self.db_path = db_path
        self.queue = Queue()
        self._stop = threading.Event()

    def start(self):
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self._stop.set()
        self.thread.join()

    def enqueue(self, row):
        """Row must be a tuple: (ts, value, sensor)."""
        self.queue.put(row)

    def _run(self):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        conn.execute("PRAGMA journal_mode=WAL;")


        while not self._stop.is_set():
            try:
                row = self.queue.get(timeout=0.5)
            except Empty:
                continue

            try:
                cur.execute(
                    "INSERT INTO moisture_readings (ts, value, sensor) VALUES (?, ?, ?)",
                    row
                )
                conn.commit()
            except Exception as e:
                print("SQLite write error:", e)
                time.sleep(0.1)

        conn.close()

