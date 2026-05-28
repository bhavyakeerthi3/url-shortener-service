"""
SQLite persistence layer for the URL shortener.

The functions keep database access small and explicit so the service can be
tested with temporary databases and swapped for a managed store later.
"""

import sqlite3
import time
from pathlib import Path

DB_PATH = "urls.db"


def get_connection(db_path: str | Path = DB_PATH):
    """Return a SQLite connection with dict-like rows."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str | Path = DB_PATH):
    """Create the URL table and lookup index if they do not exist."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS urls (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            short_code  TEXT    NOT NULL UNIQUE,
            long_url    TEXT    NOT NULL,
            click_count INTEGER NOT NULL DEFAULT 0,
            created_at  REAL    NOT NULL
        )
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_short_code ON urls (short_code)
    """)

    conn.commit()
    conn.close()


def find_by_long_url(long_url: str, db_path: str | Path = DB_PATH) -> dict | None:
    """Return an existing mapping for the URL if one has already been created."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT short_code, long_url, click_count, created_at
        FROM urls
        WHERE long_url = ?
        ORDER BY id ASC
        LIMIT 1
    """, (long_url,))

    row = cursor.fetchone()
    conn.close()

    return dict(row) if row else None


def save_url(short_code: str, long_url: str, db_path: str | Path = DB_PATH) -> bool:
    """
    Insert a new short_code -> long_url mapping.

    Returns True if inserted and False if the code already exists. The caller
    decides whether to reuse an existing URL or retry with a salted code.
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO urls (short_code, long_url, created_at)
        VALUES (?, ?, ?)
    """, (short_code, long_url, time.time()))

    inserted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return inserted


def get_url(short_code: str, db_path: str | Path = DB_PATH) -> str | None:
    """Return the long URL for a short code and increment its click count."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT long_url FROM urls WHERE short_code = ?",
        (short_code,)
    )
    row = cursor.fetchone()

    if row:
        cursor.execute(
            "UPDATE urls SET click_count = click_count + 1 WHERE short_code = ?",
            (short_code,)
        )
        conn.commit()

    conn.close()
    return row["long_url"] if row else None


def get_stats(short_code: str, db_path: str | Path = DB_PATH) -> dict | None:
    """Return short code metadata and click analytics."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT short_code, long_url, click_count, created_at
        FROM urls
        WHERE short_code = ?
    """, (short_code,))

    row = cursor.fetchone()
    conn.close()

    return dict(row) if row else None
