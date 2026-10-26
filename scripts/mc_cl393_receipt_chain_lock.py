r"""F113 / CL-393 — the receipt chain's append under a lock, gated with REAL
processes racing on one chain. Research record and gate; wires nothing.

    py -3.14 scripts/mc_cl393_receipt_chain_lock.py                    # the gate, fixed seeds
    py -3.14 scripts/mc_cl393_receipt_chain_lock.py --seed 20261026    # plus one fresh seed
    py -3.14 scripts/mc_cl393_receipt_chain_lock.py --plant-head       # a plant (see PLANTS)
    py -3.14 scripts/mc_cl393_receipt_chain_lock.py --record           # the dated record

Writes chains only inside its own tempfile.mkdtemp folder (removed after),
and its record only with --record, through `gate_report.write_record`.

The invariants, arms, seeds and decision rule D1 were fixed BEFORE the first
run in `artifacts/mc_cl393_receipt_chain_lock/preregistration.md`; read it,
not this docstring, for what each invariant claims.

  I1 NO FORK                  P processes append on a barrier: VALID, P*K rows, none refused
  I2 ONE RECEIPT PER EVENT    P processes receipt the same M keys: exactly M rows
  I3 NO TRANSIENT BREAK       a reader beside 4 writers never reads TORN or TAMPERED
  I4 TWO SPELLINGS, ONE LOCK  the real path and a junction onto it serialise
  I5 A DEAD HOLDER FREES IT   a killed lock holder does not block the next append
  I6 A TORN TAIL STAYS TORN   a real partial last line still reads TORN and refuses
  I7 SAME BYTES               one writer: the built chain equals HEAD's byte for byte

A process race is not reproduced by a seed: the seed fixes the events and the
orders. BUILT must hold in EVERY world; a plant must FIRE in at least one, and
the count of worlds it fired in is printed. A plant that fires in none is
NOT FIRED, never RED.
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import multiprocessing as mp
import os
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import locked_append as LA  # noqa: E402
from adaptive_apex.reporting import receipts  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl393_receipt_chain_lock"
FIXED_SEEDS = (20261026, 393)
P, K = 6, 30            # I1: writers, appends each (pre-registered)
M = 20                  # I2: event keys every writer receipts
R_WRITERS, R_EACH = 4, 50
DEAD_WAIT_S = 10.0      # I5: the bound on the next append after a killed holder
PLANTS = ("head", "find-then-append", "unsettled-reader", "lock-by-spelling",
          "lockfile-exists", "drop-torn-tail")

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet, on one path.
R24 = {
    "red": ["--plant-head: HEAD 4ea05819's append (verify-read-write, no lock) in every writer — "
            "I1 must go RED (a fork reads TAMPERED and later appends are refused)",
            "--plant-find-then-append: the backfill's unlocked find followed by the locked append — "
            "I2 must go RED (one event receipted twice)",
            "--plant-unsettled-reader: HEAD's verify as the reader — I3 must go RED where a "
            "transient TORN is observable (rule D1)",
            "--plant-lock-by-spelling: the lock kept in a separate folder keyed by the path STRING — "
            "I4 must go RED (the junction spelling takes a second lock)",
            "--plant-lockfile-exists: a lock that is a file's existence — I5 must go RED (a killed "
            "holder leaves it behind)",
            "--plant-drop-torn-tail: a settle that discards a partial last line — I6 must go RED"],
    "green": ["receipts.append / append_once / verify as built, in the identical arenas"],
    "same_path": "each plant replaces exactly one implementation slot (the writer's append, the "
                 "backfill's receipt, the reader's verify, the lock's key, the lock's kind, the "
                 "settle) in the same arena, on the same seeded events and process counts",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer (the run day by habit)"},
}


# ------------------------------------------------------------ HEAD, frozen ---
# HEAD 4ea05819's verify and append, verbatim in logic: the plant. They call
# the module's hash and row reader, which this fold leaves unchanged (I7).

def head_verify(path: str) -> dict:
    rows, torn = receipts._read_rows(path)
    if not rows and not torn:
        return {"posture": receipts.EMPTY, "rows": 0}
    prev = receipts.GENESIS
    for i, r in enumerate(rows):
        if "_unparseable" in r or "signed" not in r:
            return {"posture": receipts.TAMPERED, "rows": len(rows)}
        expect = receipts._row_hash(r.get("seq"), r.get("prev_hash"), r.get("t"),
                                    r.get("kind"), r.get("event"), signed=r.get("signed"))
        if r.get("prev_hash") != prev or r.get("hash") != expect or r.get("seq") != i:
            return {"posture": receipts.TAMPERED, "rows": len(rows)}
        prev = r["hash"]
    if torn:
        return {"posture": receipts.TORN, "rows": len(rows)}
    return {"posture": receipts.VALID, "rows": len(rows)}


def head_append(path: str, *, t: str, kind: str, event: dict) -> dict:
    state = head_verify(path)
    if state["posture"] not in (receipts.EMPTY, receipts.VALID):
        raise ValueError(f"receipts chain is {state['posture']} — refusing to append")
    rows, _ = receipts._read_rows(path)
    seq = len(rows)
    prev = rows[-1]["hash"] if rows else receipts.GENESIS
    h = receipts._row_hash(seq, prev, t, kind, event, signed=False)
    row = {"seq": seq, "prev_hash": prev, "hash": h, "t": t, "kind": kind,
           "event": event, "signed": False}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    return row


def _spelling_lock_append(lockdir: str):
    """The plant for I4: the same locked append, but the lock lives in a
    separate folder keyed by the path STRING, so two spellings of one file
    take two locks."""
    def app(path, *, t, kind, event):
        key = hashlib.sha256(os.path.abspath(path).encode()).hexdigest()[:16]
        with LA.pair_lock(os.path.join(lockdir, key)):
            return head_append(path, t=t, kind=kind, event=event)
    return app


def _impl(name: str, lockdir: str = ""):
    if name == "head":
        return head_append
    if name == "built":
        return receipts.append
    if name == "spelling":
        return _spelling_lock_append(lockdir)
    raise KeyError(name)


# ------------------------------------------------------------ child bodies ---

def _child_append(path, impl, lockdir, wid, k, seed, barrier, q):
    app = _impl(impl, lockdir)
    rng = random.Random(seed * 1000 + wid)
    refused = 0
    barrier.wait()
    for i in range(k):
        try:
            app(path, t="2026-10-26", kind=rng.choice(("fill", "lesson", "run", "drill")),
                event={"w": wid, "i": i, "v": rng.random()})
        except (ValueError, LA.AppendLockTimeout):
            refused += 1
    q.put(("w", wid, refused))


def _child_once(path, impl, wid, keys, seed, barrier, q):
    rng = random.Random(seed * 1000 + wid)
    order = list(keys)
    rng.shuffle(order)
    barrier.wait()
    for key in order:
        ev = {"fill_id": key}
        if impl == "built":
            receipts.append_once(path, t="2026-10-26", kind="fill", event=ev, key="fill_id")
        else:   # the backfill's pattern: find, then the (locked) append
            if receipts.find(path, kind="fill", key="fill_id", value=key) is None:
                receipts.append(path, t="2026-10-26", kind="fill", event=ev)
    q.put(("w", wid, 0))


def _child_reader(path, impl, stop_path, barrier, q):
    seen = {}
    barrier.wait()
    while not os.path.exists(stop_path):
        v = head_verify(path) if impl == "head" else receipts.verify(path)
        seen[v["posture"]] = seen.get(v["posture"], 0) + 1
    v = head_verify(path) if impl == "head" else receipts.verify(path)
    seen[v["posture"]] = seen.get(v["posture"], 0) + 1
    q.put(("r", 0, seen))


def _child_hold(path, kind, ready):
    if kind == "lockfile":
        fd = os.open(path + ".xlock", os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
        open(ready, "a").close()     # the ready flag: an empty file in the arena
        time.sleep(300)
    else:
        with LA.pair_lock(path):
            open(ready, "a").close()     # the ready flag: an empty file in the arena
            time.sleep(300)


def _run_procs(targets):
    q = mp.Queue()
    procs = [mp.Process(target=f, args=a + (q,)) for f, a in targets]
    for p in procs:
        p.start()
    out = [q.get(timeout=600) for _ in procs]
    for p in procs:
        p.join(timeout=60)
    return out


# ------------------------------------------------------------ the arenas ---

def i1_no_fork(tmp, seed, plant):
    path = os.path.join(tmp, f"i1_{seed}", "chain.jsonl")
    impl = "head" if plant == "head" else "built"
    bar = mp.Barrier(P)
    res = _run_procs([(_child_append, (path, impl, "", w, K, seed, bar)) for w in range(P)])
    refused = sum(r[2] for r in res)
    v = head_verify(path)
    ok = v["posture"] == receipts.VALID and v["rows"] == P * K and refused == 0
    return {"ok": ok, "posture": v["posture"], "rows": v["rows"], "want": P * K, "refused": refused}


def i2_one_receipt(tmp, seed, plant):
    path = os.path.join(tmp, f"i2_{seed}", "chain.jsonl")
    impl = "plant" if plant == "find-then-append" else "built"
    keys = [f"F-{seed}-{j:02d}" for j in range(M)]
    bar = mp.Barrier(P)
    _run_procs([(_child_once, (path, impl, w, keys, seed, bar)) for w in range(P)])
    rows, _ = receipts._read_rows(path)
    got = [r["event"]["fill_id"] for r in rows if isinstance(r.get("event"), dict)]
    dup = len(got) - len(set(got))
    v = head_verify(path)
    ok = v["posture"] == receipts.VALID and len(got) == M and dup == 0 and set(got) == set(keys)
    return {"ok": ok, "posture": v["posture"], "rows": len(got), "want": M, "duplicates": dup}


def i3_reader(tmp, seed, plant):
    d = os.path.join(tmp, f"i3_{seed}")
    os.makedirs(d, exist_ok=True)
    path, stop = os.path.join(d, "chain.jsonl"), os.path.join(d, "stop")
    impl = "head" if plant == "unsettled-reader" else "built"
    bar = mp.Barrier(R_WRITERS + 1)
    q = mp.Queue()
    rp = mp.Process(target=_child_reader, args=(path, impl, stop, bar, q))
    ws = [mp.Process(target=_child_append, args=(path, "built", "", w, R_EACH, seed, bar, q))
          for w in range(R_WRITERS)]
    rp.start()
    for w in ws:
        w.start()
    got = [q.get(timeout=600) for _ in ws]
    open(stop, "a").close()     # the stop flag: an empty file in the arena
    seen = q.get(timeout=600)[2]
    for p in ws + [rp]:
        p.join(timeout=60)
    bad = seen.get(receipts.TORN, 0) + seen.get(receipts.TAMPERED, 0)
    v = head_verify(path)
    return {"ok": bad == 0 and v["posture"] == receipts.VALID, "transient_bad": bad,
            "seen": seen, "refused": sum(g[2] for g in got)}


def i4_spellings(tmp, seed, plant):
    real = os.path.join(tmp, f"i4_{seed}_real")
    jx = os.path.join(tmp, f"i4_{seed}_jx")
    os.makedirs(real, exist_ok=True)
    mk = subprocess.run(["cmd", "/c", "mklink", "/J", jx, real], capture_output=True, text=True)
    if mk.returncode != 0:
        return {"ok": False, "reason": f"junction not made: {mk.stderr.strip()[:200]}"}
    lockdir = os.path.join(tmp, f"i4_{seed}_locks")
    os.makedirs(lockdir, exist_ok=True)
    impl = "spelling" if plant == "lock-by-spelling" else "built"
    bar = mp.Barrier(P)
    res = _run_procs([(_child_append, (os.path.join(real if w % 2 else jx, "chain.jsonl"), impl,
                                       lockdir, w, K, seed, bar)) for w in range(P)])
    refused = sum(r[2] for r in res)
    v = head_verify(os.path.join(real, "chain.jsonl"))
    os.rmdir(jx)        # the junction only, never its target
    ok = v["posture"] == receipts.VALID and v["rows"] == P * K and refused == 0
    return {"ok": ok, "posture": v["posture"], "rows": v["rows"], "want": P * K, "refused": refused}


def i5_dead_holder(tmp, seed, plant):
    d = os.path.join(tmp, f"i5_{seed}")
    os.makedirs(d, exist_ok=True)
    path, ready = os.path.join(d, "chain.jsonl"), os.path.join(d, "ready")
    kind = "lockfile" if plant == "lockfile-exists" else "os"
    h = mp.Process(target=_child_hold, args=(path, kind, ready))
    h.start()
    t0 = time.monotonic()
    while not os.path.exists(ready):
        if time.monotonic() - t0 > 60:
            h.kill()
            return {"ok": False, "reason": "holder never took the lock"}
        time.sleep(0.01)
    h.kill()            # TerminateProcess: no finally, no unlock
    h.join(timeout=30)
    t1 = time.monotonic()
    appended = False
    if kind == "lockfile":
        while time.monotonic() - t1 < DEAD_WAIT_S:
            try:
                fd = os.open(path + ".xlock", os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(fd)
                head_append(path, t="2026-10-26", kind="fill", event={"s": seed})
                os.remove(path + ".xlock")
                appended = True
                break
            except FileExistsError:
                time.sleep(0.05)
    else:
        try:
            with LA.pair_lock(path, timeout=DEAD_WAIT_S):
                receipts.append(path, t="2026-10-26", kind="fill", event={"s": seed})
            appended = True
        except LA.AppendLockTimeout:
            appended = False
    waited = round(time.monotonic() - t1, 3)
    return {"ok": appended and waited <= DEAD_WAIT_S, "appended": appended, "waited_s": waited}


def _drop_torn_verify(path):
    """The plant for I6: a settle that discards a partial last line."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if text and not text.endswith("\n"):
        text = text[: text.rfind("\n") + 1]
    tmp = path + ".view"
    with open(tmp, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    try:
        return head_verify(tmp)
    finally:
        os.remove(tmp)


def i6_torn_tail(tmp, seed, plant):
    d = os.path.join(tmp, f"i6_{seed}")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, "chain.jsonl")
    rng = random.Random(seed)
    for i in range(5):
        receipts.append(path, t="2026-10-26", kind="fill", event={"i": i, "v": rng.random()})
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write('{"seq": 5, "prev_hash": "partial')
    v = _drop_torn_verify(path) if plant == "drop-torn-tail" else receipts.verify(path)
    refused = False
    try:
        receipts.append(path, t="2026-10-26", kind="fill", event={"i": 5})
    except ValueError:
        refused = True
    return {"ok": v["posture"] == receipts.TORN and refused, "posture": v["posture"],
            "append_refused": refused}


def i7_same_bytes(tmp, seed):
    a, b = os.path.join(tmp, f"i7_{seed}_head.jsonl"), os.path.join(tmp, f"i7_{seed}_built.jsonl")
    for path, app in ((a, head_append), (b, receipts.append)):
        rng = random.Random(seed)
        for i in range(40):
            app(path, t=f"2026-10-{(i % 26) + 1:02d}", kind=rng.choice(("fill", "lesson")),
                event={"i": i, "v": rng.random()})
    same = Path(a).read_bytes() == Path(b).read_bytes()
    return {"ok": same}


def hold_times(tmp, n=200):
    path = os.path.join(tmp, "hold", "chain.jsonl")
    ms = []
    for i in range(n):
        t0 = time.perf_counter()
        receipts.append(path, t="2026-10-26", kind="fill", event={"i": i})
        ms.append((time.perf_counter() - t0) * 1000)
    ms.sort()
    return {"n": n, "p50_ms": round(statistics.median(ms), 2),
            "p99_ms": round(ms[int(0.99 * (n - 1))], 2), "max_ms": round(ms[-1], 2)}


ARENAS = (("I1", i1_no_fork, "head"), ("I2", i2_one_receipt, "find-then-append"),
          ("I3", i3_reader, "unsettled-reader"), ("I4", i4_spellings, "lock-by-spelling"),
          ("I5", i5_dead_holder, "lockfile-exists"), ("I6", i6_torn_tail, "drop-torn-tail"))


def run(seeds, plant=None) -> dict:
    tmp = tempfile.mkdtemp(prefix="mc_cl393_")
    res = {"plant": plant, "seeds": list(seeds),
           "settle_built": "settle" in inspect.signature(receipts.verify).parameters,
           "append_once_built": hasattr(receipts, "append_once")}
    try:
        for name, fn, own in ARENAS:
            if plant is not None and plant != own:
                continue
            if name == "I2" and not res["append_once_built"] and plant is None:
                res[name] = {"ok": False, "reason": "append_once is not built"}
                continue
            per = {s: fn(tmp, s, plant) for s in seeds}
            res[name] = {"per_seed": per, "ok": all(v["ok"] for v in per.values()),
                         "worlds_failed": sum(1 for v in per.values() if not v["ok"])}
        if plant is None:
            per = {s: i7_same_bytes(tmp, s) for s in seeds}
            res["I7"] = {"per_seed": per, "ok": all(v["ok"] for v in per.values())}
            res["hold"] = hold_times(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    res = run(seeds, plant)
    keys = [k for k in ("I1", "I2", "I3", "I4", "I5", "I6", "I7") if k in res]
    print(json.dumps(res, indent=1, default=str)[:8000])
    if plant is None:
        green = all(res[k]["ok"] for k in keys)
        ran = ", ".join(f"{k} {'ok' if res[k]['ok'] else 'FAIL'}" for k in keys)
        print(f"VERDICT {'GREEN' if green else 'RED'} (as built; {ran}; "
              f"{len(seeds)} seeds; P={P} K={K} M={M})")
        if args.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                               OUT / f"gate_seeds_{tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    k = keys[0]
    fired = res[k]["worlds_failed"]
    word = "RED" if fired else "NOT FIRED"
    print(f"PLANT {plant}: {word} on {k} ({fired} of {len(seeds)} worlds)")
    return 0 if fired else 1


if __name__ == "__main__":
    mp.freeze_support()
    sys.exit(main())
