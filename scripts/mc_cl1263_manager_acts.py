"""CL-1263 gate: the Loop Manager's every act is a row, a standing verdict is still one row per episode, and the
page for a loop that stays down names the recorded cause (R-CL1263-1, PROVISIONAL).

    py -3.14 scripts/mc_cl1263_manager_acts.py                 # fixed seeds
    py -3.14 scripts/mc_cl1263_manager_acts.py --seed N        # plus a fresh one
    py -3.14 scripts/mc_cl1263_manager_acts.py --record        # through gate_report.write_record

Pre-registered in research/R-CL1263-manager-acts-unrecorded.md section 4 (commit 63fa5258), before this script
and before any build code.
  G1  the live deploy_decisions.jsonl replayed through the built record(): rows in = rows out (648 predicted).
  G2  planted sequences: the built record() equals TRUTH (every act a row; a standing verdict a row when it
      differs in action or fp_disk from the loop's previous ROW) in every world.
  G3  the gate's own plants (acts deduplicated too; no dedup; LAUNCH_REFUSED as an act) each differ from TRUTH.
  G4  a planted boot: 15 loops STARTed again on their last fingerprint give 15 rows.
  G5  the page: the LAUNCH_REFUSED reason named; the "no recorded refusal" line; a guard refusal named only when
      dated on or after the newest act; an up loop no page; an unreadable record still pages; keys daemon:<name>.

Reads the live tree read-only (data/daemon/deploy_decisions.jsonl). Every row this gate causes is written by
deploy_gate.record into a TemporaryDirectory; guard refusals are passed in memory. Writes nothing else but its
own record under --record.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rules                                       # noqa: E402
from adaptive_apex.governance import deploy_gate as DG                       # noqa: E402
from adaptive_apex.governance import gate_report                             # noqa: E402

FIXED_SEEDS = (20261211, 1263)
RECORD = REPO / "artifacts" / "mc_cl1263_manager_acts" / "run_2026-12-11.json"
LIVE = pathlib.Path(os.environ.get("AMOS_LIVE_ROOT", r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"))
PREDICTED_G1 = 648
WORLDS = 200
ACTS = ("START", "START_UNCOMMITTED", "RESTART", "RESTART_RELEASE")
STANDING = ("DEFER_UNCOMMITTED", "REFUSE_PREFLIGHT", "REFUSE_TAMPERED", "NOT_JUDGED", "LAUNCH_REFUSED")

R24 = {
    "red": ["a real decision row is lost or duplicated in replay (G1)",
            "the built record differs from TRUTH in any planted world (G2)",
            "a plant (acts deduplicated, no dedup, LAUNCH_REFUSED as an act) never differs from TRUTH (G3)",
            "a boot's restarts onto unchanged code are not 15 rows (G4)",
            "the down page drops or invents a cause, changes its key, or is suppressed by an unreadable record (G5)"],
    "green": ["rows in = rows out on the live record (G1)",
              "TRUTH reproduced exactly in every planted world (G2), with every plant caught (G3)",
              "15 boot rows (G4)", "the six page cases (G5)"],
    "same_path": "plants and the built record() run on the same seeded event sequences; only the dedup rule differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}


def _rows(root):
    p = os.path.join(root, DG.DECISIONS)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def _put(root, loop, action, fp, note=""):
    return DG.record(root, DG.Decision(action, loop, note=note), head="h", fp_running=None, fp_disk=fp)


# ------------------------------------------------------------------ G1
def g1():
    fails, src = [], LIVE / DG.DECISIONS
    if not src.exists():
        return dict(g1_fails=[f"live record absent: {src}"], g1_in=0, g1_out=0)
    with open(src, encoding="utf-8") as fh:
        live = [json.loads(l) for l in fh if l.strip()]
    with tempfile.TemporaryDirectory() as td:
        for r in live:
            extra = {k: v for k, v in r.items() if k not in
                     ("loop", "action", "head", "fp_running", "fp_disk", "uncommitted", "new_findings", "note", "at")}
            DG.record(td, DG.Decision(r["action"], r["loop"], list(r.get("uncommitted") or []),
                                      list(r.get("new_findings") or []), r.get("note") or ""),
                      head=r.get("head") or "", fp_running=r.get("fp_running"), fp_disk=r.get("fp_disk"),
                      extra=extra or None)
        out = _rows(td)
    if len(out) != len(live):
        fails.append(f"G1: {len(live)} rows in, {len(out)} out")
    if [(r["loop"], r["action"]) for r in out] != [(r["loop"], r["action"]) for r in live]:
        fails.append("G1: the replayed sequence differs from the live one")
    return dict(g1_fails=fails, g1_in=len(live), g1_out=len(out), g1_predicted=PREDICTED_G1,
                g1_count_moved=len(live) != PREDICTED_G1)


# ------------------------------------------------------------------ G2 / G3
def _world(rng):
    loops = [f"L{i}" for i in range(rng.randint(1, 15))]
    events = []
    for lp in loops:
        fps = [f"fp{j}" for j in range(rng.randint(1, 4))]
        for _ in range(rng.randint(5, 80)):
            kind = rng.choice(ACTS + STANDING)
            events.append((lp, kind, rng.choice(fps)))
    rng.shuffle(events)
    return events


def _apply(events, mode):
    """The expected rows under a dedup rule: 'truth', 'old', 'none', 'launch_act'."""
    last, out = {}, []
    for lp, kind, fp in events:
        prev = last.get(lp)
        same = prev is not None and prev == (kind, fp)
        if mode == "none":
            keep = True
        elif mode == "old":
            keep = not same
        elif mode == "launch_act":
            keep = kind in ACTS + ("LAUNCH_REFUSED",) or not same
        else:
            keep = kind in ACTS or not same
        if keep:
            out.append((lp, kind, fp))
            last[lp] = (kind, fp)
    return out


def g2_g3(seed):
    rng = random.Random(seed)
    fails, caught = [], {"old": 0, "none": 0, "launch_act": 0}
    for w in range(WORLDS):
        events = _world(rng)
        truth = _apply(events, "truth")
        with tempfile.TemporaryDirectory() as td:
            for lp, kind, fp in events:
                _put(td, lp, kind, fp)
            built = [(r["loop"], r["action"], r["fp_disk"]) for r in _rows(td)]
        if built != truth:
            fails.append(f"seed {seed} world {w}: built {len(built)} rows, TRUTH {len(truth)}")
        for m in caught:
            if _apply(events, m) != truth:
                caught[m] += 1
    g3 = [f"seed {seed}: plant {m} never differs from TRUTH" for m, c in caught.items() if c == 0]
    return dict(seed=seed, worlds=WORLDS, g2_fails=fails[:10], g2_fail_count=len(fails),
                g3_plant_worlds_differing=caught, g3_fails=g3)


# ------------------------------------------------------------------ G4
def g4():
    with tempfile.TemporaryDirectory() as td:
        for i in range(15):
            _put(td, f"loop{i}", "START", "f")
        before = len(_rows(td))
        for i in range(15):
            _put(td, f"loop{i}", "START", "f")
        added = len(_rows(td)) - before
    return dict(g4_added=added, g4_fails=[] if added == 15 else [f"G4: a boot added {added} rows, not 15"])


# ------------------------------------------------------------------ G5
def g5():
    fails = []
    with tempfile.TemporaryDirectory() as td:
        _put(td, "regime", "START", "f")
        _put(td, "regime", "LAUNCH_REFUSED", "f", note="no release environment at X")
        _put(td, "fabric", "START", "f")
        _put(td, "tester", "START", "f")
        alive = {"regime": False, "fabric": False, "tester": True}
        cands, diags = rules.daemons_down(alive, root=td)
        by = {c.source_id: c for c in cands}
        if "tester" in by:
            fails.append("G5 (iv): an up loop was paged")
        if any(c.key != f"daemon:{c.source_id}" for c in cands):
            fails.append("G5 (vi): a key is not daemon:<name>")
        if "regime" not in by or not any("no release environment at X" in l for l in by["regime"].lines):
            fails.append("G5 (i): the LAUNCH_REFUSED reason is not on the page")
        if "fabric" not in by or not any("no recorded refusal" in l for l in by["fabric"].lines):
            fails.append("G5 (ii): the 'no recorded refusal' line is missing")
        today = __import__("datetime").datetime.now(__import__("datetime").timezone.utc).date().isoformat()
        old = [{"loop": "fabric", "on": "2000-01-01", "action": "start", "reason": "OLD SHRUNK"}]
        new = [{"loop": "fabric", "on": today, "action": "start", "reason": "NEW SHRUNK"}]
        if "OLD SHRUNK" in rules.down_cause(td, "fabric", guard_rows=old):
            fails.append("G5 (iii): a guard refusal older than the newest act was named")
        if "NEW SHRUNK" not in rules.down_cause(td, "fabric", guard_rows=new):
            fails.append("G5 (iii): a guard refusal on the newest act's day was not named")
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, DG.DECISIONS))          # a directory where the record is: unreadable
        cands, diags = rules.daemons_down({"regime": False}, root=td)
        if len(cands) != 1:
            fails.append("G5 (v): an unreadable record suppressed the page")
    return dict(g5_fails=fails)


def run(seeds):
    out = {"r24": R24}
    out.update(g1())
    out["planted"] = [g2_g3(s) for s in seeds]
    out.update(g4())
    out.update(g5())
    fails = (out["g1_fails"] + out["g4_fails"] + out["g5_fails"]
             + [f for p in out["planted"] for f in p["g2_fails"] + p["g3_fails"]])
    out["verdict"] = "GREEN" if not fails else f"RED ({len(fails)} failure(s))"
    out["failures"] = fails
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    res = run(list(FIXED_SEEDS) + (a.seed or []))
    text = json.dumps(res, indent=1, default=str)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
