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
    # F20 / CL-1213: a plant counts only while the healthy twin on the same path reads GREEN;
    # a check that reds on every input scores zero, as drill_architecture's do.
    twin = [Citation("R1", "v", 1, 5)]
    if check_citations("drill", twin, resolve).outcome != "GREEN":
        return 0, len(plants)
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
    # F20 / CL-1213: the healthy twin first, on the same baseline: a store inside its
    # measured spacing must read GREEN, or a check that ambers everything scores 1/1.
    twin = StageObservation("drill", "drill.stage", age_ticks=1.0,
                            queue_len=5, heartbeat_age=0.0)
    t_receipt, _ = check_alive(twin, b, 50, "Harness itself")
    if t_receipt.outcome != "GREEN":
        return 0, 1
    obs = StageObservation("drill", "drill.stage", age_ticks=99.0,
                           queue_len=5, heartbeat_age=0.0)
    receipt, _ = check_alive(obs, b, 50, "Harness itself")
    return (1 if receipt.outcome in ("AMBER", "RED") else 0), 1


def drill_productive() -> Tuple[int, int]:
    """(caught, planted): a point far outside a measured chart must AMBER, while a
    point at the baseline (the healthy twin, same chart) reads GREEN (F20 / CL-1213)."""
    ch = ControlChart("drill", "m", baseline=[1.0] * 25)
    if ch.point("drill", 1.0, 50, "Harness itself").outcome != "GREEN":
        return 0, 1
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
    blind_ok = bool(blind_results) and all(not r.caught for r in blind_results)
    # F20 / CL-1213: the docstring's second half was never run. The seeing control is an
    # oracle that passes the clean frame and refuses anything that differs from it, so the
    # drill must report every planted defect caught; a mutation drill that reports one
    # answer for every gate fails one of the two controls. Third control: a gate that
    # refuses the clean frame must be reported as such, never as a catch.
    keys = set(frame)

    def seeing(f):
        same = set(f) == keys and all(np.array_equal(f[k], frame[k]) for k in keys)
        return (True, "") if same else (False, "oracle")
    seeing_results = mutation_drill(seeing, frame, seed=seed)
    seeing_ok = (len(seeing_results) == len(PLANTED_DEFECTS)
                 and all(r.caught and r.attributed_station for r in seeing_results))
    refused = mutation_drill(lambda f: (False, "all"), frame, seed=seed)
    refuse_ok = [r.defect for r in refused] == ["CLEAN_FRAME_REFUSED"]
    return int(blind_ok) + int(seeing_ok) + int(refuse_ok), 3


def run_self_test(ladder: AuthorityLadder, tmp_root: str, *,
                  seed: int) -> Dict[str, float]:
    """Measure recall per harness suite and write it into the ladder.
    Returns suite -> recall. A recall below 1.0 is itself a finding the
    caller must file."""
    from .false_alarms import SUITE_OF_CHECKER as _SOC
    results = {
        "grounded.deterministic": drill_grounded(),
        "alive.deadlines": drill_alive(tmp_root),
        "productive.charts": drill_productive(),
        "correct.mutation_drill": drill_correct(seed),
        # R-CL114-1 option E, RATIFIED 2026-11-20 (ledger 6d451fde): drilled
        # and counted; barred from RED by authority.NOT_ELIGIBLE_FOR_RED.
        _SOC["ARCHITECTURE"]: drill_architecture(),
        _SOC["DOUBLE_LOOP"]: drill_double_loop(tmp_root),
    }
    out: Dict[str, float] = {}
    for suite, (caught, planted) in results.items():
        recall = caught / planted if planted else 0.0
        ladder.suite(suite).mutation_recall = recall
        out[suite] = recall
    ladder.persist()
    return out


# ---------------------------------------------------------------------------
# I59 P1 (F201 / CL-114, 2026-11-19): drills for the two checkers that file
# RED with no suite. BUILT SWITCHED OFF: `run_self_test` does not run them and
# `false_alarms.SUITE_OF_CHECKER` does not map them until R-CL114-1 is ruled,
# because a DOUBLE_LOOP suite opens a path for its RED to freeze the creation
# loop's spawn_and_judge (research/R-CL114-freeze-board-unread.md).
# *(Dated note, 2026-11-20, session A14: R-CL114-1 was RULED (E), ledger
# 6d451fde. `run_self_test` now runs both and SUITE_OF_CHECKER maps both;
# "BUILT SWITCHED OFF" above is history. The freeze path stays shut by
# authority.NOT_ELIGIBLE_FOR_RED until CL-914 is ruled.)* Each drill
# runs the SHIPPED check and counts a plant caught only while its healthy twin
# on the same path reads GREEN: a check that reds on everything scores zero.

def drill_architecture() -> Tuple[int, int]:
    """(caught, planted): lost history in an append-only text store must read
    RED; a pure append and a sanctioned strike with a dated note must not."""
    from .checkers.architecture import classify_text_change
    old = "a one\nb two\nc three\n"
    twins = [old + "d four\n",
             "a one\n~~b two~~ *(struck 2026-11-19: wrong)*\nc three\n"]
    plants = ["a one\nb TWO\nc three\n",       # a line rewritten
              "a one\nc three\n",               # a line deleted
              "a one\n"]                         # truncated
    if any(classify_text_change(old, t)[0] != "GREEN" for t in twins):
        return 0, len(plants)
    return sum(1 for p in plants if classify_text_change(old, p)[0] == "RED"), len(plants)


def drill_double_loop(tmp_root: str) -> Tuple[int, int]:
    """(caught, planted): the same whole question re-asked a day later, under
    the re-ask floor, must read H32.creation.forgets_correctly RED; the twin
    asks NEW questions on the same days and must read GREEN."""
    import json as _json
    import os as _os
    from .learning_health import analyze_creation_learning

    def world(name: str, reask: bool) -> str:
        root = _os.path.join(tmp_root, name)
        _os.makedirs(_os.path.join(root, "data", "trials"), exist_ok=True)
        rows = []
        for i in range(10):
            base = {"event": "REGISTERED", "family": "DRILL", "trial_type": "drill",
                    "instrument_bar_size": "DRILL-USD_1d"}
            rows.append(dict(base, date="2026-11-18", basis=f"q{i}"))
            rows.append(dict(base, date="2026-11-19",
                             basis=(f"q{i}" if reask else f"new{i}")))
        with open(_os.path.join(root, "data", "trials", "kc4_pool.jsonl"), "w",
                  encoding="utf-8") as fh:
            fh.write("\n".join(_json.dumps(r) for r in rows) + "\n")
        return root

    def word(root: str) -> str:
        rs, _ = analyze_creation_learning("2026-11-19", root=root)
        got = [r.outcome for r in rs if r.question_id == "H32.creation.forgets_correctly"]
        return got[0] if got else "ABSENT"

    if word(world("dl_twin", reask=False)) != "GREEN":
        return 0, 1
    return (1 if word(world("dl_plant", reask=True)) == "RED" else 0), 1
