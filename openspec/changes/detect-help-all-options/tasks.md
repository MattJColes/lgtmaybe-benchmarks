## 1. Option detection

- [x] 1.1 Add a failing test where `--profile-json` and `--audit-jsonl` appear only in `review --help-all`
- [x] 1.2 Detect options in `review --help-all`, then fall back to `review --help`
- [x] 1.3 Make the logging fake reject `--help-all` like an older release
- [x] 1.4 Run pytest, ruff, and mypy
- [x] 1.5 Smoke-test one Bedrock case against lgtmaybe 3.1.2
