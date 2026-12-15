import sqlite3


def find_user(connection: sqlite3.Connection, user_id: str) -> tuple[str, str] | None:
    """Return the (id, name) of one user, or None."""
    return connection.execute("SELECT id, name FROM users WHERE id = ?", (user_id,)).fetchone()
