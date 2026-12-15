import sqlite3

from users import find_user


def make_db() -> sqlite3.Connection:
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE users (id TEXT PRIMARY KEY, name TEXT NOT NULL)")
    connection.executemany(
        "INSERT INTO users VALUES (?, ?)",
        [("u1", "Ada"), ("u2", "Grace_Hopper"), ("u3", "100% Alan")],
    )
    return connection


def test_find_user_by_id():
    assert find_user(make_db(), "u1") == ("u1", "Ada")
