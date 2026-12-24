"""R-CL1651-1 no-floor variant gate (F283 / CL-1651, session A2): D1 as ruled (two-month floor)
against NF (opened at the first boundary with two returns), on the SAME worlds.

Pre-registered in research/R-CL1651-1-two-month-credit.md section 6 (commit 8af5ef0a), before this
script and before any run, as ledger addendum 2037 asks. It does not re-implement the world: it imports
the existing gate scripts/mc_r_cl1651_1_credit.py, refuses unless that file is blob 78446a39 (d2630195),
and runs its `run_world` twice per draw, CAP_BARS 42 (D1) and 2 (NF), on two Random objects with the
same seed advanced in lockstep.
  (n0) validity: equal strategy lists and identical pairs at age >= 42, every draw;
  (n1) NF's E_common <= D1's E_common (D1's unopened pairs read 0), every world, every seed;
  (n2) NF's R >= D1's R, every world, every seed;
  (n3) NF's B <= +0.5 bp/day, every world, every seed.
  NF REPLACES THE FLOOR iff n0..n3 all hold; no tie allowance.
  RED --plant-raw-early: NF's credit on pairs at age < 42 is the raw mean (M1); (n1) must fail on at
  least one seed.

Reading stated here: the blob pin hashes the file's bytes with CRLF read as LF (what git stores for a
text file), so a CRLF checkout of the same commit passes and any edit refuses.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import pathlib
import random
import statistics as st
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

BASE_GATE = HERE / "scripts" / "mc_r_cl1651_1_credit.py"
BASE_BLOB = "78446a39b876e21eb41bc9cbb85d2c7d26dc1e44"

R24 = {
    "red": ["--plant-raw-early: NF's credit on pairs younger than 42 bars is the raw mean; (n1) must fail"],
    "green": ["healthy: n0 (validity), n1, n2, n3 decide; NF replaces the floor only if all hold"],
    "same_path": "mc_r_cl1651_1_credit.run_world (blob 78446a39) over capped_credit.credit",
    "seeds": {"fixed": [1651, 2026], "fresh": "the run day as YYYYMMDD"},
}

FLOOR_BARS = 42
NF_BARS = 2


def _blob(data: bytes) -> str:
    data = data.replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def load_base():
    got = _blob(BASE_GATE.read_bytes())
    if got != BASE_BLOB:
        raise SystemExit(f"REFUSED: {BASE_GATE.name} is blob {got}, section 6 pins {BASE_BLOB}")
    spec = importlib.util.spec_from_file_location("mc_r_cl1651_1_credit", BASE_GATE)
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    return g


class _RawEarly:
    """The RED plant: D1's credit below FLOOR_BARS returns is the raw mean (weight 1)."""

    def __init__(self, cc):
        self._cc = cc

    def __getattr__(self, name):
        return getattr(self._cc, name)

    def credit(self, xs, q, rule="D1", **kw):
        c = self._cc.credit(xs, q, rule, **kw)
        if rule == "D1" and c is not None and len(xs) < FLOOR_BARS:
            return self._cc.credit(xs, q, "M1", **kw)
        return c


def _one(g, rng, H, rho, cap, plant):
    seen = []
    orig_s, orig_cc, orig_cap = g.strategies, g.cc, g.CAP_BARS

    def capture(r, h, p):
        s = orig_s(r, h, p)
        seen.append(s)
        return s

    try:
        g.strategies = capture
        g.CAP_BARS = cap
        if plant:
            g.cc = _RawEarly(orig_cc)
        pairs, R, _K = g.run_world(rng, H, rho, False)
    finally:
        g.strategies, g.cc, g.CAP_BARS = orig_s, orig_cc, orig_cap
    return seen[0], pairs["D1"], R["D1"]


def _rmse_bp(d):
    return round(1e4 * math.sqrt(st.fmean([x * x for x in d])), 4) if d else None


def _mean_bp(d):
    return round(1e4 * st.fmean(d), 4) if d else None


def run_seed(g, seed, plant):
    ra, rb = random.Random(seed), random.Random(seed)
    out = {}
    valid = True
    for wname, (H, rho) in g.WORLDS.items():
        d_common, n_common, nf_all, early_nf, early_d1 = [], [], [], [], []
        Rd, Rn = [], []
        y1_d1, y1_nf = 0, 0
        for rep in range(g.REPS):
            sa, pa, Ra = _one(g, ra, H, rho, FLOOR_BARS, False)
            sb, pb, Rb = _one(g, rb, H, rho, NF_BARS, plant)
            if sa != sb:
                valid = False
            age = lambda bi, si: g.BOUNDARIES[bi] - sb[si][1]  # noqa: E731
            d1 = {(bi, si): (c, t) for c, t, bi, si in pa}
            nf = {(bi, si): (c, t) for c, t, bi, si in pb}
            if len(d1) != len(pa) or len(nf) != len(pb):
                valid = False
            for k, v in d1.items():
                if age(*k) < FLOOR_BARS or nf.get(k) != v:
                    valid = False
            for k, v in nf.items():
                if age(*k) >= FLOOR_BARS and d1.get(k) != v:
                    valid = False
            for c, t, bi, si in pb:
                dc = d1.get((bi, si), (0.0, t))[0]
                n_common.append(c - t)
                d_common.append(dc - t)
                nf_all.append(c - t)
                if age(bi, si) < FLOOR_BARS:
                    early_nf.append(c - t)
                    early_d1.append(0.0 - t)
            Rd += Ra
            Rn += Rb
            y1_d1 += len({si for _c, _t, bi, si in pa if g.BOUNDARIES[bi] <= g.Q})
            y1_nf += len({si for _c, _t, bi, si in pb if g.BOUNDARIES[bi] <= g.Q})
        out[wname] = {
            "D1": {"E_common_bp": _rmse_bp(d_common), "R": round(st.fmean(Rd), 4),
                   "credited_y1_per_world": round(y1_d1 / g.REPS, 1)},
            "NF": {"E_common_bp": _rmse_bp(n_common), "R": round(st.fmean(Rn), 4),
                   "B_bp": _mean_bp(nf_all), "credited_y1_per_world": round(y1_nf / g.REPS, 1)},
            "early_pairs": {"n": len(early_nf), "NF_E_bp": _rmse_bp(early_nf), "NF_B_bp": _mean_bp(early_nf),
                            "D1_zero_E_bp": _rmse_bp(early_d1), "D1_zero_B_bp": _mean_bp(early_d1)},
            "common_pairs": len(n_common),
        }
    return out, valid


def criteria(per, valid, bound):
    n1, n2, n3 = {}, {}, {}
    for s, ws in per.items():
        n1[s] = all(w["NF"]["E_common_bp"] <= w["D1"]["E_common_bp"] for w in ws.values())
        n2[s] = all(w["NF"]["R"] >= w["D1"]["R"] for w in ws.values())
        n3[s] = all(w["NF"]["B_bp"] <= bound for w in ws.values())
    allv = lambda d: all(d.values())  # noqa: E731
    n0 = all(valid.values())
    if not n0:
        verdict = "INVALID"
    elif allv(n1) and allv(n2) and allv(n3):
        verdict = "NF REPLACES THE FLOOR"
    else:
        verdict = "D1 AS RULED STANDS"
    return {"n0_valid": valid, "n1_every_seed": allv(n1), "n1": n1, "n2_every_seed": allv(n2), "n2": n2,
            "n3_every_seed": allv(n3), "n3": n3, "verdict": verdict}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, required=True)
    ap.add_argument("--plant-raw-early", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    g = load_base()
    seeds = R24["seeds"]["fixed"] + [a.fresh]
    per, valid = {}, {}
    for s in seeds:
        per[str(s)], valid[str(s)] = run_seed(g, s, a.plant_raw_early)
    crit = criteria(per, valid, g.BOUND_BP)
    if crit["verdict"] == "INVALID":
        outcome = "INVALID"
    elif a.plant_raw_early:
        outcome = "RED-AS-EXPECTED" if not crit["n1_every_seed"] else "RED-NOT-CAUGHT"
    else:
        outcome = "PASS"
    rec = {"gate": "mc_r_cl1651_1_nofloor", "outcome": outcome, "criteria": crit, "per_seed": per,
           "base_gate_blob": BASE_BLOB, "r24": R24, "plant_raw_early": a.plant_raw_early}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1) + "\n", a.out)
    print(json.dumps({"outcome": outcome, "criteria": crit}, indent=1))
    return 0 if outcome in ("PASS", "RED-AS-EXPECTED") else 1


if __name__ == "__main__":
    sys.exit(main())
