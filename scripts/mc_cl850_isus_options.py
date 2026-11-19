"""F03 / R-CL850-1 STEP 4 of four: the replay pre-registered in
`research/data/R-CL850/step4_preregistration.md` (committed 7029105a, before
this script existed).

The forward pool is replayed through the CL-847 hold (an ADMITTED strategy is
held when any instrument's screening status does not allow testing), under
options A (ratify ISUS PASS), B (ratify NEEDS_LOOKTHROUGH) and C (status quo).
The worlds are W1 (the live register), W2 (plus CL-844's prepared quarantine,
SIMULATED only) and W3 (a fresh register, screened in a temp dir, with and without
A's code half).

Read-only on the live stores. No clock, no randomness: no seed.

    py -3.14 scripts/mc_cl850_isus_options.py --root <live tree> > OUT.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.compliance import instrument_screening as ins  # noqa: E402
from adaptive_apex.governance import jsonl_rows  # noqa: E402
from adaptive_apex.research import screening_stage as ss  # noqa: E402
from adaptive_apex.testing import forward_holds as fh  # noqa: E402

R24 = "R-CL850-1 step 4, prereg 7029105a"
ON = "2026-11-19"
QUARANTINE = ("AMGN", "DE", "HON", "TTE", "SHEL")


def _rat(inst, verdict, why):
    return {"instrument": inst, "verdict": verdict, "basis": why,
            "screened_on": ON, "equivalent": None, "kind": "ratification"}


OPTIONS = {"A": [_rat("ISUS", "PASS", "option A")],
           "B": [_rat("ISUS", "NEEDS_LOOKTHROUGH", "option B")],
           "C": []}


def _members(row):
    got = [str(m) for m in (row.get("instruments") or []) if m]
    one = str(row.get("instrument") or "")
    return got or ([one] if one else [])


def _status(sym, uni, register):
    spec = uni.get(sym, {})
    return ss.resolve(sym, spec, register=register,
                      research_only=spec.get("_class") == "research_only")


def _held(pool, uni, register):
    out = []
    for r in pool:
        for m in _members(r):
            if not _status(m, uni, register).testing_allowed:
                out.append(str(r.get("strategy_id")))
                break
    return sorted(out)


def _contradictions(uni, register):
    from adaptive_apex.compliance.eligibility_registry import (
        build_default_registry)
    out = []
    for rec in build_default_registry()._records.values():
        a = rec.asset_id
        sym = next((k for k in (a, f"{a}.CC") if k in uni), a)
        s = _status(sym, uni, register)
        est = rec.status.value
        if (est in ("APPROVED", "CONDITIONAL") and not s.testing_allowed) or \
                (est in ("REJECTED", "BLOCK_NEW") and s.status == ss.PASS):
            out.append([a, rec.venue, est, s.status])
    return sorted(out)


def _quarantine_rows(uni):
    rows = []
    for base in QUARANTINE:
        sym = next((k for k in uni if k.split(".")[0] == base), base)
        rows.append(_rat(sym, "NEEDS_LOOKTHROUGH", "CL-844 prepared, simulated"))
    return rows


def _w3():
    res = {}
    for label, code_half in (("with_code_half", True), ("without", False)):
        saved_c = dict(ins.CERTIFIED)
        saved_f = dict(ins.STRUCTURAL_FAILS)
        try:
            if code_half:
                ins.CERTIFIED["ISUS"] = ins.CERTIFIED["ISDU"]
                ins.STRUCTURAL_FAILS.pop("ISUS", None)
            with tempfile.TemporaryDirectory() as d:
                p = os.path.join(d, "reg.jsonl")
                res[label] = {k: ins.screen(p, k, screened_on=ON).verdict
                              for k in ("ISUS", "ISDU")}
        finally:
            ins.CERTIFIED.clear(); ins.CERTIFIED.update(saved_c)
            ins.STRUCTURAL_FAILS.clear(); ins.STRUCTURAL_FAILS.update(saved_f)
    return res


def run(root):
    rows = jsonl_rows.rows(os.path.join(root, ss.REGISTER))
    pool = jsonl_rows.rows(os.path.join(root, "data", "tester",
                                        "registry.jsonl"))
    uni = fh._universe(root)
    quar = _quarantine_rows(uni)
    quar_syms = sorted(r["instrument"] for r in quar)
    on_quar = sorted(str(r.get("strategy_id")) for r in pool
                     if any(m.split(".")[0] in QUARANTINE for m in _members(r)))
    out = {"r24": R24, "pool": len(pool), "register_rows": len(rows),
           "quarantine_symbols": quar_syms, "pool_on_quarantine": on_quar,
           "W1": {}, "W2": {}}
    for k, extra in OPTIONS.items():
        r1 = ins.fold(rows + extra)
        r2 = ins.fold(rows + extra + quar)
        out["W1"][k] = {"held": _held(pool, uni, r1),
                        "contradictions": _contradictions(uni, r1)}
        out["W2"][k] = {"held": _held(pool, uni, r2)}
    out["W3"] = _w3()
    w1, w2, isus = out["W1"], out["W2"], ["BH-ISUS-001"]
    out["P1"] = (w1["A"]["held"] == [] and w1["B"]["held"] == isus
                 and w1["C"]["held"] == isus)
    out["P2"] = (w1["A"]["contradictions"] == []
                 and [c[0] for c in w1["B"]["contradictions"]] == ["ISUS"]
                 and [c[0] for c in w1["C"]["contradictions"]] == ["ISUS"])
    out["P3"] = (w2["A"]["held"] == on_quar and "BH-ISUS-001" not in w2["A"]["held"]
                 and w2["B"]["held"] == sorted(set(on_quar) | set(isus))
                 and w2["C"]["held"] == sorted(set(on_quar) | set(isus)))
    out["P4"] = (out["W3"]["with_code_half"] == {"ISUS": "PASS", "ISDU": "PASS"}
                 and out["W3"]["without"]["ISUS"] == "FAIL")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    a = ap.parse_args()
    # stdout only; the committed result is this output redirected to a file
    print(json.dumps(run(a.root), indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
