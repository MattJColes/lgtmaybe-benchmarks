"""Describes an authored case and renders its ``case.json``."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SUITE_ID = "long-horizon-validated-v4"


@dataclass(frozen=True, slots=True)
class Bug:
    label: str
    lens: str
    keywords: tuple[str, ...]
    # "path/to/module.py::Class.method" or "...::CONSTANT"; the first is where the fix goes.
    places: tuple[str, ...]
    # Run in the changed tree: prints BUG while the defect is present.
    demo: str
    # Other places where a correct finding may be reported, though the chain does not need them.
    also_reported_at: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Decoy:
    label: str
    place: str
    # Run in the changed tree: prints OK because the suspicious code is correct.
    demo: str


@dataclass(frozen=True, slots=True)
class AuthoredCase:
    name: str
    commit_message: str
    bugs: tuple[Bug, ...]
    decoys: tuple[Decoy, ...]
    # Required for the case without bugs: what makes its correct code look wrong.
    clean_trap: str | None = None


def locate(changed: Path, place: str) -> dict[str, Any]:
    """Resolve a place to the lines of the function, class or constant it names.

    Comments directly above a constant belong to it, because they often state its unit.
    """
    file, qualified = place.split("::")
    source = (changed / file).read_text(encoding="utf-8")
    scope: list[ast.stmt] = ast.parse(source).body
    node: ast.stmt | None = None
    for name in qualified.split("."):
        node = next((item for item in scope if name in _names(item)), None)
        if node is None:
            raise ValueError(f"no {qualified} in {file}")
        scope = getattr(node, "body", [])
    assert node is not None and node.end_lineno is not None
    decorators = getattr(node, "decorator_list", [])
    start = min([node.lineno, *(item.lineno for item in decorators)])
    if isinstance(node, ast.Assign | ast.AnnAssign):
        lines = source.splitlines()
        while start > 1 and lines[start - 2].lstrip().startswith("#"):
            start -= 1
    return {"file": file, "start": start, "end": node.end_lineno}


def _names(node: ast.stmt) -> set[str]:
    if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
        return {node.name}
    targets = node.targets if isinstance(node, ast.Assign) else [getattr(node, "target", None)]
    return {target.id for target in targets if isinstance(target, ast.Name)}


def render_case(case: AuthoredCase, changed: Path) -> dict[str, Any]:
    expected = []
    for bug in case.bugs:
        spans = [locate(changed, place) for place in (*bug.places, *bug.also_reported_at)]
        expected.append(
            {
                "label": bug.label,
                "lens": bug.lens,
                "file": spans[0]["file"],
                "line": spans[0]["start"],
                "keywords": list(bug.keywords),
                "spans": spans,
            }
        )
    files = sorted(path.relative_to(changed).as_posix() for path in changed.rglob("*.py"))
    rendered: dict[str, Any] = {
        "name": case.name,
        "language": "python",
        "changed_file": expected[0]["file"] if expected else files[0],
        "clean": not expected,
        "commit_message": case.commit_message,
        "coverage": ["context-scaling", "multi-file", "large-diff", "cross-file"],
        "expected": expected,
        "forbidden": [],
    }
    if case.clean_trap is not None:
        rendered["clean_trap"] = case.clean_trap
    return rendered
