"""SQLite storage for baseline records."""
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS files (
    path       TEXT PRIMARY KEY,   -- absolute path, one record per file
    sha256     TEXT NOT NULL,      -- 64 hexadecimal characters
    size       INTEGER NOT NULL,   -- bytes
    saved_at   TEXT NOT NULL       -- UTC time, ISO 8601
)
"""


class HashDatabase:
    def __init__(self, db_path):
        self.db_path = str(db_path)
        self._execute(SCHEMA)

    def _execute(self, sql, params=()):
        """Run one statement in its own transaction and return any rows."""
        # closing() closes the connection; "with conn" commits or rolls back.
        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                return conn.execute(sql, params).fetchall()

    def save(self, path, sha256, size):
        """Insert a record, or replace the existing one for this path."""
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        # The ? placeholders keep data separate from SQL (no SQL injection).
        self._execute(
            "INSERT OR REPLACE INTO files (path, sha256, size, saved_at) "
            "VALUES (?, ?, ?, ?)",
            (path, sha256, size, now),
        )

    def all_records(self):
        """Return a list of (path, sha256, size, saved_at) tuples."""
        return self._execute(
            "SELECT path, sha256, size, saved_at FROM files ORDER BY path"
        )

    def remove(self, path):
        self._execute("DELETE FROM files WHERE path = ?", (path,))
