"""MC gate for C5 (charter build order, 2026-09-19): the per-crew probe
fold. Random receipt worlds — components, lenses, outcomes, days — and four
invariants that must hold in every world:

  I1  a RED (or ERROR) on any component of a crew on the graded day gives
      that crew's lens the state `dn` — a green tick cannot outlive a red
      state (B-013's severity note, the reason this build exists);
  I2  a lens whose receipts for the crew are all SKIPPED is `ng`, never
      `ok`;
  I3  a receipt from an older run day never colours the graded day;
  I4  every component contributes to exactly one crew (the partition).

Plant: --plant-green-over-red folds with the MAXIMUM band instead of the
minimum; the gate must go RED on I1.

Usage: python scripts/mc_crew_probes.py [--worlds 300] [--seed 20260919]
       [--plant-green-over-red]
"""
from __future__ import annotations

import argparse
import random
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health import CHECKERS   # noqa: E402
from adaptive_apex.health.ledger import CheckReceipt
from adaptive_apex.health.question_bank import COMPONENTS
from adaptive_apex.reporting import crew_projection as cp

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant-green-over-red: exit 1 on seed 20261003"
    ],
    "green": [
        "the unplanted run over the gate's own worlds: exit 0 on seed 20261003"
    ],
    "same_path": "the gate's own worlds under the as-built rule (green) and the planted rule (red)",
    "seeds": {
        "fixed": [
            20260919
        ],
        "fresh": "--seed 20261003 run on 2026-10-03"
    },
    "derived_by": "tools/r24_run_gates.py --declare, 2026-10-03, measured not declared"
}

OUTCOMES = ("GREEN", "GREEN", "GREEN", "AMBER", "RED", "SKIPPED", "ERROR")
DAYS = ("2026-09-17", "2026-09-18", "2026-09-19")


def world(rng: random.Random):
    rs = []
    for _ in range(rng.randint(1, 260)):
        no = rng.choice(list(COMPONENTS))
        rs.append(CheckReceipt(run_on=rng.choice(DAYS), checker=rng.choice(CHECKERS),
                               component_no=no, component_label=COMPONENTS[no][0],
                               question_id=f"Q{rng.randint(1, 99)}",
                               outcome=rng.choice(OUTCOMES), seed=None,
                               inputs_note="mc", detail=f"mc detail {rng.randint(0, 9999)}"))
    return rs


def check(rs, fold):
    p = fold(rs)
    day = max(r.run_on for r in rs)
    assert p["day"] == day, "the graded day is not the newest run day"
    comps = cp.crew_components()
    assert sorted(sum(comps.values(), [])) == sorted(COMPONENTS), "I4 partition"
    for crew, nos in comps.items():
        todays = [r for r in rs if r.run_on == day and r.component_no in nos]
        rows = {x[0]: x[1] for x in p["crews"][crew]}
        for lens in CHECKERS:
            mine = [r for r in todays if r.checker == lens]
            if not mine:
                assert lens.lower() not in rows, f"{crew}/{lens}: a lens with no receipt is shown"
                continue
            graded = [r for r in mine if r.outcome != "SKIPPED"]
            state = rows[lens.lower()]
            if not graded:
                assert state == "ng", f"I2 {crew}/{lens}: skips alone read {state}"
            elif any(r.outcome in ("RED", "ERROR") for r in graded):
                assert state == "dn", f"I1 {crew}/{lens}: a RED reads {state}"
            elif any(r.outcome == "AMBER" for r in graded):
                assert state == "wa", f"{crew}/{lens}: an AMBER reads {state}"
            else:
                assert state == "ok", f"{crew}/{lens}: all GREEN reads {state}"
        # I3: an older-day RED with an all-green today must not colour today
        older = [r for r in rs if r.run_on != day and r.component_no in nos and r.outcome == "RED"]
        for r in older:
            lens = r.checker
            today_lens = [x for x in todays if x.checker == lens and x.outcome != "SKIPPED"]
            if today_lens and all(x.outcome == "GREEN" for x in today_lens):
                assert rows[lens.lower()] == "ok", f"I3 {crew}/{lens}: an older RED coloured today"


def planted_fold(rs):
    """The plant: the crew fold takes the BEST component instead of the worst."""
    from adaptive_apex.health.ledger import component_score
    p = cp.fold_probes(rs)
    day = p["day"]
    by = {}
    for r in rs:
        if r.run_on == day:
            by.setdefault(r.component_no, []).append(r)
    for crew, nos in cp.crew_components().items():
        for row in p["crews"][crew]:
            lens = row[0].upper()
            bands = []
            for no in nos:
                sc = component_score(by.get(no, []), graded_checkers=(lens,))
                b = sc["per_checker"].get(lens)
                if b is not None:
                    bands.append(b)
            if bands:
                best = max(bands)
                row[1] = "ok" if best >= 3 else ("wa" if best >= 1 else "dn")
    return p


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20260919)
    ap.add_argument("--plant-green-over-red", action="store_true")
    a = ap.parse_args(argv)
    rng = random.Random(a.seed)
    fold = planted_fold if a.plant_green_over_red else cp.fold_probes
    fails = 0
    for i in range(a.worlds):
        rs = world(rng)
        try:
            check(rs, fold)
        except AssertionError as ex:
            fails += 1
            if fails <= 5:
                print(f"world {i}: {ex}")
    label = "MC-CREW-PROBES"
    if fails:
        print(f"{label} RED — {fails} of {a.worlds} worlds broke an invariant (seed {a.seed})")
        return 1
    print(f"{label} GREEN — {a.worlds} worlds, seed {a.seed}: I1 red-wins, I2 skips-not-graded, I3 newest-day-only, I4 partition")
    return 0


if __name__ == "__main__":
    sys.exit(main())
