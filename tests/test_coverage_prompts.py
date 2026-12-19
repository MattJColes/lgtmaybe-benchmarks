from pathlib import Path

from lgtmaybe_bench.corpus import load_suite, missing_evidence


def test_related_test_manifest_alone_is_not_evidence() -> None:
    case = next(
        c
        for c in load_suite(Path("corpus"), "breadth-validated-v3.1").cases
        if c.truth.name == "python-related-tests-gap-v1"
    )
    test = case.raw["related_test_file"]
    text = (case.path / "changed" / test).read_text(encoding="utf-8")
    diff = "+++ b/shipping.py\n+    if premium and subtotal >= PREMIUM_MIN:\n"
    block = f"===TESTS_START===\n--- {test} ---\n{text}\n===TESTS_END==="
    assert missing_evidence(case, [diff, block])
    assert missing_evidence(case, [diff + block.replace(text, "")])
    assert missing_evidence(case, [diff.replace("PREMIUM_MIN", "5000") + block])
    assert not missing_evidence(case, [diff + block])
