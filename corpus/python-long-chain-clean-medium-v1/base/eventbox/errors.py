"""Errors that the HTTP layer turns into 4xx responses."""

from __future__ import annotations


class Invalid(ValueError):
    """The request is malformed."""


class NotAllowed(Exception):
    """The user may not do this in this workspace."""


class Conflict(Exception):
    """The request contradicts what is already stored."""
