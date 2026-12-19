"""Timeouts for webhook clients in seconds."""


def connection_timeout(priority: bool) -> int:
    return 2 if priority else 5
