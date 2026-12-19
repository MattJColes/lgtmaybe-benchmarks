"""Errors that handlers turn into responses."""

from __future__ import annotations


class DocspaceError(Exception):
    """Base class for every error a caller can act on."""


class NotFound(DocspaceError):
    """There is no such item, or the user may not know about it."""


class NotAllowed(DocspaceError):
    """The user can see the item but may not do this to it."""


class Invalid(DocspaceError):
    """The request itself is wrong."""


class EditConflict(DocspaceError):
    """Someone else changed the document first."""


class QuotaExceeded(DocspaceError):
    """The owner has no storage left for this."""


class OnHold(DocspaceError):
    """A legal hold keeps the document as it is."""
