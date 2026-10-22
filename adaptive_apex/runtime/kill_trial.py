"""The DETERMINISTIC KILL TRIAL — what a restart's kill leaves of a store.

F98 / CL-336 (2026-10-20). Real processes and the manager's own kill: a LOOP
process spawns a WRITER child and the loop's whole tree is killed with
`taskkill /PID <loop> /T /F`, exactly `scripts/daemon_manager.py` `_kill`.
The writer is stopped at a NAMED point inside the real writer code (after its
open, mid-write, before close, before and after each rename) for a
deterministic verdict, or killed at a seeded random instant inside its own
measured write window. The store left behind is classified OLD / NEW / EMPTY
/ TORN, a pair MISMATCH, a single large write WHOLE / EMPTY / PARTIAL.

Used by `scripts/mc_f98_store_writes.py` (the gate) and reusable for any
writer: add a shape to `_CHILD`. Writes only inside the temp folder a caller
passes; reads nothing of the estate. Windows only (`taskkill`).

FOUND BY RUNNING IT: a killed writer's handle can outlive the loop process
(a 256 MB write's did), so every store is read only after `_settle` sees no
handle left on it; and the durable writer fills its temp in ONE write call,
so it has no mid-write point to stop at.
"""
from __future__ import annotations

import json
import os
import random
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

_CHILD = r'''
import builtins, io, json, os, sys, time
sys.path.insert(0, REPO)
shape, point, store, ready, rows = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
NEW = {"v": "new", "rows": [{"i": i, "pad": "n" * 60} for i in range(rows)]}
TEXT = json.dumps(NEW)

def pause(tag):
    if tag == point:
        with _open(ready, "w") as fh:
            fh.write(tag)
        time.sleep(120)

_open = builtins.open
class F:
    def __init__(self, fh): self.fh, self.n = fh, 0
    def write(self, s):
        self.n += 1
        if self.n == 2: pause("mid")
        return self.fh.write(s)
    def flush(self): return self.fh.flush()
    def fileno(self): return self.fh.fileno()
    def close(self):
        pause("pre_close"); return self.fh.close()
    def __enter__(self): return self
    def __exit__(self, *a): self.close()
def hooked(path, mode="r", *a, **k):
    fh = _open(path, mode, *a, **k)
    p = os.fspath(path) if not isinstance(path, int) else ""
    if isinstance(p, str) and p.startswith(os.path.dirname(store)) and "w" in mode and not p.endswith(".ready") and not p.endswith(".go"):
        pause("after_open")
        return F(fh)
    return fh
builtins.open = io.open = hooked

from adaptive_apex.runtime import durable_replace as D
_ren = D._rename_once
def ren(src, dst):
    if shape == "journal_pair":
        # CL-351: the journal renames each file twice — temp to `.pending`
        # (stage) and `.pending` over the file (apply); "2" is the sidecar.
        kind = "stage" if dst.endswith(".pending") else "apply"
        tag = kind + ("2" if ".side" in os.path.basename(dst) else "")
        pause("pre_" + tag); _ren(src, dst); pause("post_" + tag)
        return
    tag = "2" if dst.endswith(".side") else ""
    pause("pre_rename" + tag); _ren(src, dst); pause("post_rename" + tag)
D._rename_once = ren

if point == "none" and shape != "one_write":
    with _open(ready + ".go", "w") as fh: fh.write("go")
if shape == "in_place_dump":
    with open(store, "w", encoding="utf-8") as fh:
        json.dump(NEW, fh)
elif shape == "in_place_text":
    import pathlib
    pathlib.Path(store).write_text(TEXT, encoding="utf-8")
elif shape == "durable":
    D.write_text(store, TEXT)
elif shape == "durable_pair":
    D.write_texts(((store, TEXT), (store + ".side", json.dumps({"v": "new"}))))
elif shape == "journal_pair":
    D.write_texts(((store, TEXT), (store + ".side", json.dumps({"v": "new"}))), if_refused="defer")
elif shape == "one_write":
    fd = os.open(store, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_BINARY)
    data = b"x" * (rows * 1024)
    with _open(ready + ".go", "w") as fh: fh.write("go")
    os.write(fd, data)
    os.close(fd)
'''.replace("REPO)", repr(str(REPO)) + ")")

_LOOP = "import subprocess, sys\np = subprocess.Popen([sys.executable, '-c', sys.argv[1]] + sys.argv[2:])\np.wait()\n"
OLD = {"v": "old", "rows": [{"i": i, "pad": "o" * 60} for i in range(10)]}


def _kill(pid: int) -> None:
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)


def _settle(path, budget_s=30.0) -> float:
    """Wait until no process holds `path` open: a rename onto itself's probe
    fails on Windows while any handle without delete-sharing is open. The kill
    returns when the LOOP is gone; the writer grandchild's handle can outlive
    it (found by running the E1 arm: a 256 MB write's handle was still open
    when the store was reset), so a store is read only after it settles.
    Returns the seconds waited."""
    t0 = time.perf_counter()
    while os.path.exists(path):
        try:
            os.rename(path, path + ".probe")
            os.rename(path + ".probe", path)
            break
        except OSError:
            if time.perf_counter() - t0 > budget_s:
                raise
            time.sleep(0.01)
    return time.perf_counter() - t0


def _seed(shape, store):
    for p in (store, store + ".side", store + ".pending", store + ".side.pending"):
        if os.path.exists(p):
            _settle(p)
            os.remove(p)
    with open(store, "w", encoding="utf-8") as fh:
        json.dump(OLD, fh)
    with open(store + ".side", "w", encoding="utf-8") as fh:
        json.dump({"v": "old"}, fh)


def _read(path):
    if not os.path.exists(path):
        return "MISSING"
    b = open(path, "rb").read()
    if not b:
        return "EMPTY"
    try:
        return json.loads(b)["v"].upper()
    except Exception:
        return "TORN"


def _classify(shape, store):
    a = _read(store)
    if shape not in ("durable_pair", "journal_pair"):
        return a
    b = _read(store + ".side")
    if a in ("OLD", "NEW") and b in ("OLD", "NEW"):
        return a if a == b else "MISMATCH"
    return f"{a}/{b}"


def _one(d, shape, point, rows, delay=0.0):
    store, ready = os.path.join(d, "store.json"), os.path.join(d, "x.ready")
    _seed(shape, store)
    for p in (ready, ready + ".go"):
        if os.path.exists(p):
            os.remove(p)
    loop = subprocess.Popen([sys.executable, "-c", _LOOP, _CHILD, shape, point, store, ready, str(rows)])
    t0 = time.perf_counter()
    marker = ready if point != "none" else ready + ".go"
    while not os.path.exists(marker):
        if loop.poll() is not None:
            return "NO_PAUSE:" + _classify(shape, store)
        if time.perf_counter() - t0 > 60:
            break
        time.sleep(0.0005)
    if point == "none":
        time.sleep(delay)
    _kill(loop.pid)
    loop.wait()
    for p in (store, store + ".side"):
        _settle(p)
    for f in os.listdir(d):
        if f.endswith(".tmp"):
            _settle(os.path.join(d, f))
            os.remove(os.path.join(d, f))
    if shape == "one_write":
        n = os.path.getsize(store)
        return "WHOLE" if n == rows * 1024 else "EMPTY" if n == 0 else f"PARTIAL:{n}"
    return _classify(shape, store)


def _one_journal(d, point, rows=30000):
    """CL-351: kill the journal publish at `point`, read the pair RAW (what an
    outside reader sees) and again after `recover_set` (what the next door
    reader or publish leaves). Returns (raw, recovered)."""
    from adaptive_apex.runtime import durable_replace as D
    store = os.path.join(d, "store.json")
    raw = _one(d, "journal_pair", point, rows)
    for f in os.listdir(d):
        if f.endswith(".pending"):
            _settle(os.path.join(d, f))
    D.recover_set([store, store + ".side"])
    left = sorted(f for f in os.listdir(d) if f.endswith(".pending"))
    rec = _classify("journal_pair", store)
    return raw, rec + ("+PENDING" if left else "")


JOURNAL_POINTS = ("after_open", "pre_stage", "post_stage", "pre_stage2", "post_stage2",
                  "pre_apply", "post_apply", "pre_apply2", "post_apply2")


def arm_journal(d):
    """Every named point of the journal publish, killed; raw and recovered."""
    out = {}
    for pt in JOURNAL_POINTS:
        raw, rec = _one_journal(d, pt)
        out[pt] = {"raw": raw, "recovered": rec}
    return out


def _window(d, shape, rows):
    """The writer's own measured duration, so kill instants land inside it."""
    t = []
    for _ in range(3):
        store = os.path.join(d, "store.json")
        _seed(shape, store)
        t0 = time.perf_counter()
        subprocess.run([sys.executable, "-c", _CHILD, shape, "never", store, os.path.join(d, "w.ready"), str(rows)])
        t.append(time.perf_counter() - t0)
    return max(t)


def arm_pause(d):
    plan = {"in_place_dump": ("after_open", "mid", "pre_close"),
            "in_place_text": ("after_open",),
            # the durable writer fills its temp in ONE write call, so it has no
            # mid-write point to stop at
            "durable": ("after_open", "pre_close", "pre_rename", "post_rename"),
            "durable_pair": ("after_open", "pre_rename", "post_rename", "pre_rename2", "post_rename2")}
    return {f"{s}@{p}": _one(d, s, p, 30000) for s, ps in plan.items() for p in ps}


def arm_timing(d, seed, n):
    rng = random.Random(seed)
    out = {}
    for shape in ("in_place_dump", "durable"):
        w = _window(d, shape, 600000)
        tally = {}
        for _ in range(n):
            r = _one(d, shape, "none", 600000, rng.uniform(0.0, 1.2 * w))
            tally[r] = tally.get(r, 0) + 1
        out[shape] = {"window_s": round(w, 3), "tally": tally}
    return out


def arm_e1(d, seed, n):
    rng = random.Random(seed + 1)
    rows = 262144                                  # 256 MB in one call
    w = _window(d, "one_write", rows)
    tally = {}
    for _ in range(n):
        r = _one(d, "one_write", "none", rows, rng.uniform(0.0, 1.0 * w))
        r = r if not r.startswith("PARTIAL") else "PARTIAL"
        tally[r] = tally.get(r, 0) + 1
    return {"window_s": round(w, 3), "bytes": rows * 1024, "tally": tally}


def arm_contend(d, seconds=20.0):
    from adaptive_apex.governance.locked_append import pair_lock
    from adaptive_apex.runtime import durable_replace as D
    p = Path(d) / "S_US_daily.csv"
    side = p.with_suffix(".provenance.json")
    import hashlib

    def body(k):
        rows = "\n".join(f"2020-01-{1 + i % 28:02d},{k}.{i}" for i in range(120000))
        return "date,close\n" + rows + "\n"

    def digest(t):
        return hashlib.sha256(t.encode()).hexdigest()[:16]
    t0 = body(0)
    with pair_lock(p):
        D.write_texts(((p, t0), (side, json.dumps({"d": digest(t0)}))))
    stop = threading.Event()
    stats = {"publishes": 0, "fell_back": 0, "refused": 0, "door_reads": 0, "door_torn": 0,
             "outside_reads": 0, "outside_errors": 0}

    def writer():
        k = 0
        while not stop.is_set():
            k += 1
            t = body(k)
            try:
                with pair_lock(p):
                    r = D.write_texts(((p, t), (side, json.dumps({"d": digest(t)}))), if_refused="in_place")
                stats["publishes"] += 1
                stats["fell_back"] += r == D.FELL_BACK_IN_PLACE
            except D.ReplaceRefused:
                stats["refused"] += 1

    def door():
        while not stop.is_set():
            with pair_lock(p):
                t = p.read_text(encoding="utf-8")
                s = json.loads(side.read_text(encoding="utf-8"))
            stats["door_reads"] += 1
            stats["door_torn"] += digest(t) != s["d"]

    def outside():
        while not stop.is_set():
            try:
                with open(p, encoding="utf-8") as fh:
                    fh.read()
                stats["outside_reads"] += 1
            except OSError:
                stats["outside_errors"] += 1

    th = [threading.Thread(target=f) for f in (writer, door, door, outside, outside, outside)]
    for t in th:
        t.start()
    time.sleep(seconds)
    stop.set()
    for t in th:
        t.join()
    return stats


def arm_cost(d, n=200):
    from adaptive_apex.runtime import durable_replace as D
    out = {}
    for size in (2_000, 200_000):
        text = json.dumps({"x": "y" * size})
        for sync in (False, True):
            ts = []
            for i in range(n):
                t0 = time.perf_counter()
                D.write_text(os.path.join(d, f"c{size}.json"), text, fsync=sync)
                ts.append((time.perf_counter() - t0) * 1000)
            ts.sort()
            out[f"{size}B_{'fsync' if sync else 'nofsync'}"] = {
                "median_ms": round(statistics.median(ts), 3), "p99_ms": round(ts[int(0.99 * n) - 1], 3)}
    return out




def arm_contend_journal(d, seconds=20.0, mode="defer", readers=3):
    """CL-351: the cache pair published under the pair lock while `readers`
    plain-`open` readers OUTSIDE the lock read the CSV at full duty and two
    door readers inside it recover and read what the door serves.

    `mode="defer"` is the build; `mode="in_place"` is the plant (R-F98-2's
    fallback, the harm CL-351 names). Every generation k is tagged in the CSV
    body and its sidecar, so a door read is checked against the newest
    COMMITTED generation, not only for a torn pair: `door_behind` counts a
    door read older than the newest publish that had returned before it."""
    from adaptive_apex.governance.locked_append import pair_lock
    from adaptive_apex.runtime import durable_replace as D
    import hashlib
    p = Path(d) / f"J_{mode}_daily.csv"
    side = p.with_suffix(".provenance.json")

    def body(k):
        rows = "\n".join(f"2020-01-{1 + i % 28:02d},{k}.{i}" for i in range(120000))
        return f"date,close\n#gen,{k}\n" + rows + "\n"

    def digest(t):
        return hashlib.sha256(t.encode()).hexdigest()[:16]
    t0 = body(0)
    with pair_lock(p):
        D.write_texts(((p, t0), (side, json.dumps({"d": digest(t0), "k": 0}))))
    stop = threading.Event()
    committed = [0]
    stats = {"publishes": 0, "fell_back": 0, "deferred": 0, "refused": 0,
             "door_reads": 0, "door_torn": 0, "door_behind": 0,
             "outside_reads": 0, "outside_lag_total": 0, "outside_errors": 0}

    def served(x):
        pp = Path(D.pending_path(x))
        return pp if pp.exists() else x

    def writer():
        k = 0
        while not stop.is_set():
            k += 1
            t = body(k)
            try:
                with pair_lock(p):
                    r = D.write_texts(((p, t), (side, json.dumps({"d": digest(t), "k": k}))),
                                      if_refused=mode)
                    committed[0] = k
                stats["publishes"] += 1
                stats["fell_back"] += r == D.FELL_BACK_IN_PLACE
                stats["deferred"] += r == D.DEFERRED
            except D.ReplaceRefused:
                stats["refused"] += 1

    def door():
        while not stop.is_set():
            with pair_lock(p):
                want = committed[0]
                if mode == "defer":
                    D.recover_set([str(p), str(side)])
                with D.open_shared(str(served(p))) as fh:
                    t = fh.read()
                with D.open_shared(str(served(side))) as fh:
                    s = json.loads(fh.read())
            stats["door_reads"] += 1
            stats["door_torn"] += digest(t) != s["d"]
            got = int(t.split("\n", 2)[1].split(",")[1]) if t.startswith("date") else -1
            stats["door_behind"] += got < want

    def outside():
        while not stop.is_set():
            try:
                with open(p, encoding="utf-8") as fh:
                    t = fh.read()
                stats["outside_reads"] += 1
                got = int(t.split("\n", 2)[1].split(",")[1])
                stats["outside_lag_total"] += max(0, committed[0] - got)
            except (OSError, ValueError, IndexError):
                stats["outside_errors"] += 1

    th = [threading.Thread(target=f) for f in [writer, door, door] + [outside] * readers]
    for t in th:
        t.start()
    time.sleep(seconds)
    stop.set()
    for t in th:
        t.join()
    if mode == "defer":
        with pair_lock(p):
            stats["final_recovery"] = D.recover_set([str(p), str(side)])["state"]
    stats["mode"] = mode
    return stats


def arm_door(d):
    """CL-351: `market_data`'s door on a temporary cache: a pair whose CSV
    was replaced with its journal lost must read as a MISS; its twin, a whole
    pair whose CSV is newer and agrees, must read as data."""
    from adaptive_apex.data_vendors import market_data as M
    old = (M.CACHE, M.VINTAGES)
    M.CACHE, M.VINTAGES = Path(d), Path(d) / "vintages"
    out = {}
    try:
        p = Path(d) / "DOOR_US_daily.csv"
        M._publish(p, "date,value\n2020-01-01,1.0", {"symbol": "DOOR.US"})
        t = time.time() + 5
        os.utime(p, (t, t))
        out["twin_newer_agreeing"] = M._read_cached(p, lambda r: r)[0]["value"]
        p.write_text("date,value\n2020-01-01,9.0", encoding="utf-8")
        os.utime(p, (t + 5, t + 5))
        try:
            M._read_cached(p, lambda r: r)
            out["plant_mixed"] = "READ AS DATA"
        except M.CachePairMismatch:
            out["plant_mixed"] = "MISS"
    finally:
        M.CACHE, M.VINTAGES = old
    return out
