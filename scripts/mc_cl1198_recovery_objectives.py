"""CL-1198 (F104) gate: the recovery-objectives table, scored against the pre-registration in
`research/R-CL1198-rpo-rto-four-steps.md` section 4 (C1-C8). Deterministic: no random draws.

    py -3.14 scripts/mc_cl1198_recovery_objectives.py [LIVE_TREE]

LIVE_TREE defaults to C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod. Exit 0 when every criterion
passes, 1 otherwise. Read-only.
"""
from __future__ import annotations

import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.governance import recovery_objectives as RO  # noqa: E402

LIVE = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
H = 3600.0
T0 = 1_790_000_000.0


def rec(gaps_h, ok=None, drill=None):
    """A synthetic record: first row at T0, each next row after the given gap (hours)."""
    rows, t = [], T0
    for i in range(len(gaps_h) + 1):
        if i:
            t += gaps_h[i - 1] * H
        r = {"kind": "run", "stamp": f"s{i:02d}", "epoch": t,
             "copy_ok": True if ok is None else ok[i]}
        rows.append(r)
    if drill:
        for i, k, v in drill:
            rows[i][k] = v
    return rows


def states(out, key):
    return {g["group"]: g[key] for g in out["groups"]}


def main(live: str) -> int:
    res = {}
    path = os.path.join(live, RO.RECORD_REL)
    raw = open(path, "rb").read()
    rows = RO.load_rows(path)
    now = max(r["epoch"] for r in rows)
    print(f"real record {path}: {len(rows)} rows, sha256 {hashlib.sha256(raw).hexdigest()}, now {now:.0f}")
    real = RO.assess(rows, now)
    print(RO.render(real))
    res["C1"] = all(v == "MET" for v in states(real, "now_state").values()) and \
        all(v == "MET" for v in states(real, "worst_state").values())

    nine = [24.0] * 9
    p2 = RO.assess(rec(nine[:4] + [30.0] + nine[5:]), T0 + 9 * 24 * H + 6 * H)
    res["C2"] = all(v == "EXCEEDED" for v in states(p2, "worst_state").values()) and \
        all(abs(g["worst_hours"] - 30.0) < 1e-9 for g in p2["groups"])

    r3 = rec(nine)
    p3 = RO.assess(r3, r3[-1]["epoch"] + 27 * H)
    res["C3"] = all(v == "EXCEEDED" for v in states(p3, "now_state").values())

    r4 = rec(nine)
    p4 = RO.assess(r4, r4[-1]["epoch"] + 6 * H)
    res["C4"] = all(v == "MET" for v in states(p4, "now_state").values()) and \
        all(v == "MET" for v in states(p4, "worst_state").values())

    ok5 = [True] * 10
    ok5[5] = False
    p5 = RO.assess(rec(nine, ok=ok5), T0 + 9 * 24 * H + H)
    res["C5"] = all(v == "EXCEEDED" for v in states(p5, "worst_state").values()) and \
        all(abs(g["worst_hours"] - 48.0) < 1e-9 for g in p5["groups"])

    r6 = rec(nine, drill=[(2, "drill_s", 13.74), (6, "store_drill_s", 12.54), (8, "drill_s", 36.41)])
    p6 = RO.assess(r6, r6[-1]["epoch"] + H)
    numeric_rto = [k for g in p6["groups"] for k, v in g.items()
                   if "rto" in k.lower() and isinstance(v, (int, float)) and "lower_bound" not in k]
    res["C6"] = (all(v == "UNMEASURED" for v in states(p6, "rto_state").values())
                 and all(g["rto_lower_bound_s"] == 36.41 and g["rto_lower_bound_from"].startswith("s08")
                         for g in p6["groups"])
                 and not numeric_rto)

    hl = real.get("host_loss") or {}
    res["C7"] = hl.get("state") == "UNBOUNDED" and "863" in str(hl.get("cite", "")) and \
        "UNBOUNDED" in RO.render(real) and "863" in RO.render(real)

    census = ["data/tester/t1_state.jsonl", "data/aux/zz_cl1198_unclassified_probe.bin"]
    from adaptive_apex.governance.live_stores import classify, U
    probe_u = classify(census[1]) == U
    p8 = RO.assess(r4, r4[-1]["epoch"] + H, census=census)
    in_group = any(census[1] in g.get("paths", []) for g in p8["groups"])
    res["C8"] = probe_u and (p8.get("unclassified") or {}).get("files") == 1 and not in_group and \
        all(U not in g["classes"] for g in p8["groups"])

    print()
    for k in sorted(res):
        print(f"{k} {'PASS' if res[k] else 'FAIL'}")
    return 0 if all(res.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else LIVE))
