"""Re-derive the reviewer's qualification cases with the robust SZZ, and draw the fresh spot-check (F149 / CL-616,
Hussain's ruling in the dated note under ledger addendum 1162, step 5).

Reads the gate's real-case record (artifacts/cl616_robust_szz/real_<seed>.json) and the prior hand-checks
(artifacts/cl616_role_replays/reviewer_szz_cases_2026-11-11.json), applies `role_cases.robust_reviewer_set`, and
draws 8 of the ADMITTED ids with the seed pre-registered in research/R-CL616-robust-szz.md section 7 (61612).
No model is run and nothing is spent. The spot-check's result is Hussain's, recorded by a session afterwards.

Run: py -3.14 scripts/run_robust_szz_rederive.py --on 2026-11-12 [--gate-seed 6161]
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import role_cases as RC           # noqa: E402

SPOT_SEED = 61612            # pre-registered, research/R-CL616-robust-szz.md section 7
SPOT_N = 8


def rederive(real_rows, prior):
    cases = []
    for x in real_rows:
        r = dict(x["robust"])
        r["candidates"] = tuple(r.get("candidates") or ())
        r["excluded"] = tuple(r.get("excluded") or ())
        cases.append(RC.RobustCase(**r))
    hand = {cl: (v or {}).get("introducer") for cl, v in prior["hand_checks"].items()}
    return cases, RC.robust_reviewer_set(cases, hand)


def spot(derived):
    admitted = sorted(cl for cl, v in derived.items() if v["state"] == "ADMITTED")
    return random.Random(SPOT_SEED).sample(admitted, min(SPOT_N, len(admitted)))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", required=True, help="the run date, YYYY-MM-DD")
    ap.add_argument("--gate-seed", type=int, default=6161)
    a = ap.parse_args(argv)
    real_rows = json.loads((REPO / "artifacts" / "cl616_robust_szz" / f"real_{a.gate_seed}.json").read_text(encoding="utf-8"))
    prior = json.loads((REPO / "artifacts" / "cl616_role_replays" / "reviewer_szz_cases_2026-11-11.json")
                       .read_text(encoding="utf-8"))
    cases, derived = rederive(real_rows, prior)
    by_commit = {}
    for cl, v in derived.items():
        if v["state"] == "ADMITTED":
            by_commit.setdefault(v["commit"], []).append(cl)
    sample = spot(derived)
    rec = {"what": "F149 CL-616: the reviewer's cases re-derived by the robust SZZ (research/R-CL616-robust-szz.md)",
           "recorded_on": a.on, "gate_seed": a.gate_seed, "spot_seed": SPOT_SEED,
           "counts": {s: sum(1 for v in derived.values() if v["state"] == s) for s in ("ADMITTED", "HELD", "OUT")},
           "admitted_auto": sum(1 for v in derived.values() if v.get("how") == "auto"),
           "admitted_hand_agrees": sum(1 for v in derived.values() if v.get("how") == "hand_agrees"),
           "reviewer_set": sorted([sha, sorted(cls)] for sha, cls in by_commit.items()),
           "cases": derived,
           "spot_check": {"seed": SPOT_SEED, "sample": sample,
                          "show": {cl: {"commit": derived[cl]["commit"], "how": derived[cl]["how"],
                                        "robust": next(c.as_dict() for c in cases if c.cl == cl)} for cl in sample},
                          "result": None}}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1, default=str),
                 REPO / "artifacts" / "cl616_robust_szz" / f"reviewer_cases_robust_{a.on}.json")
    print(json.dumps({k: rec[k] for k in ("counts", "admitted_auto", "admitted_hand_agrees")}))
    print(f"reviewer set: {len(by_commit)} distinct introducing commits")
    print(f"spot-check (seed {SPOT_SEED}): {sample}")
    return 0


if __name__ == "__main__":                                      # pragma: no cover
    raise SystemExit(main())
