"""R-CL932-1's step-4 break-test: does the nightly smoke test's bound END a hang, and what may it be?

Pre-registration: research/R-CL932-nightly-smoke-budget-options.md section 6, committed (158137c0) before this
script existed. It judges the PROVISIONAL `guarded_run` in `adaptive_apex/governance/test_deadline.py` (built
after this script is committed) against the shape the test has at 579d8b7f, carried literally below. H1-H4 on
three deterministic stand-ins; C1 measures the cleanup allowance on real estate copies of this tree; R1 replays
the post-fix rows of the live durations store (read-only).

    py -3.14 scripts/mc_r_cl932_1_hang_guard.py [--copies 3] [--store <test_durations.jsonl>] [--out FILE]

No randomness is drawn, so there is no seed (registered).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

R24 = {
    "red": [
        "H1: the as-built call (subprocess.run, capture_output, timeout 20 s) on a stand-in whose child holds stdout "
        "has NOT returned by 80 s (the hazard; reported either way).",
        "H3: guarded_run on a stand-in cut inside step s3 returns a timeout reading whose message names s3 open.",
    ],
    "green": [
        "H2: guarded_run on the hanging stand-in returns by 80 s and no PID of its tree is alive afterwards.",
        "H4: guarded_run on a stand-in that exits at once returns rc 0, no timeout, within 30 s, with its line.",
        "C1: 3600 - 205 - CLEANUP_S >= 1200, CLEANUP_S = 2x the worst of N measured cleanups, rounded up to 10 s.",
    ],
    "same_path": "H1 and H2 run the same stand-in in the same mode; only the runner differs (as built vs guarded_run).",
    "seeds": {"fixed": [], "fresh": "none: the plants are deterministic processes and nothing is drawn"},
}

BOUND_PLANT_S = 20
GIVE_UP_S = 80
COPY_AND_CLONE_S = 205          # section 4, measured at 05c166c0
FLOOR_S = 1200                  # section 5: about 1.3x today's nightly; below it O5' is dropped
FIX = "27ace47f"
KEY = "tests/test_health_nightly_smoke.py"
DEFAULT_STORE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\governance\test_durations.jsonl"

STAND_IN = r'''
import os, subprocess, sys, time
mode, pidfile = sys.argv[1], sys.argv[2]
sys.path.insert(0, sys.argv[3])
if mode == "hang":
    c = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)"])
    open(pidfile, "w").write(f"{os.getpid()} {c.pid}")
    print("hang: child started", flush=True)
    time.sleep(600)
elif mode == "slow":
    from adaptive_apex.health import nightly_phases as NP
    open(pidfile, "w").write(f"{os.getpid()}")
    s = NP.Steps(time.time)
    s.begin()
    s.mark("s1"); time.sleep(1)
    s.mark("s2"); time.sleep(1)
    s.mark("s3"); sys.stdout.flush(); time.sleep(600)
else:
    open(pidfile, "w").write(f"{os.getpid()}")
    print("ok: done", flush=True)
'''


def alive(pid: int) -> bool:
    r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True)
    return str(pid) in r.stdout


def pids(pidfile: str):
    try:
        return [int(x) for x in open(pidfile).read().split()]
    except (OSError, ValueError):
        return []


def as_built(argv, cwd, timeout):
    """The test's call at 579d8b7f, literally (its env aside)."""
    return subprocess.run(argv, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def _remove(path: str) -> None:
    """tests/test_health_nightly_smoke.py `_remove` at 579d8b7f, literally."""
    def retry(func, target, _exc):
        try:
            os.chmod(target, 0o700)
            func(target)
        except OSError:
            pass
    shutil.rmtree(path, onerror=retry)


def h1(script, scratch):
    from adaptive_apex.governance.release_gates import kill_tree
    pf = os.path.join(scratch, "h1.pid")
    argv = [sys.executable, script, "hang", pf, REPO]
    box = {}
    t = threading.Thread(target=lambda: box.update(r=_try(as_built, argv, scratch, BOUND_PLANT_S)), daemon=True)
    t0 = time.monotonic()
    t.start()
    t.join(GIVE_UP_S)
    returned = not t.is_alive()
    took = time.monotonic() - t0
    for p in pids(pf):
        kill_tree(p)
    t.join(30)
    return {"returned_by_80s": returned, "seconds": round(took, 1), "what": repr(box.get("r"))[:200],
            "hazard_reproduced": not returned}


def _try(f, *a):
    try:
        return f(*a)
    except Exception as exc:          # TimeoutExpired is the as-built call's "returned"
        return exc


def h2(script, scratch, TD):
    pf = os.path.join(scratch, "h2.pid")
    t0 = time.monotonic()
    r = TD.guarded_run([sys.executable, script, "hang", pf, REPO], cwd=scratch, env=dict(os.environ),
                       bound_s=BOUND_PLANT_S)
    took = time.monotonic() - t0
    time.sleep(2)
    ps = pids(pf)
    left = [p for p in ps if alive(p)]
    return {"timed_out": r.get("timed_out"), "seconds": round(took, 1), "pids": ps, "alive_after": left,
            "pass": bool(r.get("timed_out")) and took <= GIVE_UP_S and len(ps) == 2 and not left}


def h3(script, scratch, TD):
    pf = os.path.join(scratch, "h3.pid")
    r = TD.guarded_run([sys.executable, script, "slow", pf, REPO], cwd=scratch, env=dict(os.environ),
                       bound_s=BOUND_PLANT_S)
    msg = TD.nightly_reading(r)
    ok = bool(r.get("timed_out")) and "s3" in msg and "s1" in msg and "s2" in msg and "open" in msg
    return {"timed_out": r.get("timed_out"), "message": msg, "pass": ok}


def h4(script, scratch, TD):
    pf = os.path.join(scratch, "h4.pid")
    t0 = time.monotonic()
    r = TD.guarded_run([sys.executable, script, "ok", pf, REPO], cwd=scratch, env=dict(os.environ),
                       bound_s=BOUND_PLANT_S)
    took = time.monotonic() - t0
    return {"rc": r.get("rc"), "timed_out": r.get("timed_out"), "seconds": round(took, 1),
            "pass": r.get("rc") == 0 and not r.get("timed_out") and took <= 30 and "ok: done" in (r.get("out") or "")}


def c1(script, n):
    from adaptive_apex.governance import git_env
    from adaptive_apex.governance.release_gates import kill_tree
    from adaptive_apex.health import benchmark as bm
    sums = []
    for i in range(n):
        scratch = tempfile.mkdtemp(prefix="hc_smoke_c1_")
        work = os.path.join(scratch, "estate")
        bm.make_estate_copy(REPO, work)
        git_env.private_clone(REPO, work)
        pf = os.path.join(scratch, "ok.pid")
        p = subprocess.Popen([sys.executable, script, "ok", pf, REPO], stdout=subprocess.DEVNULL)
        p.wait(60)
        big = os.path.join(scratch, "out.bin")
        with open(big, "wb") as fh:
            fh.write(b"x" * (1 << 20))
        t0 = time.monotonic()
        kill_tree(p.pid)
        t1 = time.monotonic()
        with open(big, "rb") as fh:
            fh.read().decode("utf-8", errors="replace")
        t2 = time.monotonic()
        _remove(scratch)
        t3 = time.monotonic()
        sums.append({"kill": round(t1 - t0, 2), "read": round(t2 - t1, 3), "remove": round(t3 - t2, 1),
                     "sum": round(t3 - t0, 1), "left_behind": os.path.exists(scratch)})
    worst = max(s["sum"] for s in sums)
    cleanup = int(math.ceil(2 * worst / 10.0) * 10)
    bound = 3600 - COPY_AND_CLONE_S - cleanup
    return {"runs": sums, "worst": worst, "CLEANUP_S": cleanup, "bound_today": bound, "pass": bound >= FLOOR_S}


def r1(store, bound):
    cache = {}

    def post(c):
        if c not in cache:
            cache[c] = subprocess.run(["git", "-C", REPO, "merge-base", "--is-ancestor", FIX, c],
                                      capture_output=True).returncode == 0
        return cache[c]
    n = over = 0
    for line in open(store, encoding="utf-8", errors="replace"):
        if KEY not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        f = (r.get("files") or {}).get(KEY)
        if not f or f.get("s") is None or float(f["s"]) < 120 or not r.get("commit") or not post(r["commit"]):
            continue
        n += 1
        over += (float(f["s"]) - COPY_AND_CLONE_S) > bound
    return {"post_fix_rows": n, "over_bound": over}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--copies", type=int, default=3)
    ap.add_argument("--store", default=DEFAULT_STORE)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    from adaptive_apex.governance import test_deadline as TD
    head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    scratch = tempfile.mkdtemp(prefix="cl932_gate_")
    script = os.path.join(scratch, "stand_in.py")
    with open(script, "w", encoding="utf-8") as fh:
        fh.write(STAND_IN)
    res = {"head": head, "R24": R24}
    res["H1"] = h1(script, scratch)
    res["H2"] = h2(script, scratch, TD)
    res["H3"] = h3(script, scratch, TD)
    res["H4"] = h4(script, scratch, TD)
    res["C1"] = c1(script, a.copies)
    res["R1"] = r1(a.store, res["C1"]["bound_today"])
    shutil.rmtree(scratch, ignore_errors=True)
    ok = all(res[k]["pass"] for k in ("H2", "H3", "H4", "C1"))
    res["verdict"] = "PASS" if ok else "FAIL: " + ", ".join(k for k in ("H2", "H3", "H4", "C1") if not res[k]["pass"])
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text + "\n", a.out)
    print(text)
    print(res["verdict"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
