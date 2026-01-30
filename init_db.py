"""
init_db.py — Create and initialise the SQLite database for long‑term
soil moisture storage.

This script creates:
- moisture_readings table
- index on timestamp for fast range queries

Run once during setup:
    python init_db.py
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "moisture.db"
print("DB_PATH =", DB_PATH)

SCHEMA = """
CREATE TABLE IF NOT EXISTS moisture_readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    value REAL NOT NULL,
    sensor TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_moisture_ts
    ON moisture_readings (ts);
"""

def init_db(db_path=DB_PATH):
    db_path.parent.mkdir(parents=True, exist_ok=True)  # ensure /data exists
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.executescript(SCHEMA)
    conn.commit()
    conn.close()

    print(f"Database initialised at: {db_path}")

if __name__ == "__main__":
    init_db()
