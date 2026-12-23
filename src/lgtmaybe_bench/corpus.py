"""Corpus discovery and validation."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from lgtmaybe_bench.scoring import CaseTruth, parse_case

LENSES = {
    "security",
    "correctness",
    "performance",
    "complexity",
    "tests",
    "documentation",
    "deprecation",
    "intent",
    "ponytail",
    "spec",
    "architecture",
    "feature-completeness",
}
LANGUAGES = {
    "python",
    "typescript",
    "javascript",
    "rust",
    "dart",
    "java",
    "go",
    "github-actions",
    "terraform",
}
CORE_LANGUAGES = frozenset({"python", "typescript", "javascript", "rust", "dart", "java", "go"})
CROSS_CUTTING = frozenset({"github-actions", "terraform"})
TEN_LENSES = frozenset(LENSES - {"architecture", "feature-completeness"})
_COUNT_WORDS = {
    1: "one",
    2: "two",
    3: "three",
    4: "four",
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
    11: "eleven",
    13: "thirteen",
    17: "seventeen",
}


FEATURE_COMPLETENESS = "feature-completeness"
# lgtmaybe's sibling-site bar: a site names at least this share of the siblings, never fewer
# than SIBLING_SITE_MINIMUM of them (lgtmaybe change add-completeness-lens).
SIBLING_SITE_SHARE = 0.75
SIBLING_SITE_MINIMUM = 3
_NAME_WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|[0-9]+")


def _spellings(name: str) -> set[str]:
    """The spellings lgtmaybe matches: as written, snake, kebab, SCREAMING, camel, Pascal."""
    words = [word.lower() for word in _NAME_WORD.findall(name)]
    if not words:
        return {name}
    return {
        name,
        "_".join(words),
        "-".join(words),
        "_".join(words).upper(),
        words[0] + "".join(word.capitalize() for word in words[1:]),
        "".join(word.capitalize() for word in words),
    }


def names_member(text: str, name: str) -> bool:
    """Whether text names a member in any spelling, never inside a longer identifier."""
    return any(
        re.search(rf"(?<![A-Za-z0-9_]){re.escape(spelling)}(?![A-Za-z0-9_])", text)
        for spelling in _spellings(name)
    )


def _sibling_site_errors(case_dir: Path, raw: dict[str, Any], file: str) -> str | None:
    base_site = case_dir / "base" / file
    changed_site = case_dir / "changed" / file
    if not base_site.is_file() or base_site.read_bytes() != changed_site.read_bytes():
        return f"{file} must be identical in base and changed"
    feature = raw.get("feature_completeness")
    member_file = feature.get("member_file") if isinstance(feature, dict) else None
    member = feature.get("member") if isinstance(feature, dict) else None
    siblings = feature.get("siblings") if isinstance(feature, dict) else None
    if (
        not isinstance(member_file, str)
        or not isinstance(member, str)
        or not isinstance(siblings, list)
        or len(siblings) < SIBLING_SITE_MINIMUM
        or not all(isinstance(sibling, str) and sibling for sibling in siblings)
    ):
        return "feature_completeness needs member_file, member and at least three siblings"
    base_members = case_dir / "base" / member_file
    changed_members = case_dir / "changed" / member_file
    base_text = base_members.read_text(encoding="utf-8") if base_members.is_file() else ""
    changed_text = changed_members.read_text(encoding="utf-8") if changed_members.is_file() else ""
    written = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(member)}(?![A-Za-z0-9_])")
    if written.search(base_text) or not written.search(changed_text):
        return f"{member} is not added in {member_file}"
    for sibling in siblings:
        if not re.search(rf"(?<![A-Za-z0-9_]){re.escape(sibling)}(?![A-Za-z0-9_])", base_text):
            return f"sibling {sibling} is not in base {member_file}"
    site = changed_site.read_text(encoding="utf-8")
    if names_member(site, member):
        return f"{file} already names {member}"
    named = sum(names_member(site, sibling) for sibling in siblings)
    needed = max(SIBLING_SITE_MINIMUM, math.ceil(SIBLING_SITE_SHARE * len(siblings)))
    if named < needed:
        return f"{file} names {named} of {len(siblings)} siblings, needs {needed}"
    return None


@dataclass(frozen=True, slots=True)
class BreadthShape:
    """The fixed matrix one breadth suite promises: published shapes never change."""

    cases: int
    cases_per_language: int
    clean_per_language: int
    lenses: frozenset[str]
    # Per-language clean counts that differ from clean_per_language.
    clean_overrides: Mapping[str, int] = field(default_factory=dict)
    # Language/lens cells the suite cannot measure; an entry in one is an error.
    exempt_cells: frozenset[tuple[str, str]] = frozenset()

    case_overrides: Mapping[str, int] = field(default_factory=dict)
    paired_cells: frozenset[tuple[str, str]] = frozenset()
    # Extra targets a cell holds beyond its single or paired count.
    extra_cells: Mapping[tuple[str, str], int] = field(default_factory=dict)

    def clean_for(self, language: str) -> int:
        return self.clean_overrides.get(language, self.clean_per_language)

    def cell_count(self, language: str, lens: str) -> int:
        base = 2 if (language, lens) in self.paired_cells else 1
        return base + self.extra_cells.get((language, lens), 0)


# lgtmaybe cannot parse Dart, so it can never show a Dart sibling site: Dart's
# feature-completeness case is clean instead.
_ALL_LENS_SHAPE = BreadthShape(
    53,
    7,
    2,
    frozenset(LENSES),
    clean_overrides={"dart": 3},
    exempt_cells=frozenset({("dart", "feature-completeness")}),
)
_COVERAGE_SHAPE = BreadthShape(
    79,
    11,
    4,
    frozenset(LENSES),
    exempt_cells=_ALL_LENS_SHAPE.exempt_cells,
    case_overrides={"dart": 9},
    paired_cells=frozenset(
        (language, lens)
        for language in CORE_LANGUAGES
        for lens in ("spec", "tests")
        if (language, lens) != ("dart", "tests")
    ),
)
# The lens each language's weakened-test target is caught by: an edited expectation
# is an intent mismatch, every other weakened test is a tests finding.
WEAKENED_TEST_LENSES = {language: "tests" for language in CORE_LANGUAGES} | {"javascript": "intent"}
BREADTH_SHAPES = {
    "breadth": BreadthShape(32, 4, 1, TEN_LENSES),
    "breadth-validated": BreadthShape(32, 4, 1, TEN_LENSES),
    "breadth-validated-v2": _ALL_LENS_SHAPE,
    # v3 hardens the saturated lenses' cases and keeps v2's matrix.
    "breadth-validated-v3": _ALL_LENS_SHAPE,
    "breadth-validated-v3.1": _COVERAGE_SHAPE,
    # v3.2 adds a weakened-test target and a legitimate-edit control per core language.
    "breadth-validated-v3.2": replace(
        _COVERAGE_SHAPE,
        cases=93,
        cases_per_language=13,
        clean_per_language=5,
        case_overrides={"dart": 11},
        extra_cells={(language, lens): 1 for language, lens in WEAKENED_TEST_LENSES.items()},
    ),
}

_v32 = BREADTH_SHAPES["breadth-validated-v3.2"]
BREADTH_SHAPES["breadth-validated-v3.3"] = replace(
    _v32,
    cases=97,
    case_overrides={**_v32.case_overrides, "python": 17},
    clean_overrides={"python": 8},
    extra_cells={**_v32.extra_cells, ("python", "spec"): 1},
)


@dataclass(frozen=True, slots=True)
class CorpusCase:
    path: Path
    truth: CaseTruth
    raw: dict[str, Any]


@dataclass(frozen=True, slots=True)
class CorpusSuite:
    id: str
    case_ids: tuple[str, ...]
    cases: tuple[CorpusCase, ...]


@dataclass(frozen=True, slots=True)
class MatrixCoverage:
    language_lens_cells: int
    clean_language_cases: int
    cross_cutting_cases: int
    has_spec_cases: bool
    has_test_cases: bool
    has_single_file: bool
    has_multi_file: bool
    has_large_diff: bool


def discover_cases(root: Path, *, require_coverage: bool = False) -> list[CorpusCase]:
    """Load cases and validate every referenced changed-tree location."""
    if not root.is_dir():
        raise ValueError(f"corpus directory not found: {root}")
    cases: list[CorpusCase] = []
    for metadata in sorted(root.glob("*/case.json")):
        raw = json.loads(metadata.read_text(encoding="utf-8"))
        truth = parse_case(raw)
        if truth.name != metadata.parent.name:
            raise ValueError(
                f"case name {truth.name!r} must match directory {metadata.parent.name!r}"
            )
        for entry in (*truth.expected, *truth.forbidden):
            if entry.lens not in LENSES:
                raise ValueError(f"{truth.name}: invalid lens {entry.lens!r}")
            source = metadata.parent / "changed" / entry.file
            if not source.is_file():
                raise ValueError(f"{truth.name}: missing changed file {entry.file}")
            line_count = len(source.read_text(encoding="utf-8").splitlines())
            if entry.line > line_count:
                raise ValueError(f"{truth.name}: line {entry.line} is outside {entry.file}")
            for alternate in entry.alternate_lines:
                if alternate > line_count:
                    raise ValueError(
                        f"{truth.name}: alternate line {alternate} is outside {entry.file}"
                    )
            if entry.lens == FEATURE_COMPLETENESS:
                error = _sibling_site_errors(metadata.parent, raw, entry.file)
                if error:
                    raise ValueError(f"{truth.name}: {error}")
        if not (metadata.parent / "base").is_dir():
            raise ValueError(f"{truth.name}: missing base tree")
        cases.append(CorpusCase(metadata.parent, truth, raw))
    if not cases:
        raise ValueError("corpus contains no cases")
    if require_coverage:
        counts = {lens: 0 for lens in LENSES}
        for case in cases:
            for entry in case.truth.expected:
                counts[entry.lens] += 1
        missing = [lens for lens, count in sorted(counts.items()) if count < 2]
        if missing:
            raise ValueError(
                f"corpus coverage needs two expected findings for: {', '.join(missing)}"
            )
        if not any(len({entry.file for entry in case.truth.expected}) > 1 for case in cases):
            raise ValueError("corpus coverage requires a multi-file case")
    return cases


def select_cases(cases: list[CorpusCase], names: list[str] | None) -> list[CorpusCase]:
    if not names:
        return cases
    by_name = {case.truth.name: case for case in cases}
    unknown = [name for name in names if name not in by_name]
    if unknown:
        raise ValueError(f"unknown case(s): {', '.join(unknown)}")
    return [by_name[name] for name in names]


def load_suite(root: Path, suite_id: str) -> CorpusSuite:
    """Load one immutable ordered suite manifest and its case versions."""
    if suite_id == "legacy-v1":
        legacy_cases = tuple(
            case
            for case in discover_cases(root, require_coverage=True)
            if case.truth.language is None
        )
        return CorpusSuite(
            suite_id,
            tuple(case.truth.name for case in legacy_cases),
            legacy_cases,
        )
    manifest = root / "suites" / f"{suite_id}.json"
    if not manifest.is_file():
        raise ValueError(f"unknown suite: {suite_id}")
    raw = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or raw.get("id") != suite_id:
        raise ValueError(f"suite manifest id must be {suite_id!r}")
    case_ids = raw.get("cases")
    if (
        not isinstance(case_ids, list)
        or not case_ids
        or not all(isinstance(case_id, str) and case_id for case_id in case_ids)
    ):
        raise ValueError("suite cases must be a non-empty string list")
    if len(set(case_ids)) != len(case_ids):
        raise ValueError(f"suite {suite_id}: duplicate case membership")
    cases = select_cases(discover_cases(root), case_ids)
    for case in cases:
        language = case.truth.language
        if language not in LANGUAGES:
            value = "missing" if language is None else repr(language)
            raise ValueError(f"{case.truth.name}: unknown language {value}")
    return CorpusSuite(suite_id, tuple(case_ids), tuple(cases))


def infer_suite_id(raw_result: dict[str, Any]) -> str:
    """Label pre-suite evidence without rewriting published raw files."""
    configuration = raw_result.get("configuration")
    if not isinstance(configuration, dict):
        return "legacy-v1"
    suite = configuration.get("suite")
    return suite if isinstance(suite, str) and suite else "legacy-v1"


def validate_breadth_matrix(suite: CorpusSuite) -> MatrixCoverage:
    """Reject accidental weighting or missing behavior classes in either breadth suite."""
    shape = BREADTH_SHAPES.get(suite.id)
    if shape is None:
        raise ValueError("breadth matrix validation requires a breadth suite")
    if len(suite.cases) != shape.cases:
        raise ValueError(f"breadth requires {shape.cases} cases, found {len(suite.cases)}")

    cells: Counter[tuple[str, str]] = Counter()
    clean_by_language: Counter[str] = Counter()
    cases_by_language: Counter[str] = Counter()
    cross_clean: Counter[str] = Counter()
    coverage_tags: set[str] = set()
    has_single_file = False
    for case in suite.cases:
        language = case.truth.language
        if language not in LANGUAGES:
            value = "missing" if language is None else repr(language)
            raise ValueError(f"{case.truth.name}: unknown language {value}")
        if case.truth.clean and case.truth.expected:
            raise ValueError(f"{case.truth.name}: clean case has expected findings")
        cases_by_language[language] += 1
        if case.truth.clean:
            clean_by_language[language] += 1
        if language in CORE_LANGUAGES:
            for entry in case.truth.expected:
                if entry.lens not in shape.lenses:
                    raise ValueError(f"{case.truth.name}: {entry.lens} is not a breadth lens")
                if (language, entry.lens) in shape.exempt_cells:
                    raise ValueError(
                        f"{case.truth.name}: {language}/{entry.lens} is exempt in {suite.id}"
                    )
                cells[(language, entry.lens)] += 1
        else:
            cross_clean[language] += int(case.truth.clean)
        raw_tags = case.raw.get("coverage", [])
        if not isinstance(raw_tags, list) or not all(isinstance(tag, str) for tag in raw_tags):
            raise ValueError(f"{case.truth.name}: coverage must be a string list")
        coverage_tags.update(raw_tags)
        has_single_file |= "multi-file" not in raw_tags

    for language in sorted(CORE_LANGUAGES):
        required = shape.case_overrides.get(language, shape.cases_per_language)
        if cases_by_language[language] != required:
            raise ValueError(
                f"breadth requires {_COUNT_WORDS[required]} {language} cases, "
                f"found {cases_by_language[language]}"
            )
        if clean_by_language[language] != shape.clean_for(language):
            raise ValueError(
                f"breadth requires {_COUNT_WORDS[shape.clean_for(language)]} clean {language} "
                f"case(s), found {clean_by_language[language]}"
            )
    for technology in sorted(CROSS_CUTTING):
        if cases_by_language[technology] != 2 or cross_clean[technology] != 1:
            raise ValueError(f"breadth requires one defect and one clean {technology} case")

    for language in sorted(CORE_LANGUAGES):
        for lens in sorted(shape.lenses):
            if (language, lens) in shape.exempt_cells:
                continue
            count = cells[(language, lens)]
            expected = shape.cell_count(language, lens)
            if count > expected:
                raise ValueError(f"duplicate language/lens cell: {language}/{lens}")
            if count < expected:
                raise ValueError(f"missing language/lens cell: {language}/{lens}")
    if "multi-file" not in coverage_tags:
        raise ValueError("breadth requires multi-file coverage")
    if "large-diff" not in coverage_tags:
        raise ValueError("breadth requires documented large-diff coverage")

    return MatrixCoverage(
        language_lens_cells=len(cells),
        clean_language_cases=sum(clean_by_language[language] for language in CORE_LANGUAGES),
        cross_cutting_cases=sum(cases_by_language[technology] for technology in CROSS_CUTTING),
        has_spec_cases=all(cells[(language, "spec")] >= 1 for language in CORE_LANGUAGES),
        has_test_cases=all(cells[(language, "tests")] >= 1 for language in CORE_LANGUAGES),
        has_single_file=has_single_file,
        has_multi_file="multi-file" in coverage_tags,
        has_large_diff="large-diff" in coverage_tags,
    )


def missing_evidence(case: CorpusCase, prompts: list[str]) -> list[str]:
    """Require the full evidence block alongside its changed file, including controls."""
    missing = []
    for family, evidence, target in (
        ("SPEC", "spec_file", "assertion_file"),
        ("TESTS", "related_test_file", "branch_file"),
    ):
        path = case.raw.get(evidence)
        if not path:
            continue
        target_path = case.raw.get(target, case.truth.changed_file)
        text = (case.path / "changed" / path).read_text(encoding="utf-8").strip()
        source = (case.path / "changed" / target_path).read_text(encoding="utf-8").splitlines()
        targets = {
            "+" + source[entry.line - 1]
            for entry in (*case.truth.expected, *case.truth.forbidden)
            if entry.file == target_path and entry.lens == family.lower()
        }
        for prompt in prompts:
            _, header, diff = prompt.partition(f"+++ b/{target_path}\n")
            section = diff.partition("\n+++ b/")[0]
            _, start, rest = prompt.partition(f"==={family}_START===")
            block, end, _ = rest.partition(f"==={family}_END===")
            if (
                start
                and end
                and f"--- {path} ---\n{text}" in block
                and header
                and targets.issubset(section.splitlines())
            ):
                break
        else:
            missing.append(f"{family} evidence {path} alongside {target_path}")
    return missing
