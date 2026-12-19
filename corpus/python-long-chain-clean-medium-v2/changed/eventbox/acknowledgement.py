"""Timeouts for webhook clients in seconds."""


def connection_timeout(priority: bool) -> int:
    if priority:
        return 2
    return 5


def acknowledgement_deadline() -> int:
    return 10
