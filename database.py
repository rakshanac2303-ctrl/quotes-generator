"""SQLite database initialization and query helpers for QuoteVerse."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Iterator

from moods import MOOD_CATEGORIES, VALID_MOODS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "quoteverse.db")


def get_db_path() -> str:
    """Return the active SQLite database path."""
    return os.environ.get("QUOTEVERSE_DB", DEFAULT_DB_PATH)


def get_connection() -> sqlite3.Connection:
    """Open a SQLite connection with Row factory enabled."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection, committing on success and always closing it."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create database tables and indexes if they do not exist."""
    with db_session() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS quotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                api_id INTEGER,
                quote TEXT NOT NULL,
                author TEXT NOT NULL,
                mood TEXT NOT NULL DEFAULT 'wisdom',
                is_favorite INTEGER NOT NULL DEFAULT 0,
                source TEXT NOT NULL DEFAULT 'dummyjson',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_quotes_created_at ON quotes(created_at DESC)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_quotes_mood ON quotes(mood)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_quotes_favorite ON quotes(is_favorite)"
        )


def _serialize_row(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a SQLite row into a JSON-friendly dictionary."""
    created_at = row["created_at"]
    try:
        dt = datetime.fromisoformat(created_at)
        formatted_date = dt.strftime("%b %d, %Y")
        formatted_time = dt.strftime("%I:%M %p").lstrip("0")
        formatted_datetime = f"{formatted_date} • {formatted_time}"
    except ValueError:
        formatted_date = created_at
        formatted_time = ""
        formatted_datetime = created_at

    return {
        "id": row["id"],
        "api_id": row["api_id"],
        "quote": row["quote"],
        "author": row["author"],
        "mood": row["mood"],
        "is_favorite": bool(row["is_favorite"]),
        "source": row["source"],
        "created_at": created_at,
        "formatted_date": formatted_date,
        "formatted_time": formatted_time,
        "formatted_datetime": formatted_datetime,
    }


def save_quote(
    quote: str,
    author: str,
    mood: str,
    api_id: int | None = None,
    source: str = "dummyjson",
) -> dict[str, Any]:
    """Persist a generated quote into SQLite with the current date and time."""
    clean_mood = mood if mood in VALID_MOODS else "wisdom"
    created_at = datetime.now().isoformat(timespec="seconds")

    with db_session() as conn:
        cursor = conn.execute(
            """
            INSERT INTO quotes (api_id, quote, author, mood, is_favorite, source, created_at)
            VALUES (?, ?, ?, ?, 0, ?, ?)
            """,
            (api_id, quote.strip(), author.strip(), clean_mood, source, created_at),
        )
        new_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM quotes WHERE id = ?", (new_id,)).fetchone()
        return _serialize_row(row)


def get_quotes(
    search: str = "",
    mood: str = "all",
    favorites_only: bool = False,
    sort: str = "newest",
    limit: int | None = None,
    offset: int = 0,
) -> dict[str, Any]:
    """Query saved quote history with search, mood, favorite, and sort filters."""
    conditions: list[str] = []
    params: list[Any] = []

    if search.strip():
        like = f"%{search.strip()}%"
        conditions.append("(quote LIKE ? OR author LIKE ? OR mood LIKE ?)")
        params.extend([like, like, like])

    if mood and mood != "all" and mood in VALID_MOODS:
        conditions.append("mood = ?")
        params.append(mood)

    if favorites_only:
        conditions.append("is_favorite = 1")

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    order_map = {
        "newest": "created_at DESC, id DESC",
        "oldest": "created_at ASC, id ASC",
        "author": "author COLLATE NOCASE ASC, id DESC",
        "favorites": "is_favorite DESC, created_at DESC, id DESC",
    }
    order_clause = order_map.get(sort, order_map["newest"])

    with db_session() as conn:
        total_row = conn.execute(
            f"SELECT COUNT(*) AS cnt FROM quotes {where_clause}", params
        ).fetchone()
        total = int(total_row["cnt"]) if total_row else 0

        query = f"SELECT * FROM quotes {where_clause} ORDER BY {order_clause}"
        query_params = list(params)
        if limit is not None:
            query += " LIMIT ? OFFSET ?"
            query_params.extend([limit, max(0, offset)])

        rows = conn.execute(query, query_params).fetchall()

    return {
        "items": [_serialize_row(r) for r in rows],
        "total": total,
    }


def get_quote_by_id(quote_id: int) -> dict[str, Any] | None:
    """Fetch a single quote record by ID."""
    with db_session() as conn:
        row = conn.execute("SELECT * FROM quotes WHERE id = ?", (quote_id,)).fetchone()
        return _serialize_row(row) if row else None


def toggle_favorite(quote_id: int) -> dict[str, Any] | None:
    """Toggle the favorite flag of a quote and return the updated record."""
    with db_session() as conn:
        row = conn.execute("SELECT * FROM quotes WHERE id = ?", (quote_id,)).fetchone()
        if not row:
            return None
        new_state = 0 if row["is_favorite"] else 1
        conn.execute(
            "UPDATE quotes SET is_favorite = ? WHERE id = ?",
            (new_state, quote_id),
        )
        updated = conn.execute(
            "SELECT * FROM quotes WHERE id = ?", (quote_id,)
        ).fetchone()
        return _serialize_row(updated)


def delete_quote(quote_id: int) -> bool:
    """Delete a quote from history by ID."""
    with db_session() as conn:
        cursor = conn.execute("DELETE FROM quotes WHERE id = ?", (quote_id,))
        return cursor.rowcount > 0


def clear_history(keep_favorites: bool = True) -> int:
    """Clear quote history, optionally preserving favorited quotes."""
    with db_session() as conn:
        if keep_favorites:
            cursor = conn.execute("DELETE FROM quotes WHERE is_favorite = 0")
        else:
            cursor = conn.execute("DELETE FROM quotes")
        return cursor.rowcount


def get_stats() -> dict[str, Any]:
    """Return aggregate statistics for the dashboard."""
    today_prefix = datetime.now().strftime("%Y-%m-%d")

    with db_session() as conn:
        totals = conn.execute(
            """
            SELECT
                COUNT(*) AS total_quotes,
                COALESCE(SUM(is_favorite), 0) AS total_favorites
            FROM quotes
            """
        ).fetchone()

        today_row = conn.execute(
            "SELECT COUNT(*) AS today_count FROM quotes WHERE created_at LIKE ?",
            (f"{today_prefix}%",),
        ).fetchone()

        mood_rows = conn.execute(
            "SELECT mood, COUNT(*) AS cnt FROM quotes GROUP BY mood ORDER BY cnt DESC"
        ).fetchall()

    mood_counts = {m["slug"]: 0 for m in MOOD_CATEGORIES}
    for row in mood_rows:
        if row["mood"] in mood_counts:
            mood_counts[row["mood"]] = int(row["cnt"])

    top_mood = mood_rows[0]["mood"] if mood_rows else None

    return {
        "total_quotes": int(totals["total_quotes"]) if totals else 0,
        "total_favorites": int(totals["total_favorites"]) if totals else 0,
        "today_count": int(today_row["today_count"]) if today_row else 0,
        "top_mood": top_mood,
        "mood_counts": mood_counts,
    }
