r"""R-CL1522-1 step 4: is the F70 gate's positional exactness (E1) a correct judge of its own worlds?

Pre-registration: research/R-CL1522-exactness-by-date.md section 5. This gate changes no check in the tree.
It loads scripts/mc_f70_data_acts.py at its pinned blob three times:

    E1   as it is (positional: zip(a.series, clean));
    E4   the candidate repair: each of the two positional `exact` expressions (part_s, part_s9)
         replaced by `_exact_e4`: by date over the bars served, and no bar up to the last served
         missing (these worlds plant no print from the other side);
    E3   the rejected alternative, for the record: by date, missing bars must equal the declared
         `dropped`.

Each substitution must hit exactly once, or the gate refuses. Arms, each in its own process:

    off_none       step off, nothing planted
    on_none        LOCATED_STEP on in-process (the switch is parked), nothing planted
    off_declared   step off; every APPLIED result loses one real bar 10 bars after its applied bar,
                   and declares it in `dropped`
    off_silent     step off; the same bar lost, undeclared

The claim under test (recommendation E0, section 4 of the note): the gate AS IT STANDS (E1) judges these
worlds correctly, because they plant no print from the other side, so its positional pairing gives the
same verdict as the by-date reading (E4) on every row. Criteria (both seeds):
  C1 off_none: E1 reads S1, S4, S6 and S9 True, and E4's exact equals E1's on every judged row.
  C2 off_declared: E1 reads S1 False (a declared loss of a real bar is caught as it stands).
  C3 off_silent: E1 reads S1 False (a silent loss is caught as it stands).
  C4 on_none: E4's exact equals E1's on every judged row, bars missing or not.
Reported only: E3 under each arm (predicted GREEN under off_declared: its blind spot); on_none's
invariants (RED wherever CL-1549 deletes a real bar) and its rows with a bar missing.

    py -3.14 scripts/mc_cl1522_exactness.py --seed 20270307 --out artifacts/mc_cl1522/run1.json
"""
from __future__ import annotations

import argparse
import dataclasses
import importlib.util
import json
import subprocess
import sys
import types
from pathlib import Path

R24 = {
    "red": ["off_declared: an application that loses a real bar and declares it; E1 must read S1 RED (C2)",
            "off_silent: an application that loses a real bar silently; E1 must read S1 RED (C3)"],
    "green": ["off_none: the shipped modules, step off; E1 must read S1, S4, S6, S9 GREEN and agree with E4 "
              "on every row (C1)"],
    "same_path": "the F70 gate at its pinned blob; only the two exactness expressions differ between E1, E3 and E4",
    "seeds": {"fixed": [], "fresh": "pre-registered: 20270307, 20270308"},
}

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
GATE = "scripts/mc_f70_data_acts.py"
PINS = {GATE: None, "adaptive_apex/series/split_adjust.py": None}   # filled from the pre-registration
ARMS = ("off_none", "on_none", "off_declared", "off_silent")
PLANT_OFFSET = 10

S_OLD = ("exact = max(abs(math.log(p / c)) for (_, p), c in\n"
         "                                        zip(a.series, clean)) < 1e-6")
S_NEW = "exact = _exact_e(a, dates, clean)"
S9_OLD = ("exact = max(abs(math.log(q / c0))\n"
          "                                            for q, c0 in zip(served, clean)) < 1e-6")
S9_NEW = "exact = _exact_e(a, dates[:cut], clean)"

HELPERS = '''
_MISSING = []

def _exact_e(a, dates, clean):
    """R-CL1522-1 candidate ({mode}): exactness by date over the bars served."""
    if not a.series:
        _MISSING.append(False)
        return False
    cd = dict(zip(dates, clean))
    served = [d for d, _ in a.series]
    have = set(served)
    missing = sorted(d for d in dates if d <= served[-1] and d not in have)
    _MISSING.append(bool(missing))
    if {mode!r} == "E4" and missing:
        return False
    if {mode!r} == "E3" and missing != sorted(x for r in a.readings for x in r.dropped):
        return False
    return max(abs(math.log(p / cd[d])) for d, p in a.series) < 1e-6
'''


def _blob(rel: str) -> str:
    return subprocess.run(["git", "hash-object", rel], capture_output=True, text=True, cwd=HERE).stdout.strip()


def _load(mode: str) -> types.ModuleType:
    src = (HERE / GATE).read_text(encoding="utf-8")
    if mode != "E1":
        for old, new in ((S_OLD, S_NEW), (S9_OLD, S9_NEW)):
            if src.count(old) != 1:
                raise SystemExit(f"REFUSED: substitution does not hit exactly once ({src.count(old)}): {old[:40]}")
            src = src.replace(old, new)
        anchor = "def part_s(seed: int) -> dict:"
        if src.count(anchor) != 1:
            raise SystemExit("REFUSED: part_s anchor not found once")
        src = src.replace(anchor, HELPERS.format(mode=mode) + "\n\n" + anchor)
    m = types.ModuleType(f"mc_f70_cl1522_{mode}")
    m.__file__ = str(HERE / GATE)
    sys.modules[m.__name__] = m
    exec(compile(src, str(HERE / GATE), "exec"), m.__dict__)
    return m


def _plant(sa, declared: bool) -> None:
    real = sa.adjust

    def planted(*aa, **kk):
        out = real(*aa, **kk)
        if not out.readings or out.readings[0].verdict != sa.APPLIED:
            return out
        r0 = out.readings[0]
        idx = [d for d, _ in out.series]
        if r0.bar not in idx:
            return out
        j = idx.index(r0.bar) + PLANT_OFFSET
        if j >= len(idx) - 1:
            return out
        lost = idx[j]
        out.series = [x for x in out.series if x[0] != lost]
        if declared:
            out.readings[0] = dataclasses.replace(r0, dropped=tuple(sorted(set(r0.dropped) | {lost})))
        return out
    sa.adjust = planted


def _arm(name: str, seed: int) -> dict:
    from adaptive_apex.series import split_adjust as sa
    from adaptive_apex.data_vendors import market_data as md
    md.NON_US_ADJUSTED_DEFAULT = False   # the F70 gate's own main() pin (CL-984 (c1), addendum 1542)
    sa.LOCATED_STEP = name == "on_none"
    if name in ("off_declared", "off_silent"):
        _plant(sa, declared=name == "off_declared")
    out = {"arm": name}
    rows = {}
    for mode in ("E1", "E4", "E3"):
        g = _load(mode)
        ps, p9 = g.part_s(seed), g.part_s9(seed)
        js, j9 = g.judge_s(ps), g.judge_s9(p9)
        out[mode] = {"S1": js["S1"], "S4": js["S4"], "S6": js["S6"], "S9": j9["S9"]}
        rows[mode] = ([r["exact"] for r in ps["rows"]], [r["exact"] for r in p9["rows"]])
        if mode == "E4":
            miss = list(g._MISSING)
        if mode == "E1":
            out["s1_scope_applied"] = js["_counts"]["raw_seen_applied"]
    e1 = rows["E1"][0] + rows["E1"][1]
    e4 = rows["E4"][0] + rows["E4"][1]
    e3 = rows["E3"][0] + rows["E3"][1]
    judged = [i for i, x in enumerate(e4) if x is not None]   # the helper ran once per judged row, in order
    if len(judged) != len(miss):
        raise SystemExit(f"REFUSED: {len(judged)} judged rows but {len(miss)} helper calls")
    flag = dict(zip(judged, miss))
    out["rows_judged"] = len(judged)
    out["rows_with_bar_missing"] = sum(miss)
    out["e4_ne_e1_rows"] = sum(e4[i] != e1[i] for i in judged)
    out["e4_ne_e1_rows_no_bar_missing"] = sum(e4[i] != e1[i] for i in judged if not flag[i])
    out["e4_ne_e3_rows"] = sum(e4[i] != e3[i] for i in judged)
    return out


def feasible_inputs(seed: int) -> int:
    """The decision times: S1's seen raw rows the shipped rule APPLIES, step off, nothing planted."""
    from adaptive_apex.series import split_adjust as sa
    from adaptive_apex.data_vendors import market_data as md
    md.NON_US_ADJUSTED_DEFAULT = False
    sa.LOCATED_STEP = False
    g = _load("E1")
    return int(g.judge_s(g.part_s(seed))["_counts"]["raw_seen_applied"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--arm", default=None, help="internal: one arm in this process")
    ap.add_argument("--feas", action="store_true", help="internal: the feasibility count")
    a = ap.parse_args(argv)
    if a.feas:
        print(feasible_inputs(a.seed))
        return 0
    if a.arm:
        print(json.dumps(_arm(a.arm, a.seed), default=str))
        return 0
    pins = json.loads((HERE / "research" / "cl1522" / "pins.json").read_text(encoding="utf-8"))
    seen = {rel: _blob(rel) for rel in pins}
    if seen != pins:
        print(f"REFUSED: a file under test is not at its pinned blob: {seen}")
        return 2
    from adaptive_apex.governance import prereg_feasibility as PF
    p = subprocess.run([sys.executable, __file__, "--seed", str(a.seed), "--feas"],
                       capture_output=True, text=True, cwd=HERE)
    n = int(p.stdout.strip().splitlines()[-1])
    feas = PF.require_inputs({k: PF.times_entry(n) for k in ("C1", "C2", "C3", "C4")})   # before scoring
    arms = {}
    for name in ARMS:   # each arm in its own process: no monkeypatch leaks between arms
        p = subprocess.run([sys.executable, __file__, "--seed", str(a.seed), "--arm", name],
                           capture_output=True, text=True, cwd=HERE)
        if p.returncode != 0:
            print(p.stderr[-3000:])
            return 2
        arms[name] = json.loads(p.stdout.strip().splitlines()[-1])
    on = arms["on_none"]
    c = {
        "C1": all(arms["off_none"]["E1"][k] for k in ("S1", "S4", "S6", "S9"))
              and arms["off_none"]["e4_ne_e1_rows"] == 0,
        "C2": arms["off_declared"]["E1"]["S1"] is False,
        "C3": arms["off_silent"]["E1"]["S1"] is False,
        "C4": on["e4_ne_e1_rows"] == 0,
    }
    rec = {"seed": a.seed, "arms": arms, "criteria": c, "feasibility": feas, "blobs": seen,
           "outcome": "GREEN" if all(c.values()) else "RED",
           "prereg": "research/R-CL1522-exactness-by-date.md section 5"}
    out = json.dumps(rec, indent=1, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        write_record(out, a.out)
    print(out)
    print(f"OUTCOME {rec['outcome']} (seed {a.seed}; S1 applied rows {n})")
    return 0 if rec["outcome"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
