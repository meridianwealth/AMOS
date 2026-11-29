"""Monte Carlo gate for F58 / CL-167 — the live stores out of git, their
evidence snapshots, and the residual guard, run END TO END on throwaway repos
with the REAL modules: `safe_commit.plan/land` (the untrack act),
`evidence_snapshot.take/restore_to/holds`, `store_floor.restart_guard`,
`AppendOnlyMonitor` with an out-of-tree baseline, and
`ledger_stage.snapshot_citations`. No daemon and no live store is touched;
every repo is under the temp folder and deleted.

INVARIANTS (each must hold on every seed):
  I1 rewind-proof   after the untrack act, `stash`, `stash -u`,
                    `checkout -- .`, `reset --hard HEAD`, `clean -fd` leave
                    the store byte-identical
  I2 residual seen  every operation git still lets rewind or delete it —
                    `stash --all`, `clean -fdx`, checkout / switch / reset /
                    restore onto a pre-untrack tree, revert of the untrack —
                    is read SHRUNK/DELETED/REWRITTEN by the floor, RED by the
                    monitor, and REFUSED by the restart guard; the floor
                    stays refused on a second look
  I3 recoverable    the evidence branch survives every operation in I2,
                    `restore_to` returns exactly the captured rows, and
                    switching to the evidence branch leaves the live store
                    byte-identical (the prefixed layout)
  I4 healthy quiet  a store that only grows under a concurrent appender over
                    many cycles: floor GROWN/SAME, monitor GREEN, guard OK,
                    zero false refusals; no snapshot ever holds a torn row
  I5 citations      the stager refuses the caller's own addendum citing a
                    D/E store with no snapshot, passes it with a holding
                    token, refuses a token whose snapshot does not hold the
                    store, and only NAMES a peer's
  I6 commit route   safe_commit refuses to commit a live store, refuses to
                    untrack a fixture, and untracks a live store leaving its
                    file on disk unchanged
  I7 one branch     concurrent snapshot takers leave ONE linear evidence
                    history; every landed snapshot is on it, every loser said,
                    and the tip holds every racer's row unless it was refused
  I8 copies inert   an estate copy run under the real git dir (the smoke
                    test, the benchmark) is refused and the evidence branch
                    is unchanged

PLANTS (each re-breaks one design decision and MUST turn the gate RED):
  --plant-tracked-baseline  the monitor's baseline back in the tree, tracked
                            (the estate's monitor before F58) -> I2
  --plant-skip-missing      a missing store reads SKIPPED (before F58) -> I2
  --plant-same-path-layout  snapshots at the stores' own paths -> I3
  --plant-no-guard          the restart guard always allows -> I2
  --plant-lower-floor       a shrunk store lowers its floor -> I2
  --plant-whole-read        the snapshot reads the whole file, torn row and
                            all -> I4
  --plant-copy-snapshots    an estate copy counts as the live tree -> I8

Usage: py -3.14 scripts/mc_f58_live_stores.py [--seeds 167,58] [--fresh]
       [--plant-...] [--record artifacts/<new name>.json]
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import evidence_snapshot as ES  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.governance import ledger_stage  # noqa: E402
from adaptive_apex.governance import live_stores as LS  # noqa: E402
from adaptive_apex.governance import safe_commit as SC  # noqa: E402
from adaptive_apex.governance import store_floor as SF  # noqa: E402
from adaptive_apex.health.checkers import architecture as ARCH  # noqa: E402

R24 = {
    "red": ["--plant-tracked-baseline: the monitor's baseline tracked in the tree -> I2 RED",
            "--plant-skip-missing: a missing store reads SKIPPED -> I2 RED",
            "--plant-same-path-layout: snapshots at the live paths -> I3 RED",
            "--plant-no-guard: the restart guard always allows -> I2 RED",
            "--plant-lower-floor: a shrunk store lowers its floor -> I2 RED",
            "--plant-whole-read: the snapshot keeps a torn last row -> I4 RED",
            "--plant-copy-snapshots: an estate copy under the real git dir counts as live -> I8 RED"],
    "green": ["the unplanted run: I1-I7 hold on every seed; a growing store under a "
              "concurrent appender is never refused (I4)"],
    "same_path": "the same throwaway repo, the same real modules and the same seeded "
                 "operations; each plant changes one function's behaviour only",
    "seeds": {"fixed": [167, 58], "fresh": "the run's clock seed, printed"},
}

STORE = "data/trials/kc4_pool.jsonl"         # a D store GUARDED for `creation`
FIXTURE = "data/backtests/fixture.csv"       # an F file, stays tracked
SAFE_OPS = ["stash", "stash -u", "checkout -- .", "reset --hard HEAD", "clean -fd"]
RESIDUAL_OPS = ["stash --all", "clean -fdx", "checkout PRE", "switch old",
                "reset --hard PRE", "restore --source PRE", "revert untrack"]


def sh(repo, *args, check=False, env=None):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True,
                          env=git_env.scrubbed(**(env or {})), check=check)


def rows(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as fh:
        return fh.read().count(b"\n")


def content(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as fh:
        return fh.read()


def append(path, rng, n):
    with open(path, "a", newline="\n") as fh:
        for _ in range(n):
            fh.write(json.dumps({"r": rng.random(), "pad": "x" * rng.randint(10, 400)}) + "\n")


# --------------------------------------------------------------- plants
@contextlib.contextmanager
def planted(name):
    saved = []

    def patch(obj, attr, val):
        saved.append((obj, attr, getattr(obj, attr)))
        setattr(obj, attr, val)
    if name == "skip-missing":
        orig = ARCH.AppendOnlyMonitor.check_and_update

        def cau(self, p):
            return "SKIPPED" if not os.path.exists(p) else orig(self, p)
        patch(ARCH.AppendOnlyMonitor, "check_and_update", cau)
    elif name == "same-path-layout":
        patch(ES, "PREFIX", "")
    elif name == "no-guard":
        patch(SF, "restart_guard", lambda repo, loop, **k: SF.GuardVerdict(loop, True))
    elif name == "lower-floor":
        orig_obs = SF.Floors.observe

        def obs(self, rels, save=True):
            out = orig_obs(self, rels, save=save)
            for r in out:
                if r.state in ("SHRUNK", "REWRITTEN", "DELETED"):
                    full = os.path.join(self.repo, r.path)
                    if os.path.exists(full):
                        sz = os.path.getsize(full)
                        self.floors[r.path] = {"bytes": sz, "tail": SF._tail_sha(full, sz)}
                    else:
                        self.floors.pop(r.path, None)
            self._save()
            return out
        patch(SF.Floors, "observe", obs)
    elif name == "copy-snapshots":
        patch(LS, "is_live_tree", lambda repo: True)
    elif name == "whole-read":
        def whole(path):
            try:
                with open(path, "rb") as fh:
                    return fh.read(), ""
            except FileNotFoundError:
                return None, "absent"
        patch(ES, "read_consistent", whole)
    try:
        yield
    finally:
        for obj, attr, val in reversed(saved):
            setattr(obj, attr, val)


# --------------------------------------------------------------- the world
def make_world(seed, plant):
    """A repo in the TRACKED era, then the untrack act through safe_commit."""
    rng = random.Random(seed)
    d = tempfile.mkdtemp(prefix="f58_")
    sh(d, "init", "-q", "-b", "main", check=True)
    sh(d, "config", "user.email", "t@t"); sh(d, "config", "user.name", "t")
    sh(d, "config", "core.autocrlf", "false")
    for sub in ("data/trials", "data/backtests", "data/health"):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    append(os.path.join(d, STORE), rng, rng.randint(15, 30))
    with open(os.path.join(d, FIXTURE), "w") as fh:
        fh.write("a,b\n1,2\n")
    with open(os.path.join(d, "code.py"), "w") as fh:
        fh.write("x = 1\n")
    sh(d, "add", "-A"); sh(d, "commit", "-qm", "tracked era", check=True)
    pre = sh(d, "rev-parse", "HEAD").stdout.decode().strip()
    sh(d, "branch", "old")
    # the act, through the real route
    with open(os.path.join(d, ".gitignore"), "w", newline="\n") as fh:
        fh.write(LS.gitignore_block([STORE]))
    p = SC.plan(d, [".gitignore"], untrack=[STORE])
    if p.reasons:
        raise RuntimeError(f"the untrack act was refused: {p.reasons}")
    SC.land(d, p, "untrack the live store (F58 world)")
    SC.sync_index(d, [".gitignore", STORE])
    append(os.path.join(d, STORE), rng, rng.randint(15, 30))   # live rows after the act
    # baselines: floor + monitor + the first snapshot
    base = os.path.join(d, ".git", "amos-test")
    if plant == "tracked-baseline":
        mon_base = os.path.join(d, "data", "health")
    else:
        mon_base = os.path.join(base, "append_only")
    return d, pre, rng, base, mon_base


def baseline(d, base, mon_base, plant, day="2026-10-12"):
    SF.Floors(d, base).observe([STORE])
    mon = ARCH.AppendOnlyMonitor(root=os.path.join(d, "data", "health"), baseline_root=mon_base)
    mon.check_and_update(os.path.join(d, STORE))
    if plant == "tracked-baseline":       # the baseline file is committed with the state
        sh(d, "add", "-f", "data/health/" + ARCH.SNAPSHOT_BASENAME)
        sh(d, "commit", "-qm", "baseline tracked")
    return ES.take(d, day, paths=[STORE], reason="gate")


def run_op(d, op, pre):
    if op == "checkout PRE":
        return sh(d, "checkout", "-q", pre)
    if op == "switch old":
        return sh(d, "switch", "-q", "old")
    if op == "reset --hard PRE":
        return sh(d, "reset", "--hard", "-q", pre)
    if op == "restore --source PRE":
        return sh(d, "restore", "--source", pre, STORE)
    if op == "revert untrack":
        return sh(d, "revert", "--no-edit", "HEAD")
    return sh(d, *op.split())


# --------------------------------------------------------------- invariants
def i1(seed, plant):
    out = {}
    for op in SAFE_OPS:
        d, pre, rng, base, mon_base = make_world(seed, plant)
        try:
            before = content(os.path.join(d, STORE))
            run_op(d, op, pre)
            out[op] = content(os.path.join(d, STORE)) == before
        finally:
            shutil.rmtree(d, ignore_errors=True)
    return all(out.values()), out


def i2_i3(seed, plant):
    seen, recover = {}, {}
    for op in RESIDUAL_OPS:
        d, pre, rng, base, mon_base = make_world(seed, plant)
        try:
            snap = baseline(d, base, mon_base, plant)
            append(os.path.join(d, STORE), rng, 3)
            SF.Floors(d, base).observe([STORE])
            mon = ARCH.AppendOnlyMonitor(root=os.path.join(d, "data", "health"),
                                         baseline_root=mon_base)
            mon.check_and_update(os.path.join(d, STORE))
            before_rows = rows(os.path.join(d, STORE))
            r = run_op(d, op, pre)
            after_rows = rows(os.path.join(d, STORE))
            changed = after_rows != before_rows
            fl = SF.Floors(d, base).observe([STORE])[0].state
            fl2 = SF.Floors(d, base).observe([STORE])[0].state
            mon = ARCH.AppendOnlyMonitor(root=os.path.join(d, "data", "health"),
                                         baseline_root=mon_base)
            mv = mon.check_and_update(os.path.join(d, STORE))
            g = SF.restart_guard(d, "creation", root=base)
            seen[op] = {"changed": changed, "before": before_rows, "after": after_rows,
                        "floor": fl, "floor_again": fl2, "monitor": mv, "guard_ok": g.ok,
                        "git_rc": r.returncode}
            # I3: the evidence branch survives and restores the captured rows
            tip = ES.newest(d)
            out = os.path.join(d, ".git", "restored.jsonl")
            ok3 = tip == snap.commit
            if ok3:
                e = ES.restore_to(d, tip, STORE, out)
                ok3 = rows(out) == e["rows"]
            recover[op] = ok3
        finally:
            shutil.rmtree(d, ignore_errors=True)
    bad = {op: v for op, v in seen.items()
           if not v["changed"]
           or v["floor"] not in ("SHRUNK", "DELETED", "REWRITTEN")
           or v["floor_again"] not in ("SHRUNK", "DELETED", "REWRITTEN")
           or v["monitor"] != "RED" or v["guard_ok"]}
    # the prefixed layout: switching to the evidence branch never touches the store
    d, pre, rng, base, mon_base = make_world(seed, plant)
    try:
        baseline(d, base, mon_base, plant)
        before = content(os.path.join(d, STORE))
        sh(d, "switch", "-q", ES.BRANCH)
        on_ev = content(os.path.join(d, STORE))
        sh(d, "switch", "-q", "main")
        back = content(os.path.join(d, STORE))
        layout_ok = on_ev == before and back == before
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return (not bad, {"detected": seen, "missed": bad}), \
        (all(recover.values()) and layout_ok, {"restored": recover, "layout_ok": layout_ok})


def i4(seed, plant, cycles=12):
    d, pre, rng, base, mon_base = make_world(seed, plant)
    refusals, torn_captured, mons = 0, 0, []
    try:
        baseline(d, base, mon_base, plant)
        path = os.path.join(d, STORE)
        stop = [False]

        def appender():
            r2 = random.Random(seed + 1)
            while not stop[0]:
                with open(path, "a", newline="\n") as fh:
                    row = json.dumps({"r": r2.random(), "pad": "y" * r2.randint(10, 3000)}) + "\n"
                    cut = r2.randint(1, len(row) - 1)
                    fh.write(row[:cut]); fh.flush()       # a row in progress, visibly
                    time.sleep(0.001)
                    fh.write(row[cut:])
        t = threading.Thread(target=appender)
        t.start()
        try:
            for c in range(cycles):
                time.sleep(0.01)
                g = SF.restart_guard(d, "creation", root=base)
                refusals += not g.ok
                mon = ARCH.AppendOnlyMonitor(root=os.path.join(d, "data", "health"),
                                             baseline_root=mon_base)
                mons.append(mon.check_and_update(path))
                s = ES.take(d, f"2026-10-{12 + (c % 15):02d}", paths=[STORE], reason="gate")
                if s.commit:
                    data = ES._git(d, "show", f"{s.commit}:{ES.PREFIX}{STORE}").stdout
                    torn_captured += bool(data) and not data.endswith(b"\n")
        finally:
            stop[0] = True
            t.join()
    finally:
        shutil.rmtree(d, ignore_errors=True)
    ok = refusals == 0 and torn_captured == 0 and all(m in ("GREEN", "SKIPPED") for m in mons)
    return ok, {"cycles": cycles, "false_refusals": refusals, "torn_rows_captured": torn_captured,
                "monitor": sorted(set(mons))}


def i5(seed, plant):
    d, pre, rng, base, mon_base = make_world(seed, plant)
    try:
        snap = baseline(d, base, mon_base, plant)
        head = "# L\n\n## Addendum 1 — old\nbody\nRULINGS: none.\nFILES: none.\n"
        cite = f"`{STORE}`"

        def add(n, extra):
            return head + f"\n## Addendum {n} — new\ncites {cite}{extra}\nRULINGS: none.\nFILES: none.\n"
        r_none, _ = ledger_stage.snapshot_citations(head, add(2, ""), d, mine=[2])
        r_held, _ = ledger_stage.snapshot_citations(head, add(2, f" evidence@{snap.commit[:12]}"),
                                                    d, mine=[2])
        r_bad, _ = ledger_stage.snapshot_citations(
            head, add(2, f" evidence@{sh(d, 'rev-parse', 'main').stdout.decode()[:12]}"), d, mine=[2])
        r_peer, cites = ledger_stage.snapshot_citations(head, add(3, ""), d, mine=[2])
        ok = bool(r_none) and not r_held and bool(r_bad) and not r_peer and \
            any(c.state == "NO_TOKEN" and not c.mine for c in cites)
        return ok, {"refused_untokened": bool(r_none), "passed_held": not r_held,
                    "refused_foreign_token": bool(r_bad), "peer_named_not_refused": not r_peer}
    finally:
        shutil.rmtree(d, ignore_errors=True)


def i6(seed, plant):
    d, pre, rng, base, mon_base = make_world(seed, plant)
    try:
        on_disk = content(os.path.join(d, STORE))
        tracked_now = sh(d, "ls-files", STORE).stdout.decode().strip()
        refuse_commit = SC.plan(d, [STORE]).reasons
        refuse_fixture = SC.plan(d, [], untrack=[FIXTURE]).reasons
        ok = (not tracked_now and on_disk is not None and bool(refuse_commit)
              and bool(refuse_fixture))
        return ok, {"untracked_and_on_disk": not tracked_now and on_disk is not None,
                    "commit_refused": bool(refuse_commit), "fixture_untrack_refused": bool(refuse_fixture)}
    finally:
        shutil.rmtree(d, ignore_errors=True)


def i7(seed, plant, racers=6):
    d, pre, rng, base, mon_base = make_world(seed, plant)
    try:
        baseline(d, base, mon_base, plant)
        results = []
        # Appends go under a lock, as the estate's writers do (CL-100's
        # `locked_append`): unlocked appends from several handles lose a row
        # on Windows (measured 2 of 40 runs, six writers), which is the
        # harness failing, not the snapshot.
        wlock = threading.Lock()

        def taker(i):
            with wlock, open(os.path.join(d, STORE), "a", newline="\n") as fh:
                fh.write(json.dumps({"racer": i}) + "\n")
            try:
                s = ES.take(d, "2026-10-13", paths=[STORE], reason=f"racer {i}", attempts=3)
                results.append(("landed", s.commit))
            except ES.SnapshotError as exc:
                results.append(("refused", str(exc)[:80]))
        ts = [threading.Thread(target=taker, args=(i,)) for i in range(racers)]
        [t.start() for t in ts]; [t.join() for t in ts]
        chain = ES._git(d, "rev-list", ES.REF).stdout.decode().split()
        landed = [c for k, c in results if k == "landed" and c]
        linear = all(len(ES._git(d, "rev-list", "--parents", "-n1", c).stdout.decode().split()) <= 2
                     for c in chain)
        # no captured state lost: a racer whose take found nothing new saw its
        # own row already in the tip, so the tip must hold EVERY racer's row
        # unless that racer was refused and said so
        tip_rows = ES._git(d, "show", f"{ES.REF}:{ES.PREFIX}{STORE}").stdout.decode()
        refused_n = sum(k == "refused" for k, _ in results)
        file_rows = content(os.path.join(d, STORE)).decode()
        missing = [i for i in range(racers) if json.dumps({"racer": i}) in file_rows
                   and json.dumps({"racer": i}) not in tip_rows]
        ok = (all(c in chain for c in landed) and linear and len(results) == racers
              and len(missing) <= refused_n)
        return ok, {"landed": len(landed), "refused_said": refused_n,
                    "branch_length": len(chain), "linear": linear,
                    "racer_rows_missing_from_tip": missing}
    finally:
        shutil.rmtree(d, ignore_errors=True)


def i8(seed, plant):
    """An estate COPY run under the real git dir (the smoke test's and the
    benchmark's shape) takes no snapshot and leaves the evidence branch
    exactly as it was — found by running the build, 2026-10-12."""
    d, pre, rng, base, mon_base = make_world(seed, plant)
    work = tempfile.mkdtemp(prefix="f58_copy_")
    saved = {k: os.environ.get(k) for k in ("GIT_DIR", "GIT_WORK_TREE")}
    try:
        snap = baseline(d, base, mon_base, plant)
        os.makedirs(os.path.join(work, "data", "trials"))
        with open(os.path.join(work, STORE), "w", newline="\n") as fh:
            fh.write('{"planted": 1}\n' * 50)
        pt = git_env.pointed(os.path.join(d, ".git"), work)     # CL-358: never the live git dir
        os.environ.update({k: pt[k] for k in git_env.SETTER_VARS})
        try:
            ES.take(work, "2026-10-13", paths=[STORE], reason="copy run")
            refused = False
        except ES.SnapshotError:
            refused = True
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    try:
        tip = ES.newest(d)
        ok = refused and tip == snap.commit
        return ok, {"copy_refused": refused, "branch_unchanged": tip == snap.commit}
    finally:
        shutil.rmtree(d, ignore_errors=True)
        shutil.rmtree(work, ignore_errors=True)


def run(seeds, plant):
    per_seed = {}
    with planted(plant):
        for seed in seeds:
            r = {}
            r["I1"] = i1(seed, plant)
            r["I2"], r["I3"] = i2_i3(seed, plant)
            r["I4"] = i4(seed, plant)
            r["I5"] = i5(seed, plant)
            r["I6"] = i6(seed, plant)
            r["I7"] = i7(seed, plant)
            r["I8"] = i8(seed, plant)
            per_seed[seed] = {k: {"holds": v[0], "detail": v[1]} for k, v in r.items()}
    failed = sorted({k for s in per_seed.values() for k, v in s.items() if not v["holds"]})
    return {"plant": plant or None, "seeds": seeds, "failed": failed,
            "verdict": "GREEN" if not failed else "RED", "per_seed": per_seed}


PLANTS = ["tracked-baseline", "skip-missing", "same-path-layout", "no-guard",
          "lower-floor", "whole-read", "copy-snapshots"]
EXPECT = {"tracked-baseline": "I2", "skip-missing": "I2", "same-path-layout": "I3",
          "no-guard": "I2", "lower-floor": "I2", "whole-read": "I4", "copy-snapshots": "I8"}


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):                       # pragma: no cover
        pass
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", default="167,58")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--all-plants", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    ap.add_argument("--record")
    a = ap.parse_args(argv)
    seeds = [int(x) for x in a.seeds.split(",") if x]
    if a.fresh:
        fresh = int(time.time()) % 100000                      # a fresh seed, printed
        print(f"fresh seed: {fresh}")
        seeds.append(fresh)
    chosen = [p for p in PLANTS if getattr(a, "plant_" + p.replace("-", "_"))]
    report = {"gate": "mc_f58_live_stores", "R24": R24}
    if a.all_plants or not chosen:
        base = run(seeds, "")
        report["unplanted"] = base
        print(f"UNPLANTED: {base['verdict']}  failed={base['failed']}")
    plants_run = PLANTS if a.all_plants else chosen
    report["plants"] = {}
    for p in plants_run:
        r = run(seeds[:1], p)
        caught = EXPECT[p] in r["failed"]
        report["plants"][p] = {"failed": r["failed"], "expected": EXPECT[p], "caught": caught}
        print(f"PLANT {p:18s}: {'RED' if r['failed'] else 'GREEN'}  failed={r['failed']}  "
              f"expected {EXPECT[p]} -> {'caught' if caught else 'MISSED'}")
    green = report.get("unplanted", {}).get("verdict", "GREEN") == "GREEN"
    plants_ok = all(v["caught"] for v in report["plants"].values())
    n = len(report["plants"])
    report["verdict"] = ("GREEN" if green and plants_ok else "RED") + \
        f" ({n} plant(s) run, {sum(v['caught'] for v in report['plants'].values())} caught)"
    print("VERDICT:", report["verdict"])
    out = gate_report.write_report(report, "mc_f58_live_stores.json", record=a.record)
    print(f"report: {out}")
    return 0 if report["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
