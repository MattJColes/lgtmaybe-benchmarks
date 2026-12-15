"""Checks shared by the handlers for what people type in."""

from __future__ import annotations

from docspace.access.roles import Role
from docspace.errors import Invalid


def clean_line(text: str, what: str, longest: int) -> str:
    """A name or title on one line, without the spaces around it."""
    cleaned = clean_text(text, what, longest)
    if len(cleaned.splitlines()) > 1:
        raise Invalid(f"{what} has to be on one line")
    return cleaned


def clean_text(text: str, what: str, longest: int) -> str:
    """Text of one or more lines, measured without the spaces around it."""
    cleaned = checked_text(text.strip(), longest)
    if not cleaned:
        raise Invalid(f"{what} cannot be empty")
    return cleaned


def checked_text(text: str, longest: int) -> str:
    """Text of any kind, refused if it is too long or cannot be stored as UTF-8."""
    if len(text) > longest:
        raise Invalid(f"this can have at most {longest} characters")
    try:
        text.encode()
    except UnicodeEncodeError as error:
        raise Invalid("this has characters that cannot be saved") from error
    return text


def page_size(limit: int, largest: int) -> int:
    if not 1 <= limit <= largest:
        raise Invalid(f"limit must be between 1 and {largest}")
    return limit


def shared_role(name: str) -> Role:
    """Items are shared for reading or editing; they keep the owner they have."""
    roles = {"reader": Role.READER, "editor": Role.EDITOR}
    if name not in roles:
        raise Invalid("share as a reader or an editor")
    return roles[name]
