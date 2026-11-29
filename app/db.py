"""Database access for MealMate.

Design pattern: SINGLETON (creational)
--------------------------------------
The whole app shares exactly one `Database` object, so there is one SQLite
connection, one place where the schema is created, and one lock that keeps
writes safe when Flask serves requests on several threads.

Calling `Database()` anywhere returns the same instance. Tests call
`Database.reset()` so that each test can start with a fresh database file.
"""
import sqlite3
import threading

SCHEMA = """
CREATE TABLE IF NOT EXISTS members (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT    NOT NULL,
    room      TEXT    NOT NULL,
    phone     TEXT    NOT NULL UNIQUE,
    active    INTEGER NOT NULL DEFAULT 1,
    joined_on TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS meals (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL REFERENCES members(id),
    date      TEXT    NOT NULL,
    count     INTEGER NOT NULL CHECK (count BETWEEN 0 AND 3),
    UNIQUE (member_id, date)
);

CREATE TABLE IF NOT EXISTS expenses (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    date   TEXT    NOT NULL,
    item   TEXT    NOT NULL,
    amount REAL    NOT NULL CHECK (amount > 0)
);

CREATE TABLE IF NOT EXISTS deposits (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL REFERENCES members(id),
    date      TEXT    NOT NULL,
    amount    REAL    NOT NULL CHECK (amount > 0),
    method    TEXT    NOT NULL,
    reference TEXT    NOT NULL
);
"""


class Database:
    """Singleton wrapper around one SQLite connection."""

    _instance = None
    _create_lock = threading.Lock()

    def __new__(cls, path="mealmate.db"):
        with cls._create_lock:
            if cls._instance is None:
                instance = super().__new__(cls)
                instance._init(path)
                cls._instance = instance
        return cls._instance

    def _init(self, path):
        self.path = path
        self._write_lock = threading.Lock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row  # rows behave like dicts
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def execute(self, sql, params=()):
        """Run an INSERT/UPDATE/DELETE and commit. Returns the cursor."""
        with self._write_lock:
            cursor = self._conn.execute(sql, params)
            self._conn.commit()
            return cursor

    def query(self, sql, params=()):
        """Run a SELECT and return all rows."""
        with self._write_lock:
            return self._conn.execute(sql, params).fetchall()

    def query_one(self, sql, params=()):
        rows = self.query(sql, params)
        return rows[0] if rows else None

    @classmethod
    def reset(cls):
        """Close and forget the instance (used by tests)."""
        with cls._create_lock:
            if cls._instance is not None:
                cls._instance._conn.close()
                cls._instance = None
