r"""Replay gate for F140 / CL-607: which thinning of the close's heaviest gates saves time without deferring a red?

    py -3.14 scripts/mc_cl607_heavy_gates.py [--heavy-s 1800] [--out PATH]

THE RECORD, NOT A SIMULATION. Every queued close (`data/governance/close_queue.jsonl`): its owner, its hand-out day and
its pinned head give its FOLD, the owner's own commits since the hand-out up to that head, and their changed paths.
Every real gate run (`data/governance/gate_verdicts.jsonl`) gives each gate's mean run time and, for a close, its
verdict at that head. A gate is HEAVY when its mean run time is at least `--heavy-s` (a priori 1800 s: half an hour
is more than a close's whole non-gate work).

OPTIONS (CL-560 left "whether and how to thin" open; R-CL591-1 already built the wider selection):
  O0  today: every gate the fold selects runs at close
  O1  heavy gates never run at close; the nightly promotion, which runs every gate on the working line, catches
      them within a day
  O2  a heavy gate runs at close only on a DIRECT hit: the fold changed the gate's own file or a module it imports
      directly; otherwise it is left to the nightly
MEASURES, per option: heavy gate-hours run at close; heavy runs that read RED or TIMEOUT at a close head (`deferred`,
reds the close would not have seen and the nightly would, up to a day later).

PRE-REGISTERED (written 2026-11-10 before the first run):
  R1  every option is scored on at least 5 closes with a heavy gate selected, else the comparison is UNMEASURED
  R2  the recommendation is O2 if it saves at least 40% of O0's heavy close-hours and defers no RED; else O1 if it
      defers no RED; else O0 (no thinning)
  R3  the replay honours its own definitions: a plant fold that changes a heavy gate's own file is a direct hit,
      and one that changes only a module two imports away is not; and on the REAL index the direct imports are
      fewer than the transitive closure. AMENDED after the first run, stated: that run read the transitive closure
      as direct (O2 saved 0%), and its plant used a hand-made dict, so it could not see it.
The recommendation is printed; choosing it is Hussain's ruling. Exit 0 when R1 and R3 hold, 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))


def _git(*args):
    from adaptive_apex.governance import git_env
    r = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=git_env.scrubbed())
    return r.stdout if r.returncode == 0 else ""


def fold_paths(session: str, since: str, head: str) -> set:
    paths = set()
    rows = _git("log", "--first-parent", f"--since={since}T00:00:00Z", "--format=%H%x1f%(trailers:key=Commit-Session,"
                "valueonly,separator=%x2c)", head)
    for ln in rows.splitlines():
        sha, _, who = ln.partition("\x1f")
        if who.strip().split(",")[0].strip() == session:
            paths |= set(_git("show", "--name-only", "--format=", sha).split())
    return paths


def direct_hit(gate: str, changed: set, imports: dict) -> bool:
    return gate in changed or bool(changed & set(imports.get(gate, ())))


def score(closes, mean_s, verdict, imports, wide, heavy_s):
    out = {o: {"hours": 0.0, "deferred": 0, "deferred_gates": []} for o in ("O0", "O1", "O2")}
    with_heavy = 0
    for c in closes:
        sel = {g for g, cl in wide.items() if c["changed"] & (cl | {g})}
        heavy = [g for g in sel if mean_s.get(g, 0) >= heavy_s]
        if heavy:
            with_heavy += 1
        for g in heavy:
            h = mean_s[g] / 3600
            v = verdict.get((g, c["head"]))
            bad = v in ("RED", "TIMEOUT")
            out["O0"]["hours"] += h
            if bad:
                out["O1"]["deferred"] += 1
                out["O1"]["deferred_gates"].append(g)
            if direct_hit(g, c["changed"], imports):
                out["O2"]["hours"] += h
            elif bad:
                out["O2"]["deferred"] += 1
                out["O2"]["deferred_gates"].append(g)
    for o in out:
        out[o]["hours"] = round(out[o]["hours"], 2)
    return out, with_heavy


def plants(imports) -> list:
    fails = []
    g, im = "scripts/mc_plant.py", {"scripts/mc_plant.py": {"adaptive_apex/a.py"}}
    if not direct_hit(g, {g}, im):
        fails.append("R3: a fold changing the gate's own file is not a direct hit")
    if direct_hit(g, {"adaptive_apex/far.py"}, im):
        fails.append("R3: a module two imports away read as a direct hit")
    return fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--heavy-s", type=float, default=1800.0)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import close_queue as CQ
    from adaptive_apex.governance import gate_closure as GC
    from adaptive_apex.governance import live_root as LR
    live = Path(LR.live_root(REPO))
    rows = [json.loads(ln) for ln in (live / "data/governance/gate_verdicts.jsonl").read_text(
        encoding="utf-8", errors="replace").splitlines() if ln.strip()]
    tot, n = defaultdict(float), defaultdict(int)
    verdict = {}
    for r in rows:
        g = r.get("gate")
        tot[g] += r.get("seconds") or 0
        n[g] += 1
        if r.get("side") == "head":
            verdict[(g, r.get("commit"))] = r.get("verdict")
    mean_s = {g: tot[g] / n[g] for g in tot}
    from adaptive_apex.governance import test_select as TS
    scanned = TS.scan(REPO)
    idx = GC.indices(scanned)
    # DIRECT imports, depth one, from the scan itself: `indices()["imports"]` is the TRANSITIVE import closure, and
    # the first run of this gate read it as direct, so O2 could save nothing (0%); found by reading its own output
    direct = {g: set(scanned["imports"].get(g, ())) for g in idx["wide"]}
    state = AS.load()
    closes = []
    for j in CQ.fold(CQ.read(live / CQ.RECORD_REL)).values():
        hand = next((x for x in reversed(state.get(j.cluster, [])) if x.session == j.session
                     and (x.handed_on or "") <= j.submitted[:10]), None)
        if hand is None or not j.at_head:
            continue
        closes.append({"id": j.id, "head": j.at_head, "changed": fold_paths(j.session, hand.handed_on, j.at_head)})
    res, with_heavy = score(closes, mean_s, verdict, direct, idx["wide"], a.heavy_s)
    fails = plants(direct)
    # R3 on the REAL index: a heavy gate's direct imports are strictly fewer than its transitive closure
    if direct and all(len(direct[g]) >= len(idx["imports"].get(g, ())) for g in direct if idx["imports"].get(g)):
        fails.append("R3: the direct index equals the transitive one; O2 would read the wide selection")
    if with_heavy < 5:
        fails.append(f"R1: only {with_heavy} closes selected a heavy gate; the comparison is UNMEASURED")
    o0, o2 = res["O0"]["hours"], res["O2"]["hours"]
    saved = (o0 - o2) / o0 if o0 else 0.0
    rec = ("O2" if saved >= 0.40 and res["O2"]["deferred"] == 0 else
           "O1" if res["O1"]["deferred"] == 0 else "O0")
    heavy = sorted(g for g, s in mean_s.items() if s >= a.heavy_s)
    for o, r in res.items():
        print(f"{o}: heavy close-hours {r['hours']:7.2f}  deferred reds {r['deferred']:3d}  {sorted(set(r['deferred_gates']))}")
    print(f"closes replayed {len(closes)}, with a heavy gate selected {with_heavy}; heavy gates {len(heavy)}; "
          f"O2 saves {saved:.0%} of O0's heavy close-hours")
    print("RECOMMENDATION (R2):", rec)
    out = {"heavy_s": a.heavy_s, "heavy_gates": heavy, "closes": len(closes), "closes_with_heavy": with_heavy,
           "options": res, "o2_saving": round(saved, 4), "recommendation": rec, "fails": fails,
           "verdict": "GREEN" if not fails else "RED"}
    print("VERDICT", out["verdict"], *fails, sep="\n  ")
    if a.out:
        from adaptive_apex.governance import gate_report
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        gate_report.write_record(json.dumps(out, indent=1), a.out)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
