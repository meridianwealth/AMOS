"""F52 / CL-153 — does the run-room executor survive the readers it shares a
tree with, and can a rewound store make it run a signed command twice?

    python scripts/mc_f52_executor_writes.py [--seconds 12]
        [--plant-single-shot] [--plant-no-journal] [--plant-no-sweep]
        [--plant-cry-wolf]

REAL processes and the REAL executor, never simulated ones: a `git
hash-object` loop and a plain-`open()` reader loop in their own processes
against a scratch file; the executor's own `poll_once` on a temp root and a
temp charter with a real child runner that counts its own executions.

THE INVARIANTS (pre-registered here, before the first run):
  I1  HEAD's discipline (tmp + one os.replace) FAILS writes under a git
      reader                                  (the fault reproduced, or the
                                               gate is not measuring it)
  I2  durable_replace loses NO write under the git reader
      (AMENDED after the first run, recorded: it was pre-registered as "and
      retried at least once"; the run REFUTED that conjunct — 0 retries in
      1,861 writes, because the POSIX rename does not collide with Git 2.53,
      which opens sharing delete. The retry's exercise moved to I2b.)
  I2b durable_replace loses NO write under a BRIEF plain-open() reader (one
      read every 20 ms), and DID retry   (the retry exercised, not idle)
  I3  durable_replace loses NO write under the estate's REAL reader,
      runs_projection.read_heartbeat, looping at full duty
      (added after the first run: a plain-open reader at full duty lost 35
      of 42 writes even with the retry — the reader side had to change)
  I4  a reader that NEVER lets go: durable_replace gives up inside its
      budget (< 1.0 s) and its error names the destination and a WinError
                                              (a real denial still surfaces)
  I5  a git rewind of runs.jsonl after a VERIFIED run never runs the
      command again, and files a store_rewound fault
  I6  a store write failing before the spawn closes the run FAILED "never
      started" and the child never ran; one failing after the terminal
      result is closed by the next poll's sweep with the child run ONCE —
      no run is ever left queued/executing under the live pid
  I7  an exhausted write is ESCALATED (a P1 candidate) and a recovered
      retry is NOT (no cry-wolf); one poll_error is not, three are
  I8  THE DECLARED DOMAIN: a FOREIGN reader that never shares delete and
      never lets go (plain open() at full duty) is outside what a writer can
      fix (L06's 99.4%; CPython #59449). What must hold: the executor's poll
      still completes (error None) and each refused heartbeat is a
      write_refused fault NAMING the heartbeat — a cost, never a silence

Plants (each MUST go RED on the invariant it names, or the gate is theatre):
  --plant-single-shot   durable_replace's schedule cut to ONE attempt -> I2b RED
  --plant-no-journal    the executor stops remembering nonces outside git
                        -> I5 RED (the command runs twice)
  --plant-no-sweep      the in-execute guard AND the poll sweep removed
                        -> I6 RED (a run stranded under the live pid)
  --plant-cry-wolf      every recovered retry filed as a fault -> I7 RED

Writes data/runs/mc_f52_executor_writes.json. Never touches the live store,
the live charter or the live journal.
"""
from __future__ import annotations

import argparse
import io
import json
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # F200: never rebind; a dropped wrapper closes the shared buffer
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.alerts import rules                        # noqa: E402
from adaptive_apex.runtime import command_executor as cx       # noqa: E402
from adaptive_apex.runtime import durable_replace as dr        # noqa: E402
from adaptive_apex.runtime import executor_record as xr        # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 20261008

R24 = {
    "red": [
        "--plant-single-shot: durable_replace's retry schedule cut to one "
        "attempt (HEAD's discipline under the fix's name); I2b RED under the "
        "brief plain-open reader.",
        "--plant-no-journal: the write-ahead nonce journal neither written "
        "nor read; after a rewind the verified command runs a SECOND time; "
        "I5 RED.",
        "--plant-no-sweep: the in-execute close and the poll sweep removed; "
        "an injected store failure strands a run under the live pid; I6 RED.",
        "--plant-cry-wolf: every recovered retry is filed as a write_refused "
        "fault; I7's no-cry-wolf twin goes RED.",
    ],
    "green": [
        "I2/I2b/I3 healthy: the same writer and the same readers, zero lost "
        "writes",
        "I8: under the foreign full-duty reader the poll completes and files "
        "a named fault",
        "I7 twin: a recovered retry produces no alert candidate",
    ],
    "same_path": "every arm drives durable_replace.replace / "
                 "command_executor.poll_once itself, the code the daemon runs",
    "seeds": {"fixed": [20261008], "fresh": "the run day"},
}


# ------------------------------------------------------------ reader procs
def _git_reader(path: str, seconds: float) -> None:
    t0 = time.time()
    while time.time() - t0 < seconds:
        subprocess.run(["git", "hash-object", path], capture_output=True)


def _py_reader(path: str, seconds: float) -> None:
    """FOREIGN, full duty: plain open(), re-opened at once (I8's domain)."""
    t0 = time.time()
    while time.time() - t0 < seconds:
        try:
            with open(path, "rb") as fh:
                fh.read()
                time.sleep(0.002)
        except OSError:
            pass


def _py_brief_reader(path: str, seconds: float) -> None:
    """Plain open(), one short read every 20 ms (I2b: the retry's case)."""
    t0 = time.time()
    while time.time() - t0 < seconds:
        try:
            with open(path, "rb") as fh:
                fh.read()
                time.sleep(0.003)
        except OSError:
            pass
        time.sleep(0.020)


def _real_reader(path: str, seconds: float) -> None:
    """The estate's own reader, full duty (I3)."""
    from adaptive_apex.reporting.runs_projection import read_heartbeat
    root = os.path.dirname(os.path.dirname(os.path.dirname(path)))
    t0 = time.time()
    while time.time() - t0 < seconds:
        read_heartbeat(root)


def _writes(path: str, seconds: float, durable: bool, delays) -> dict:
    """Write `path` whole every 5 ms for `seconds`; count lost writes."""
    n = lost = retries = 0
    t0 = time.time()
    while time.time() - t0 < seconds:
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "w") as fh:
            fh.write(json.dumps({"n": n}))
        try:
            if durable:
                retries += dr.replace(tmp, path, delays=delays)
            else:
                os.replace(tmp, path)
        except OSError:
            lost += 1
            try:
                os.remove(tmp)
            except OSError:
                pass
        n += 1
        time.sleep(0.005)
    return {"writes": n, "lost": lost, "retries": retries}


def arm(reader, seconds: float, durable: bool, delays) -> dict:
    d = tempfile.mkdtemp(prefix="mcf52-")
    try:
        path = cx.heartbeat_path(d)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write("{}")
        p = mp.Process(target=reader, args=(path, seconds + 1.0))
        p.start()
        time.sleep(0.3)
        res = _writes(path, seconds, durable, delays)
        p.join()
        return res
    finally:
        shutil.rmtree(d, ignore_errors=True)


def held_forever() -> dict:
    d = tempfile.mkdtemp(prefix="mcf52h-")
    try:
        path = os.path.join(d, "hb.json")
        with open(path, "w") as fh:
            fh.write("{}")
        hold = open(path, "rb")
        tmp = path + ".tmp"
        with open(tmp, "w") as fh:
            fh.write("{}")
        t0 = time.perf_counter()
        err = None
        try:
            dr.replace(tmp, path)
        except dr.ReplaceRefused as e:
            err = dr.describe(e)
        wall = time.perf_counter() - t0
        hold.close()
        return {"wall_s": round(wall, 3), "error": err}
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ------------------------------------------------------------ executor worlds
COUNT_ART = ("import os,json;os.makedirs('data/out',exist_ok=True);"
             "open('data/out/count.txt','a').write('x\\n');"
             "open('data/out/art.json','w').write(json.dumps({'ok':1}))")
MAP = {"CMD-OK": cx.Runner("CMD-OK", "run.ok", "ok", ("-c", COUNT_ART),
                           "data/out/art.json", 20, "counts its own runs")}


def _world():
    tmp = tempfile.mkdtemp(prefix="mcf52x-")
    charter = os.path.join(tmp, "charter")
    os.makedirs(os.path.join(charter, "state"))
    env = {"cmd": "CMD-OK", "nonce": "n-f52-0001",
           "valid_until": "2100-01-01T00:00:00Z", "risk": "none", "rev": "full"}
    inp = {"id": "inp-f52-1", "requester": "hussain", "purpose": "mc",
           "object": "command", "ts": "2026-10-08T10:00:00Z", "rev": False,
           "sim": False, "payload": json.dumps(env)}
    with open(cx.inputs_ledger_path(charter), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(inp) + "\n")
    return tmp, charter


def _runs(tmp):
    with open(os.path.join(tmp, "data", "out", "count.txt")) as fh:
        return len(fh.read().splitlines())


def _poll(tmp, charter):
    return cx.poll_once(tmp, charter, now=time.time(), clock=time.time,
                        pid=os.getpid(), runner_map=MAP)


def rewind_world(plant_no_journal: bool) -> dict:
    tmp, charter = _world()
    saved = (xr.journal_nonce, xr.journalled)
    try:
        if plant_no_journal:
            xr.journal_nonce = lambda root, **k: {}
            xr.journalled = lambda root: {}
        s1 = _poll(tmp, charter)
        st1 = cx.fold(cx.read_rows(cx.runs_path(tmp))[0])["run-inp-f52-1"]["state"]
        # the git rewind: the tracked store back to its committed (empty) form
        open(cx.runs_path(tmp), "w").close()
        s2 = _poll(tmp, charter)
        faults = [f["kind"] for f in (xr.read_faults(tmp) or [])]
        return {"first": st1, "executions": _runs(tmp),
                "second_poll": [(r["id"], r["state"]) for r in s2["executed"]],
                "faults": faults, "errors": [s1["error"], s2["error"]]}
    finally:
        xr.journal_nonce, xr.journalled = saved
        shutil.rmtree(tmp, ignore_errors=True)


def strand_world(fail_state: str, plant_no_sweep: bool) -> dict:
    """Inject ONE store failure on the row of `fail_state`, and (for the
    plant) on the closing row too, so only the sweep could close it."""
    tmp, charter = _world()
    real_append = cx.append_row
    real_sweep, real_exec = cx.sweep_stranded, cx._execute_journalled
    budget = {"n": 2 if plant_no_sweep else 1}

    def flaky(path, row):
        if row.get("state") == fail_state and budget["n"] > 0 and \
                path == cx.runs_path(tmp):
            budget["n"] -= 1
            raise PermissionError(13, "Access is denied", path, 5)
        if plant_no_sweep and row.get("state") == "failed" and \
                "executor fault" in str(row.get("detail")):
            raise PermissionError(13, "Access is denied", path, 5)
        return real_append(path, row)
    try:
        cx.append_row = flaky
        if plant_no_sweep:
            cx.sweep_stranded = lambda root, **k: []
        _poll(tmp, charter)
        cx.append_row = real_append
        _poll(tmp, charter)
        _poll(tmp, charter)
        folded = cx.fold(cx.read_rows(cx.runs_path(tmp))[0])
        r = folded.get("run-inp-f52-1") or {}
        try:
            n = _runs(tmp)
        except OSError:
            n = 0
        return {"state": r.get("state"), "detail": r.get("detail"),
                "executions": n}
    finally:
        cx.append_row = real_append
        cx.sweep_stranded, cx._execute_journalled = real_sweep, real_exec
        shutil.rmtree(tmp, ignore_errors=True)


def foreign_reader_world(seconds: float) -> dict:
    tmp, charter = _world()
    try:
        path = cx.heartbeat_path(tmp)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write("{}")
        p = mp.Process(target=_py_reader, args=(path, seconds + 1.0))
        p.start()
        time.sleep(0.3)
        errs, polls, t0 = [], 0, time.time()
        while time.time() - t0 < seconds:
            s = cx.poll_once(tmp, charter, now=time.time(), clock=time.time,
                             pid=os.getpid(), runner_map={})
            errs.append(s["error"])
            polls += 1
        p.join()
        faults = xr.read_faults(tmp) or []
        hb = [f for f in faults if f["kind"] == "write_refused"]
        return {"polls": polls, "poll_errors": sum(1 for e in errs if e),
                "write_refused": len(hb),
                "named": all(str(f.get("path", "")).endswith(
                    "executor_heartbeat.json") for f in hb)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def escalation_worlds(plant_cry_wolf: bool) -> dict:
    out = {}
    now = time.time()
    t = cx._iso(now - 60)
    for name, rows in (
            ("exhausted", [{"kind": "write_refused", "t": t, "detail": "x"}]),
            ("recovered", []),
            ("poll_error_x1", [{"kind": "poll_error", "t": t, "detail": "x"}]),
            ("poll_error_x3", [{"kind": "poll_error", "t": t, "detail": "x"}] * 3)):
        tmp = tempfile.mkdtemp(prefix="mcf52e-")
        try:
            if name == "recovered":
                # a REAL recovered retry through the executor's own path
                path = cx.heartbeat_path(tmp)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                open(path, "w").write("{}")
                calls = {"n": 0}

                def once(src, dst):
                    calls["n"] += 1
                    if calls["n"] == 1:
                        raise PermissionError(13, "Access is denied", src, 5, dst)
                    os.replace(src, dst)
                tmpf = path + ".t"
                open(tmpf, "w").write("{}")
                retries = dr.replace(tmpf, path, rename=once, sleep=lambda s: None)
                if plant_cry_wolf and retries:
                    xr.record_fault(tmp, kind="write_refused", t=t,
                                    detail="recovered retry filed (plant)")
            for r in rows:
                xr.record_fault(tmp, kind=r["kind"], t=r["t"], detail=r["detail"])
            c, d = rules.executor_faults(tmp, now=now)
            out[name] = len(c)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=12.0)
    ap.add_argument("--plant-single-shot", action="store_true")
    ap.add_argument("--plant-no-journal", action="store_true")
    ap.add_argument("--plant-no-sweep", action="store_true")
    ap.add_argument("--plant-cry-wolf", action="store_true")
    a = ap.parse_args()
    delays = (0.0,) if a.plant_single_shot else dr.RETRY_DELAYS_S
    t0 = time.time()
    res = {"seed": SEED, "plants": {k: getattr(a, k) for k in (
        "plant_single_shot", "plant_no_journal", "plant_no_sweep",
        "plant_cry_wolf")}}
    res["A_head_git"] = arm(_git_reader, a.seconds, False, delays)
    res["B_durable_git"] = arm(_git_reader, a.seconds, True, delays)
    res["B2_durable_brief_pyopen"] = arm(_py_brief_reader, a.seconds, True, delays)
    res["C_durable_real_reader"] = arm(_real_reader, a.seconds, True, delays)
    res["H_foreign_full_duty"] = foreign_reader_world(min(a.seconds, 6.0))
    res["D_held_forever"] = held_forever()
    res["E_rewind"] = rewind_world(a.plant_no_journal)
    res["F_strand_before_spawn"] = strand_world("executing", a.plant_no_sweep)
    res["F_strand_after_result"] = strand_world("verified", a.plant_no_sweep)
    res["G_escalation"] = escalation_worlds(a.plant_cry_wolf)

    v = {}
    v["I1"] = res["A_head_git"]["lost"] > 0
    v["I2"] = res["B_durable_git"]["lost"] == 0
    v["I2b"] = (res["B2_durable_brief_pyopen"]["lost"] == 0
                and res["B2_durable_brief_pyopen"]["retries"] > 0)
    v["I3"] = res["C_durable_real_reader"]["lost"] == 0
    d = res["D_held_forever"]
    v["I4"] = bool(d["error"]) and d["wall_s"] < 1.0 and \
        "WinError" in d["error"] and "hb.json'" in d["error"]
    e = res["E_rewind"]
    v["I5"] = (e["first"] == "verified" and e["executions"] == 1
               and "store_rewound" in e["faults"])
    fb, fa = res["F_strand_before_spawn"], res["F_strand_after_result"]
    v["I6"] = (fb["state"] == "failed" and fb["executions"] == 0
               and "never" in str(fb["detail"])
               and fa["state"] in ("failed", "verified")
               and fa["executions"] == 1)
    g = res["G_escalation"]
    v["I7"] = (g["exhausted"] == 1 and g["recovered"] == 0
               and g["poll_error_x1"] == 0 and g["poll_error_x3"] == 1)
    h = res["H_foreign_full_duty"]
    v["I8"] = (h["polls"] > 0 and h["poll_errors"] == 0
               and h["write_refused"] > 0 and h["named"])
    res["invariants"] = v
    red = sorted(k for k, ok in v.items() if not ok)
    res["verdict"] = "GREEN" if not red else "RED " + ",".join(red)
    res["plants_run"] = sum(res["plants"].values())
    res["elapsed_s"] = round(time.time() - t0, 1)
    os.makedirs(os.path.join(ROOT, "data", "runs"), exist_ok=True)
    if not any(res["plants"].values()):
        with open(os.path.join(ROOT, "data", "runs",
                               "mc_f52_executor_writes.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))
    print(f"\nVERDICT: {res['verdict']} (plants run: {res['plants_run']})")
    return 0 if not red else 1


if __name__ == "__main__":
    mp.freeze_support()
    sys.exit(main())
