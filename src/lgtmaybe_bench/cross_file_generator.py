"""Deterministic one-shot builder for the ``long-horizon-validated-v3`` suite.

Each defect-bearing case plants the eight cross-file bugs in ``cross_file_cases``: a
producer function and a consumer about half the diff away, in another module, so the
gap grows with diff size, which is what the suite measures. Which bug sits at which
slot rotates with the case size, so position and difficulty are not confounded. Every
case also carries decoys that look defective but are correct. Consumers import their
producer at module level, or inside the function when a module-level import would
close an import cycle. The output is a corpus artefact: once a raw result references a
case it is immutable, and benchmark runs never import this module.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path

from lgtmaybe_bench.context_generator import (
    INERT_KINDS,
    TARGET_FRACTIONS,
    TEMPLATES,
    CaseSpec,
    PlannedFunction,
    PlannedModule,
    _plan_case,
    _root_word,
)
from lgtmaybe_bench.cross_file_cases import DECOYS, PAIRS, Pair

__all__ = ["CASE_SPECS", "DECOYS", "PAIRS", "SUITE_ID", "generate_suite"]

SUITE_ID = "long-horizon-validated-v3"
CASE_SPECS = (
    CaseSpec("python-cross-file-small-v1", 600),
    CaseSpec("python-cross-file-medium-v1", 1_500),
    CaseSpec("python-cross-file-large-v1", 4_500),
    CaseSpec("python-cross-file-xlarge-v1", 8_000),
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
    pair: Pair | None = None
    slot: str | None = None
    target: bool = False


Placement = dict[tuple[str, int], Role]


def _with_import(lines: list[str], source: str, names: tuple[str, ...]) -> list[str]:
    docstring_end = next(i for i, line in enumerate(lines) if line.rstrip().endswith('"""'))
    statement = f"    from {source} import {', '.join(names)}"
    return [*lines[: docstring_end + 1], statement, *lines[docstring_end + 1 :]]


@dataclass
class _Planner:
    """Places pairs and decoys on planned functions, nearest to their target fractions."""

    modules: list[PlannedModule]
    roles: Placement = field(default_factory=dict)
    #: Module paths each module imports at module level, and the import statements.
    imports: dict[str, list[str]] = field(default_factory=dict)
    statements: dict[str, list[str]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.functions = [
            (module, index) for module in self.modules for index in range(len(module.functions))
        ]
        self.module_index = [self.modules.index(module) for module, _ in self.functions]
        self.free = list(range(len(self.functions)))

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

    def _reaches(self, start: str, goal: str) -> bool:
        seen, stack = set(), [start]
        while stack:
            path = stack.pop()
            if path == goal:
                return True
            seen.add(path)
            stack.extend(p for p in self.imports.get(path, []) if p not in seen)
        return False

    def _import(self, consumer: int, producer: int, pair: Pair) -> list[str]:
        """Return the consumer's lines, importing the producer without forming a cycle."""
        names = tuple(name.format(n=pair.noun) for name in pair.imports)
        source = self.path(producer).removesuffix(".py").replace("/", ".")
        lines = pair.consumer(pair.noun)
        if self._reaches(self.path(producer), self.path(consumer)):
            return _with_import(lines, source, names)
        self.imports.setdefault(self.path(consumer), []).append(self.path(producer))
        self.statements.setdefault(self.path(consumer), []).append(
            f"from {source} import {', '.join(names)}"
        )
        return lines

    def place_pair(self, pair: Pair, slot: str, fraction: float) -> None:
        last = len(self.functions) - 1
        consumer = self.take(fraction * last)
        half = len(self.functions) // 2
        producer = self.take(
            consumer - half if consumer >= half else consumer + half, self.module_index[consumer]
        )
        consumer_lines = self._import(consumer, producer, pair)
        self.assign(producer, Role(pair.producer(pair.noun), pair, slot))
        self.assign(consumer, Role(consumer_lines, pair, slot, target=True))


def _assign_roles(modules: list[PlannedModule], clean: bool, rotation: int) -> _Planner:
    planner = _Planner(modules)
    if not clean:
        rotated = SLOTS[rotation:] + SLOTS[:rotation]
        for pair, (slot, fraction) in zip(PAIRS, rotated, strict=True):
            planner.place_pair(pair, slot, fraction)
    last = len(planner.functions) - 1
    for decoy, fraction in zip(DECOYS, DECOY_FRACTIONS, strict=True):
        planner.assign(planner.take(fraction * last), Role(decoy.source(decoy.noun)))
    return planner


def _bracket_rate(func: PlannedFunction, rng: random.Random, variant: str) -> list[str]:
    """A correct progressive-bracket filler; the shared rate template ignores its floors."""
    root = _root_word(rng, "brackets", variant)
    return [
        f"def {func.name}(value: float, {root}: list[tuple[float, float]]) -> float:",
        f'    """Apply the {func.noun} rate table to a value.',
        "",
        "    Each (floor, rate) bracket applies to the part of the value between its floor",
        "    and the next bracket's floor; brackets are sorted by floor.",
        '    """',
        f'    ceilings = [floor for floor, _ in {root}[1:]] + [float("inf")]',
        "    total = 0.0",
        f"    for (floor, rate), ceiling in zip({root}, ceilings, strict=True):",
        "        if value > floor:",
        "            total += (min(value, ceiling) - floor) * rate",
        "    return round(total, 2)",
    ]


def _inert(module: PlannedModule, function: PlannedFunction, case: str, variant: str) -> list[str]:
    rng = random.Random(f"{case}:{module.path}:{function.name}:{variant}")
    kind = function.kind if function.kind in INERT_KINDS else rng.choice(INERT_KINDS)
    return (_bracket_rate if kind == "rate" else TEMPLATES[kind])(function, rng, variant)


Located = dict[Pair, tuple[int, str]]
Spans = dict[Pair, list[dict[str, object]]]


def _emit(
    module: PlannedModule, case: str, variant: str, planner: _Planner
) -> tuple[list[str], Located, Spans]:
    """Return one module's lines, each target's 1-based line and slot, and pair spans."""
    mine = {i: role for (path, i), role in planner.roles.items() if path == module.path}
    lines = [f'"""{module.domain.capitalize()} {module.topic} helpers."""']
    if variant == "changed":
        if any("datetime.datetime" in "\n".join(role.lines) for role in mine.values()):
            lines.append("import datetime")
        lines.extend(planner.statements.get(module.path, []))
    lines.append("")
    targets: Located = {}
    spans: Spans = {}
    for index, function in enumerate(module.functions):
        if index:
            lines.extend(("", ""))
        role = mine.get(index) if variant == "changed" else None
        body = role.lines if role else _inert(module, function, case, variant)
        if role and role.pair and role.slot:
            span = {"file": module.path, "start": len(lines) + 1, "end": len(lines) + len(body)}
            spans.setdefault(role.pair, []).append(span)
            if role.target:
                offset = next(n for n, line in enumerate(body) if role.pair.marker in line)
                targets[role.pair] = (len(lines) + 1 + offset, role.slot)
        lines.extend(body)
    lines.append("")
    return lines, targets, spans


def _entry(
    pair: Pair, file: str, line: int, slot: str, spans: list[dict[str, object]]
) -> dict[str, object]:
    return {
        "label": f"{pair.label} @ {slot}",
        "lens": pair.lens,
        "file": file,
        "line": line,
        "keywords": list(pair.keywords),
        "spans": sorted(spans, key=lambda span: span["file"] != file),
    }


def _commit_message(module_count: int, replaced: int, clean: bool) -> str:
    utilities = "CSV, export, event and owner-lookup utilities"
    added = (
        utilities
        if clean
        else "snapshot, credit, reservation, purge, exchange-rate, lookup, reference and "
        f"history helpers plus {utilities}"
    )
    return (
        f"Rework {module_count} pipeline modules: replace {replaced} helpers with {added}, "
        "and rename parameters and retune constants across the remaining helpers"
    )


def _generate_case(case_dir: Path, spec: CaseSpec, rotation: int) -> None:
    modules = _plan_case(spec)
    planner = _assign_roles(modules, spec.clean, rotation)
    found: dict[Pair, tuple[str, int, str]] = {}
    spans: Spans = {}
    for variant in ("base", "changed"):
        for module in modules:
            lines, targets, module_spans = _emit(module, spec.name, variant, planner)
            path = case_dir / variant / module.path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
            for pair, (line, slot) in targets.items():
                found[pair] = (module.path, line, slot)
            for pair, pair_spans in module_spans.items():
                spans.setdefault(pair, []).extend(pair_spans)
    case: dict[str, object] = {
        "name": spec.name,
        "language": "python",
        "changed_file": modules[0].path,
        "clean": spec.clean,
        "commit_message": _commit_message(len(modules), len(planner.roles), spec.clean),
        "coverage": ["context-scaling", "multi-file", "large-diff", "cross-file"],
        "expected": [_entry(pair, *found[pair], spans[pair]) for pair in PAIRS if pair in found],
        "forbidden": [],
    }
    if spec.clean:
        case["clean_trap"] = (
            "New helpers that look defective but are correct: parameterised SQL with a row "
            "limit, a header-skipping range, a None default and a timezone-aware timestamp."
        )
    (case_dir / "case.json").write_text(
        json.dumps(case, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


def generate_suite(corpus_root: Path) -> None:
    """Write the five cross-file cases and the suite manifest."""
    for rotation, spec in enumerate(CASE_SPECS):
        _generate_case(corpus_root / spec.name, spec, rotation)
    manifest = {"id": SUITE_ID, "cases": [spec.name for spec in CASE_SPECS]}
    target = corpus_root / "suites" / f"{SUITE_ID}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
