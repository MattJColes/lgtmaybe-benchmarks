"""Reads CSV and JSON files into rows of text."""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

MAX_BYTES = 20_000_000

Cells = tuple[dict[str, str], frozenset[str]]


class FeedError(ValueError):
    """The file as a whole cannot be read."""


@dataclass(frozen=True, slots=True)
class RawRow:
    """A row as the supplier wrote it.

    Rows are numbered from 1, not counting headings
    or blank lines. unreadable holds the headings whose JSON value is not text or a number.
    """

    number: int
    values: Mapping[str, str]
    unreadable: frozenset[str] = frozenset()


def read_file(file_name: str, content: bytes) -> list[RawRow]:
    """Read a whole file, choosing the format by its extension."""
    if len(content) > MAX_BYTES:
        raise FeedError(f"{file_name} is larger than {MAX_BYTES:,} bytes")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise FeedError(f"{file_name} is not UTF-8 text") from error
    rows = _read_json(text) if file_name.lower().endswith(".json") else _read_csv(text)
    return [RawRow(number, *cells) for number, cells in enumerate(rows, start=1)]


def _read_csv(text: str) -> Iterator[Cells]:
    reader = csv.DictReader(io.StringIO(text, newline=""), restkey="", restval="")
    try:
        for row in reader:
            # Cells past the last heading are gathered under "", which is no field's name.
            row.pop("", None)
            yield {heading.strip(): cell.strip() for heading, cell in row.items()}, frozenset()
    except csv.Error as error:
        raise FeedError(f"not a CSV file: {error}") from error


def _read_json(text: str) -> Iterator[Cells]:
    try:
        # Numbers stay as written, so a cost never passes through a float.
        rows = json.loads(text, parse_int=str, parse_float=str)
    except (ValueError, RecursionError) as error:
        raise FeedError(f"not a JSON file: {error}") from error
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise FeedError("expected a JSON list of objects")
    for row in rows:
        cells = {heading.strip(): value for heading, value in row.items() if value is not None}
        written = {name: value.strip() for name, value in cells.items() if isinstance(value, str)}
        yield written, frozenset(cells.keys() - written.keys())
