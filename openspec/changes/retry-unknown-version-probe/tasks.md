## 1. Version check

- [x] 1.1 Add failing tests: a transient unknown is retried, a persistent unknown still stops the run, and a run that starts unknown is not retried
- [x] 1.2 Re-probe an unknown version with bounded backoff before comparing
- [x] 1.3 Run pytest, ruff, and mypy
