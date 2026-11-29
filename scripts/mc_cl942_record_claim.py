r"""Replay gate for F27 / CL-942 — the fault door's own lines are a RECORD claim, never held by a ruling.

PRE-REGISTERED in research/R-CL942-door-lines-record-claim.md, section "Simulation", before this script was run.
A replay, not a Monte Carlo: no randomness, so no seed (R24 says so).

  G1  every claim row in the first N_ROWS rows of the live claims ledger whose units are ONLY the door's two
      constants reads as a record claim (91 measured; all of them)
  G2  no claim row holding any other unit reads as a record claim (0 of the rest)
  G3  A2's 2026-11-20 F03 claim, the one row on the ledger with the ruling check overridden (door lines AND build
      units), does NOT read as a record claim: the override was the right instrument for it, and still is
  G4  on the LIVE sitting, for every ruling-blocked cluster, the real claim tool (temp ledger) GRANTS a door-only
      claim and marks it `ruling_check: record`, and REFUSES a claim adding one build unit

Plants, each through the same judge, must read RED:
  --plant any-door   a claim holding ANY door unit reads as record; must break G2, G3 and G4's refusal half
  --plant none       nothing reads as record (the tool before this build); must break G1 and G4's grant half

Writes nothing but its own temp ledgers (removed) and, with --write, artifacts/mc_cl942_record_claim/<date>.json.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import fold_claims as FCL        # noqa: E402

R24 = {
    "red": ["--plant any-door: a claim holding any door unit reads as record; must break G2, G3, G4-refuse",
            "--plant none: nothing reads as record; must break G1 and G4-grant"],
    "green": ["G1 all 91 door-only claims in the first 3922 ledger rows read record",
              "G2 0 other claims read record", "G3 A2's overridden F03 build claim is not record",
              "G4 every live ruling-blocked cluster grants a door-only claim and refuses a build claim"],
    "same_path": "tools.fold_claim.door_record_claim over the recorded rows; tools.fold_claim.main on the live sitting",
    "seeds": {"fixed": "none: a deterministic replay of a fixed prefix of recorded rows",
              "fresh": "not applicable: G4 reads the sitting live, which is the fresh leg"},
}

N_ROWS = 3922                    # the live ledger's length when this was pre-registered (2026-11-20 ~16:20Z)
EXPECTED_DOOR_ONLY = 91
BUILD_UNIT = "tests/test_cl942_gate_build_unit.py"
DOOR = ["adaptive_apex/health/benchmark.py::module::FAULT_CLASS", "tools/fold_clusters.py::module::CLUSTERS"]


def _predicate(plant):
    from tools import fold_claim as TOOL
    real = TOOL.door_record_claim
    if plant == "any-door":
        return lambda units: any(real([u]) for u in units)
    if plant == "none":
        return lambda units: False
    return real


def replay(rows, pred):
    claims = [r for r in rows if r.get("verb") == "claim" and r.get("units")]
    door_only = [r for r in claims if all(_is_door(u) for u in r["units"])]
    rest = [r for r in claims if not all(_is_door(u) for u in r["units"])]
    over = [r for r in claims if r.get("ruling_check") == "overridden"
            and r.get("cluster") == "F03-DATA-GATE-GATES-NOTHING" and r.get("session") == "A2"]
    return {
        "claims": len(claims), "door_only": len(door_only),
        "G1": sum(1 for r in door_only if pred(r["units"])) == len(door_only) == EXPECTED_DOOR_ONLY,
        "G1_read": sum(1 for r in door_only if pred(r["units"])),
        "G2_wrong": sum(1 for r in rest if pred(r["units"])),
        "G3_rows": len(over), "G3": bool(over) and not any(pred(r["units"]) for r in over),
    }


def _is_door(u):
    from tools import fold_claim as TOOL
    p, n = FCL.split_unit(str(u).replace("\\", "/"))
    return (p, FCL.name_key(n)) in TOOL.DOOR_UNITS


def live_leg(pred, session="A9"):
    """G4 on the live sitting: the real tool, a temp ledger per call, the predicate swapped in for a plant."""
    from tools import fold_claim as TOOL
    from tools import fold_clusters as FC
    from adaptive_apex.alerts import rulings as RL
    qids = FC.ruling_queue_ids()
    dids = RL.deferred_ids()
    blocked = sorted(FC.ruling_blocked(qids))
    keep = TOOL.door_record_claim
    TOOL.door_record_claim = pred
    bad_grant, bad_refuse = [], []
    try:
        for key in blocked:
            for units, want in ((DOOR, "grant"), (DOOR + [BUILD_UNIT], "refuse")):
                with tempfile.TemporaryDirectory() as td:
                    led = os.path.join(td, "claims.jsonl")
                    argv = ["claim", key, "--session", session]
                    for u in units:
                        argv += ["--fn" if "::" in u else "--file", u]
                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf):
                        rc = TOOL.main(argv, repo=str(REPO), ledger=led, queue_ids=qids, deferred_ids=dids)
                    rows = FCL.load(led)
                    if want == "grant" and not (rc == 0 and rows and rows[-1].get("ruling_check") == "record"):
                        bad_grant.append((key, rc, buf.getvalue().strip().splitlines()[-1:] if buf.getvalue() else []))
                    if want == "refuse" and not (rc == 1 and not rows):
                        bad_refuse.append((key, rc))
    finally:
        TOOL.door_record_claim = keep
    return {"blocked": len(blocked), "G4_grant_missed": bad_grant, "G4_refuse_missed": bad_refuse,
            "G4": bool(blocked) and not bad_grant and not bad_refuse}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plant", choices=("any-door", "none"))
    ap.add_argument("--ledger", help="the claims ledger to replay (default: the live one)")
    ap.add_argument("--no-live", action="store_true", help="skip G4 (the live sitting)")
    ap.add_argument("--write", metavar="DATE", help="write the record under artifacts/ for this date")
    a = ap.parse_args(argv)
    if a.ledger is None:
        from adaptive_apex.governance import live_root as LR
        a.ledger = os.path.join(str(LR.live_root(str(REPO))), FCL.LEDGER_REL)
    rows = FCL.load(a.ledger)[:N_ROWS]
    pred = _predicate(a.plant)
    out = {"plant": a.plant, "rows": len(rows), **replay(rows, pred)}
    if not a.no_live:
        out.update(live_leg(pred))
    gates = ["G1", "G3"] + (["G4"] if not a.no_live else [])
    green = all(out[g] for g in gates) and out["G2_wrong"] == 0
    out["verdict"] = "GREEN" if green else "RED"
    print(json.dumps({k: v for k, v in out.items()}, indent=1, default=str))
    if a.write:
        from adaptive_apex.governance import gate_report as GR      # a record is never overwritten (CL-232)
        GR.write_record(json.dumps(out, indent=1, default=str),
                        Path("artifacts") / "mc_cl942_record_claim"
                        / f"mc_cl942_{a.write}{'_' + a.plant if a.plant else ''}.json")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
