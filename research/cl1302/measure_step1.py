"""R-CL1302-1 step 1: the release-pair measurements, read-only against the live root.

Session A10, F119 / CL-1302, 2026-12-21. Reads, never writes, the live root's
`artifacts/release_inventory/`, `data/governance/release_acts.jsonl`,
`data/governance/releases.json`, `data/prospecting/loop_progress.jsonl` and
`data/loop_state/bg_progress.jsonl`; writes one record under this tree's
`artifacts/cl1302_staged_adoption/`.

    py -3.14 research/cl1302/measure_step1.py --live C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod --on 2026-12-21
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)

from adaptive_apex.governance import rollback_drill as rd  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402

KIND = "no completed round trip in the development span"


def _jsonl(path):
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip().strip("\x00")
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def inventories(live):
    recs = []
    for p in glob.glob(os.path.join(live, "artifacts", "release_inventory", "*", "*.json")):
        with open(p, encoding="utf-8") as fh:
            r = json.load(fh)
        recs.append((str(r.get("on")), os.path.relpath(p, live).replace("\\", "/"), r))
    return sorted(recs)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--on", required=True, help="the reading day, passed (S8)")
    a = ap.parse_args(argv)
    live = a.live
    out = {"on": a.on, "live": live, "measure": "research/cl1302/measure_step1.py"}

    # M1: every recorded inventory, per loop ending, and whether its own tail names an error field.
    inv = inventories(live)
    out["M1_inventories"] = [
        {"file": f, "commit": r.get("commit", "")[:9], "on": on,
         "loops": {L["loop"]: {"ended": L["ended"], "seconds": L.get("seconds"),
                               "tail_names_error": any(w in (L.get("tail") or "") for w in ("_error", "Traceback"))}
                   for L in r.get("loops", [])},
         "loop_seconds_total": round(sum(L.get("seconds") or 0 for L in r.get("loops", [])), 1)}
        for on, f, r in inv]

    # M2: the built compare over each consecutive recorded pair (the hermetic 2b96bbe first).
    pairs = []
    for (_, fa, ra), (_, fb, rb) in zip(inv, inv[1:]):
        c = rd.compare(ra, rb)
        pairs.append({"base": fa, "other": fb, "verdicts": dict(Counter(v[0] for v in c.values())),
                      "not_same_ok": {n: list(v) for n, v in c.items() if v[0] != rd.SAME_OK}})
    out["M2_pairs"] = pairs
    out["M2_other_fails_total"] = sum(p["verdicts"].get(rd.OTHER_FAILS, 0) for p in pairs)

    # M3: the fabric pass that ran while CL-459 was live: exit code against its own tail.
    for on, f, r in inv:
        for L in r.get("loops", []):
            if L["loop"] == "fabric" and "presence_refresh_error" in (L.get("tail") or ""):
                out.setdefault("M3_fabric_exit0_with_error", []).append(
                    {"file": f, "ended": L["ended"], "ends_well": rd.ends_well(L["ended"])})

    # M4: the adopts, and the days between them.
    acts = _jsonl(os.path.join(live, "data", "governance", "release_acts.jsonl"))
    out["M4_adopts"] = [{"seq": r["seq"], "t": r["t"], "by": r["event"].get("by"),
                         "previous": r["event"].get("previous")} for r in acts if r["kind"] == "release_adopt"]
    out["M4_rollbacks"] = [{"seq": r["seq"], "t": r["t"], "by": r["event"].get("by")}
                           for r in acts if r["kind"] == "release_rollback"]
    with open(os.path.join(live, "data", "governance", "releases.json"), encoding="utf-8") as fh:
        st = json.load(fh)
    out["M4_state_keys"] = sorted(st)

    # M5: CL-1155 on the stores: the first creation row of the new kind, and the first fabric cycle that
    # records the refresh error after it.
    first_kind = None
    with open(os.path.join(live, "data", "loop_state", "bg_progress.jsonl"), encoding="utf-8", errors="replace") as fh:
        for i, line in enumerate(fh):
            if KIND in line:
                try:
                    r = json.loads(line.strip().strip("\x00"))
                except ValueError:
                    continue
                first_kind = {"row": i, "t": r.get("t"), "run": r.get("run_id") or r.get("run")}
                break
    out["M5_first_new_kind_row"] = first_kind
    # The fabric's rows carry `cycle_on` (a date) and `release`, no time: count them by release.
    by_release, first_err = Counter(), None
    for i, r in enumerate(_jsonl(os.path.join(live, "data", "prospecting", "loop_progress.jsonl"))):
        err = str(r.get("presence_refresh_error") or "")
        if KIND[:30] in err:
            by_release[str(r.get("release"))] += 1
            if first_err is None:
                first_err = {"row": i, "cycle_on": r.get("cycle_on"), "release": r.get("release"),
                             "error": err[:160]}
    out["M5_first_fabric_error"] = first_err
    out["M5_fabric_error_cycles_by_release"] = dict(by_release)

    dest = os.path.join(REPO, "artifacts", "cl1302_staged_adoption", f"step1_{a.on}.json")
    dest = str(gate_report.write_record(json.dumps(out, indent=1, sort_keys=True) + "\n", dest))
    print(json.dumps({k: v for k, v in out.items() if not k.startswith("M1")}, indent=1)[:4000])
    print("record:", dest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
