"""SQLite store: processed message IDs (dedup), approval queue, sent log."""
import sqlite3
from datetime import datetime


class Store:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript(
            """
            CREATE TABLE IF NOT EXISTS processed (msg_id TEXT PRIMARY KEY, at TEXT);
            CREATE TABLE IF NOT EXISTS queue (msg_id TEXT PRIMARY KEY, customer TEXT,
                category TEXT, draft TEXT, status TEXT);
            CREATE TABLE IF NOT EXISTS sent (msg_id TEXT, customer TEXT, text TEXT, at TEXT);
            """
        )

    def claim(self, msg_id):
        """Atomically mark a message as processed. False if already seen."""
        try:
            with self.db:
                self.db.execute("INSERT INTO processed VALUES (?, ?)",
                                (msg_id, datetime.now().isoformat(timespec="seconds")))
            return True
        except sqlite3.IntegrityError:
            return False

    def enqueue(self, msg_id, customer, category, draft):
        with self.db:
            self.db.execute("INSERT INTO queue VALUES (?,?,?,?, 'pending')",
                            (msg_id, customer, category, draft))

    def pending(self):
        return self.db.execute(
            "SELECT msg_id, customer, category, draft FROM queue WHERE status='pending'").fetchall()

    def resolve(self, msg_id, status):
        with self.db:
            self.db.execute("UPDATE queue SET status=? WHERE msg_id=?", (status, msg_id))

    def log_sent(self, msg_id, customer, text):
        with self.db:
            self.db.execute("INSERT INTO sent VALUES (?,?,?,?)",
                            (msg_id, customer, text, datetime.now().isoformat(timespec="seconds")))

    def sent(self):
        return self.db.execute("SELECT msg_id, customer, text FROM sent").fetchall()
