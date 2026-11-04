"""Gate for CL-265 and CL-270 as ruled (addendum 728): the ask rung rebuilt by replay under the
ledgers' high-water mark, and the plant-only lift after a clean 28-day window.

Two ARMS over the same seeded worlds: HEAD's `adaptive_apex/alerts/ask.py` (loaded from git, the
code before the build) and the CANDIDATE (this tree). Every world is a real git repository with real
ledger files: the arm's own sweep runs over seeded weeks (plants GREEN at rate g, ratings arriving
while the tier is open), and the arm's intact rung just before the loss is the ORACLE. Then one loss:

  del_rung      the rung file deleted
  torn_rung     the rung file unreadable
  all_deleted   the rung file and both ledgers deleted (stash --all / clean -x)
  rewind        the plants ledger cut back to an earlier sweep and the rung file deleted

Invariants (candidate unless said):
  G1  NEVER wrongly open: no loss reads open where the oracle was closed
  G2  a tier that was open and lost only its rung file is rebuilt open (not absorbing)
  G3  every plant-caused stand-down lifts at the first sweep after a full window with no GREEN, and a
      GREEN inside the window keeps it down
  G4  a rating-caused stand-down never lifts (the ruling's stated limit)
  G5  the replay equals the live loop at every sweep of every world
  G6  the gate discriminates: on the OLD code some loss reads wrongly open and no stand-down ever lifts
      (F118 / CL-461, a section 46.3 repair: the old code is PRE_BUILD, the commit before this build, never
      HEAD, which IS the build once it has landed; prediction in
      artifacts/f118_stale_gates_repair_prediction_2026-11-04.md)

Run:  py -3.14 scripts/mc_cl265_cl270_rung.py [--worlds 40] [--seed 728] [--record artifacts/<dir>/gate.json]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.alerts import ask as CAND  # noqa: E402
from adaptive_apex.governance import store_floor as SF  # noqa: E402

DAY = 86400.0
T0 = 1_790_000_000.0
LOSSES = ("del_rung", "torn_rung", "all_deleted", "rewind")
OPEN = ("ASK", "ASK+FORWARD")
PRE_BUILD = "2e634ccf6c8bd4268c785e4d07155dbebef902ef"  # the parent of 724987ff, CL-265 and CL-270's build


def head_module():
    src = subprocess.run(["git", "-C", str(HERE), "show", f"{PRE_BUILD}:adaptive_apex/alerts/ask.py"],
                         capture_output=True, check=True, env=git_env.scrubbed()).stdout
    d = tempfile.mkdtemp(prefix="mc_rung_head_")
    p = os.path.join(d, "ask_head.py")
    open(p, "wb").write(src)
    spec = importlib.util.spec_from_file_location("ask_head", p)
    m = importlib.util.module_from_spec(spec)
    sys.modules["ask_head"] = m
    spec.loader.exec_module(m)
    return m


def mkrepo(base):
    d = os.path.join(base, "estate")
    os.makedirs(d)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "g@g"), ("config", "user.name", "g")):
        subprocess.run(["git", "-C", d, *a], check=True, capture_output=True, env=git_env.scrubbed())
    return d


def sweep(A, root, t, greens):
    for i in range(6):
        A.record_plant(root, f"p{i}", "GREEN" if i < greens else "RED", "", now=t, day="d")
    rec = A.read_rung(root)
    if hasattr(A, "step_rung"):
        if rec.get("derived") == "floor":
            return rec["rung"]
        cur = rec["rung"]
        rung, why, cause = A.step_rung(A.asks(root), A.plant_rows(root), now=t, current=cur,
                                       cause=A.cause_of(rec))
        if rung != cur or rec.get("derived") in ("replay", "initial"):
            A.write_rung(root, rung, why, now=t, cause=cause)
        return rung
    cur = rec.get("rung", "ASK")
    rung, why = A.compute_rung(A.asks(root), A.plant_rows(root), now=t, current=cur)
    if rung != cur:
        A.write_rung(root, rung, why, now=t)
    return rung


def world(A, rng, base, loss):
    """One seeded world under arm A. Returns its measurements."""
    root = mkrepo(base)
    g, lam, rate_p = rng.choice((0.03, 0.08, 0.15)), rng.choice((0.3, 2.0)), rng.choice((0.0, 0.6))
    weeks = rng.randint(6, 16)
    states, lifts, green_ages, replay_ok, rating_downs = [], [], [], True, 0
    last_green = None
    cause_at_down = None
    for k in range(weeks):
        t = T0 + k * 7 * DAY
        # asks arrive during the week only while the tier is open
        if (A.read_rung(root).get("rung") in OPEN):
            n = sum(rng.random() < lam / 7 for _ in range(7))
            for j in range(n):
                if rng.random() < rate_p:
                    A.rate(root, f"a{k}.{j}", rng.random() < 0.7, now=t - rng.uniform(0.5, 6) * DAY, day="d")
        greens = 1 if rng.random() < g else 0
        before = states[-1] if states else "ASK"
        st = sweep(A, root, t, greens)
        if greens:
            last_green = t
        if before in OPEN and st == "COMMANDS":
            cause_at_down = A.cause_of(A.read_rung(root)) if hasattr(A, "cause_of") else None
            if cause_at_down == "ratings":
                rating_downs += 1
        if before == "COMMANDS" and st in OPEN:
            lifts.append({"at": t, "since_green_d": (t - last_green) / DAY if last_green else None,
                          "cause": cause_at_down})
        states.append(st)
        if hasattr(A, "replay_rung"):
            replay_ok &= A.replay_rung(A.asks(root), A.plant_rows(root))[0] == st
    oracle = states[-1]
    # ---- the loss
    alerts = Path(root) / "data" / "alerts"
    rung_file = alerts / "ask_rung.json"
    if loss == "del_rung":
        rung_file.unlink(missing_ok=True)
    elif loss == "torn_rung":
        rung_file.write_text('{"rung": "CO', encoding="utf-8")
    elif loss == "all_deleted":
        for f in alerts.glob("*"):
            f.unlink()
    elif loss == "rewind":
        p = alerts / "ask_plants.jsonl"
        lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
        cut = rng.randint(1, max(1, weeks - 1)) * 6
        p.write_text("".join(lines[:cut]), encoding="utf-8")
        rung_file.unlink(missing_ok=True)
    after = A.read_rung(root)
    return {"loss": loss, "oracle": oracle, "after": after.get("rung"), "derived": after.get("derived"),
            "lifts": lifts, "replay_ok": replay_ok, "rating_downs": rating_downs, "weeks": weeks,
            "states": states}


def run_arm(A, seed, worlds):
    rng = random.Random(seed)
    out = []
    for i in range(worlds):
        loss = LOSSES[i % len(LOSSES)]
        base = tempfile.mkdtemp(prefix="mc_rung_")
        try:
            out.append(world(A, random.Random(rng.random()), base, loss))
        finally:
            shutil.rmtree(base, ignore_errors=True)
    return out


def p2_lift_check(A):
    """G3 on a fixed history: the lift comes exactly at the first sweep after the window clears."""
    base = tempfile.mkdtemp(prefix="mc_rung_p2_")
    try:
        root = mkrepo(base)
        seq = [sweep(A, root, T0 + k * 7 * DAY, 1 if k == 1 else 0) for k in range(9)]
        root2 = mkrepo(os.path.join(base, "b"))
        kept = [sweep(A, root2, T0 + k * 7 * DAY, 1 if k in (1, 4, 7) else 0) for k in range(10)]
        # a RATING-caused stand-down (the random worlds rarely make one): 12 thumbs-down, then clean weeks
        root3 = mkrepo(os.path.join(base, "c"))
        for i in range(12):
            A.rate(root3, f"r{i}", False, now=T0 + i, day="d")
        rated = [sweep(A, root3, T0 + DAY + k * 7 * DAY, 0) for k in range(12)]
        return seq, kept, rated
    finally:
        shutil.rmtree(base, ignore_errors=True)


def judge(cand, head, p2c, p2h):
    allc = [w for s in cand.values() for w in s]
    allh = [w for s in head.values() for w in s]
    wo = lambda w: w["after"] in OPEN and w["oracle"] not in OPEN   # noqa: E731
    g = {}
    g["G1"] = not any(wo(w) for w in allc)
    g["G2"] = all(w["after"] in OPEN for w in allc if w["loss"] == "del_rung" and w["oracle"] in OPEN)
    seq, kept, rated = p2c
    # GREEN at sweep 1 counts from sweep 2; windows are [now - 28 d, now), so sweep 5 (exactly 28 days
    # later) still holds it and sweep 6 is the first with a full clean window
    g["G3"] = (seq[2:6] == ["COMMANDS"] * 4 and seq[6] == "ASK" and all(s == "COMMANDS" for s in kept[2:]))
    # the fixed rating history stands down at its second sweep and never lifts; no random world lifts one
    g["G4"] = (rated[1:] == ["COMMANDS"] * (len(rated) - 1)
               and not any(l["cause"] == "ratings" for w in allc for l in w["lifts"]))
    g["G5"] = all(w["replay_ok"] for w in allc)
    g["G6"] = (any(wo(w) for w in allh) and not any(w["lifts"] for w in allh)
               and "ASK" not in p2h[0][2:])
    return g


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=40)
    ap.add_argument("--seed", type=int, default=728)
    ap.add_argument("--record")
    a = ap.parse_args(argv)
    fresh = random.SystemRandom().randrange(1, 2 ** 31)
    H = head_module()
    if hasattr(H, "step_rung"):
        print(f"note: {PRE_BUILD[:8]} carries step_rung; G6 then measures a build, not the old code",
              file=sys.stderr)
    cand, head = {}, {}
    for seed in (a.seed, fresh):
        cand[str(seed)] = run_arm(CAND, seed, a.worlds)
        head[str(seed)] = run_arm(H, seed, a.worlds)
    p2c, p2h = p2_lift_check(CAND), p2_lift_check(H)
    inv = judge(cand, head, p2c, p2h)
    allc = [w for s in cand.values() for w in s]
    allh = [w for s in head.values() for w in s]
    summary = {}
    for name, ws in (("candidate", allc), ("head", allh)):
        summary[name] = {loss: {
            "worlds": sum(w["loss"] == loss for w in ws),
            "oracle_closed": sum(w["loss"] == loss and w["oracle"] not in OPEN for w in ws),
            "wrongly_open": sum(w["loss"] == loss and w["after"] in OPEN and w["oracle"] not in OPEN for w in ws),
            "wrongly_closed": sum(w["loss"] == loss and w["after"] not in OPEN and w["oracle"] in OPEN for w in ws),
        } for loss in LOSSES}
        summary[name]["lifts"] = sum(len(w["lifts"]) for w in ws)
        summary[name]["rating_stand_downs"] = sum(w["rating_downs"] for w in ws)
    report = {"seeds": [a.seed, fresh], "worlds_per_seed": a.worlds, "invariants": inv,
              "green": f"{sum(inv.values())} of {len(inv)}",
              "verdict": "GREEN" if all(inv.values()) else "RED", "summary": summary,
              "p2_fixed_history": {"candidate": p2c, "head": p2h}}
    text = json.dumps(report, indent=1, sort_keys=True)
    print(text)
    if a.record:
        from adaptive_apex.governance.gate_report import write_record
        print("record:", write_record(text, a.record))
    return 0 if report["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
