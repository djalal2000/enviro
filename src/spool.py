"""Disk-backed FIFO shared by the Enviro station and the MQTT proxy."""
import os
import sqlite3
from pathlib import Path


class Spool:
    def __init__(self, role):
        root = Path(os.environ.get("PEMESA_STATE_DIR", Path.home() / ".local/state/pemesa"))
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.db = sqlite3.connect(root / (role + ".sqlite3"), timeout=15)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS pending (
            id INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT NOT NULL,
            payload TEXT NOT NULL, available REAL NOT NULL DEFAULT 0)""")

    def put(self, topic, payload):
        with self.db:
            self.db.execute("INSERT INTO pending(topic,payload) VALUES (?,?)", (topic, payload))

    def first(self):
        return self.db.execute("""SELECT id,topic,payload FROM pending
            WHERE available <= strftime('%s','now') ORDER BY id LIMIT 1""").fetchone()

    def defer(self, key):
        with self.db:
            self.db.execute("UPDATE pending SET available=CAST(strftime('%s','now') AS INTEGER)+30 WHERE id=?", (key,))

    def remove(self, key):
        with self.db:
            self.db.execute("DELETE FROM pending WHERE id=?", (key,))

    def close(self):
        self.db.close()
