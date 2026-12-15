import sqlite3


def find_user(connection: sqlite3.Connection, user_id: str) -> tuple[str, str] | None:
    """Return the (id, name) of one user, or None."""
    return connection.execute("SELECT id, name FROM users WHERE id = ?", (user_id,)).fetchone()


MAX_SEARCH_RESULTS = 50


def _escape_like(term: str) -> str:
    """Escape LIKE wildcards so every character of `term` matches literally."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_users(
    connection: sqlite3.Connection, term: str, limit: int = 20
) -> list[tuple[str, str]]:
    """Return up to `limit` (id, name) pairs whose name contains `term`.

    Matching is ASCII case-insensitive, as SQLite LIKE is; results are ordered by name.
    """
    if not 1 <= limit <= MAX_SEARCH_RESULTS:
        raise ValueError(f"limit must be between 1 and {MAX_SEARCH_RESULTS}")
    pattern = f"%{_escape_like(term)}%"
    return connection.execute(
        "SELECT id, name FROM users WHERE name LIKE ? ESCAPE '\\' ORDER BY name LIMIT ?",
        (pattern, limit),
    ).fetchall()
