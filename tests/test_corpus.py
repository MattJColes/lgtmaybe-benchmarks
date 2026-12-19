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
from lgtmaybe_bench.scoring import SEVERITY_ORDER, CaseTruth, CatalogEntry, Finding, _matches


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


def test_discovery_rejects_an_alternate_line_outside_the_file(tmp_path: Path) -> None:
    make_case(tmp_path, "bad-alternate", "security")
    metadata = tmp_path / "bad-alternate" / "case.json"
    data = json.loads(metadata.read_text(encoding="utf-8"))
    data["expected"][0]["alternate_lines"] = [2]
    metadata.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ValueError, match="alternate line 2 is outside"):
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
    for language in ("python", "typescript", "javascript", "rust", "java", "go"):
        name = f"{language}-feature-completeness-gap-v1"
        expected = (CatalogEntry("gap", "feature-completeness", "site.txt", 1, ("member",)),)
        truth = CaseTruth(name, "app.txt", expected, (), language=language)
        cases.append(CorpusCase(Path(name), truth, {"coverage": ["multi-file"]}))
    truth = CaseTruth(
        "dart-feature-completeness-clean-v1",
        "app.txt",
        (),
        (),
        language="dart",
        clean=True,
        clean_trap="every sibling site is updated in the diff",
    )
    cases.append(CorpusCase(Path(truth.name), truth, {"coverage": []}))
    return CorpusSuite(
        "breadth-validated-v2", tuple(case.truth.name for case in cases), tuple(cases)
    )


def _with_expected(
    suite: CorpusSuite, name: str, expected: tuple[CatalogEntry, ...]
) -> CorpusSuite:
    cases = tuple(
        replace(case, truth=replace(case.truth, expected=expected))
        if case.truth.name == name
        else case
        for case in suite.cases
    )
    return replace(suite, cases=cases)


def test_architecture_is_a_catalogued_lens(tmp_path: Path) -> None:
    make_case(tmp_path, "boundary", "architecture")

    assert "architecture" in LENSES
    assert discover_cases(tmp_path)[0].truth.expected[0].lens == "architecture"


def test_v2_breadth_matrix_adds_architecture_cells_and_clean_traps() -> None:
    coverage = validate_breadth_matrix(_v2_matrix_suite())

    assert coverage.language_lens_cells == 83
    assert coverage.clean_language_cases == 15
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


@pytest.mark.parametrize("suite_id", ["breadth", "breadth-validated"])
@pytest.mark.parametrize("lens", ["architecture", "feature-completeness"])
def test_ten_lens_breadth_rejects_newer_lens_cells(suite_id: str, lens: str) -> None:
    suite = replace(_matrix_suite(), id=suite_id)
    first = suite.cases[0]
    extra = replace(
        first,
        truth=replace(
            first.truth,
            expected=(*first.truth.expected, CatalogEntry("new", lens, "app.txt", 9, ("new",))),
        ),
    )
    with pytest.raises(ValueError, match=f"{lens} is not a breadth lens"):
        validate_breadth_matrix(replace(suite, cases=(extra, *suite.cases[1:])))


def test_feature_completeness_is_a_catalogued_lens() -> None:
    assert "feature-completeness" in LENSES


def test_v2_breadth_matrix_rejects_missing_feature_completeness_cell() -> None:
    suite = _with_expected(_v2_matrix_suite(), "go-feature-completeness-gap-v1", ())

    with pytest.raises(ValueError, match="missing language/lens cell: go/feature-completeness"):
        validate_breadth_matrix(suite)


def test_v2_breadth_matrix_rejects_duplicate_feature_completeness_cell() -> None:
    entry = CatalogEntry("gap", "feature-completeness", "site.txt", 1, ("member",))
    suite = _with_expected(_v2_matrix_suite(), "go-feature-completeness-gap-v1", (entry, entry))

    with pytest.raises(ValueError, match="duplicate language/lens cell: go/feature-completeness"):
        validate_breadth_matrix(suite)


def test_v2_breadth_matrix_rejects_an_exempt_dart_feature_completeness_cell() -> None:
    suite = _v2_matrix_suite()
    entry = CatalogEntry("gap", "feature-completeness", "site.txt", 1, ("member",))
    cases = tuple(
        replace(case, truth=replace(case.truth, expected=(*case.truth.expected, entry)))
        if case.truth.name == "dart-runtime-v1"
        else case
        for case in suite.cases
    )

    with pytest.raises(ValueError, match="dart/feature-completeness is exempt"):
        validate_breadth_matrix(replace(suite, cases=cases))


def test_v2_breadth_matrix_requires_three_clean_dart_cases() -> None:
    suite = _v2_matrix_suite()
    cases = tuple(
        replace(case, truth=replace(case.truth, clean=False, clean_trap=None))
        if case.truth.name == "dart-feature-completeness-clean-v1"
        else case
        for case in suite.cases
    )

    with pytest.raises(ValueError, match=r"three clean dart case\(s\), found 2"):
        validate_breadth_matrix(replace(suite, cases=cases))


def test_published_breadth_shapes_are_unchanged() -> None:
    from lgtmaybe_bench.corpus import BREADTH_SHAPES, TEN_LENSES

    for suite_id in ("breadth", "breadth-validated"):
        shape = BREADTH_SHAPES[suite_id]
        assert (shape.cases, shape.cases_per_language, shape.clean_per_language) == (32, 4, 1)
        assert shape.lenses == TEN_LENSES
        assert not shape.clean_overrides
        assert not shape.exempt_cells
    assert "feature-completeness" not in TEN_LENSES
    assert "architecture" not in TEN_LENSES
    assert len(TEN_LENSES) == 10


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

    replaced = dict(_broadened_pairs())
    expected_prefix = tuple(replaced.get(name, name) for name in published.case_ids)
    assert suite.case_ids[: len(published.case_ids)] == expected_prefix
    assert coverage.language_lens_cells == 83
    assert coverage.clean_language_cases == 15
    assert sum(case.truth.clean for case in suite.cases) == 17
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


def test_validated_breadth_v2_appends_feature_completeness_cases() -> None:
    suite = load_suite(Path("corpus"), "breadth-validated-v2")
    added = suite.cases[46:]

    assert [case.truth.name for case in added] == [
        f"{language}-feature-completeness-gap-v1"
        for language in ("python", "typescript", "javascript", "go", "java", "rust")
    ] + ["dart-feature-completeness-clean-v1"]
    for case in added:
        entries = (*case.truth.expected, *case.truth.forbidden)
        sites = {entry.file for entry in entries if entry.lens == "feature-completeness"}
        for site in sites:
            assert (case.path / "base" / site).read_bytes() == (
                case.path / "changed" / site
            ).read_bytes()
        if case.truth.clean:
            assert case.truth.language == "dart"
            assert case.truth.clean_trap
            continue
        assert [entry.lens for entry in case.truth.expected] == ["feature-completeness"]
        assert [entry.lens for entry in case.truth.forbidden] == ["feature-completeness"]
        assert case.truth.expected[0].severity_at_least in {"low", "medium"}
        member = case.raw["feature_completeness"]["member"]
        assert any(member.casefold() in k.casefold() for k in case.truth.expected[0].keywords)


def test_older_breadth_manifests_are_unchanged() -> None:
    for suite_id, cases in (("breadth", 32), ("breadth-validated", 32)):
        suite = load_suite(Path("corpus"), suite_id)
        assert len(suite.case_ids) == cases
        assert not any("feature-completeness" in name for name in suite.case_ids)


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


_SIBLINGS = ["UsEast", "UsWest", "EuCentral", "ApSouth"]
_MEMBER_BASE = "enum Region {\n    UsEast,\n    UsWest,\n    EuCentral,\n    ApSouth,\n}\n"
_MEMBER_CHANGED = _MEMBER_BASE.replace("    ApSouth,\n", "    ApSouth,\n    ApNorth,\n")
_SITE = (
    'match s {\n    "us-east" => UsEast,\n    "us-west" => UsWest,\n'
    '    "eu-central" => EuCentral,\n    "ap-south" => ApSouth,\n    _ => err,\n}\n'
)


def make_sibling_case(
    root: Path,
    *,
    lens: str = "feature-completeness",
    site: str = _SITE,
    changed_site: str | None = None,
    member: str = "ApNorth",
    siblings: list[str] | None = None,
    member_changed: str = _MEMBER_CHANGED,
    metadata: dict[str, object] | None = None,
) -> Path:
    case = root / "sibling-gap"
    for revision, member_text, site_text in (
        ("base", _MEMBER_BASE, site),
        ("changed", member_changed, site if changed_site is None else changed_site),
    ):
        (case / revision).mkdir(parents=True)
        (case / revision / "region.rs").write_text(member_text, encoding="utf-8")
        (case / revision / "config.rs").write_text(site_text, encoding="utf-8")
    feature = {
        "member_file": "region.rs",
        "member": member,
        "siblings": _SIBLINGS if siblings is None else siblings,
    }
    (case / "case.json").write_text(
        json.dumps(
            {
                "name": "sibling-gap",
                "changed_file": "region.rs",
                "expected": [
                    {
                        "label": "parser misses ApNorth",
                        "lens": lens,
                        "file": "config.rs",
                        "line": 5,
                        "keywords": ["ApNorth"],
                    }
                ],
                "forbidden": [],
                "feature_completeness": feature if metadata is None else metadata,
            }
        ),
        encoding="utf-8",
    )
    return case


def test_sibling_site_target_on_an_unchanged_file_is_accepted(tmp_path: Path) -> None:
    make_sibling_case(tmp_path)

    assert discover_cases(tmp_path)[0].truth.expected[0].lens == "feature-completeness"


def test_sibling_site_target_on_a_changed_file_is_rejected(tmp_path: Path) -> None:
    make_sibling_case(tmp_path, changed_site=_SITE + "// edited\n")

    with pytest.raises(ValueError, match="config.rs must be identical in base and changed"):
        discover_cases(tmp_path)


def test_sibling_site_that_already_names_the_member_is_rejected(tmp_path: Path) -> None:
    site = _SITE.replace("    _ => err,\n", '    "ap-north" => todo,\n    _ => err,\n')
    make_sibling_case(tmp_path, site=site)

    with pytest.raises(ValueError, match="config.rs already names ApNorth"):
        discover_cases(tmp_path)


def test_sibling_site_with_too_few_siblings_is_rejected(tmp_path: Path) -> None:
    site = 'match s {\n    "us-east" => UsEast,\n    "us-west" => UsWest,\n    _ => err,\n}\n'
    make_sibling_case(tmp_path, site=site)

    with pytest.raises(ValueError, match="config.rs names 2 of 4 siblings, needs 3"):
        discover_cases(tmp_path)


def test_sibling_site_needs_declared_member_metadata(tmp_path: Path) -> None:
    make_sibling_case(tmp_path, metadata={"member_file": "region.rs", "member": "ApNorth"})

    with pytest.raises(ValueError, match="feature_completeness needs member_file, member"):
        discover_cases(tmp_path)


def test_sibling_site_needs_the_member_added_in_the_changed_revision(tmp_path: Path) -> None:
    make_sibling_case(tmp_path, member_changed=_MEMBER_BASE)

    with pytest.raises(ValueError, match="ApNorth is not added in region.rs"):
        discover_cases(tmp_path)


def test_sibling_site_needs_each_sibling_in_the_member_file(tmp_path: Path) -> None:
    make_sibling_case(tmp_path, siblings=[*_SIBLINGS[:3], "SaEast"])

    with pytest.raises(ValueError, match="sibling SaEast is not in base region.rs"):
        discover_cases(tmp_path)


def test_other_lenses_keep_the_changed_file_rule(tmp_path: Path) -> None:
    make_sibling_case(tmp_path, lens="correctness")

    assert discover_cases(tmp_path)[0].truth.expected[0].file == "config.rs"


@pytest.mark.parametrize(
    ("name", "text", "named"),
    [
        ("ApNorth", "ApNorth =>", True),
        ("ApNorth", '"ap-north" =>', True),
        ("ApNorth", "AP_NORTH = 1", True),
        ("ApNorth", "ap_north: str", True),
        ("ApNorth", "apNorth: true", True),
        ("ApNorth", "ApNorthEast =>", False),
        ("ApNorth", "SOUTH_AP_NORTH", False),
        ("ZAI", 'case "zai":', True),
        ("ZAI", "Provider.ZAI:", True),
        ("ZAI", "zaire", False),
        ("CRYPTO", "case CRYPTO ->", True),
        ("KindAdjustment", "KindAdjustment: post", True),
        ("KindAdjustment", "adjustment", False),
    ],
)
def test_sibling_spellings(name: str, text: str, named: bool) -> None:
    from lgtmaybe_bench.corpus import names_member

    assert names_member(text, name) is named


CORE_LANGUAGES_ORDER = ("python", "typescript", "javascript", "rust", "dart", "java", "go")
BROADENED_FAMILIES = ("runtime-safety", "efficiency-design", "contract-evolution")


def _broadened_pairs() -> list[tuple[str, str]]:
    return [
        (f"{language}-{family}-v2", f"{language}-{family}-v3")
        for language in CORE_LANGUAGES_ORDER
        for family in BROADENED_FAMILIES
    ] + [("github-actions-security-v2", "github-actions-security-v3")]


def test_breadth_v2_uses_keyword_broadened_replacements() -> None:
    published = load_suite(Path("corpus"), "breadth-validated")
    suite = load_suite(Path("corpus"), "breadth-validated-v2")
    replaced = dict(_broadened_pairs())

    expected_prefix = tuple(replaced.get(name, name) for name in published.case_ids)
    assert suite.case_ids[: len(published.case_ids)] == expected_prefix
    assert not any(name in suite.case_ids for name in replaced)
    assert all(name in published.case_ids for name in replaced)


@pytest.mark.parametrize(("predecessor", "replacement"), _broadened_pairs())
def test_broadened_case_only_widens_its_targets(predecessor: str, replacement: str) -> None:
    old_root, new_root = Path("corpus") / predecessor, Path("corpus") / replacement
    for tree in ("base", "changed"):
        old_files = sorted(p.relative_to(old_root / tree) for p in (old_root / tree).rglob("*"))
        new_files = sorted(p.relative_to(new_root / tree) for p in (new_root / tree).rglob("*"))
        assert new_files == old_files
        for relative in old_files:
            old_path, new_path = old_root / tree / relative, new_root / tree / relative
            if old_path.is_file():
                assert new_path.read_bytes() == old_path.read_bytes()

    old = json.loads((old_root / "case.json").read_text(encoding="utf-8"))
    new = json.loads((new_root / "case.json").read_text(encoding="utf-8"))
    assert new["name"] == replacement
    assert len(new["expected"]) == len(old["expected"])
    broadened = 0
    widened = ("keywords", "alternate_lines", "severity_at_least")
    for old_entry, new_entry in zip(old["expected"], new["expected"], strict=True):
        prior = old_entry["keywords"]
        assert new_entry["keywords"][: len(prior)] == prior
        assert "alternate_lines" not in old_entry
        old_floor = SEVERITY_ORDER[old_entry.get("severity_at_least") or "info"]
        assert SEVERITY_ORDER[new_entry.get("severity_at_least") or "info"] <= old_floor
        broadened += new_entry != old_entry
        assert {k: v for k, v in new_entry.items() if k not in widened} == {
            k: v for k, v in old_entry.items() if k not in widened
        }
    assert broadened >= 1
    strip = ("name", "expected")
    assert {k: v for k, v in new.items() if k not in strip} == {
        k: v for k, v in old.items() if k not in strip
    }


@pytest.mark.parametrize(
    ("family", "label", "title"),
    [
        (
            "runtime-safety",
            "first report row is dropped",
            "Return all rows instead of dropping the first one",
        ),
        (
            "runtime-safety",
            "weak test misses lost report rows",
            "Assert exact rows returned, not just non-None",
        ),
        (
            "efficiency-design",
            "per-item repository lookup",
            "Restore the batched repository lookup",
        ),
        (
            "runtime-safety",
            "weak test misses lost report rows",
            "Restore a content assertion instead of only checking rows is non-empty",
        ),
        (
            "efficiency-design",
            "nested eligibility checks",
            "Flatten the nested ifs into one condition",
        ),
        (
            "contract-evolution",
            "fetch user breaks compatibility promise",
            "Keep the original signature so callers stay compatible",
        ),
    ],
)
def test_broadened_keywords_credit_paraphrased_findings(
    family: str, label: str, title: str
) -> None:
    cases = {case.truth.name: case for case in discover_cases(Path("corpus"))}
    for language in CORE_LANGUAGES_ORDER:
        old = cases[f"{language}-{family}-v2"].truth
        new = cases[f"{language}-{family}-v3"].truth
        target = next(entry for entry in new.expected if entry.label == label)
        finding = Finding(target.file, target.line, "high", title, "", {})
        assert [e.label for e in new.expected if _matches(finding, e)] == [label]
        assert not any(_matches(finding, e) for e in old.expected if e.label == label)


@pytest.mark.parametrize(("predecessor", "replacement"), _broadened_pairs())
def test_broadened_keywords_keep_targets_independent(predecessor: str, replacement: str) -> None:
    case = next(c for c in discover_cases(Path("corpus")) if c.truth.name == replacement)
    for target in case.truth.expected:
        for keyword in target.keywords:
            example = Finding(target.file, target.line, "critical", keyword, "", {})
            matches = [entry.label for entry in case.truth.expected if _matches(example, entry)]
            assert matches == [target.label], (replacement, target.label, keyword, matches)


LONG_HORIZON_SIZES = ("small", "medium", "large", "xlarge")


def _long_horizon_pairs() -> list[tuple[str, str]]:
    return [
        (f"python-context-{size}-v2", f"python-context-{size}-v3") for size in LONG_HORIZON_SIZES
    ]


def test_long_horizon_v2_suite_uses_v3_cases_and_the_published_clean_case() -> None:
    suite = load_suite(Path("corpus"), "long-horizon-validated-v2")
    published = load_suite(Path("corpus"), "long-horizon-validated")

    assert suite.case_ids == (
        *(replacement for _, replacement in _long_horizon_pairs()),
        "python-context-clean-large-v2",
    )
    assert published.case_ids == (
        *(predecessor for predecessor, _ in _long_horizon_pairs()),
        "python-context-clean-large-v2",
    )


@pytest.mark.parametrize(("predecessor", "replacement"), _long_horizon_pairs())
def test_long_horizon_v3_only_widens_targets_and_removes_accidental_defects(
    predecessor: str, replacement: str
) -> None:
    old_root, new_root = Path("corpus") / predecessor, Path("corpus") / replacement
    edited = 0
    for tree in ("base", "changed"):
        old_files = sorted(p.relative_to(old_root / tree) for p in (old_root / tree).rglob("*"))
        new_files = sorted(p.relative_to(new_root / tree) for p in (new_root / tree).rglob("*"))
        assert new_files == old_files
        for relative in old_files:
            if not (old_root / tree / relative).is_file():
                continue
            old_text = (old_root / tree / relative).read_text(encoding="utf-8")
            new_text = (new_root / tree / relative).read_text(encoding="utf-8")
            if tree == "base" or new_text == old_text:
                assert new_text == old_text
                continue
            edited += 1
            assert _remove_accidental_defects(old_text) == new_text
    assert edited == 2

    old = json.loads((old_root / "case.json").read_text(encoding="utf-8"))
    new = json.loads((new_root / "case.json").read_text(encoding="utf-8"))
    assert new["name"] == replacement
    changed = 0
    for old_entry, new_entry in zip(old["expected"], new["expected"], strict=True):
        assert new_entry["keywords"][: len(old_entry["keywords"])] == old_entry["keywords"]
        assert "alternate_lines" not in old_entry
        changed += new_entry != old_entry
        ignored = ("keywords", "alternate_lines")
        assert {k: v for k, v in new_entry.items() if k not in ignored} == {
            k: v for k, v in old_entry.items() if k not in ignored
        }
    assert changed == 5
    assert new["commit_message"].startswith("Rework ")
    assert "replace several helpers" in new["commit_message"]
    strip = ("name", "expected", "commit_message")
    assert {k: v for k, v in new.items() if k not in strip} == {
        k: v for k, v in old.items() if k not in strip
    }


def _remove_accidental_defects(text: str) -> str:
    """The only code edits the long-horizon -v3 cases may make to their -v2 predecessors."""
    return text.replace(
        '"""Load queued order rows for one owner through an open cursor."""',
        '"""Load order rows for one owner through an open cursor."""',
    ).replace(
        '    return str(ordered[-1].get("id"))',
        '    return None if ordered[-1].get("id") is None else str(ordered[-1].get("id"))',
    )


@pytest.mark.parametrize(
    ("label", "offset", "title", "credited"),
    [
        ("off-by-one-skip", 0, "Start the loop at index 0 so the first entry is ranked", True),
        ("mutable-default-argument", 0, "Create a fresh event list for each call", True),
        ("quadratic-membership-scan", -4, "Use a set for seen to avoid quadratic dedup", True),
        ("nested-routing-loops", 0, "Hoist the zone/weight count out of the carrier loop", True),
        ("nested-routing-loops", 0, "Compute the viable route count once for all carriers", True),
        (
            "misleading-constant-time-docstring",
            4,
            "Remove the sort or stop promising constant time",
            True,
        ),
        (
            "misleading-constant-time-docstring",
            7,
            "The docstring is fine but id may be None",
            False,
        ),
    ],
)
def test_long_horizon_v3_credits_paraphrased_and_offset_findings(
    label: str, offset: int, title: str, credited: bool
) -> None:
    cases = {case.truth.name: case for case in discover_cases(Path("corpus"))}
    for predecessor, replacement in _long_horizon_pairs():
        old = cases[predecessor].truth
        new = cases[replacement].truth
        target = next(entry for entry in new.expected if entry.label.startswith(f"{label} @"))
        finding = Finding(target.file, target.line + offset, "high", title, "", {})
        new_matches = [entry.label for entry in new.expected if _matches(finding, entry)]
        assert new_matches == ([target.label] if credited else [])
        assert not any(_matches(finding, entry) for entry in old.expected)


@pytest.mark.parametrize(("predecessor", "replacement"), _long_horizon_pairs())
def test_long_horizon_v3_keywords_keep_targets_independent(
    predecessor: str, replacement: str
) -> None:
    case = next(c for c in discover_cases(Path("corpus")) if c.truth.name == replacement)
    for target in case.truth.expected:
        for line in (target.line, *target.alternate_lines):
            for keyword in target.keywords:
                example = Finding(target.file, line, "critical", keyword, "", {})
                matches = [e.label for e in case.truth.expected if _matches(example, e)]
                assert matches == [target.label], (replacement, target.label, line, keyword)


def _target(case_name: str, label: str) -> CatalogEntry:
    case = next(c for c in discover_cases(Path("corpus")) if c.truth.name == case_name)
    return next(entry for entry in case.truth.expected if entry.label.startswith(label))


@pytest.mark.parametrize("language", CORE_LANGUAGES_ORDER)
def test_low_severity_weakened_test_finding_is_credited(language: str) -> None:
    target = _target(f"{language}-runtime-safety-v3", "weak test misses lost report rows")
    finding = Finding(target.file, target.line, "low", "Assert the returned rows", "", {})
    assert _matches(finding, target)


@pytest.mark.parametrize("language", CORE_LANGUAGES_ORDER)
def test_factory_finding_on_its_use_site_is_credited(language: str) -> None:
    target = _target(f"{language}-efficiency-design-v3", "one-use collection factory")
    (use_line,) = target.alternate_lines
    finding = Finding(target.file, use_line, "low", "Initialize the result list directly", "", {})
    assert _matches(finding, target)


def test_token_exposure_on_the_trigger_line_is_credited() -> None:
    target = _target("github-actions-security-v3", "pull_request_target")
    finding = Finding(target.file, 2, "high", "Keep the release token out of PR code", "", {})
    assert _matches(finding, target)


HARDENED_FAMILIES = (
    ("runtime-safety-v3", "runtime-safety-v4"),
    ("efficiency-design-v3", "efficiency-design-v4"),
    ("contract-evolution-v3", "contract-evolution-v4"),
    ("architecture-v1", "architecture-v2"),
)
SATURATED_LENSES = frozenset(
    {"security", "architecture", "correctness", "performance", "tests", "documentation", "intent"}
)
CLEAN_REPLACEMENTS = {
    f"{language}-clean-context-v2": f"{language}-clean-context-v3"
    for language in (*CORE_LANGUAGES_ORDER, "github-actions")
}


def _hardened_pairs() -> dict[str, str]:
    return {
        f"{language}-{old}": f"{language}-{new}"
        for language in CORE_LANGUAGES_ORDER
        for old, new in HARDENED_FAMILIES
    }


def _anchor_lines(entry: CatalogEntry) -> list[tuple[str, int]]:
    lines = [(entry.file, line) for line in (entry.line, *entry.alternate_lines)]
    lines += [(span.file, n) for span in entry.spans for n in range(span.start, span.end + 1)]
    return lines


def test_breadth_v3_keeps_the_v2_matrix_shape() -> None:
    from lgtmaybe_bench.corpus import BREADTH_SHAPES

    assert BREADTH_SHAPES["breadth-validated-v3"] == BREADTH_SHAPES["breadth-validated-v2"]
    coverage = validate_breadth_matrix(replace(_v2_matrix_suite(), id="breadth-validated-v3"))
    assert coverage.language_lens_cells == 83


def test_breadth_v3_replaces_saturated_lens_cases_and_unclean_clean_cases() -> None:
    v2 = load_suite(Path("corpus"), "breadth-validated-v2")
    suite = load_suite(Path("corpus"), "breadth-validated-v3")
    replaced = {**_hardened_pairs(), **CLEAN_REPLACEMENTS}

    assert suite.case_ids == tuple(replaced.get(name, name) for name in v2.case_ids)
    for case in suite.cases:
        lenses = {entry.lens for entry in case.truth.expected}
        if case.truth.language in CORE_LANGUAGES_ORDER and lenses & SATURATED_LENSES:
            assert case.truth.name in replaced.values(), case.truth.name


@pytest.mark.parametrize("name", sorted(CLEAN_REPLACEMENTS.values()))
def test_breadth_v3_clean_replacements_are_reviewable_changes(name: str) -> None:
    case = next(c for c in discover_cases(Path("corpus")) if c.truth.name == name)
    changed = case.path / "changed"
    added = 0
    for path in changed.rglob("*"):
        if path.is_file():
            base = case.path / "base" / path.relative_to(changed)
            old = base.read_text(encoding="utf-8").splitlines() if base.is_file() else []
            added += len(path.read_text(encoding="utf-8").splitlines()) - len(old)

    assert case.truth.clean and case.truth.clean_trap
    assert case.raw["commit_message"].strip()
    assert 20 <= added <= 60, added


def test_breadth_v3_validates_with_independent_targets_and_decoys() -> None:
    suite = load_suite(Path("corpus"), "breadth-validated-v3")
    coverage = validate_breadth_matrix(suite)

    assert coverage.language_lens_cells == 83
    assert coverage.clean_language_cases == 15
    assert sum(case.truth.clean for case in suite.cases) == 17
    for case in suite.cases:
        if case.truth.name not in _hardened_pairs().values():
            continue
        assert case.truth.forbidden, f"{case.truth.name} has no decoy"
        for target in case.truth.expected:
            assert target.spans, (case.truth.name, target.label)
            for file, line in _anchor_lines(target):
                assert (case.path / "changed" / file).is_file(), (case.truth.name, file)
                for keyword in target.keywords:
                    for body in ("", target.label):
                        example = Finding(file, line, "critical", keyword, body, {})
                        matches = [e.label for e in case.truth.expected if _matches(example, e)]
                        assert matches == [target.label], (case.truth.name, file, line, keyword)
        for decoy in case.truth.forbidden:
            for file, line in _anchor_lines(decoy):
                for keyword in decoy.keywords:
                    example = Finding(file, line, "critical", keyword, decoy.label, {})
                    assert not any(_matches(example, e) for e in case.truth.expected), (
                        case.truth.name,
                        decoy.label,
                    )


def test_coverage_matrix_counts_cells_not_individual_targets() -> None:
    cases = list(_v2_matrix_suite().cases)
    for language in ("python", "typescript", "javascript", "rust", "dart", "java", "go"):
        for lens in ("spec", "tests"):
            if language == "dart" and lens == "tests":
                continue
            target = CatalogEntry("gap", lens, "app.txt", 1, ("gap",))
            for clean in (True, False):
                name = f"{language}-{lens}-{clean}"
                truth = CaseTruth(
                    name, "app.txt", () if clean else (target,), (), language=language, clean=clean
                )
                cases.append(CorpusCase(Path(name), truth, {}))
    suite = CorpusSuite("breadth-validated-v3.1", tuple(c.truth.name for c in cases), tuple(cases))
    matrix = validate_breadth_matrix(suite)
    assert matrix.language_lens_cells == 83
    assert matrix.clean_language_cases == 28
    assert matrix.has_test_cases and matrix.has_spec_cases
    with pytest.raises(ValueError, match="missing language/lens cell: go/tests"):
        validate_breadth_matrix(_with_expected(suite, "go-tests-False", ()))
