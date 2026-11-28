r"""CL-832 / cl730 ruling, STEP 1: break-test each option ALONE on the gate's own worlds (session A6, 2026-11-18).

    py -3.14 research/measure_cl730_options.py [--worlds 300] [--seeds 730 731]

Drives `scripts/mc_cl730_one_hand._world` UNCHANGED, with three writers:
  shipped     assignments.hand as built (0d9e3b85)
  plant       the gate's own plant: assignments.busy_hands -> [] (no one-hand read)
  red_blind   a MUTANT the gate does not carry: the writer ignores a hand whose close came back red, so it
              hands a THIRD cluster to a session a red close re-busied (G3 makes it busy, and the writer is
              still owed the refusal)
and reads, per writer, what each option would grade:
  W1        the pre-registered W1: sessions holding >1 busy hand, counted after EVERY act (the gate today)
  W1_hand   the reported decomposition: W1 states with no red-closed hand among the busy ones (option O2)
  W1_act    NEW: a hand WRITTEN by assignments.hand after which its session holds >1 busy hand (option O2')
No clock is read; a world is determined by (seed, index), as in the gate.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for p in (REPO, REPO / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import mc_cl730_one_hand as G                                   # noqa: E402
from adaptive_apex.governance import assignments as AS          # noqa: E402
from adaptive_apex.governance import dispatcher as D            # noqa: E402


def run(writer: str, worlds: int, seeds) -> dict:
    real_hand, real_busy = AS.hand, AS.busy_hands
    real_hb, real_dbusy = D.hand_busy, D.busy_hands
    tally = {"W1": 0, "W1_hand": 0, "W1_act": 0, "W1_nonred": 0, "hands_written": 0}
    in_hand = [False]

    def dbusy(session, state, jobs):
        out = real_dbusy(session, state, jobs)
        if writer == "F3" and any("came back" in w for _, w in out):
            # F3 (step 4a): a red verdict ALSO re-busies the session's other open hands
            extra = [(h[-1].key, " (F3: re-busied by a sibling's red close)") for h in state.values()
                     if h and h[-1].state == "OPEN" and h[-1].session == session
                     and h[-1].key not in {k for k, _ in out}]
            out = out + extra
        if not in_hand[0] and sum(1 for _, w in out if "came back" not in w) > 1:
            tally["W1_nonred"] += 1                      # O5: >1 non-red busy hand, read outside the writer
        return out

    def hb(a, hist, jobs):
        why = real_hb(a, hist, jobs)
        if writer == "F2" and why and "came back" in why:
            return None                                  # F2 (step 4a): a red verdict read as passing
        return why

    def hand(c, s, *a, root=None, jobs=None, **k):
        in_hand[0] = True
        try:
            out = real_hand(c, s, *a, root=root, jobs=jobs, **k)
        finally:
            in_hand[0] = False
        tally["hands_written"] += 1
        if len(D.busy_hands(s, AS.load(root), jobs or {})) > 1:
            tally["W1_act"] += 1
        return out

    if writer == "red_blind":
        AS.busy_hands = lambda *a, **k: [h for h in real_busy(*a, **k) if "came back" not in h[1]]
    AS.hand = hand
    D.busy_hands, D.hand_busy = dbusy, hb
    try:
        for seed in seeds:
            for i in range(worlds):
                with tempfile.TemporaryDirectory(prefix="m730_") as td:
                    try:
                        w = G._world(seed, i, Path(td), plant=(writer == "plant"))
                    except AS.AssignmentRefused:
                        # a finish-path mutant can drive the gate's world into a state it cannot take (two
                        # closes for one hand): counted, named, never silent
                        tally["world_broke"] = tally.get("world_broke", 0) + 1
                        continue
                tally["W1"] += w["w1"]
                tally["W1_hand"] += w["w1_hand"]
    finally:
        AS.hand, AS.busy_hands = real_hand, real_busy
        D.busy_hands, D.hand_busy = real_dbusy, real_hb
    return tally


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seeds", type=int, nargs="+", default=[730, 731])
    a = ap.parse_args(argv)
    # STEP 4 (pre-registered 33ba4775): per seed, the three writers and the finish-path mutants F2, F3.
    # F1 (a passing verdict read as red) is not run: in these worlds a CLOSED verdict closes the hand in the
    # same act (AS.close), so no reading of a passing close is ever made - it has no reach here, stated.
    res = {seed: {w: run(w, a.worlds, [seed]) for w in ("shipped", "plant", "red_blind", "F2", "F3")}
           for seed in a.seeds}
    print(json.dumps({"worlds": a.worlds, "by_seed": res}, indent=1))
    return 0


if __name__ == "__main__":                                      # pragma: no cover
    sys.exit(main())
