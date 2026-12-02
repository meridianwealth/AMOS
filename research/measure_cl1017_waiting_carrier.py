"""CL-1017 step 1: who holds a register item whose residue waits on data? Read-only.

    py -3.14 research/measure_cl1017_waiting_carrier.py [--live ROOT]

F72-FILL-CAPTURE-UNSCHEDULED / CL-1017, session A13, 2026-12-02. Reads, never writes:
  M1  the execution record at the live root: rows by source, and how many are measurable
      non-historical executions (the event E2-4's re-score waits on);
  M2  E2-4 as the harness runs it today (passed, and its failure text);
  M3  F72's open rows, the rulings record's DEFERRED ids, and whether the dispatcher holds F72;
  M4  F72's hand history in the live assignments store (how many times it was handed);
  M5  the register items open with no open carrier (CL-961), and the CARRIES table's size;
  M6  every DEFERRED occasion on the record, and whether any reader of its arrival exists.
No clock is read; no randomness.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tools"))
LIVE_DEFAULT = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default=LIVE_DEFAULT)
    a = ap.parse_args(argv)
    live = Path(a.live)

    from adaptive_apex.runtime import execution_record as ER
    store = ER.default_path(live)
    rows = ER.read_rows(store) if store.exists() else []
    pairs = ER.read_executions(store)
    hist = [p for p in pairs if p[1] == ER.HISTORICAL_SOURCE]
    nonhist = [p for p in pairs if p[1] != ER.HISTORICAL_SOURCE]
    print("M1 execution record:", store, "exists" if store.exists() else "ABSENT")
    print("   rows by source:", dict(Counter(r.get("source") for r in rows)))
    print(f"   read_executions: {len(hist)} historical, {len(nonhist)} non-historical, "
          f"{sum(1 for e, _ in nonhist if e.measurable)} measurable non-historical")

    from adaptive_apex.scenarios import apex_harness as H
    cwd = os.getcwd()
    os.chdir(live)
    try:
        rec = H.e2_4()
    finally:
        os.chdir(cwd)
    d = rec.__dict__ if hasattr(rec, "__dict__") else {}
    keys = [k for k in d if any(w in k for w in ("pass", "fail", "verdict", "reason"))]
    print("M2 e2_4:", {k: (str(d[k])[:160]) for k in keys})

    import fold_clusters as FC
    from adaptive_apex.alerts import rulings as RL
    live_rows = FC.open_rows()
    f72 = next(c for c in FC.CLUSTERS if c.key == "F72-FILL-CAPTURE-UNSCHEDULED")
    print("M3 F72 rows:", f72.rows, "open:", FC.open_in(f72, live_rows))
    dids = RL.deferred_ids()
    print("   DEFERRED ids:", sorted(dids))
    print("   deferred_held:", FC.deferred_held(live_rows))

    asg = live / "data" / "governance" / "assignments" / "assignments.jsonl"
    ev = [json.loads(l) for l in asg.read_text(encoding="utf-8").splitlines() if l.strip()]
    f = [e for e in ev if e.get("cluster") == f72.key]
    print("M4 F72 events:", dict(Counter(e.get("event") for e in f)),
          "handed to:", [e.get("session") for e in f if e.get("event") == "handed"])

    orph = FC.unowned_items(live=live_rows)
    print("M5 orphans:", len(orph), [o["qid"] for o in orph])
    print("   CARRIES entries:", len(FC.CARRIES),
          "open:", sum(1 for r in FC.CARRIES if r in live_rows))
    m14 = [r for r, t in FC.CARRIES.items() if "M14-E24" in ((t,) if isinstance(t, str) else t)]
    print("   carriers of M14-E24:", m14, "open:", [r for r in m14 if r in live_rows])

    w = RL.deferred_watch()
    print("M6 deferred occasions:", len(w))
    for r in w:
        print("   ", r["id"], "|", r["occasion"][:200])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
