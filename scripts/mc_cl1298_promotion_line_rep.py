r"""R-CL1298 replication gate (F119 / CL-1298, session A14, 2026-12-10): re-runs the section-5 gate
`scripts/mc_cl1298_promotion_line.py` (pinned at blob 186bfd52) and its gate under test
`scripts/mc_git_promotion.py` (pinned at blob d0644dfa) UNCHANGED, after reading each deciding input in the o4e
form (`prereg_feasibility.require_inputs`), as pre-registered in research/R-CL1298-promotion-shadow-line.md
section 6 (commit 8e635b55).

    py -3.14 scripts/mc_cl1298_promotion_line_rep.py LIVE_ROOT [--record]

PREDICTION (fixed before the first run): section 5 reproduces. P1 holds; P2 fails with exactly 10 kind-C key
misses and 10 kind-A "false" misses on each of seeds 11, 23, 47, 1298 and no other miss; P3 holds with the one
key "HC.release.promotion since 2026-10-30" and 0 disagreements; P4 holds. Exit 0 when it reproduces.
READ-ONLY on LIVE_ROOT. With --record the record goes through gate_report.write_record to
artifacts/cl1298_promotion_line/rep_run1.json.
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PINS = {"scripts/mc_cl1298_promotion_line.py": "186bfd5266778e31d65fc57a89bff6e05cb24384",
        "scripts/mc_git_promotion.py": "d0644dfa0e74ebd3c3463a60e4461209615beaa4"}
WANT_X = {("C", "key"): 10, ("A", "false"): 10}
WANT_KEY = ["HC.release.promotion since 2026-10-30"]


def _blob(path: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), "rev-parse", f"HEAD:{path}"],
                          capture_output=True, text=True).stdout.strip()


def _load_gate():
    spec = importlib.util.spec_from_file_location("mc_cl1298_pinned", ROOT / "scripts" / "mc_cl1298_promotion_line.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None) -> int:
    from adaptive_apex.governance import prereg_feasibility as PF
    ap = argparse.ArgumentParser()
    ap.add_argument("live")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    live = Path(a.live)
    blobs = {p: _blob(p) for p in PINS}
    pinned = all(blobs[p] == b for p, b in PINS.items())
    if not pinned:
        print(json.dumps({"blobs": blobs, "pins": PINS}), "PIN BROKEN")
        return 1
    G = _load_gate()
    from adaptive_apex.health import shadow_exit as SX
    n_live = len([r for r in SX.read_rows(str(live), [G.Q]) if r.get("question_id") == G.Q])
    feas = PF.require_inputs({"X_worlds": PF.times_entry(len(G.SEEDS) * G.WORLDS),
                              "L_live_receipts": PF.times_entry(n_live),
                              "D_runs": PF.times_entry(2), "I_probes": PF.times_entry(2)})
    X = [G.arm_x(s) for s in G.SEEDS]
    L, I, D = G.arm_l(live), G.arm_i(), G.arm_d()
    tallies = {x["seed"]: dict(collections.Counter((f["kind"], f.get("what", "key")) for f in x["fails"]))
               for x in X}
    checks = {
        "P1_holds": D["holds"] is True,
        "P2_fails_exactly_as_section_5": all(
            {tuple(k.split("|")) if isinstance(k, str) else k: v for k, v in t.items()} == WANT_X
            for t in tallies.values()) and len(tallies) == 4,
        "P3_holds_same_key": L["holds"] is True and L["open_keys"] == WANT_KEY and not L["disagree"],
        "P4_holds": I["holds"] is True,
    }
    reproduces = all(checks.values())
    rec = {"gate": "scripts/mc_cl1298_promotion_line_rep.py", "prereg": "8e635b55", "pins": PINS, "blobs": blobs,
           PF.BLOCK: feas, "X": X, "X_tallies": {str(k): {f"{a}|{b}": n for (a, b), n in v.items()}
                                                  for k, v in tallies.items()},
           "L": L, "I": I, "D": D, "checks": checks, "reproduces": reproduces}
    text = json.dumps(rec, indent=1, sort_keys=True, default=str)
    print(json.dumps(checks), "REPRODUCES" if reproduces else "DOES NOT REPRODUCE")
    if a.record:
        from adaptive_apex.governance import gate_report
        out = ROOT / "artifacts" / "cl1298_promotion_line" / "rep_run1.json"
        print(gate_report.write_record(text + "\n", out))
    return 0 if reproduces else 1


if __name__ == "__main__":
    raise SystemExit(main())
