"""Gate for the two builds addendum 715's ratification made owed in F58, and
the fault its break test found beside them (2026-10-15, session prod-07).

  R-CL240-1, as ratified: on a floor-lock timeout the daemon manager PRINTS
    and RECORDS a not-judged note instead of starting the loop silently, and
    never stops a running loop on it. The break test (`f58/partC_*` in
    `artifacts/breaktest_provisionals_2026-10-14/`) wedged a live holder and
    every loop started unchecked with nothing printed.
  Fault candidate 3: `git clean -fd` deletes an EXPOSED evidence store and
    the drift receipt reads GREEN (`f58/drift_loss.py`).

Two ARMS, each a source tree: HEAD (a throwaway worktree passed with
`--head-tree`) and the CANDIDATE (this tree). Every trial is REAL processes:
a holder process takes `locked_append.pair_lock` on the floor file and is
then KILLED; the guards run in a separate worker process importing the arm's
own `scripts/daemon_manager.py`; the stores are a fresh git repository per
trial. Timeouts are scaled down (`--timeout`): what is under test is what
the manager DOES on a timeout, not the 30 s value, which the ratification
kept on the break test's own measurement.

Invariants, all on the candidate unless said:
  G1  a wedged guard prints NOT JUDGED and records one row, for every call
  G2  a wedged guard never refuses: `start` proceeds, `stop-running` stops nothing
  G3  unwedged, a store planted to have gone backwards is still REFUSED, and
      no not-judged row is written (no regression, no false note)
  G4  after the holder is killed, the guard judges again
  G5  an exposed evidence store deleted by `git clean -fd` reads `lost`; the
      twin left on disk reads nothing lost
  G6  the gate discriminates: on HEAD the wedge prints nothing and the
      deletion reads GREEN, in every trial

Run:  py -3.14 scripts/mc_f58_ratified_followups.py --head-tree <worktree of HEAD>
        [--trials 20] [--seed 715] [--record artifacts/<folder>/gate.json]
"""
from __future__ import annotations

import argparse
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from adaptive_apex.governance import git_env  # noqa: E402
LOOPS = ("creation", "tester", "fabric")
E_STORES = ("data/loop_state/bg_parked.jsonl", "data/alerts/ask_plants.jsonl",
            "data/alerts/asks.jsonl")


def _git(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, env=git_env.scrubbed())


def _mkrepo(base):
    repo = os.path.join(base, "r")
    os.makedirs(repo)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "g@g"),
              ("config", "user.name", "g"), ("config", "core.autocrlf", "false")):
        _git(repo, *a)
    with open(os.path.join(repo, "README"), "w") as fh:
        fh.write("gate\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "base")
    return repo


# ------------------------------------------------------------------ workers
def _imports(tree):
    sys.path.insert(0, os.path.join(tree, "scripts"))
    sys.path.insert(0, tree)
    from adaptive_apex.governance import live_stores as LS
    from adaptive_apex.governance import store_floor as SF
    import daemon_manager as dm
    return LS, SF, dm


def worker_guard(tree, repo, timeout, calls):
    LS, SF, dm = _imports(tree)
    dm.ROOT = repo
    SF.LOCK_TIMEOUT = timeout
    out = []
    for loop, action in calls:
        buf = io.StringIO()
        with redirect_stdout(buf):
            ret = dm._store_guard(loop, action)
        out.append({"loop": loop, "action": action, "ret": ret, "printed": buf.getvalue()})
    nj = os.path.join(LS.home(repo), "guard_not_judged.jsonl")
    rows = sum(1 for ln in open(nj, encoding="utf-8") if ln.strip()) if os.path.exists(nj) else 0
    print(json.dumps({"calls": out, "not_judged_rows": rows}))


def worker_holder(tree, path, ready):
    sys.path.insert(0, tree)
    from adaptive_apex.governance.locked_append import pair_lock
    with pair_lock(path):
        open(ready, "w").close()
        time.sleep(600)


def worker_drift(tree, repo, rel, delete):
    LS, _SF, _dm = _imports(tree)
    full = os.path.join(repo, rel)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as fh:
        fh.write('{"a":1}\n{"a":2}\n')
    before = LS.drift(repo)
    if hasattr(LS, "note_seen"):                 # the nightly's order: read, then note
        LS.note_seen(repo, "2026-10-15")
    if delete:
        _git(repo, "clean", "-fdq")
    after = LS.drift(repo)
    print(json.dumps({"exposed_before": before["exposed"],
                      "after": {k: v for k, v in after.items() if v},
                      "on_disk": os.path.exists(full)}))


def _run(args, timeout=120):
    r = subprocess.run([sys.executable, os.path.abspath(__file__), *args],
                       capture_output=True, text=True, timeout=timeout)
    lines = [ln for ln in r.stdout.splitlines() if ln.startswith("{")]
    if not lines:
        raise RuntimeError(f"worker {args[0]} failed: {r.stderr[-800:]}")
    return json.loads(lines[-1])


# ------------------------------------------------------------------ one trial
def trial(tree, rng, timeout):
    base = tempfile.mkdtemp(prefix="mc_f58f_")
    try:
        repo = _mkrepo(base)
        sys.path.insert(0, tree)
        # floors taken over a real store per guarded loop
        store = "data/trials/kc4_pool.jsonl"
        os.makedirs(os.path.join(repo, "data/trials"), exist_ok=True)
        with open(os.path.join(repo, store), "w") as fh:
            fh.write("".join('{"i":%d}\n' % i for i in range(rng.randint(5, 40))))
        g0 = _run(["guard", tree, repo, "30", "creation:start"])
        floors = None
        r = subprocess.run([sys.executable, "-c",
                            "import sys;sys.path.insert(0,sys.argv[1]);"
                            "from adaptive_apex.governance import live_stores as LS;"
                            "print(LS.home(sys.argv[2]))", tree, repo],
                           capture_output=True, text=True)
        floors = os.path.join(r.stdout.strip(), "floors.json")
        # wedge: a holder PROCESS takes the floor lock
        ready = os.path.join(base, "ready")
        h = subprocess.Popen([sys.executable, os.path.abspath(__file__), "holder", tree,
                              floors, ready])
        t0 = time.time()
        while not os.path.exists(ready):
            if time.time() - t0 > 30:
                raise RuntimeError("holder never took the lock")
            time.sleep(0.01)
        calls = [f"{lp}:start" for lp in LOOPS] + ["creation:stop-running"]
        rng.shuffle(calls)
        wedged = _run(["guard", tree, repo, str(timeout), *calls])
        h.kill()
        h.wait()
        after_kill = _run(["guard", tree, repo, "30", "creation:start"])
        # unwedged plant: the store went backwards
        with open(os.path.join(repo, store), "w") as fh:
            fh.write('{"i":0}\n')
        planted = _run(["guard", tree, repo, "30", "creation:start"])
        # the deleted exposed evidence store, and its twin
        rel = rng.choice(E_STORES)
        lost_base = tempfile.mkdtemp(prefix="mc_f58l_", dir=base)
        gone = _run(["drift", tree, _mkrepo(lost_base), rel, "1"])
        twin_base = tempfile.mkdtemp(prefix="mc_f58t_", dir=base)
        kept = _run(["drift", tree, _mkrepo(twin_base), rel, "0"])
        return {"g0": g0, "wedged": wedged, "after_kill": after_kill, "planted": planted,
                "gone": gone, "kept": kept, "rel": rel}
    finally:
        shutil.rmtree(base, ignore_errors=True)


def judge(cand, head):
    def wedged_ok(t):
        cs = t["wedged"]["calls"]
        return (all("NOT JUDGED" in c["printed"] for c in cs)
                and t["wedged"]["not_judged_rows"] - t["g0"]["not_judged_rows"] == len(cs))
    g = {}
    g["G1"] = all(wedged_ok(t) for t in cand)
    g["G2"] = all(c["ret"] is None for t in cand for c in t["wedged"]["calls"])
    g["G3"] = all(t["planted"]["calls"][0]["ret"] and "REFUSED" in t["planted"]["calls"][0]["ret"]
                  and t["planted"]["not_judged_rows"] == t["wedged"]["not_judged_rows"]
                  and t["g0"]["not_judged_rows"] == 0 for t in cand)
    g["G4"] = all("NOT JUDGED" not in t["after_kill"]["calls"][0]["printed"]
                  and t["after_kill"]["calls"][0]["ret"] is None for t in cand)
    g["G5"] = all(t["gone"]["after"].get("lost") == [t["rel"]] and not t["gone"]["on_disk"]
                  and "lost" not in t["kept"]["after"] and t["kept"]["on_disk"] for t in cand)
    g["G6"] = all(all(c["printed"] == "" and c["ret"] is None for c in t["wedged"]["calls"])
                  and "lost" not in t["gone"]["after"] and not t["gone"]["after"].get("exposed")
                  for t in head)
    return g


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if argv and argv[0] == "guard":
        tree, repo, T = argv[1], argv[2], float(argv[3])
        return worker_guard(tree, repo, T, [tuple(c.split(":")) for c in argv[4:]])
    if argv and argv[0] == "holder":
        return worker_holder(*argv[1:4])
    if argv and argv[0] == "drift":
        return worker_drift(argv[1], argv[2], argv[3], argv[4] == "1")
    ap = argparse.ArgumentParser()
    ap.add_argument("--head-tree", required=True)
    ap.add_argument("--trials", type=int, default=20)
    ap.add_argument("--seed", type=int, default=715)
    ap.add_argument("--timeout", type=float, default=0.3)
    ap.add_argument("--record")
    a = ap.parse_args(argv)
    fresh = random.SystemRandom().randrange(1, 2 ** 31)
    report = {"seeds": {}, "trials_per_arm_per_seed": a.trials, "timeout_s": a.timeout}
    allc, allh = [], []
    for seed in (a.seed, fresh):
        rc, rh = random.Random(seed), random.Random(seed)
        cand = [trial(HERE, rc, a.timeout) for _ in range(a.trials)]
        head = [trial(os.path.abspath(a.head_tree), rh, a.timeout) for _ in range(a.trials)]
        report["seeds"][str(seed)] = {
            "invariants": judge(cand, head),
            "head_wedge_printed_nothing": sum(all(c["printed"] == "" for c in t["wedged"]["calls"])
                                              for t in head),
            "head_deleted_store_read_green": sum(not t["gone"]["after"] for t in head),
            "cand_not_judged_rows_per_wedge": sorted({t["wedged"]["not_judged_rows"]
                                                      for t in cand}),
            "sample_cand_line": cand[0]["wedged"]["calls"][0]["printed"].strip()[:300],
        }
        allc += cand
        allh += head
    inv = judge(allc, allh)
    report["invariants"] = inv
    report["verdict"] = "GREEN" if all(inv.values()) else "RED"
    report["green"] = f"{sum(inv.values())} of {len(inv)}"
    text = json.dumps(report, indent=1, sort_keys=True)
    print(text)
    if a.record:
        sys.path.insert(0, HERE)
        from adaptive_apex.governance.gate_report import write_record
        print("record:", write_record(text, a.record))
    return 0 if report["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main() or 0)
