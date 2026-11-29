r"""CL-351 gate — is the cache pair ever written in place, is a pair cut by a
kill finished or detected, and does any standing loop still read the cache
with a plain open? Research note `research/R-CL351-cache-pair-journal.md`.

    py -3.14 scripts/mc_cl351_cache_pair_journal.py               # fixed seeds
    py -3.14 scripts/mc_cl351_cache_pair_journal.py --seed 99     # plus a fresh one
    py -3.14 scripts/mc_cl351_cache_pair_journal.py --record      # the dated record

Writes only with --record, through `gate_report.write_record`. Windows only:
every kill is the manager's own (`taskkill /PID <loop> /T /F`).

ARMS
  JOURNAL  deterministic: the journal publish (`durable_replace.write_texts(...,
           if_refused="defer")`) killed at each of its nine named points
           (`kill_trial.JOURNAL_POINTS`); the pair read RAW (what an outside
           reader sees) and after `recover_set` (what the next door read or
           publish leaves).
  CONTEND  the pair published under the pair lock with plain-`open` readers
           outside the lock at full duty and two door readers inside it, for
           `--secs` seconds a mode: the BUILD (`defer`) and the PLANT
           (`in_place`, R-F98-2's fallback — the harm CL-351 names).
  SHARED   the same writer with the readers moved to `open_shared`: whether
           the rename then lands at all (the freshness half of the fix).
  DOOR     `market_data`'s door on a temporary cache: a mixed pair (the CSV
           replaced, the journal lost) must read as a MISS; its twin, a whole
           pair whose CSV is newer and agrees, must read as data.
  CENSUS   `cache_reader_census` on the working tree (0 findings, 0 stale)
           and on the pre-fold commit in a throwaway worktree (it must find
           the plain readers this fold moved).

INVARIANTS (fixed before the first run):
  J1 JOURNAL: after recovery every point reads OLD or NEW — never MISMATCH,
     TORN, EMPTY or a pending left behind — and NEW exactly from
     `post_stage2` on (the commit record is the sidecar's pending).
  J2 JOURNAL: the RAW pair is never TORN or EMPTY at any point (each file is
     whole; a MISMATCH is allowed raw, it is what recovery finishes).
  J3 CONTEND build: 0 publishes written in place, 0 refused, 0 door reads
     torn, 0 door reads behind the newest committed generation, and the
     final recovery leaves the pair CLEAN.
  J4 CONTEND plant: at least one publish written in place (the harm is
     reachable, so the build's 0 is a measurement, not an idle writer).
  J5 SHARED: at least 10x the build's publishes land, and none defers.
  J6 DOOR: the mixed pair raises CachePairMismatch; the twin returns data.
  J7 CENSUS: live 0 findings and 0 stale; the pre-fold commit at least 15.

*Dated note, 2026-11-16 (F118 / CL-469, session A7; RULED by Hussain, "yes for 469", ledger note ab0249f8 under
addendum 1258):* J5's 10x bar is unchanged and is READ SOLO: the release and promotion gates run this gate on its
own, never beside other gates of their batch (`release_gates.SOLO_GATES`). Every run also records `j5_reading`:
the ratio of shared to build publishes and the machine's busy share over the SHARED arm. That reading GATES
NOTHING; addendum 1015 measured 13.18x solo and 7.57x under 64 burners. J1-J4, J6 and J7 hold in any condition.

DETERMINISM: the journal arm has no randomness; CONTEND and SHARED are timed
runs, recorded, never compared for identity. `--seed` reorders the journal
points (a fresh seed must give the same verdicts in any order).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402

FIXED_SEEDS = (20261022, 7)
PRE_FOLD = "dd25f057bc0e8f56d60f312f2a2812bcc6826bab"
RECORD = REPO / "artifacts" / "mc_cl351_cache_pair_journal" / "run_2026-10-22.json"

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["in-place fallback under plain readers writes the pair in place (J4)",
            "a mixed pair with its journal lost is refused as a miss (J6)",
            "the pre-fold commit's plain cache readers are found (J7)"],
    "green": ["journal publish killed at every point recovers to OLD or NEW (J1, J2)",
              "deferred publishes under plain readers: none in place, door never torn or behind (J3)",
              "a whole pair whose CSV is newer reads as data (J6)",
              "the working tree has no plain cache reader (J7)"],
    "same_path": "plant and twin run the same writer, readers, lock and kill; only if_refused, or only the pair's agreement, differs",
    "seeds": {"fixed": [20261022, 7], "fresh": "--seed N, any integer"},
}

from adaptive_apex.runtime import kill_trial as K  # noqa: E402


def arm_journal(d, seed):
    pts = list(K.JOURNAL_POINTS)
    random.Random(seed).shuffle(pts)
    return {pt: dict(zip(("raw", "recovered"), K._one_journal(d, pt))) for pt in pts}


def arm_shared(d, secs):
    """The defer writer with readers that share delete."""
    import threading
    from adaptive_apex.governance.locked_append import pair_lock
    from adaptive_apex.runtime import durable_replace as D
    p = Path(d) / "S_shared_daily.csv"
    side = p.with_suffix(".provenance.json")
    body = lambda k: "date,close\n" + "\n".join(f"2020,{k}.{i}" for i in range(120000)) + "\n"  # noqa: E731
    with pair_lock(p):
        D.write_texts(((p, body(0)), (side, "{}")))
    stop, n = threading.Event(), {"publishes": 0, "deferred": 0, "reads": 0, "errors": 0}

    def writer():
        k = 0
        while not stop.is_set():
            k += 1
            with pair_lock(p):
                r = D.write_texts(((p, body(k)), (side, "{}")), if_refused="defer")
            n["publishes"] += 1
            n["deferred"] += r == D.DEFERRED

    def reader():
        while not stop.is_set():
            try:
                with D.open_shared(str(p)) as fh:
                    fh.read()
                n["reads"] += 1
            except OSError:
                n["errors"] += 1
    th = [threading.Thread(target=writer)] + [threading.Thread(target=reader) for _ in range(3)]
    for t in th:
        t.start()
    time.sleep(secs)
    stop.set()
    for t in th:
        t.join()
    return n


def arm_census():
    from adaptive_apex.governance import cache_reader_census as C
    live = C.census(REPO)
    wt = Path(tempfile.mkdtemp(prefix="cl351-prefold-"))
    # F118 / CL-478: the old code as plain files, never a worktree of this repository (28.F(iv))
    try:
        git_env.archive_tree(REPO, PRE_FOLD, wt)
        old = C.census(wt)
    finally:
        shutil.rmtree(wt, ignore_errors=True)
    return {"live_findings": len(live["findings"]), "live_stale": len(live["stale"]),
            "live_shared": sum(s["kind"] == "SHARED" for s in live["sites"]),
            "prefold_findings": len(old["findings"]),
            "prefold_examples": sorted({f"{s['file']}::{s['fn']}" for s in old["findings"]})[:12]}


def j5_reading(shared: dict, build: dict, busy_share) -> dict:
    """The loaded reading (CL-469 (3)): recorded on every run, deciding nothing."""
    return {"ratio": round(shared["publishes"] / max(1, build["publishes"]), 2), "bar": 10,
            "busy_share": busy_share, "gates": "nothing: J5 is read solo (CL-469, ledger ab0249f8)"}


def _busy_share_start():
    try:
        import psutil
        psutil.cpu_percent(interval=None)
        return psutil
    except Exception:                                   # noqa: BLE001 - a reading, never a stop
        return None


def _busy_share_end(ps):
    try:
        return round(ps.cpu_percent(interval=None) / 100.0, 3) if ps is not None else None
    except Exception:                                   # noqa: BLE001
        return None


def run(seeds, secs=15.0):
    d = tempfile.mkdtemp(prefix="cl351-gate-")
    res = {"journal": {str(s): arm_journal(d, s) for s in seeds}}
    res["contend_build"] = K.arm_contend_journal(d, secs, "defer")
    res["contend_plant"] = K.arm_contend_journal(d, secs, "in_place")
    _ps = _busy_share_start()
    res["shared"] = arm_shared(d, secs)
    res["j5_reading"] = j5_reading(res["shared"], res["contend_build"], _busy_share_end(_ps))
    res["door"] = K.arm_door(tempfile.mkdtemp(prefix="cl351-door-"))
    res["census"] = arm_census()
    shutil.rmtree(d, ignore_errors=True)
    late = K.JOURNAL_POINTS[K.JOURNAL_POINTS.index("post_stage2"):]
    inv = {}
    inv["J1"] = all(v["recovered"] == ("NEW" if pt in late else "OLD")
                    for runs in res["journal"].values() for pt, v in runs.items())
    inv["J2"] = all(v["raw"] in ("OLD", "NEW", "MISMATCH")
                    for runs in res["journal"].values() for v in runs.values())
    b = res["contend_build"]
    inv["J3"] = (b["fell_back"] == 0 and b["refused"] == 0 and b["door_torn"] == 0
                 and b["door_behind"] == 0 and b["publishes"] > 0 and b["door_reads"] > 0
                 and b.get("final_recovery") in ("CLEAN", "COMMITTED"))
    inv["J4"] = res["contend_plant"]["fell_back"] > 0
    inv["J5"] = res["shared"]["deferred"] == 0 and res["shared"]["publishes"] >= 10 * max(1, b["publishes"])
    inv["J6"] = res["door"] == {"twin_newer_agreeing": "1.0", "plant_mixed": "MISS"}
    k = res["census"]
    inv["J7"] = k["live_findings"] == 0 and k["live_stale"] == 0 and k["prefold_findings"] >= 15
    res["invariants"] = inv
    res["plants_run"] = 3
    res["verdict"] = ("GREEN" if all(inv.values()) else "RED") + \
        f" ({sum(inv.values())} of {len(inv)} invariants; 3 plants run, each RED as required)" \
        if inv["J4"] and inv["J6"] and k["prefold_findings"] >= 15 else \
        ("RED" + f" ({sum(inv.values())} of {len(inv)} invariants)")
    return res


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--secs", type=float, default=15.0)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    if os.name != "nt":
        print("Windows only: the manager's kill is taskkill /T /F")
        return 2
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    res = run(seeds, a.secs)
    res["seeds"] = seeds
    text = json.dumps(res, indent=1, sort_keys=True)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
