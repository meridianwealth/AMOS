"""MC V-gate for R-HC-VIS (health visibility: words, inlet, funnel).
Seed 20260916. Three arms, each with a planted defect that MUST be
caught; exit 1 on any violation."""
from __future__ import annotations

import json
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health import CHECKERS
from adaptive_apex.health.creation_funnel import (
    STARVE_JUDGED_FLOOR, STARVING, FLOWING, IDLE, measure_creation_funnel)
from adaptive_apex.health.full_assurance import words_and_percentages
from adaptive_apex.health.ledger import CheckReceipt
from adaptive_apex.health.receipt_findings import (
    AMBER_PERSISTENCE_DAYS, mechanical_findings)
from adaptive_apex.health.watcher import creation_starving, funnel_snapshot

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "internal plants: 1 RED (plant seen) line(s) on the gate's own run"
    ],
    "green": [
        "the unplanted run over the gate's own worlds: exit 0 on seed fixed"
    ],
    "same_path": "the gate's own worlds under the as-built rule (green) and the planted rule (red)",
    "seeds": {
        "fixed": [
            20260916
        ],
        "fresh": "takes no --seed: fixed only (stated)"
    },
    "derived_by": "tools/r24_run_gates.py --declare, 2026-10-03, measured not declared"
}

SEED = 20260916
BAND = {"RED": 0, "ERROR": 0, "AMBER": 1, "GREEN": 2}
WORD = {0: "failing", 1: "watch", 2: "fine"}
MECH = [c for c in CHECKERS if c != "CAPABILITY"]


def _r(rng, checker, outcome, run_on, qid=None, no=None, detail=None):
    no = no or rng.randint(1, 50)
    qid = qid or f"Q{no}.{rng.choice('CAGP')}1"
    return CheckReceipt(run_on=run_on, checker=checker, component_no=no,
                        component_label=f"c{no}", question_id=qid,
                        outcome=outcome, seed=None, inputs_note="mc",
                        detail=detail or f"{qid} {outcome}")


def arm_words(rng, n=300):
    """Arm 1: words equal the worst NON-SKIPPED receipt's band, per
    checker; a checker with any real receipt is never 'not graded';
    adding the night's receipts never RAISES a grade that own-only had
    (own ⊂ combined can only lower or keep)."""
    fails = []
    for i in range(n):
        own = [_r(rng, "CAPABILITY", rng.choice(["GREEN", "AMBER"]),
                  "2026-09-17") for _ in range(rng.randint(0, 5))]
        night = [_r(rng, rng.choice(MECH),
                    rng.choice(["GREEN", "AMBER", "RED", "SKIPPED"]),
                    "2026-09-17") for _ in range(rng.randint(0, 40))]
        combined = words_and_percentages(night + own)["checker_words"]
        alone = words_and_percentages(own)["checker_words"]
        for c in CHECKERS:
            real = [r for r in night + own
                    if r.checker == c and r.outcome != "SKIPPED"]
            if real:
                want = WORD[min(BAND[r.outcome] for r in real)]
                if combined[c] != want:
                    fails.append(f"words#{i}: {c} {combined[c]} != {want}")
                if combined[c] == "not graded":
                    fails.append(f"words#{i}: {c} not graded with receipts")
            elif combined[c] != "not graded":
                fails.append(f"words#{i}: {c} graded with no receipt")
            rank = {"failing": 0, "watch": 1, "fine": 2, "not graded": 3}
            if rank[combined[c]] > rank[alone[c]]:
                fails.append(f"words#{i}: {c} raised {alone[c]} -> "
                             f"{combined[c]} by adding receipts")
    # planted: a RED must read failing, never watch
    planted = words_and_percentages([_r(rng, "CORRECT", "RED", "x"),
                                     _r(rng, "CORRECT", "GREEN", "x")])
    if planted["checker_words"]["CORRECT"] != "failing":
        fails.append("planted RED did not read failing")
    return fails


def arm_inlet(rng, n=300):
    """Arm 2: standing RED => exactly one finding id across reruns;
    AMBER files iff persisted >= AMBER_PERSISTENCE_DAYS distinct days;
    CAPABILITY never files here; identical stations collapse."""
    fails = []
    for i in range(n):
        days = [f"2026-09-{d:02d}" for d in range(10, 18)]
        qid = f"Q{rng.randint(1, 50)}.C1"
        history, ids = [], set()
        for d in days:
            night = [_r(rng, "CORRECT", "RED", d, qid=qid, no=34)]
            found, _ = mechanical_findings(night, history)
            ids.update(f.finding_id for f in found)
            history += night
        if len(ids) != 1:
            fails.append(f"inlet#{i}: standing RED produced {len(ids)} ids")
        # AMBER persistence, random streak length
        k = rng.randint(1, 6)
        st = f"c14.metric{rng.randint(0, 9)}"
        hist = [_r(rng, "PRODUCTIVE", "AMBER", days[j], qid="Q14.P1", no=14,
                   detail=f"{st}: 1 outside 3-sigma [0, 0.5]")
                for j in range(k - 1)]
        tonight = [_r(rng, "PRODUCTIVE", "AMBER", days[k - 1], qid="Q14.P1",
                      no=14, detail=f"{st}: 1 outside 3-sigma [0, 0.5]")]
        found, tally = mechanical_findings(tonight, hist)
        want = 1 if k >= AMBER_PERSISTENCE_DAYS else 0
        if len(found) != want:
            fails.append(f"inlet#{i}: AMBER streak {k} filed {len(found)}")
        # station collapse: same station under m components => 1 condition
        m = rng.randint(2, 5)
        group = [_r(rng, "PRODUCTIVE", "AMBER", days[-1], qid=f"Q{c}.P1",
                    no=c, detail=f"c{c:02d}.telemetry_rows: 9 outside 3-sigma")
                 for c in rng.sample(range(1, 50), m)]
        _, tally = mechanical_findings(group, [])
        if tally["conditions"] != 1:
            fails.append(f"inlet#{i}: {m} components -> "
                         f"{tally['conditions']} conditions")
    # planted: CAPABILITY RED must NOT file through this path
    found, _ = mechanical_findings(
        [_r(rng, "CAPABILITY", "RED", "2026-09-17", qid="CAP.G8", no=50)], [])
    if found:
        fails.append("planted CAPABILITY RED filed through the mechanical path")
    return fails


def _estate(root, passes_days, fail_days):
    os.makedirs(os.path.join(root, "data/loop_state"), exist_ok=True)
    with open(os.path.join(root, "data/loop_state/bg_passes.jsonl"), "w",
              encoding="utf-8") as fh:
        for i, d in enumerate(passes_days):
            fh.write(json.dumps({"strategy_id": f"P{i}", "run_on": d,
                                 "g1_state": "PASSED"}) + "\n")
    with open(os.path.join(root, "data/loop_state/bg_failures.jsonl"), "w",
              encoding="utf-8") as fh:
        for i, d in enumerate(fail_days):
            fh.write(json.dumps({"strategy_id": f"F{i}", "run_on": d,
                                 "g1_state": "FAILED",
                                 "g1_doors": {"cost_speed_limit": "FAILED"}})
                     + "\n")


def arm_funnel(rng, n=300):
    """Arm 3: rule fires iff (no pass in window AND judged >= floor);
    a pass inside the window silences; idle waits; absent store => None."""
    fails = []
    today = "2026-09-17"
    for i in range(n):
        root = tempfile.mkdtemp(prefix="mc-hc-")
        p_days = [f"2026-09-{rng.randint(1, 17):02d}"
                  for _ in range(rng.randint(0, 3))]
        f_days = [f"2026-09-{rng.randint(1, 17):02d}"
                  for _ in range(rng.randint(0, 60))]
        _estate(root, p_days, f_days)
        m = measure_creation_funnel(root, today)
        in_win = lambda d: d >= "2026-09-11"
        p_in = sum(1 for d in p_days if in_win(d))
        j_in = p_in + sum(1 for d in f_days if in_win(d))
        want = (FLOWING if p_in else
                STARVING if j_in >= STARVE_JUDGED_FLOOR else IDLE)
        if m["state"] != want:
            fails.append(f"funnel#{i}: state {m['state']} != {want} "
                         f"(p_in={p_in}, j_in={j_in})")
        snap = funnel_snapshot(root)
        fired = creation_starving(snap) is not None
        # The watcher measures as of the DATA's newest day, so compare
        # against that day's window, not today's.
        data_day = max(p_days + f_days) if (p_days + f_days) else None
        if data_day:
            win = lambda d: d >= f"2026-09-{max(1, int(data_day[-2:]) - 6):02d}"
            pw = sum(1 for d in p_days if win(d))
            jw = pw + sum(1 for d in f_days if win(d))
            want_fire = (pw == 0 and jw >= STARVE_JUDGED_FLOOR)
            if fired != want_fire:
                fails.append(f"funnel#{i}: watcher fired={fired} "
                             f"want={want_fire} (pw={pw}, jw={jw})")
        elif fired:
            fails.append(f"funnel#{i}: watcher fired on an empty estate")
    # planted negative controls
    root = tempfile.mkdtemp(prefix="mc-hc-")
    _estate(root, ["2026-09-16"], ["2026-09-15"] * 40)
    if measure_creation_funnel(root, today)["state"] != FLOWING:
        fails.append("planted pass inside window did not silence")
    root = tempfile.mkdtemp(prefix="mc-hc-")
    _estate(root, [], ["2026-09-15"] * 40)
    os.remove(os.path.join(root, "data/loop_state/bg_passes.jsonl"))
    if measure_creation_funnel(root, today) is not None:
        fails.append("planted dead passes ledger read as a number")
    return fails


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    rng = random.Random(SEED)
    fails = arm_words(rng) + arm_inlet(rng) + arm_funnel(rng)
    if fails:
        print(f"MC HEALTH-VISIBILITY RED — {len(fails)} violation(s)")
        for f in fails[:20]:
            print("  ", f)
        return 1
    print("MC HEALTH-VISIBILITY GREEN — seed 20260916: words 300 populations "
          "+ planted RED; inlet 300 (standing RED one id, AMBER persistence, "
          "station collapse) + planted CAPABILITY; funnel 300 estates + "
          "planted pass-in-window + planted dead ledger")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
