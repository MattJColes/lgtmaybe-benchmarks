"""Confirm lgtmaybe shows every place of each planted bug to the model in one request.

Runs the real ``lgtmaybe review`` with a suite's canonical profile against a local stand-in
endpoint that records each prompt and reports no findings, so it needs no key and costs nothing:

    uv run python scripts/check_review_batches.py long-horizon-validated-v4
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from lgtmaybe_bench.corpus import CorpusCase, load_suite, missing_evidence
from lgtmaybe_bench.profiles import CANONICAL_PROFILE_ID, LONG_HORIZON_PROFILE_ID, get_profile
from lgtmaybe_bench.runner import RunConfig, build_case_repo, run_review
from lgtmaybe_bench.scoring import Span

ROOT = Path(__file__).resolve().parents[1]


class Recorder(BaseHTTPRequestHandler):
    prompts: list[str] = []

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        parts: list[str] = []
        for message in body["messages"]:
            content = message["content"]
            blocks = content if isinstance(content, list) else [{"text": content}]
            parts.extend(str(block.get("text", "")) for block in blocks)
        self.prompts.append("\n".join(parts))
        message = {"role": "assistant", "content": json.dumps({"findings": []})}
        reply = {
            "id": "stand-in",
            "object": "chat.completion",
            "created": 0,
            "model": body.get("model", "stand-in"),
            "choices": [{"index": 0, "finish_reason": "stop", "message": message}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }
        data = json.dumps(reply).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: object) -> None:
        """Keep the request log out of the report."""


def shows(prompt: str, changed: Path, span: Span) -> bool:
    """Whether every line of the span is in the prompt's section for its file."""
    start = prompt.find(f"+++ b/{span.file}\n")
    if start < 0:
        return False
    end = prompt.find("\n+++ b/", start + 1)
    section = prompt[start : end if end > 0 else len(prompt)]
    shown = {line[1:] for line in section.splitlines() if line[:1] in {"+", " "}}
    lines = (changed / span.file).read_text(encoding="utf-8").splitlines()
    return all(line in shown for line in lines[span.start - 1 : span.end])


def check_case(case: CorpusCase, api_base: str, profile_id: str) -> list[str]:
    """Review one case and return the labels no single prompt shows whole."""
    Recorder.prompts = []
    profile = get_profile(profile_id)
    config = RunConfig(
        provider="openai-compatible",
        model="stand-in",
        reasoning_effort=profile.reasoning_effort,
        max_tokens=profile.max_tokens,
        max_input_tokens=profile.max_input_tokens,
        preset=profile.preset,
        api_base=api_base,
        concurrency=4,
        timeout=600,
        static_analysis=profile.static_analysis,
        mid_review_retrieval=profile.mid_review_retrieval,
    )
    with tempfile.TemporaryDirectory(prefix="lgtmaybe-batches-") as temporary:
        repo = build_case_repo(case.path, Path(temporary) / "repo")
        profile_json = Path(temporary) / "profile.json"
        observation = run_review(repo, config, ["lgtmaybe"], profile_json_path=profile_json)
    if observation.failures or not Recorder.prompts:
        raise SystemExit(f"{case.truth.name}: review failed\n{observation.stderr[-2000:]}")
    batches = {call.batch for call in observation.calls}
    print(f"{case.truth.name}: {len(batches)} batch(es), {len(Recorder.prompts)} prompts")
    changed = case.path / "changed"
    return missing_evidence(case, Recorder.prompts) + [
        entry.label
        for entry in case.truth.expected
        if not any(all(shows(p, changed, s) for s in entry.spans) for p in Recorder.prompts)
    ]


def main() -> int:
    os.environ.setdefault("OPENAI_COMPATIBLE_API_KEY", "stand-in")
    server = ThreadingHTTPServer(("127.0.0.1", 0), Recorder)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    split = 0
    suite = load_suite(ROOT / "corpus", sys.argv[1])
    breadth = suite.id.startswith("breadth")
    profile_id = CANONICAL_PROFILE_ID if breadth else LONG_HORIZON_PROFILE_ID
    for case in suite.cases:
        # Only the new pairs have evidence metadata. Legacy sibling sites are off-diff.
        if breadth and not ("related_test_file" in case.raw or "spec_file" in case.raw):
            continue
        missing = check_case(case, f"http://127.0.0.1:{server.server_port}/v1", profile_id)
        split += len(missing)
        for label in missing:
            print(f"  not shown whole in any one prompt: {label}")
    server.shutdown()
    return 1 if split else 0


if __name__ == "__main__":
    sys.exit(main())
