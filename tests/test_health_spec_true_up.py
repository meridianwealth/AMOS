"""I28 HC-SPEC-TRUE-UP — the v10 master names every surface the nightly
asks about, and CLAUDE.md points at the benchmark and the freeze board.

The pin outlives the true-up: a new HC question claimed in
detector_changes.py without an entry in the master's dated closure
section fails here, so the master cannot drift behind the code again
without the suite saying so.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from adaptive_apex.health.detector_changes import CHANGES

REPO = Path(__file__).resolve().parents[1]
SECTION = "health_visibility_closure_2026_10_02_03"


def _master() -> dict:
    return yaml.safe_load((REPO / "amos_health_checker_v10.yaml").read_text(encoding="utf-8"))


def test_the_master_carries_the_dated_closure_section_and_build_order_is_untouched():
    spec = _master()
    assert SECTION in spec and len(spec[SECTION]) >= 17
    assert len(spec["build_order"]) == 35          # the hash-tied list did not move


def test_every_claimed_hc_question_is_named_in_the_master():
    text = "\n".join(_master()[SECTION])
    missing = []
    for reg in CHANGES:
        for q in reg.questions:
            # a question family is named by its prefix (HC.doors.* etc.) or in full
            stem = q if q.count(".") < 2 else ".".join(q.split(".")[:2]) + ".*"
            if q not in text and stem not in text:
                missing.append(q)
    assert missing == [], f"HC questions the nightly asks and the master does not name: {missing}"


def test_claude_md_points_at_the_benchmark_and_the_freeze_board():
    md = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    assert "scripts/run_health_benchmark.py" in md and "adaptive_apex/health/freeze_board.py" in md
    assert re.search(r"Would the health checker catch the NEXT fault", md)
    assert "Is anything FROZEN right now" in md
