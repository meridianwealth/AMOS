"""Gate for F129 / CL-540: a daemon page goes only for a loop the manager could not bring
back, and a failed read never makes a healthy loop a ghost.

    py -3.14 scripts/mc_cl540_daemon_pages.py                  # the gate
    py -3.14 scripts/mc_cl540_daemon_pages.py --seed N         # plus a fresh seed
    py -3.14 scripts/mc_cl540_daemon_pages.py --plant-at-once  # a plant; RED is success
    py -3.14 scripts/mc_cl540_daemon_pages.py --record         # the dated record

THE GAP (R3). `rules.daemons_down` paged on the first dead reading, while its own body said
the manager restarts the loop within five minutes: 105 pages to 2026-11-04, all later read
resolved. And `daemon_manager._proc_create_time` returned None, "not running", on any failed
read, so one failed read could make a healthy loop a ghost, get it killed and page it.

PRE-REGISTERED before the first run (research note research/R-CL539-CL540-what-reaches-the-phone.md section 7).
Each world is one loop polled every 60 s for six hours, with the REAL `rules.daemon_persistence`
deciding each poll:
  RESTART  it stops U{0..5} times, each back within U(0, 9.5) minutes
  STUCK    it stops once and stays down for the rest of the run
  CRASH    after a start it reads down for every poll: a loop dying within seconds of each
           ensure, polled at 60 s, so a poll catches it alive with probability 0.05
INVARIANTS:
  I1 NO_FALSE_PAGE   a RESTART world never pages, and each stop is one self-healed record
  I2 REAL_PAGED      a STUCK world pages within 12 minutes of stopping
  I3 CRASH_PAGED     a CRASH world pages within the run
  I4 NO_GHOST_KILL   with the create-time read failing, the REAL `clear_unmanaged` kills no
                     managed loop, whatever the failure; a process no record names is still killed
  I5 RECORD_NAMES    a process the pid record names by pid is skipped, with a row saying so,
                     even when its create time disagrees
  I6 REPLAY          over the real outbox's sent-to-resolved gaps (read when the file exists), the
                     window keeps only the pages whose loop stayed down past it
DECISION RULE: adopt as built iff I1-I6 hold on every seed, and each plant turns its invariant RED.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rules as R             # noqa: E402
from scripts import daemon_manager as DM                # noqa: E402

OUT = REPO / "artifacts" / "cl540_daemon_pages"
R24 = {
    "ratchet": "I2 tightens only: the window may shrink but a stuck loop may never wait longer than 12 minutes",
    "triangulation": "code (the rule and the walker), the outbox's real gaps, research (the note's graded table)",
}
FIXED_SEEDS = (20261104, 540, 7)
N_WORLDS = 300
PLANTS = ("at-once", "timeout-dead", "kill-named")
TARGET = {"at-once": "I1", "timeout-dead": "I4", "kill-named": "I5"}
POLL_S = 60.0
RUN_S = 6 * 3600.0


def _run_world(alive_at, after_s):
    """Polls one loop through the real rule. Returns (first page time, healed count)."""
    root = f"world-{random.random()}"
    t, first, healed = 0.0, None, 0
    while t < RUN_S:
        shown, back = R.daemon_persistence(root, {"x": alive_at(t)}, now=t, after_s=after_s)
        healed += len(back)
        cands, _ = R.daemons_down(shown)
        if cands and first is None:
            first = t
        t += POLL_S
    R._DOWN_SINCE.pop(os.path.abspath(root), None)
    return first, healed


def worlds(seed, after_s):
    rng = random.Random(seed)
    res = {"I1": True, "I2": True, "I3": True}
    for _ in range(N_WORLDS):
        stops = []
        t = rng.uniform(600, 3000)
        for _k in range(rng.randint(0, 5)):
            d = rng.uniform(0, 9.5 * 60)
            stops.append((t, t + d))
            t += d + rng.uniform(900, 3000)
        # a stop is seen only if a poll falls inside it
        seen = sum(1 for a, b in stops if math.ceil(a / POLL_S) * POLL_S < b)
        first, healed = _run_world(lambda x: not any(a <= x < b for a, b in stops), after_s)
        if first is not None or healed != seen:
            res["I1"] = False
        stop_at = rng.uniform(600, 3000)
        first, _ = _run_world(lambda x: x < stop_at, after_s)
        if first is None or first - stop_at > 12 * 60:
            res["I2"] = False
        crash = random.Random(rng.random())
        first, _ = _run_world(lambda x: crash.random() < 0.05, after_s)
        if first is None:
            res["I3"] = False
    return res


def _walker(plant):
    """The REAL clear_unmanaged over one managed process and one stray, its reads failing."""
    root = str(REPO)
    loop_p = SimpleNamespace(pid=111, argv=("py", "x"), cwd=root, create_time=1000.0)
    stray = SimpleNamespace(pid=222, argv=("py", "y"), cwd=root, create_time=2000.0)
    ident = SimpleNamespace(loop="tester", reason="runs the loop's script under this root", verdict="LOOP")
    records = {"tester": {"pid": 111, "create_time": 1000.0}}
    killed, rows = [], []
    ct = (lambda pid: None) if plant == "timeout-dead" else (lambda pid: DM.UNREAD)

    from adaptive_apex.runtime import process_identity as PI
    with mock.patch.object(DM, "_candidates", lambda: [(loop_p, ident), (stray, ident)]), \
            mock.patch.object(DM, "LOOPS", {"tester": (["x"], "l")}), \
            mock.patch.object(DM, "_read_pid", lambda n: records.get(n)), \
            mock.patch.object(DM, "_proc_create_time", ct), \
            mock.patch.object(DM, "_recheck", lambda pr: pr), \
            mock.patch.object(PI, "same_process", lambda a, b: (True, "same process")), \
            mock.patch.object(DM, "_kill", lambda pid: killed.append(pid)), \
            mock.patch.object(DM, "_record_kill", lambda r: rows.append(r)), \
            mock.patch.object(DM.time, "sleep", lambda s: None):
        if plant == "timeout-dead":
            # the old walker: no record-names-this-process skip either
            real = DM._read_pid
            with mock.patch.object(DM, "_read_pid", lambda n: records.get(n) if real is None else records.get(n)):
                rows_before = DM._ghosts()
            killed.extend(pr.pid for pr, _i in rows_before)
        else:
            DM.clear_unmanaged()
    i4 = 111 not in killed and 222 in killed

    killed2, rows2 = [], []
    bad_ct = lambda pid: 999999.0           # the record's create time disagrees
    with mock.patch.object(DM, "_candidates", lambda: [(loop_p, ident)]), \
            mock.patch.object(DM, "LOOPS", {"tester": (["x"], "l")}), \
            mock.patch.object(DM, "_read_pid", lambda n: records.get(n)), \
            mock.patch.object(DM, "_proc_create_time", bad_ct), \
            mock.patch.object(DM, "_recheck", lambda pr: pr), \
            mock.patch.object(PI, "same_process", lambda a, b: (True, "same process")), \
            mock.patch.object(DM, "_kill", lambda pid: killed2.append(pid)), \
            mock.patch.object(DM, "_record_kill", lambda r: rows2.append(r)), \
            mock.patch.object(DM.time, "sleep", lambda s: None):
        if plant == "kill-named":
            killed2.extend(pr.pid for pr, _i in DM._ghosts())
        else:
            DM.clear_unmanaged()
    i5 = not killed2 and any(r.get("recheck") == "the pid record names this process" for r in rows2)
    return i4, i5


def replay(after_s):
    p = REPO / "data" / "alerts" / "outbox.jsonl"
    if not p.exists():
        return {"read": False}
    open_at, gaps = {}, []
    for raw in p.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(raw)
        except ValueError:
            continue
        k = str(r.get("key"))
        if not k.startswith("daemon:"):
            continue
        if r.get("kind") == "sent":
            open_at.setdefault(k, r.get("at"))
        elif r.get("kind") == "resolved" and k in open_at:
            gaps.append(float(r.get("at")) - float(open_at.pop(k)))
    return {"read": True, "pairs": len(gaps), "pages_kept": sum(1 for g in gaps if g >= after_s),
            "max_gap_min": round(max(gaps) / 60, 1) if gaps else None}


def run(seeds, plant=None):
    after = 0.0 if plant == "at-once" else R.DAEMON_PAGE_AFTER_S
    out = {"seeds": list(seeds), "per_seed": {}, "after_s": after}
    for s in seeds:
        out["per_seed"][s] = worlds(s, after)
    i4, i5 = _walker(plant)
    rp = replay(after)
    out["replay"] = rp
    out["invariants"] = {k: all(v[k] for v in out["per_seed"].values()) for k in ("I1", "I2", "I3")}
    out["invariants"].update(I4=i4, I5=i5, I6=(not rp["read"]) or rp["pages_kept"] < rp["pairs"])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    res = run(seeds, plant)
    print(json.dumps(res, indent=1, default=str))
    inv = res["invariants"]
    if plant is not None:
        fired = not inv[TARGET[plant]]
        print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {TARGET[plant]} ({len(seeds)} seeds ran)")
        return 0 if fired else 1
    green = all(inv.values())
    print(f"VERDICT {'GREEN' if green else 'RED'} (as built; "
          + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items())
          + f"; {len(seeds)} seeds x {N_WORLDS} worlds ran)")
    if args.record and green:
        from adaptive_apex.governance.gate_report import write_record
        tag = "_".join(str(s) for s in seeds)
        print("record:", write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                                      OUT / f"gate_seeds_{tag}.json"))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
