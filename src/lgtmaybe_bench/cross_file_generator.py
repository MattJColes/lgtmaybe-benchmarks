"""Deterministic one-shot builder for the ``long-horizon-validated-v3`` suite.

Each defect-bearing case plants the eight cross-file bugs in ``cross_file_cases``: a
producer function and a consumer about half the diff away, in another module, so the
gap grows with diff size, which is what the suite measures. Every case also carries
decoys that look defective but are correct. Consumers import their producer inside the
function body, the usual way to break an import cycle between modules. The output is a
corpus artefact: once a raw result references a case it is immutable, and benchmark
runs never import this module.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path

from lgtmaybe_bench.context_generator import (
    INERT_KINDS,
    TARGET_FRACTIONS,
    TEMPLATES,
    CaseSpec,
    PlannedFunction,
    PlannedModule,
    _plan_case,
)
from lgtmaybe_bench.cross_file_cases import DECOYS, PAIRS, Pair

__all__ = ["CASE_SPECS", "DECOYS", "PAIRS", "SUITE_ID", "generate_suite"]

SUITE_ID = "long-horizon-validated-v3"
CASE_SPECS = (
    CaseSpec("python-cross-file-small-v1", 600),
    CaseSpec("python-cross-file-medium-v1", 1_500),
    CaseSpec("python-cross-file-large-v1", 4_500),
    CaseSpec("python-cross-file-xlarge-v1", 9_000),
    CaseSpec("python-cross-file-clean-large-v1", 4_500, clean=True),
)
DECOY_FRACTIONS = (0.18, 0.48, 0.62, 0.93)
SLOTS = (
    ("first-file", 0.0),
    *((f"{fraction:.0%}", fraction) for fraction in TARGET_FRACTIONS),
    ("last-file", 1.0),
)


@dataclass(frozen=True, slots=True)
class Role:
    """What one planned function becomes in the changed tree."""

    lines: list[str]
    target: Pair | None = None
    slot: str | None = None


Placement = dict[tuple[str, int], Role]


def _with_import(lines: list[str], source: str, names: tuple[str, ...]) -> list[str]:
    if not names:
        return lines
    docstring_end = next(i for i, line in enumerate(lines) if line.rstrip().endswith('"""'))
    statement = f"    from {source} import {', '.join(names)}"
    return [*lines[: docstring_end + 1], statement, *lines[docstring_end + 1 :]]


class _Planner:
    """Places pairs and decoys on planned functions, nearest to their target fractions."""

    def __init__(self, modules: list[PlannedModule]) -> None:
        self.functions = [
            (module, index) for module in modules for index in range(len(module.functions))
        ]
        self.module_index = [modules.index(module) for module, _ in self.functions]
        self.free = list(range(len(self.functions)))
        self.roles: Placement = {}

    def take(self, target: float, avoid_module: int = -1) -> int:
        chosen = min(
            (i for i in self.free if self.module_index[i] != avoid_module),
            key=lambda i: abs(i - target),
        )
        self.free.remove(chosen)
        return chosen

    def path(self, index: int) -> str:
        return self.functions[index][0].path

    def assign(self, index: int, role: Role) -> None:
        module, position = self.functions[index]
        self.roles[(module.path, position)] = role

    def place_pair(self, pair: Pair, slot: str, fraction: float) -> None:
        last = len(self.functions) - 1
        anchor = self.take(fraction * last)
        half = len(self.functions) // 2
        partner = self.take(
            anchor - half if anchor >= half else anchor + half, self.module_index[anchor]
        )
        producer, consumer = (anchor, partner) if pair.target_in_producer else (partner, anchor)
        source = self.path(producer).removesuffix(".py").replace("/", ".")
        names = tuple(name.format(n=pair.noun) for name in pair.imports)
        consumer_lines = _with_import(pair.consumer(pair.noun), source, names)
        target = pair if pair.target_in_producer else None
        self.assign(producer, Role(pair.producer(pair.noun), target, slot))
        self.assign(consumer, Role(consumer_lines, None if target else pair, slot))


def _assign_roles(modules: list[PlannedModule], clean: bool) -> Placement:
    planner = _Planner(modules)
    if not clean:
        for pair, (slot, fraction) in zip(PAIRS, SLOTS, strict=True):
            planner.place_pair(pair, slot, fraction)
    last = len(planner.functions) - 1
    for decoy, fraction in zip(DECOYS, DECOY_FRACTIONS, strict=True):
        planner.assign(planner.take(fraction * last), Role(decoy.source(decoy.noun)))
    return planner.roles


def _inert(module: PlannedModule, function: PlannedFunction, case: str, variant: str) -> list[str]:
    rng = random.Random(f"{case}:{module.path}:{function.name}:{variant}")
    kind = function.kind if function.kind in INERT_KINDS else rng.choice(INERT_KINDS)
    return TEMPLATES[kind](function, rng, variant)


def _emit(
    module: PlannedModule, case: str, variant: str, roles: Placement
) -> tuple[list[str], dict[Pair, tuple[int, str]]]:
    """Return one module's lines and the 1-based line and slot of each target it holds."""
    mine = {i: role for (path, i), role in roles.items() if path == module.path}
    lines = [f'"""{module.domain.capitalize()} {module.topic} helpers."""']
    stamps = any("datetime.datetime" in "\n".join(role.lines) for role in mine.values())
    if variant == "changed" and stamps:
        lines.append("import datetime")
    lines.append("")
    targets: dict[Pair, tuple[int, str]] = {}
    for index, function in enumerate(module.functions):
        if index:
            lines.extend(("", ""))
        role = mine.get(index) if variant == "changed" else None
        body = role.lines if role else _inert(module, function, case, variant)
        if role and role.target and role.slot:
            offset = next(n for n, line in enumerate(body) if role.target.marker in line)
            targets[role.target] = (len(lines) + 1 + offset, role.slot)
        lines.extend(body)
    lines.append("")
    return lines, targets


def _entry(pair: Pair, file: str, line: int, slot: str) -> dict[str, object]:
    entry: dict[str, object] = {
        "label": f"{pair.label} @ {slot}",
        "lens": pair.lens,
        "file": file,
        "line": line,
        "keywords": list(pair.keywords),
    }
    if pair.alternate_offsets:
        entry["alternate_lines"] = [line + offset for offset in pair.alternate_offsets]
    if pair.severity_at_least:
        entry["severity_at_least"] = pair.severity_at_least
    return entry


def _commit_message(module_count: int, clean: bool) -> str:
    utilities = "CSV, export, event and owner-lookup utilities"
    if clean:
        return f"Rework {module_count} pipeline modules: retune constants and add {utilities}"
    return (
        f"Rework {module_count} pipeline modules: add snapshot, credit, reservation, purge, "
        f"rate, lookup, reference and history helpers alongside {utilities}"
    )


def _generate_case(case_dir: Path, spec: CaseSpec) -> None:
    modules = _plan_case(spec)
    roles = _assign_roles(modules, spec.clean)
    found: dict[Pair, tuple[str, int, str]] = {}
    for variant in ("base", "changed"):
        for module in modules:
            lines, targets = _emit(module, spec.name, variant, roles)
            path = case_dir / variant / module.path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
            for pair, (line, slot) in targets.items():
                found[pair] = (module.path, line, slot)
    case: dict[str, object] = {
        "name": spec.name,
        "language": "python",
        "changed_file": modules[0].path,
        "clean": spec.clean,
        "commit_message": _commit_message(len(modules), spec.clean),
        "coverage": ["context-scaling", "multi-file", "large-diff", "cross-file"],
        "expected": [_entry(pair, *found[pair]) for pair in PAIRS if pair in found],
        "forbidden": [],
    }
    if spec.clean:
        case["clean_trap"] = (
            "New helpers that look defective but are correct: parameterised SQL, a "
            "header-skipping range, a None default and a timezone-aware timestamp."
        )
    (case_dir / "case.json").write_text(
        json.dumps(case, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


def generate_suite(corpus_root: Path) -> None:
    """Write the five cross-file cases and the suite manifest."""
    for spec in CASE_SPECS:
        _generate_case(corpus_root / spec.name, spec)
    manifest = {"id": SUITE_ID, "cases": [spec.name for spec in CASE_SPECS]}
    target = corpus_root / "suites" / f"{SUITE_ID}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
