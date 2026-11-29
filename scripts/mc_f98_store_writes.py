r"""F98 / CL-336 gate — does a restart's kill tear a store, and does the fix hold?
Research note `research/R-F98-in-place-store-writes.md`.

    py -3.14 scripts/mc_f98_store_writes.py                  # the gate, fixed seeds
    py -3.14 scripts/mc_f98_store_writes.py --seed 99        # plus one fresh seed
    py -3.14 scripts/mc_f98_store_writes.py --record         # the dated record

Writes only with --record, through `gate_report.write_record`. Every arm runs
REAL processes and the manager's own kill (`taskkill /PID <loop> /T /F`, as
`scripts/daemon_manager.py` `_kill`): a LOOP process spawns a WRITER child and
the loop's whole tree is killed. Windows only.

ARMS
  PAUSE    deterministic: the writer is stopped at a named point inside the
           REAL writer code (after its open, mid-write, before close, before
           and after each rename, between the two renames of a pair) and
           killed there; the store is classified OLD / NEW / EMPTY / TORN /
           MISMATCH.
  TIMING   seeded random kill instants across a large store's write window.
  E1       is ONE write call ever torn by the kill? A single `os.write` of a
           large buffer, killed at seeded instants inside it; the file must be
           empty or whole. The append fix (one flushed write per record)
           rests on it — the research note's open question E1.
  CONTEND  the cache pair published through the durable writer under the
           pair lock while readers OUTSIDE the lock read with plain `open`
           (the 17 the L06 note names) and readers inside it read as the
           door does: how often a rename is refused into the R-F98-2
           fallback, and whether a door reader ever reads a torn pair.
  CENSUS   the census on the working tree (no finding, no stale
           declaration) and on the pre-fold commit's files in a throwaway
           worktree (it must find the in-place stores the fold moved).
  COST     the price of the data flush: write latency with and without it.

INVARIANTS (fixed before the first run):
  I1 PAUSE: in-place after its open reads EMPTY and before its close is not
     OLD; durable reads OLD at every point before its rename and NEW after
     (it fills its temp in one write call, so it has no mid-write point); a
     pair killed between its renames reads MISMATCH and never TORN.
  I2 TIMING: durable writes torn 0 of n; in-place writes torn at least once.
  I3 E1: no single write call is left partial (size 0 or whole, every kill).
  I4 CONTEND: door readers read 0 torn pairs; refused publishes 0 (the
     fallback absorbs any refusal; its count is reported).
  I5 CENSUS: the working tree has 0 findings and 0 stale declarations; the
     pre-fold commit has at least 40 (the fold moved 71 sites).
  I6 COST: the flushed write's median stays under 25 ms on a 200 KB store.

DETERMINISM: seeds are arguments; kill instants are drawn from them. Measured
times vary run to run and are recorded, never compared for identity.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402

FIXED_SEEDS = (20261020, 7)
PRE_FOLD = "2e89c1a689f7dad1d8f2fc97049be9da0f58f19c"
RECORD = REPO / "artifacts" / "mc_f98_store_writes" / "run_2026-10-20.json"

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["in-place write killed after open reads EMPTY (I1)", "in-place write torn by timed kills (I2)",
            "pair killed between renames reads MISMATCH (I1)", "census on the pre-fold commit finds the moved sites (I5)"],
    "green": ["durable write killed at every point reads OLD or NEW (I1, I2)", "single write call never partial (I3)",
              "door readers never torn under contention (I4)", "census on the working tree is empty (I5)"],
    "same_path": "plant and twin run the same child, the same store and the same kill; only the writer differs",
    "seeds": {"fixed": [20261020, 7], "fresh": "--seed N, any integer"},
}

from adaptive_apex.runtime.kill_trial import (  # noqa: E402
    arm_contend, arm_cost, arm_e1, arm_pause, arm_timing)


def arm_census():
    from adaptive_apex.governance import store_write_census as C
    live = C.census(REPO)
    wt = Path(tempfile.mkdtemp(prefix="f98-prefold-"))
    # F118 / CL-478: the old code as plain files, never a worktree of this repository (28.F(iv))
    try:
        git_env.archive_tree(REPO, PRE_FOLD, wt)
        old = C.census(wt)
    finally:
        shutil.rmtree(wt, ignore_errors=True)
    return {"live_findings": len(live["findings"]), "live_stale": len(live["stale"]),
            "live_sites": len(live["sites"]),
            "prefold_findings": len(old["findings"]),
            "prefold_examples": sorted({f"{s['file']}::{s['fn']}" for s in old["findings"]})[:12]}


def run(seeds, n_timing=30, n_e1=30, contend_s=20.0):
    d = tempfile.mkdtemp(prefix="f98-gate-")
    res = {"pause": arm_pause(d)}
    res["timing"] = {str(s): arm_timing(d, s, n_timing) for s in seeds}
    res["e1"] = {str(s): arm_e1(d, s, n_e1) for s in seeds}
    res["contend"] = arm_contend(d, contend_s)
    res["census"] = arm_census()
    res["cost"] = arm_cost(d)
    shutil.rmtree(d, ignore_errors=True)
    inv = {}
    p = res["pause"]
    inv["I1"] = (p["in_place_dump@after_open"] == "EMPTY" and p["in_place_text@after_open"] == "EMPTY"
                 and p["in_place_dump@pre_close"] != "OLD"
                 and all(p[f"durable@{x}"] == "OLD" for x in ("after_open", "pre_close", "pre_rename"))
                 and p["durable@post_rename"] == "NEW"
                 and all(p[f"durable_pair@{x}"] == "OLD" for x in ("after_open", "pre_rename"))
                 and p["durable_pair@post_rename"] == "MISMATCH" and p["durable_pair@pre_rename2"] == "MISMATCH"
                 and p["durable_pair@post_rename2"] == "NEW")
    inv["I2"] = all(v["durable"]["tally"].get("TORN", 0) + v["durable"]["tally"].get("EMPTY", 0) == 0
                    for v in res["timing"].values()) and \
        any(v["in_place_dump"]["tally"].get("TORN", 0) + v["in_place_dump"]["tally"].get("EMPTY", 0) > 0
            for v in res["timing"].values())
    inv["I3"] = all(v["tally"].get("PARTIAL", 0) == 0 for v in res["e1"].values())
    c = res["contend"]
    inv["I4"] = c["door_torn"] == 0 and c["refused"] == 0 and c["publishes"] > 0 and c["door_reads"] > 0
    k = res["census"]
    inv["I5"] = k["live_findings"] == 0 and k["live_stale"] == 0 and k["prefold_findings"] >= 40
    inv["I6"] = res["cost"]["200000B_fsync"]["median_ms"] < 25.0
    res["invariants"] = inv
    res["verdict"] = "GREEN" if all(inv.values()) else "RED"
    return res


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--n", type=int, default=30)
    a = ap.parse_args(argv)
    if os.name != "nt":
        print("Windows only: the manager's kill is taskkill /T /F")
        return 2
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    res = run(seeds, n_timing=a.n, n_e1=a.n)
    res["seeds"] = seeds
    text = json.dumps(res, indent=1, sort_keys=True)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
