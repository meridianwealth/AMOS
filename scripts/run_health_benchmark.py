"""The health-checker benchmark — register `I31 HC-BENCHMARK`.

    py -3.14 scripts/run_health_benchmark.py                 # seed 1 + a fresh seed
    py -3.14 scripts/run_health_benchmark.py --seeds 1,2,3   # the fixed set only
    py -3.14 scripts/run_health_benchmark.py --classes K03,K09 --no-record

Plants one fresh instance of every fault class into a temporary copy of the
estate, runs the REAL nightly (`scripts/run_health_checker.py`) inside each
copy, and reports caught over planted. The classes, the planters and the
judging rule are in `adaptive_apex/health/benchmark.py`; read its docstring
before trusting a figure printed here.

Two halves, printed separately:
  * the FIXED seeds are the ratchet — an instance that was caught must stay
    caught, and a fall exits 2;
  * the FRESH seed is drawn from the run day, has never been planted before,
    and is the figure that answers the owner's standard.

~~It reads the live estate~~ *(struck 2026-11-30, F20 / CL-993: it read the tree it was run from, and a
session's worktree carries no live stores under ARCH-06 §28.F; the 2026-11-29 row, d2eb8a15, was such a run.)*
It copies its OWN tree's code and the LIVE tree's stores (`benchmark.stores_root`, the §28.F resolver), refuses
to record a run whose stores are not the live tree's, and records the store root on every row; the ratchet
reads only rows taken on the live stores (`benchmark.ratchet_previous`). It writes only a temporary directory and, unless
`--no-record` is given, one appended row in
`artifacts/health_benchmark/history.jsonl`. The live health store is never
written: the nightly runs with the copy as its working directory. Git is
~~asked read-only questions against the live object store (`GIT_OPTIONAL_LOCKS`
off)~~ *(struck 2026-10-23, CL-358: it was not read-only — GIT_DIR named the live
`.git` and a harness inside the nightly committed "base" to the live branch)*.
Each copy now carries its OWN repository (`git_env.private_clone`: objects
hardlinked, origin removed), so the sections that need a history are not dark
and every git write lands in the copy.

The wall clock is read once, here at the edge.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as _dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import git_env, repo_watch  # noqa: E402
from adaptive_apex.health import benchmark as bm            # noqa: E402

HISTORY = os.path.join(REPO, "artifacts", "health_benchmark", "history.jsonl")
#: F20 / CL-993: the root the copies take their stores from (the live tree, from a worktree or a release).
STORES = bm.stores_root(REPO)
NIGHTLY = os.path.join("scripts", "run_health_checker.py")
#: The nightly's own seed is held fixed so a control and a plant differ in
#: the plant alone. (Its fresh-seed rule, H9, is about its drills.)
NIGHTLY_SEED = "7"


def _remove(path: str) -> None:
    """Remove a working copy. A plain rmtree left directories behind on
    Windows (ten of them by 2026-10-02): a file a copy inherited read-only
    cannot be deleted until it is made writable."""
    def retry(func, target, _exc):
        try:
            os.chmod(target, 0o700)
            func(target)
        except OSError:
            pass
    shutil.rmtree(path, onerror=retry)


def _env(work: str) -> dict:
    """CL-358 (2026-10-23): the copy carries its OWN repository
    (`git_env.private_clone`, made before the nightly runs), so the child
    gets NO GIT_DIR. Before this, GIT_DIR named the LIVE .git and a harness's
    scratch commit landed on the live branch (fb81af0)."""
    return git_env.scrubbed(GIT_OPTIONAL_LOCKS="0", PYTHONIOENCODING="utf-8",
                            PYTHONDONTWRITEBYTECODE="1")


def run_one(base: str, scratch: str, label: str, run_on: str, now: float,
            klass=None, seed=None, benign=False, keep=False) -> dict:
    """Clone, plant (or not), run the nightly, observe, discard."""
    work = os.path.join(scratch, label)
    bm.clone(base, work)
    git_env.private_clone(REPO, work)            # CL-358: the copy's own history
    out = {"label": label, "klass": klass, "seed": seed, "benign": benign}
    try:
        if klass is not None:
            try:
                p = bm.plant(klass, work, seed, run_on, now, benign=benign)
            except bm.PlantUnavailable:
                out["unavailable"] = True
                return out
            out["plant"] = p
        before = bm.store_lengths(work)
        t0 = time.time()
        r = subprocess.run(
            [sys.executable, NIGHTLY, "--run-on", run_on, "--seed", NIGHTLY_SEED],
            cwd=work, env=_env(work), capture_output=True, text=True,
            encoding="utf-8", errors="replace")
        out["seconds"] = round(time.time() - t0, 1)
        out["rc"] = r.returncode
        out["stderr_tail"] = r.stderr[-600:]
        out["obs"] = bm.observe(work, before)
        return out
    finally:
        if not keep:
            _remove(work)


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="1",
                    help="the fixed (ratchet) seeds, comma-separated")
    ap.add_argument("--no-fresh", action="store_true",
                    help="skip the fresh, date-drawn seed")
    ap.add_argument("--classes", default=",".join(sorted(bm.PLANTERS)))
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--no-record", action="store_true")
    ap.add_argument("--keep", action="store_true",
                    help="keep the working copies (for reading a plant)")
    args = ap.parse_args()

    now = time.time()                                  # THE ONE CLOCK READ
    run_on = _dt.date.fromtimestamp(now).isoformat()
    fixed = [int(s) for s in args.seeds.split(",") if s.strip()]
    fresh = None if args.no_fresh else int(run_on.replace("-", ""))
    classes = [c for c in args.classes.split(",") if c.strip()]

    stores_live = bm.stores_are_live(STORES)
    refusal = bm.record_refusal(STORES)
    if refusal and not args.no_record:                 # CL-993: never record a store-less run
        print("REFUSED to record: " + refusal)
        return 4
    scratch = tempfile.mkdtemp(prefix="hc_bench_")
    base = os.path.join(scratch, "base")
    t0 = time.time()
    bm.make_estate_copy(REPO, base, stores=STORES)
    print(f"estate copied to {base} in {time.time() - t0:.0f}s "
          f"(code {REPO}, stores {STORES}, live stores: {stores_live})", flush=True)

    jobs = [("ctlA", None, None, False)]
    for seed in fixed + ([fresh] if fresh is not None else []):
        for k in classes:
            jobs.append((f"{k}_s{seed}", k, seed, False))
            if k in bm.TWINNED:
                jobs.append((f"{k}_s{seed}_twin", k, seed, True))
    results = {}
    try:
        results["ctlA"] = run_one(base, scratch, "ctlA", run_on, now,
                                  keep=args.keep)
        if results["ctlA"].get("rc") != 0:
            print("the nightly did not run cleanly in an unplanted copy; "
                  "nothing can be graded\n" + results["ctlA"].get(
                      "stderr_tail", ""))
            return 3
        print(f"control A: {results['ctlA']['seconds']}s, "
              f"{len(results['ctlA']['obs'].receipts)} receipts", flush=True)
        with cf.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            futs = {pool.submit(run_one, base, scratch, label, run_on, now,
                                k, seed, benign, args.keep): label
                    for label, k, seed, benign in jobs[1:]}
            for fut in cf.as_completed(futs):
                results[futs[fut]] = fut.result()
                print(f"  ran {futs[fut]}", flush=True)
        results["ctlB"] = run_one(base, scratch, "ctlB", run_on, now,
                                  keep=args.keep)
    finally:
        if not args.keep:
            _remove(scratch)

    control = results["ctlA"]["obs"]
    noise = bm.noise_keys(control, results["ctlB"]["obs"])
    rows = []
    for label, k, seed, benign in jobs[1:]:
        if benign:
            continue
        res = results[label]
        row = {"klass": k, "name": bm.CLASSES[k][0], "seed": seed,
               "fresh": seed == fresh}
        if res.get("unavailable"):
            row.update(grade="NOT PLANTED", target="no candidate target in "
                       "this copy", evidence=[])
        elif res.get("rc") != 0:
            row.update(grade="NOT PLANTED", target=res["plant"].target,
                       evidence=["the nightly exited "
                                 f"{res.get('rc')} on this plant: "
                                 + res.get("stderr_tail", "")[-300:]])
            row["nightly_failed"] = True
        else:
            twin = results.get(label + "_twin")
            twin_obs = twin.get("obs") if twin and not twin.get(
                "unavailable") else None
            v = bm.judge(res["obs"], control, res["plant"], noise, twin_obs)
            row.update(grade=v.grade, target=res["plant"].target,
                       evidence=list(v.evidence[:3]),
                       twinned=twin_obs is not None)
        rows.append(row)

    fixed_rows = [r for r in rows if not r["fresh"]]
    fresh_rows = [r for r in rows if r["fresh"]]
    hist = []
    if os.path.exists(HISTORY):
        with open(HISTORY, encoding="utf-8") as fh:
            hist = [json.loads(line) for line in fh if line.strip()]
    previous = bm.ratchet_previous(hist)                # CL-993: rows on the live stores only
    fell = bm.regressions(previous, fixed_rows) if stores_live else []

    print()
    for r in sorted(rows, key=lambda r: (r["fresh"], r["seed"], r["klass"])):
        print(f"{'fresh' if r['fresh'] else 'fixed'} s{r['seed']:<9} "
              f"{r['klass']} {r['name']:<26} {r['grade']:<14} {r['target'][:110]}")
        for e in r["evidence"][:2]:
            print(f"      {e[:210]}")
    ff, fr = bm.figure(fixed_rows), bm.figure(fresh_rows)
    print(f"\nFIXED seeds {fixed}: caught {ff['caught']} of {ff['planted']} "
          f"planted")
    if fresh is not None:
        print(f"FRESH seed {fresh}: caught {fr['caught']} of {fr['planted']} "
              "planted  <- the foresight figure")
    print(f"noise: {len(noise)} receipt(s) differ between two unplanted runs")
    unplantable = sorted(k for k, v in bm.FAULT_CLASS.items()
                         if v.startswith(bm.K00))
    print(f"not plantable (K00): {len(unplantable)} of "
          f"{len(bm.FAULT_CLASS)} logged faults")
    for line in fell:
        print("REGRESSION: " + line)

    if not args.no_record:
        os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
        try:
            head = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                                  cwd=REPO, capture_output=True,
                                  text=True).stdout.strip()
        except OSError:
            head = ""
        from adaptive_apex.governance.locked_append import open_append
        with open_append(HISTORY, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "run_on": run_on, "head": head, "fixed_seeds": fixed,
                "fresh_seed": fresh, "classes": classes,
                "noise_receipts": len(noise),
                "control_seconds": results["ctlA"]["seconds"],
                "figure_fixed": ff, "figure_fresh": fr,
                "regressions": fell, "rows": rows,
                "stores": {"root": STORES, "live": stores_live, "code_root": REPO}},
                sort_keys=True) + "\n")
        print(f"recorded: {os.path.relpath(HISTORY, REPO)}")
        # H68 on the record as it now stands (I21).
        from adaptive_apex.health import detector_changes as dc
        print("\nDETECTOR GATE (H68), on the record:")
        for reg, v in dc.gate_all(REPO):
            print(f"  {reg.change.change_id:5s} "
                  f"{'ADOPTED' if v.adopted else 'REFUSED — shadow':17s} "
                  f"{reg.change.detector}"
                  + ("" if v.adopted else f"  [{', '.join(v.failed_checks)}]"))
    return 2 if fell else 0


if __name__ == "__main__":
    with repo_watch.watched("health_benchmark", REPO):   # CL-358: report mode
        rc = main()
    sys.exit(rc)
