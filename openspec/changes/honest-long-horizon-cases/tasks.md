## 1. Corpus

- [x] 1.1 Replace the four long-horizon `-v3` commit messages with an accurate description of the change.
- [x] 1.2 Remove the "queued" promise from `load_order_rows` and return `None` from `newest_queue_id` for a missing id, keeping every line number.

## 2. Verification

- [x] 2.1 Update the guard test to allow exactly these edits, and run `newest_queue_id` to confirm it returns `None` for a missing id.
- [x] 2.2 Run pytest, ruff and mypy, and confirm `bench report` leaves every published metric unchanged.
- [ ] 2.3 Measure the false-positive change on the next long-horizon run.
