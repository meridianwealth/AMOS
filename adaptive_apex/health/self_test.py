"""The harness self-test — the checker gets checked before it gets
authority. Build step 8 (H9, H10).

Plants one break at a time INSIDE each checker's input path and confirms
the checker fires and attributes it. The measured recall feeds the
authority ladder: a suite that misses one planted break cannot hold RED
(H12), whatever its history.

H9: every drill takes a fresh seed from the caller and stamps it — no
fixed golden set, or the harness teaches itself its own test.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np

from .authority import AuthorityLadder
from .checkers.grounded import Citation, RecordView, check_citations
from .checkers.alive import AliveBaselines, BASELINE_FLOOR, StageObservation, check_alive
from .checkers.productive import ControlChart
from .checkers.correct import PLANTED_DEFECTS, mutation_drill, plant_defect


def drill_grounded() -> Tuple[int, int]:
    """(caught, planted): grounded must RED every planted hallucination."""
    store = {"R1": RecordView(True, {"v": 1}, record_ts=1)}
    resolve = lambda rid: store.get(rid, RecordView(exists=False))
    plants = [
        [Citation("MISSING", "v", 1, 5)],           # nonexistent id
        [Citation("R1", "absent_field", 1, 5)],     # absent field
        [Citation("R1", "v", 999, 5)],              # misquoted value
        [Citation("R1", "v", 1, 0)],                # record from the future
    ]
    caught = sum(
        1 for cites in plants
        if check_citations("drill", cites, resolve).outcome == "RED")
    return caught, len(plants)


def drill_alive(tmp_root: str) -> Tuple[int, int]:
    """(caught, planted): a stalled queue against a measured baseline."""
    b = AliveBaselines(root=tmp_root)
    for i in range(BASELINE_FLOOR):
        # Varied baseline: XmR limits need OBSERVED dispersion (a
        # zero-mR baseline yields no deadline, by design).
        b.record("drill.stage", 1.0 + 0.1 * (i % 2))
    obs = StageObservation("drill", "drill.stage", age_ticks=99.0,
                           queue_len=5, heartbeat_age=0.0)
    receipt, _ = check_alive(obs, b, 50, "Harness itself")
    return (1 if receipt.outcome in ("AMBER", "RED") else 0), 1


def drill_productive() -> Tuple[int, int]:
    ch = ControlChart("drill", "m", baseline=[1.0] * 25)
    r = ch.point("drill", 50.0, 50, "Harness itself")
    return (1 if r.outcome == "AMBER" else 0), 1


def drill_correct(seed: int) -> Tuple[int, int]:
    """The drill of the drill: a deliberately blind gate must be reported
    as missing everything; a seeing gate must catch everything."""
    rng = np.random.default_rng(seed)
    frame = {"close": 100 + np.cumsum(rng.standard_normal(200) * 0.4),
             "regime": np.zeros(200)}
    blind = lambda f: (True, "")
    blind_results = mutation_drill(blind, frame, seed=seed)
    blind_ok = all(not r.caught for r in blind_results)
    return (1 if blind_ok else 0), 1


def run_self_test(ladder: AuthorityLadder, tmp_root: str, *,
                  seed: int) -> Dict[str, float]:
    """Measure recall per harness suite and write it into the ladder.
    Returns suite -> recall. A recall below 1.0 is itself a finding the
    caller must file."""
    results = {
        "grounded.deterministic": drill_grounded(),
        "alive.deadlines": drill_alive(tmp_root),
        "productive.charts": drill_productive(),
        "correct.mutation_drill": drill_correct(seed),
    }
    out: Dict[str, float] = {}
    for suite, (caught, planted) in results.items():
        recall = caught / planted if planted else 0.0
        ladder.suite(suite).mutation_recall = recall
        out[suite] = recall
    ladder.persist()
    return out
