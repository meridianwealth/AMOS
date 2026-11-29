r"""Replay gate for F27 / CL-939 — every route that issues a cluster key passes the number check.

PRE-REGISTERED in research/R-CL939-move-number-space.md, section "Simulation", before this script was run.
A replay of the live board, not a Monte Carlo: no randomness, so no seed (R24 says so).

The board (`data/governance/assignments/assignments.jsonl`) is replayed in file order over its first N_ROWS rows.
Every key-ISSUING event (a `handed` cluster, a `row_moved` or `withdrawn` successor) is put to
`assignments.number_taken` against the events before it (board half only: the cluster table as it stood at each
event is not recorded, a LIMIT the note states).

  N1  the second-issued key of each of the five shared numbers (F156, F158, F165, F208, F253) is refused: 5 of 5
  N2  no other key-issuing event is refused: 0
  N3  every event naming a key already issued passes (the grandfathering), counted and all passed

Plants, each through the same judge, must read RED:
  --plant hand-only   the check runs at `handed` only; must miss F165, F208 and F253 (N1)
  --plant none        nothing is checked; must refuse nothing (N1)

Writes nothing but, with --write DATE, artifacts/mc_cl939_move_number_space/mc_cl939_<DATE>[_plant].json.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import assignments as AS           # noqa: E402
from adaptive_apex.governance import cluster_numbers as CN       # noqa: E402

R24 = {
    "red": ["--plant hand-only: the check at handed only; must miss F165, F208, F253 (N1)",
            "--plant none: nothing checked; must refuse nothing (N1)"],
    "green": ["N1 the second key of each of F156, F158, F165, F208, F253 refused, 5 of 5",
              "N2 0 other key-issuing events refused", "N3 every event to an issued key passes"],
    "same_path": "assignments.number_taken over the live board's events, in file order",
    "seeds": {"fixed": "none: a deterministic replay of a fixed prefix of the recorded board",
              "fresh": "not applicable"},
}

N_ROWS = 1732                    # the live board's length when this was pre-registered (2026-11-20 ~17:05Z)
SHARED = {156, 158, 165, 208, 253}
ISSUING = {"handed": "cluster", "row_moved": "moved_to", "withdrawn": "moved_to"}


def replay(events, plant=None):
    refused, passed_issued, first = [], 0, {}
    for i, e in enumerate(events):
        field = ISSUING.get(e.get("event"))
        key = e.get(field) if field else None
        if not isinstance(key, str) or CN.cluster_number(key) is None:
            continue
        before = events[:i]
        already = any(key in (v for v in x.values() if isinstance(v, str)) for x in before)
        check = plant != "none" and not (plant == "hand-only" and e.get("event") != "handed")
        why = (AS.number_taken(before, key, retiring=e.get("cluster") if e.get("event") == "withdrawn" else None)
               if check else None)
        if why:
            refused.append({"i": i, "event": e.get("event"), "key": key, "why": why})
        elif already:
            passed_issued += 1
        first.setdefault(key, i)
    nums = {}
    for k, i in first.items():
        nums.setdefault(CN.cluster_number(k), []).append((i, k))
    second = {n: sorted(v)[1][1] for n, v in nums.items() if len(v) > 1}
    want = {second[n] for n in SHARED if n in second}
    got = {r["key"] for r in refused}
    return {"rows": len(events), "issuing_refused": refused, "shared_numbers": sorted(second),
            "N1": want <= got and len(want) == len(SHARED), "N1_caught": sorted(want & got),
            "N1_missed": sorted(want - got), "N2_wrong": sorted(got - want), "N3_passed_issued": passed_issued}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plant", choices=("hand-only", "none"))
    ap.add_argument("--board", help="the board to replay (default: the live one)")
    ap.add_argument("--write", metavar="DATE")
    a = ap.parse_args(argv)
    path = Path(a.board) if a.board else AS.ledger_path()
    events = AS._rows(path)[:N_ROWS]
    out = {"plant": a.plant, **replay(events, a.plant)}
    green = out["N1"] and not out["N2_wrong"]
    out["verdict"] = "GREEN" if green else "RED"
    print(json.dumps({k: v for k, v in out.items() if k != "issuing_refused"}, indent=1))
    for r in out["issuing_refused"]:
        print(f"  refused #{r['i']} {r['event']} {r['key']}: {r['why'][:90]}")
    if a.write:
        from adaptive_apex.governance import gate_report as GR       # a record is never overwritten (CL-232)
        GR.write_record(json.dumps(out, indent=1),
                        Path("artifacts") / "mc_cl939_move_number_space"
                        / f"mc_cl939_{a.write}{'_' + a.plant if a.plant else ''}.json")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
