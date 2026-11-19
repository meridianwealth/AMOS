"""CL-79 / ruling L05.a, step 1 of the four steps: break-test each option on
the stores. READ-ONLY: reads the creation loop's judged-row stores and prints.

Usage: py -3.14 research/data/R-CL79-L05a/step1_breaktest.py <live repo root>

Options for the +-1-step basis of the KC1/KC2 DIFFERENCE-scale arms:
  A  ABSENT stays (as built at addendum 589)
  B  INVARIANT: the arm never reads the ruled gate, so a step of the gate
     moves no verdict on it; reported as "unmoved", counted at its state
  C  the ratio step carried into native units: threshold +- 0.05 * |bh|
  D  an absolute step in the arm's own unit: threshold +- 0.05
  C' sign-blind multiplicative: value > (gate +- 0.05) * bh
"""
import json
import sys

DOORS = ("kc1_risk_gate", "kc2_return_floor")
STEP = 0.05          # DOOR_STEP's step for both KC doors (l_emitter)
GATE = {"kc1_risk_gate": 1.0, "kc2_return_floor": 0.5}   # KC1_GATE, KC2_FLOOR


def passes(cmp, v, t):
    return {">": v > t, ">=": v >= t, "<": v < t, "<=": v <= t}[cmp]


def rows(root):
    for fn in ("bg_failures.jsonl", "bg_passes.jsonl"):
        with open(f"{root}/data/loop_state/{fn}", encoding="utf-8",
                  errors="replace") as f:
            for line in f:
                line = line.strip().strip("\x00")
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except ValueError:
                    continue


def main(root):
    out = {d: {"declared": 0, "diff": 0, "state_replays": 0,
               "flip_C": 0, "flip_D": 0, "flip_Cprime": 0,
               "C_computable": 0, "gap_zero": 0} for d in DOORS}
    for r in rows(root):
        gv = r.get("g1_door_values") or {}
        for d in DOORS:
            dv = gv.get(d)
            if not dv or "comparison" not in dv:
                continue
            o = out[d]
            o["declared"] += 1
            if dv.get("scale") == "ratio" or dv.get("comparison") is None:
                continue
            v, t, cmp = dv.get("value"), dv.get("threshold"), dv["comparison"]
            if not isinstance(v, (int, float)) or not isinstance(t, (int, float)):
                continue
            o["diff"] += 1
            state_pass = dv.get("state") == "PASSED"
            o["state_replays"] += passes(cmp, v, t) == state_pass
            o["gap_zero"] += v == t
            # B: no flip by construction (the arm reads no gate).
            # C: native-unit step 0.05*|threshold| (only meaningful where the
            # threshold IS the comparator: KC1's arm; KC2's is a fixed 0.0).
            if t != 0.0:
                o["C_computable"] += 1
            s = STEP * abs(t)
            o["flip_C"] += (passes(cmp, v, t - s) != passes(cmp, v, t + s))
            o["flip_D"] += (passes(cmp, v, t - STEP) != passes(cmp, v, t + STEP))
            # C': the ratio arm's own inequality applied blind to the sign.
            bh = t if d == "kc1_risk_gate" else None
            if bh is not None:
                lo = passes(cmp, v, (GATE[d] - STEP) * bh)
                hi = passes(cmp, v, (GATE[d] + STEP) * bh)
                # with bh <= 0 a HIGHER gate gives a LOWER bar: looser and
                # tighter swap, which is the failure this option is tested for
                o["flip_Cprime"] += (lo != hi)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
