import sqlite3

import pytest

from users import find_user, search_users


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


def test_search_matches_a_substring():
    assert search_users(make_db(), "da") == [("u1", "Ada")]


def test_search_treats_wildcards_literally():
    assert search_users(make_db(), "_") == [("u2", "Grace_Hopper")]
    assert search_users(make_db(), "0%") == [("u3", "100% Alan")]


def test_search_rejects_an_out_of_range_limit():
    with pytest.raises(ValueError):
        search_users(make_db(), "a", limit=0)
