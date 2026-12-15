"""The cases of ``long-horizon-validated-v4``, smallest diff first and the clean case last."""

from __future__ import annotations

from lgtmaybe_bench.long_horizon_v4 import clean_medium, large, medium, small, xlarge

CASES = (small.CASE, medium.CASE, large.CASE, xlarge.CASE, clean_medium.CASE)
