"""Monte Carlo gate for CL-240 — the store-floor file under several writers
(F58-TRACKED-LIVE-STORES, second fold; research `research/R-CL237-CL240-live-store-drift-and-floor-lock.md`).

THE DEFECT, from the row: `store_floor.Floors` read the floor file whole at
construction and wrote it whole on save with no lock and no re-read, so a
writer holding an older copy lowers floors another writer raised meanwhile —
the lost update, Berenson et al. 1995's P4 "r1[x]...w2[x]...w1[x]...c1" (A).

WHAT RUNS. Real OS processes (spawn) driving the REAL `Floors` class loaded
from a FILE, so one harness drives three designs:
  head       `git show HEAD:adaptive_apex/governance/store_floor.py` — the
             code the row describes, never a re-implementation of it
  candidate  the working tree's store_floor.py
  maxmerge   HEAD with a lock-free merge on save (re-read, keep the per-key
             maximum): the state-based CRDT design (Shapiro et al. 2011, A),
             the opposing design — REPORTED, never gated
Every store and floor file lives in a temp directory; the estate is never
read or written. Seeds fixed a priori (R1: 240 and 237 are the row ids) plus
one `--fresh` draw nobody chose.

ONE TRIAL. Three stores, one writer process each (the GUARDED layout: each
loop's guard owns disjoint keys), each appending a row then observing its
own store, `--iters` times. In every second trial a fourth process REWINDS
store 0 (which no writer observes) to half its rows mid-run and `accept`s it.

INVARIANTS, each over the CANDIDATE on every seed:
  I1 no lost raise     each key's final floor equals the size its own writer
                       last observed
  I2 accept stands     the accepted key holds the ACCEPTED floor, never the
                       old higher one resurrected
  I3 no bad reading    no writer reads SHRUNK / REWRITTEN / DELETED on a store
                       that only grew — every such reading is printed
  I4 no new raises     the candidate raises no more often than HEAD (a raise
                       is "not judged" and the guard fails open; a lock must
                       not buy correctness with availability) — every raise
                       is printed by type and message
  I5 dead holder       a process KILLED while holding the lock does not wedge
                       the floor: the next observe completes inside
                       LOCK_TIMEOUT. LockFileEx (A): the OS releases a dead
                       holder's lock but "the time it takes ... depends upon
                       available system resources", so the latency is
                       MEASURED and recorded, not assumed zero
  I6 discriminates     HEAD fails I1 or I2 on at least one seed — a gate that
                       cannot see the defect on the code that has it proves
                       nothing about the fix

Usage: py -3.14 scripts/mc_cl240_floor_lock.py [--seeds 240,237] [--fresh]
       [--trials 20] [--iters 150] [--arms head,candidate,maxmerge] [--record PATH]
Exit 0 GREEN, 1 RED.
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import multiprocessing as mp
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

REL = "adaptive_apex/governance/store_floor.py"
STORES = ("s/a.jsonl", "s/b.jsonl", "s/c.jsonl")
OK = ("GROWN", "SAME", "FIRST")


def _load(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod                 # dataclasses resolve through sys.modules
    spec.loader.exec_module(mod)
    return mod


def _cls(arm: str, src: str):
    mod = _load(src, f"_floor_{arm}_{os.getpid()}")
    if arm != "maxmerge":
        return mod.Floors

    class MaxMerge(mod.Floors):
        def _save(self):
            os.makedirs(self.root, exist_ok=True)
            try:
                with open(self.path, encoding="utf-8") as fh:
                    disk = json.load(fh)
            except (OSError, ValueError):
                disk = {}
            for k, v in self.floors.items():
                if k not in disk or int(v["bytes"]) >= int(disk[k]["bytes"]):
                    disk[k] = v
            self.floors = disk
            tmp = f"{self.path}.{os.getpid()}.tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(disk, fh, sort_keys=True, indent=1)
            from adaptive_apex.runtime.durable_replace import replace
            replace(tmp, self.path)
    return MaxMerge


# ------------------------------------------------------------ worker bodies
def _writer(arm, src, repo, root, store, iters, seed, q, started):
    last, bad, raises = None, [], []
    try:
        Floors = _cls(arm, src)
        rng = random.Random(seed)
        full = os.path.join(repo, store)
        for i in range(iters):
            if i == 1:
                started.set()
            with open(full, "ab") as fh:
                fh.write((json.dumps({"r": rng.random(), "pad": "x" * rng.randint(5, 200)}) + "\n").encode())
            try:
                r = Floors(repo, root).observe([store])[0]
            except Exception as exc:
                raises.append(f"{type(exc).__name__}: {str(exc)[:120]}")
                continue
            if r.state not in OK:
                bad.append(f"{r.state} floor={r.floor_bytes} now={r.now_bytes} {r.detail}")
            last = os.path.getsize(full)    # only this writer appends here
            if rng.random() < 0.3:
                time.sleep(rng.random() * 0.002)
    except BaseException as exc:            # a dead worker reports, never hangs
        raises.append(f"worker died {type(exc).__name__}: {exc}")
    q.put((store, last, bad, raises))


def _accepter(arm, src, repo, root, delay, q, started):
    raises = []
    try:
        Floors = _cls(arm, src)
        started.wait(120)
        time.sleep(delay)
        full = os.path.join(repo, STORES[0])
        with open(full, "rb") as fh:
            data = fh.read()
        with open(full, "wb") as fh:        # a planted rewind: half the rows
            fh.write(data[: data.rfind(b"\n", 0, len(data) // 2) + 1])
        for _ in range(50):                 # a person retries a refused accept
            try:
                row = Floors(repo, root).accept(STORES[0], "planted rewind (mc_cl240)", "2026-10-14")
                q.put(("accept", row["new"]["bytes"], [], raises))
                return
            except Exception as exc:
                raises.append(f"{type(exc).__name__}: {str(exc)[:120]}")
                time.sleep(0.01)
        q.put(("accept", None, ["accept never landed in 50 attempts"], raises))
    except BaseException as exc:
        q.put(("accept", None, [f"accepter died {type(exc).__name__}: {exc}"], raises))


def _holder(src, root, ready):
    mod = _load(src, f"_floor_hold_{os.getpid()}")
    from adaptive_apex.governance import locked_append as LA
    with LA.pair_lock(os.path.join(root, mod.FLOORS)):
        ready.set()
        time.sleep(600)                     # killed long before this


# ------------------------------------------------------------ one trial
def trial(arm, src, seed, iters, with_accept):
    tmp = tempfile.mkdtemp(prefix="mc_cl240_")
    try:
        repo, root = os.path.join(tmp, "repo"), os.path.join(tmp, "home")
        os.makedirs(os.path.join(repo, "s"))
        rng = random.Random(seed)
        for s in STORES:
            with open(os.path.join(repo, s), "wb") as fh:
                fh.write(b'{"seed": 1}\n')
        Floors = _cls(arm, src)
        if with_accept:                     # store 0 grows first, so its floor is high
            with open(os.path.join(repo, STORES[0]), "ab") as fh:
                for i in range(200):
                    fh.write((json.dumps({"i": i, "pad": "y" * 50}) + "\n").encode())
        Floors(repo, root).observe(list(STORES))
        ctx = mp.get_context("spawn")
        q, started = ctx.Queue(), ctx.Event()
        writers = STORES[1:] if with_accept else STORES
        procs = [ctx.Process(target=_writer, args=(arm, src, repo, root, s, iters,
                                                   rng.randrange(1 << 30), q, started))
                 for s in writers]
        if with_accept:
            procs.append(ctx.Process(target=_accepter, args=(arm, src, repo, root,
                                                             rng.random() * 0.05, q, started)))
        for p in procs:
            p.start()
        results = [q.get(timeout=600) for _ in procs]
        for p in procs:
            p.join(timeout=60)
        floors = Floors(repo, root).floors
        out = {"lost": [], "accept_undone": [], "bad": [], "raises": []}
        for store, last, bad, raises in results:
            out["bad"] += [f"{store}: {b}" for b in bad]
            out["raises"] += raises
            fl = floors.get(STORES[0] if store == "accept" else store)
            if store == "accept":
                if last is not None and (fl is None or int(fl["bytes"]) != last):
                    out["accept_undone"].append(f"accepted {last}, file holds {fl and fl['bytes']}")
            elif last is not None and (fl is None or int(fl["bytes"]) < last):
                out["lost"].append(f"{store}: floor {fl and fl['bytes']} < last observed {last}")
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def dead_holder(src):
    tmp = tempfile.mkdtemp(prefix="mc_cl240_dead_")
    try:
        repo, root = os.path.join(tmp, "repo"), os.path.join(tmp, "home")
        os.makedirs(os.path.join(repo, "s"))
        os.makedirs(root)
        with open(os.path.join(repo, STORES[0]), "wb") as fh:
            fh.write(b'{"a": 1}\n')
        ctx = mp.get_context("spawn")
        ready = ctx.Event()
        p = ctx.Process(target=_holder, args=(src, root, ready))
        p.start()
        if not ready.wait(120):
            p.kill()
            return {"ok": False, "detail": "holder never took the lock"}
        p.kill()
        p.join(30)
        mod = _load(src, f"_floor_dead_{os.getpid()}")
        t0 = time.monotonic()
        try:
            r = mod.Floors(repo, root).observe([STORES[0]])[0]
            dt = time.monotonic() - t0
            return {"ok": r.state == "FIRST" and dt < mod.LOCK_TIMEOUT,
                    "release_latency_s": round(dt, 3), "detail": r.state}
        except Exception as exc:
            return {"ok": False, "detail": f"{type(exc).__name__}: {exc}"}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run(seeds, trials, iters, srcs):
    report = {"seeds": seeds, "trials": trials, "iters": iters, "arms": {}}
    for arm, src in srcs.items():
        per = []
        for seed in seeds:
            rng = random.Random(seed)
            agg = {"seed": seed, "lost_trials": 0, "lost_keys": 0, "accept_trials": 0,
                   "accept_undone": 0, "bad": collections.Counter(), "raises": collections.Counter()}
            for t in range(trials):
                wa = t % 2 == 1
                r = trial(arm, src, rng.randrange(1 << 30), iters, wa)
                agg["lost_trials"] += bool(r["lost"])
                agg["lost_keys"] += len(r["lost"])
                agg["accept_trials"] += wa
                agg["accept_undone"] += bool(r["accept_undone"])
                agg["bad"].update(b.split(":", 1)[1].strip().split(" ")[0] for b in r["bad"])
                agg["raises"].update(x.split(":", 1)[0] for x in r["raises"])
                for x in r["bad"][:3] + r["raises"][:3]:
                    print(f"    {arm} seed {seed} trial {t}: {x}", flush=True)
            agg["bad"], agg["raises"] = dict(agg["bad"]), dict(agg["raises"])
            per.append(agg)
            print(f"  {arm:9s} seed {seed}: lost-raise trials {agg['lost_trials']}/{trials} "
                  f"({agg['lost_keys']} keys); accept undone {agg['accept_undone']}/{agg['accept_trials']}; "
                  f"bad readings {agg['bad'] or 0}; raises {agg['raises'] or 0}", flush=True)
        report["arms"][arm] = per
    return report


#: F118 / CL-461, a section 46.3 repair: the "head" arm is the code before CL-240's build, never HEAD,
#: which IS the build once it has landed (predicted before this repair, commit 229bee3c).
PRE_BUILD = "5ae97db1211b95ef81f01f3f2e2ccdee06a4245a"  # the parent of e1a98b3b


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="240,237")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--trials", type=int, default=20)
    ap.add_argument("--iters", type=int, default=150)
    ap.add_argument("--arms", default="head,candidate,maxmerge")
    ap.add_argument("--record")
    a = ap.parse_args(argv)
    seeds = [int(s) for s in a.seeds.split(",") if s]
    if a.fresh:
        seeds.append(int.from_bytes(os.urandom(4), "big") >> 2)
    scratch = tempfile.mkdtemp(prefix="mc_cl240_src_")
    try:
        head_src = os.path.join(scratch, "store_floor_head.py")
        blob = subprocess.run(["git", "-C", REPO, "show", f"{PRE_BUILD}:{REL}"],
                              capture_output=True, check=True).stdout
        with open(head_src, "wb") as fh:
            fh.write(blob)
        cand_src = os.path.join(REPO, REL)
        arms = a.arms.split(",")
        srcs = {k: v for k, v in (("head", head_src), ("candidate", cand_src),
                                  ("maxmerge", head_src)) if k in arms}
        report = run(seeds, a.trials, a.iters, srcs)
        report["candidate_is_head_blob"] = open(cand_src, "rb").read() == blob
        report["I5_dead_holder"] = dead_holder(cand_src) if "candidate" in srcs else {"ok": None}
        cand, head = report["arms"].get("candidate", []), report["arms"].get("head", [])
        n_raise = lambda arm: sum(sum(s["raises"].values()) for s in arm)
        # a check over an arm that did not run is NOT a pass (`all([])` is True)
        checks = {
            "I1_no_lost_raise": bool(cand) and all(s["lost_trials"] == 0 for s in cand),
            "I2_accept_stands": bool(cand) and all(s["accept_undone"] == 0 for s in cand),
            "I3_no_bad_reading": bool(cand) and all(not s["bad"] for s in cand),
            "I4_no_new_raises": bool(cand) and bool(head) and n_raise(cand) <= n_raise(head),
            "I5_dead_holder": bool(report["I5_dead_holder"].get("ok")),
            "I6_discriminates": any(s["lost_trials"] or s["accept_undone"] for s in head),
        }
        report["checks"] = checks
        failed = [k for k, v in checks.items() if not v]
        report["verdict"] = (("GREEN" if not failed else "RED")
                             + f" - {len(checks) - len(failed)} of {len(checks)} invariants hold; "
                             + f"{len(seeds) * a.trials} trials per arm, {len(srcs)} arm(s)"
                             + (f"; FAILED {failed}" if failed else ""))
        print("I5 dead holder:", report["I5_dead_holder"])
        print("VERDICT:", report["verdict"])
        if report["candidate_is_head_blob"]:
            print("NOTE: the candidate IS HEAD's blob - the fix is not on disk")
        if a.record:
            from adaptive_apex.governance.gate_report import write_record
            write_record(json.dumps(report, indent=1, sort_keys=True), a.record)
        return 0 if not failed else 1
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
