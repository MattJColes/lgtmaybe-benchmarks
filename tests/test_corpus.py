from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from lgtmaybe_bench.corpus import (
    LENSES,
    CorpusCase,
    CorpusSuite,
    discover_cases,
    infer_suite_id,
    load_suite,
    select_cases,
    validate_breadth_matrix,
)
from lgtmaybe_bench.scoring import CaseTruth, CatalogEntry, Finding, _matches


def make_case(root: Path, name: str, lens: str, *, file: str = "app.py", line: int = 1) -> None:
    case = root / name
    (case / "base").mkdir(parents=True)
    (case / "changed").mkdir()
    (case / "base" / file).parent.mkdir(parents=True, exist_ok=True)
    (case / "changed" / file).parent.mkdir(parents=True, exist_ok=True)
    (case / "base" / file).write_text("safe\n", encoding="utf-8")
    (case / "changed" / file).write_text("bug\n", encoding="utf-8")
    (case / "case.json").write_text(
        json.dumps(
            {
                "name": name,
                "changed_file": file,
                "expected": [{"label": "bug", "lens": lens, "line": line, "keywords": ["bug"]}],
                "forbidden": [],
            }
        ),
        encoding="utf-8",
    )


def test_discovery_validates_paths_and_lines(tmp_path: Path) -> None:
    make_case(tmp_path, "bad-line", "security", line=2)

    with pytest.raises(ValueError, match="outside"):
        discover_cases(tmp_path)


def test_discovery_rejects_unknown_lens(tmp_path: Path) -> None:
    make_case(tmp_path, "unknown", "style")

    with pytest.raises(ValueError, match="invalid lens"):
        discover_cases(tmp_path)


def test_discovery_rejects_missing_changed_file(tmp_path: Path) -> None:
    make_case(tmp_path, "missing", "security")
    (tmp_path / "missing" / "changed" / "app.py").unlink()

    with pytest.raises(ValueError, match="missing changed file"):
        discover_cases(tmp_path)


def test_discovery_rejects_empty_keywords(tmp_path: Path) -> None:
    make_case(tmp_path, "empty-keywords", "security")
    metadata = tmp_path / "empty-keywords" / "case.json"
    raw = json.loads(metadata.read_text(encoding="utf-8"))
    raw["expected"][0]["keywords"] = []
    metadata.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ValueError, match="keywords"):
        discover_cases(tmp_path)


def test_full_corpus_requires_two_findings_per_lens(tmp_path: Path) -> None:
    make_case(tmp_path, "only-security", "security")

    with pytest.raises(ValueError, match="coverage"):
        discover_cases(tmp_path, require_coverage=True)


def test_case_selection_is_exact(tmp_path: Path) -> None:
    make_case(tmp_path, "one", "security")
    cases = discover_cases(tmp_path)

    assert select_cases(cases, ["one"])[0].truth.name == "one"
    with pytest.raises(ValueError, match="unknown case"):
        select_cases(cases, ["missing"])


def test_named_suite_loads_immutable_membership_in_manifest_order(tmp_path: Path) -> None:
    make_case(tmp_path, "one", "security")
    make_case(tmp_path, "two", "correctness")
    for name in ("one", "two"):
        metadata = tmp_path / name / "case.json"
        raw = json.loads(metadata.read_text(encoding="utf-8"))
        raw["language"] = "python"
        metadata.write_text(json.dumps(raw), encoding="utf-8")
    suites = tmp_path / "suites"
    suites.mkdir()
    (suites / "breadth.json").write_text(
        json.dumps({"id": "breadth", "cases": ["two", "one"]}),
        encoding="utf-8",
    )

    suite = load_suite(tmp_path, "breadth")

    assert suite.id == "breadth"
    assert suite.case_ids == ("two", "one")
    assert [case.truth.name for case in suite.cases] == ["two", "one"]
    assert all(case.truth.language == "python" for case in suite.cases)


def test_suite_rejects_duplicate_membership(tmp_path: Path) -> None:
    make_case(tmp_path, "one", "security")
    metadata = tmp_path / "one" / "case.json"
    raw = json.loads(metadata.read_text(encoding="utf-8"))
    raw["language"] = "python"
    metadata.write_text(json.dumps(raw), encoding="utf-8")
    suites = tmp_path / "suites"
    suites.mkdir()
    (suites / "breadth.json").write_text(
        json.dumps({"id": "breadth", "cases": ["one", "one"]}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="duplicate case"):
        load_suite(tmp_path, "breadth")


def test_clean_case_accepts_empty_truth_and_rejects_contradiction(tmp_path: Path) -> None:
    make_case(tmp_path, "clean", "security")
    metadata = tmp_path / "clean" / "case.json"
    raw = json.loads(metadata.read_text(encoding="utf-8"))
    raw.update(
        language="typescript",
        clean=True,
        clean_trap="The checked helper already enforces the boundary.",
        expected=[],
    )
    metadata.write_text(json.dumps(raw), encoding="utf-8")

    case = discover_cases(tmp_path)[0]

    assert case.truth.clean is True
    assert case.truth.expected == ()
    raw["expected"] = [{"label": "bug", "lens": "security", "line": 1, "keywords": ["bug"]}]
    metadata.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="clean case cannot declare expected"):
        discover_cases(tmp_path)


def test_legacy_raw_without_suite_is_inferred_without_rewrite() -> None:
    raw = {"configuration": {"provider": "ollama", "model": "qwen"}}

    assert infer_suite_id(raw) == "legacy-v1"
    assert "suite" not in raw["configuration"]
    assert infer_suite_id({"configuration": {"suite": "v2"}}) == "v2"


def _matrix_suite() -> CorpusSuite:
    languages = ("python", "typescript", "javascript", "rust", "dart", "java", "go")
    groups = {
        "runtime": ("security", "correctness", "tests", "spec"),
        "efficiency": ("performance", "complexity", "ponytail"),
        "contract": ("documentation", "deprecation", "intent"),
    }
    cases: list[CorpusCase] = []
    for language in languages:
        for group, lenses in groups.items():
            name = f"{language}-{group}-v1"
            expected = tuple(
                CatalogEntry(lens, lens, "app.txt", index, (lens,))
                for index, lens in enumerate(lenses, start=1)
            )
            coverage = []
            if language == "python" and group == "runtime":
                coverage.append("multi-file")
            if language == "python" and group == "efficiency":
                coverage.append("large-diff")
            truth = CaseTruth(name, "app.txt", expected, (), language=language)
            cases.append(CorpusCase(Path(name), truth, {"coverage": coverage}))
        name = f"{language}-clean-v1"
        truth = CaseTruth(
            name,
            "app.txt",
            (),
            (),
            language=language,
            clean=True,
            clean_trap="plausible but safe change",
        )
        cases.append(CorpusCase(Path(name), truth, {"coverage": []}))
    for technology in ("github-actions", "terraform"):
        for clean in (False, True):
            name = f"{technology}-{'clean' if clean else 'defect'}-v1"
            expected = () if clean else (CatalogEntry("bug", "security", "ci.txt", 1, ("bug",)),)
            truth = CaseTruth(
                name,
                "ci.txt",
                expected,
                (),
                language=technology,
                clean=clean,
                clean_trap="plausible but safe config" if clean else None,
            )
            cases.append(CorpusCase(Path(name), truth, {"coverage": []}))
    return CorpusSuite("breadth", tuple(case.truth.name for case in cases), tuple(cases))


def test_breadth_matrix_has_balanced_cells_clean_cases_and_cross_cutting_coverage() -> None:
    coverage = validate_breadth_matrix(_matrix_suite())

    assert coverage.language_lens_cells == 70
    assert coverage.clean_language_cases == 7
    assert coverage.cross_cutting_cases == 4
    assert coverage.has_spec_cases is True
    assert coverage.has_test_cases is True
    assert coverage.has_single_file is True
    assert coverage.has_multi_file is True
    assert coverage.has_large_diff is True


def test_breadth_matrix_rejects_duplicate_and_missing_language_lens_cells() -> None:
    suite = _matrix_suite()
    first = suite.cases[0]
    duplicate = replace(
        first,
        truth=replace(first.truth, expected=(*first.truth.expected, first.truth.expected[0])),
    )
    with pytest.raises(ValueError, match="duplicate language/lens cell: python/security"):
        validate_breadth_matrix(replace(suite, cases=(duplicate, *suite.cases[1:])))

    missing = replace(first, truth=replace(first.truth, expected=first.truth.expected[1:]))
    with pytest.raises(ValueError, match="missing language/lens cell: python/security"):
        validate_breadth_matrix(replace(suite, cases=(missing, *suite.cases[1:])))


def test_breadth_matrix_rejects_contradictory_clean_case_and_missing_size_class() -> None:
    suite = _matrix_suite()
    clean_index = next(index for index, case in enumerate(suite.cases) if case.truth.clean)
    clean_case = suite.cases[clean_index]
    contradictory = replace(
        clean_case,
        truth=replace(
            clean_case.truth,
            expected=(CatalogEntry("bug", "security", "x", 1, ("bug",)),),
        ),
    )
    cases = list(suite.cases)
    cases[clean_index] = contradictory
    with pytest.raises(ValueError, match="clean case has expected findings"):
        validate_breadth_matrix(replace(suite, cases=tuple(cases)))

    without_large = tuple(
        replace(
            case,
            raw={
                **case.raw,
                "coverage": [tag for tag in case.raw["coverage"] if tag != "large-diff"],
            },
        )
        for case in suite.cases
    )
    with pytest.raises(ValueError, match="large-diff"):
        validate_breadth_matrix(replace(suite, cases=without_large))


def _v2_matrix_suite() -> CorpusSuite:
    base = _matrix_suite()
    cases = list(base.cases)
    for language in ("python", "typescript", "javascript", "rust", "dart", "java", "go"):
        name = f"{language}-architecture-v1"
        expected = (CatalogEntry("boundary", "architecture", "app.txt", 1, ("adapter",)),)
        truth = CaseTruth(name, "app.txt", expected, (), language=language)
        cases.append(CorpusCase(Path(name), truth, {"coverage": ["multi-file"]}))
        name = f"{language}-design-clean-v1"
        truth = CaseTruth(
            name,
            "app.txt",
            (),
            (),
            language=language,
            clean=True,
            clean_trap="a design preference, not a defect",
        )
        cases.append(CorpusCase(Path(name), truth, {"coverage": []}))
    return CorpusSuite(
        "breadth-validated-v2", tuple(case.truth.name for case in cases), tuple(cases)
    )


def test_architecture_is_a_catalogued_lens(tmp_path: Path) -> None:
    make_case(tmp_path, "boundary", "architecture")

    assert "architecture" in LENSES
    assert discover_cases(tmp_path)[0].truth.expected[0].lens == "architecture"


def test_v2_breadth_matrix_adds_architecture_cells_and_clean_traps() -> None:
    coverage = validate_breadth_matrix(_v2_matrix_suite())

    assert coverage.language_lens_cells == 77
    assert coverage.clean_language_cases == 14
    assert coverage.cross_cutting_cases == 4


def test_v2_breadth_matrix_rejects_missing_architecture_cell() -> None:
    suite = _v2_matrix_suite()
    cases = tuple(
        replace(case, truth=replace(case.truth, expected=()))
        if case.truth.name == "go-architecture-v1"
        else case
        for case in suite.cases
    )
    with pytest.raises(ValueError, match="missing language/lens cell: go/architecture"):
        validate_breadth_matrix(replace(suite, cases=cases))


def test_v2_breadth_matrix_requires_two_clean_cases_per_language() -> None:
    suite = _v2_matrix_suite()
    cases = tuple(
        replace(case, truth=replace(case.truth, clean=False, clean_trap=None))
        if case.truth.name == "rust-design-clean-v1"
        else case
        for case in suite.cases
    )
    with pytest.raises(ValueError, match=r"two clean rust case\(s\), found 1"):
        validate_breadth_matrix(replace(suite, cases=cases))


def test_ten_lens_breadth_rejects_an_architecture_cell() -> None:
    suite = _matrix_suite()
    first = suite.cases[0]
    extra = replace(
        first,
        truth=replace(
            first.truth,
            expected=(
                *first.truth.expected,
                CatalogEntry("boundary", "architecture", "app.txt", 9, ("adapter",)),
            ),
        ),
    )
    with pytest.raises(ValueError, match="architecture is not a breadth lens"):
        validate_breadth_matrix(replace(suite, cases=(extra, *suite.cases[1:])))


def test_repository_corpus_has_complete_coverage() -> None:
    cases = discover_cases(Path("corpus"), require_coverage=True)
    lenses = {entry.lens for case in cases for entry in case.truth.expected}

    assert lenses == LENSES
    assert len(cases) >= 20
    assert any(len({entry.file for entry in case.truth.expected}) > 1 for case in cases)


def test_validated_breadth_has_independent_targets() -> None:
    suite = load_suite(Path("corpus"), "breadth-validated")
    coverage = validate_breadth_matrix(suite)

    assert coverage.language_lens_cells == 70
    assert sum(case.truth.clean for case in suite.cases) == 9
    for case in suite.cases:
        for target in case.truth.expected:
            example = Finding(
                target.file,
                target.line,
                "critical",
                target.keywords[0],
                target.label,
                {},
            )
            matches = [entry.label for entry in case.truth.expected if _matches(example, entry)]
            assert matches == [target.label], (case.truth.name, target.label, matches)


def test_validated_breadth_v2_adds_architecture_targets_and_design_traps() -> None:
    published = load_suite(Path("corpus"), "breadth-validated")
    suite = load_suite(Path("corpus"), "breadth-validated-v2")
    coverage = validate_breadth_matrix(suite)

    assert suite.case_ids[: len(published.case_ids)] == published.case_ids
    assert coverage.language_lens_cells == 77
    assert sum(case.truth.clean for case in suite.cases) == 16
    for case in suite.cases:
        if case.truth.name.endswith("-design-clean-v1"):
            assert case.truth.clean_trap
            assert any(entry.lens == "architecture" for entry in case.truth.forbidden)
        if case.truth.name.endswith("-architecture-v1"):
            assert [entry.lens for entry in case.truth.expected] == ["architecture"]
            assert len({entry.file for entry in case.truth.expected}) == 1
            assert "multi-file" in case.raw["coverage"]
        for target in case.truth.expected:
            example = Finding(
                target.file, target.line, "critical", target.keywords[0], target.label, {}
            )
            matches = [entry.label for entry in case.truth.expected if _matches(example, entry)]
            assert matches == [target.label], (case.truth.name, target.label, matches)


def test_retrieval_probe_requires_unchanged_policy_context() -> None:
    root = Path("corpus/python-retrieval-probe-v1")
    assert (root / "base/policy.py").read_bytes() == (root / "changed/policy.py").read_bytes()
    outcomes = []
    for revision in ("base", "changed"):
        result = subprocess.run(
            [sys.executable, "-c", "from review import can_export; print(can_export('viewer'))"],
            cwd=root / revision,
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
        outcomes.append(result.stdout.strip())
    assert outcomes == ["False", "True"]
