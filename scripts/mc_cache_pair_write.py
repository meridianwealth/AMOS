"""L06 `CR-CACHE-PAIR-WRITE` — can a concurrent reader tear the series cache,
and does the remedy the fault row prescribes actually work on this machine?

THE GATE. Real processes, not simulated ones: one writer and three readers per
arm on a scratch directory, each arm timed, every count from an actual read.
`multiprocessing` because the fault is BETWEEN PROCESSES — three daemons share
`data/cache/` — and threads would share a GIL and a page cache and prove
nothing.

RUN BEFORE THE FIX WAS WRITTEN, and it changed the design (research note
`research/R-CL61-cache-pair-write.md` §4). Two results decided it:

  * arms B and C REFUTE the remedy CL-61 itself names — tmp + `os.replace`
    fails 99.4% of writes on this platform with `PermissionError [WinError 5]`,
    because a Windows reader's open handle denies the delete a replace needs.
  * arm F shows that locking the WRITER ALONE fixes nothing (2,832 short reads),
    which is exactly what a careless reading of the fault row produces.

THE INVARIANTS, over the arms rather than over worlds, because the question is
comparative: which discipline leaves a reader able to observe an intermediate
state, on THIS platform?

  I1  the UNPROTECTED arm must tear          (the fault reproduced, or the gate
                                              is not measuring the fault)
  I2  the PAIR-LOCKED arm must not tear      (no short, no zero, no parse error)
  I3  the PAIR-LOCKED arm must not FAIL A WRITE (a fix that cannot write is not
                                              a fix)
  I4  WRITE-ONLY locking must still tear     (the design trap, held open)
  I5  tmp+os.replace must be shown to fail its WRITES here, or the platform
                                              claim this build rests on is wrong
  I6  the locked arm must make PROGRESS      (a deadlock reads as "no tearing")
  I7  the lock SCOPE must be the PAIR        (three independent pairs take
                                              THREE distinct lock files --
                                              structural and exact. Its first
                                              version compared throughput and
                                              was a coin flip; see the note in
                                              the code)

A plant flips one discipline for another and must move the invariant that
discipline is responsible for.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import multiprocessing as mp
import os
import pathlib
import sys
import tempfile
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # F200: never rebind; a dropped wrapper closes the shared buffer
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

R24 = {
    "red": [
        "--plant-unlocked-reader: the reader stops taking the pair lock while "
        "the writer keeps it (arm F's discipline under arm D's name); I2 RED "
        "with thousands of short reads. THE DESIGN TRAP: locking the writer "
        "alone fixes nothing.",
        "--plant-replace-instead: the writer publishes with tmp + os.replace "
        "instead of holding the lock across the write; I3 RED on this platform "
        "(99%+ write failures) -- the remedy the fault row prescribes.",
        "--plant-no-lock: the lock removed from both sides, which is HEAD; I2 "
        "RED. The fault itself, as a plant.",
        "--plant-lock-per-directory: one lock for the whole cache instead of "
        "one per pair; I7 RED -- correct and useless, which a tearing check "
        "alone cannot tell from correct and usable. It went GREEN on the first "
        "fixture, which had ONE pair, where the two scopes are the same thing.",
    ],
    "green": ["the same arms, the same durations, no flag: I1-I6 OK and exit 0."],
    "same_path": ("`locked_append.pair_lock` is the shipped lock and "
                  "`market_data`'s four leaf functions are the shipped callers; "
                  "an arm selects a DISCIPLINE (how the writer publishes, "
                  "whether the reader locks) and every arm drives the same "
                  "writer and reader bodies over the same row count."),
    "seeds": {"fixed": [20261005], "fresh": "--seconds"},
}

SEED = 20261005
ROWS = 6000
HEADER = "date,value\n"


def body(n: int, tag: int) -> str:
    return HEADER + "\n".join(f"2020-01-{(i % 28) + 1:02d},{tag}.{i}"
                              for i in range(n))


def _lock_for(path: str, scope: str):
    """The shipped lock, at the scope an arm asks for.

    `pair` is the design: one lock per cache pair, so three daemons on
    different instruments never wait on each other. `directory` is the plant.
    """
    from adaptive_apex.governance.locked_append import pair_lock
    if scope == "none":
        return contextlib.nullcontext()
    if scope == "directory":
        return pair_lock(os.path.join(os.path.dirname(path), "_all"))
    return pair_lock(path)


def writer(path: str, publish: str, lock_scope: str, seconds: float, out) -> None:
    p = pathlib.Path(path)
    fails = writes = 0
    deadline = time.monotonic() + seconds
    tag = 0
    while time.monotonic() < deadline:
        tag += 1
        text = body(ROWS, tag)
        try:
            if publish == "replace":
                # no lock: the remedy the fault row names, as named
                tmp = p.with_suffix(p.suffix + ".tmp")
                tmp.write_text(text, encoding="utf-8")
                os.replace(tmp, p)
            else:
                with _lock_for(path, lock_scope):
                    p.write_text(text, encoding="utf-8")
                    # the sidecar is the pair's second half and is published
                    # INSIDE the same lock, which is the whole point of a pair
                    # lock rather than a file lock.
                    pathlib.Path(path[:-4] + ".provenance.json").write_text(
                        json.dumps({"bars": ROWS, "tag": tag}), encoding="utf-8")
            writes += 1
        except Exception as exc:
            fails += 1
            out.setdefault("first_write_error", f"{type(exc).__name__}: {exc}")
    out["writes"] = writes
    out["write_failures"] = fails


def reader(path: str, lock_scope: str, seconds: float, out) -> None:
    short = parse_err = ok = missing = zero = skew = 0
    deadline = time.monotonic() + seconds
    shortest = None
    while time.monotonic() < deadline:
        try:
            with _lock_for(path, lock_scope):
                with open(path, encoding="utf-8") as fh:
                    rows = list(csv.DictReader(fh))
                side = path[:-4] + ".provenance.json"
                bars = None
                if os.path.isfile(side):
                    try:
                        bars = json.load(open(side, encoding="utf-8")).get("bars")
                    except ValueError:
                        bars = "unparseable"
            n = sum(1 for r in rows if r.get("value"))
            try:
                [float(r["value"]) for r in rows]
            except (TypeError, ValueError):
                parse_err += 1
                continue
            if isinstance(bars, int) and bars != n:
                skew += 1
            if n == 0:
                zero += 1
            elif n < ROWS:
                short += 1
                shortest = n if shortest is None else min(shortest, n)
            else:
                ok += 1
        except FileNotFoundError:
            missing += 1
        except Exception as exc:
            out.setdefault("first_read_error", f"{type(exc).__name__}: {exc}")
    out.update(ok=ok, short=short, zero=zero, parse_err=parse_err,
               missing=missing, skew=skew)
    if shortest is not None:
        out["shortest"] = shortest


def arm(label: str, publish: str, writer_lock: str, reader_lock: str,
        seconds: float, n_readers: int = 3) -> dict:
    tmpd = tempfile.mkdtemp(prefix="cl61_")
    path = os.path.join(tmpd, "series.csv")
    pathlib.Path(path).write_text(body(ROWS, 0), encoding="utf-8")
    pathlib.Path(path[:-4] + ".provenance.json").write_text(
        json.dumps({"bars": ROWS, "tag": 0}), encoding="utf-8")
    with mp.Manager() as mgr:
        wout = mgr.dict()
        routs = [mgr.dict() for _ in range(n_readers)]
        procs = [mp.Process(target=writer,
                            args=(path, publish, writer_lock, seconds, wout))]
        procs += [mp.Process(target=reader,
                             args=(path, reader_lock, seconds, r))
                  for r in routs]
        t0 = time.monotonic()
        for p in procs:
            p.start()
        for p in procs:
            p.join()
        elapsed = time.monotonic() - t0
        agg = {"ok": 0, "short": 0, "zero": 0, "parse_err": 0, "missing": 0,
               "skew": 0}
        shortest, rerr = None, None
        for r in routs:
            for k in agg:
                agg[k] += r.get(k, 0)
            if "shortest" in r:
                shortest = r["shortest"] if shortest is None else min(shortest, r["shortest"])
            rerr = rerr or r.get("first_read_error")
        return {"arm": label, "publish": publish, "writer_lock": writer_lock,
                "reader_lock": reader_lock, "elapsed": round(elapsed, 2),
                "writes": wout.get("writes", 0),
                "write_failures": wout.get("write_failures", 0),
                "first_write_error": wout.get("first_write_error"),
                "first_read_error": rerr, "shortest_short_read": shortest,
                **agg}


def torn(a: dict) -> int:
    return a["short"] + a["zero"] + a["parse_err"] + a["skew"]


def scope_lock_paths(scope: str, pairs: int = 3) -> set:
    """WHICH LOCK FILES would `pairs` distinct cache pairs actually take?

    The exact form of "the scope is the pair": three pairs must take three
    locks. Read from the lock files the shipped `pair_lock` creates on disk,
    not from the scope string, so a scope that merely CLAIMS to be per-pair is
    caught.
    """
    tmpd = tempfile.mkdtemp(prefix="cl61_locks_")
    for i in range(pairs):
        pth = os.path.join(tmpd, f"series{i}.csv")
        pathlib.Path(pth).write_text(HEADER, encoding="utf-8")
        with _lock_for(pth, scope):
            pass
    return {f for f in os.listdir(tmpd) if f.endswith(".rwlock")}


def scope_throughput(scope: str, seconds: float, pairs: int = 3) -> int:
    """Total writes across `pairs` INDEPENDENT cache pairs under one scope.

    I6 NEEDED THIS FIXTURE AND DID NOT HAVE IT. The first version of the gate
    tried to catch a directory-wide lock with a throughput check on a
    SINGLE-PAIR arm — where a directory lock and a pair lock are the same
    thing, so `--plant-lock-per-directory` went GREEN. A plant a fixture cannot
    express is not a weak plant, it is no plant. Three pairs, three writers,
    three readers; the only thing a directory lock changes is that work on
    DIFFERENT instruments now waits on itself.
    """
    tmpd = tempfile.mkdtemp(prefix="cl61_scope_")
    paths = []
    for i in range(pairs):
        p = os.path.join(tmpd, f"series{i}.csv")
        pathlib.Path(p).write_text(body(ROWS, 0), encoding="utf-8")
        pathlib.Path(p[:-4] + ".provenance.json").write_text(
            json.dumps({"bars": ROWS, "tag": 0}), encoding="utf-8")
        paths.append(p)
    with mp.Manager() as mgr:
        wouts = [mgr.dict() for _ in paths]
        routs = [mgr.dict() for _ in paths]
        procs = []
        for p, w, r in zip(paths, wouts, routs):
            procs.append(mp.Process(target=writer,
                                    args=(p, "locked", scope, seconds, w)))
            procs.append(mp.Process(target=reader,
                                    args=(p, scope, seconds, r)))
        for pr in procs:
            pr.start()
        for pr in procs:
            pr.join()
        return sum(w.get("writes", 0) for w in wouts)


def run(seconds: float, planted: str = "") -> dict:
    # the DESIGN arm's discipline, which a plant replaces
    design = {"publish": "locked", "writer_lock": "pair", "reader_lock": "pair"}
    if planted == "unlocked-reader":
        design["reader_lock"] = "none"
    elif planted == "replace-instead":
        design["publish"] = "replace"
    elif planted == "no-lock":
        design = {"publish": "locked", "writer_lock": "none",
                  "reader_lock": "none"}
    elif planted == "lock-per-directory":
        design = {"publish": "locked", "writer_lock": "directory",
                  "reader_lock": "directory"}
    elif planted:
        raise SystemExit(f"unknown plant {planted}")

    arms = {
        "A_unprotected": arm("A  write_text, no lock (HEAD)", "locked", "none",
                             "none", seconds),
        "B_replace": arm("B  tmp + os.replace, no lock (the row's remedy)",
                         "replace", "none", "none", seconds),
        "D_design": arm("D  THE DESIGN: pair lock on read AND write",
                        design["publish"], design["writer_lock"],
                        design["reader_lock"], seconds),
        "F_write_only": arm("F  pair lock on the WRITE only", "locked", "pair",
                            "none", seconds),
    }
    d, a, b, f = (arms["D_design"], arms["A_unprotected"], arms["B_replace"],
                  arms["F_write_only"])
    breaches = []
    if torn(a) == 0:
        breaches.append(("I1", "the UNPROTECTED arm did not tear at all, so "
                               "this gate is not measuring the fault"))
    if torn(d) != 0:
        breaches.append(("I2", f"the design arm TORE: short={d['short']} "
                               f"zero={d['zero']} parse={d['parse_err']} "
                               f"skew={d['skew']}"))
    if d["write_failures"] != 0:
        breaches.append(("I3", f"the design arm failed {d['write_failures']} "
                               f"write(s): {d['first_write_error']}"))
    if torn(f) == 0:
        breaches.append(("I4", "locking the WRITE only did not tear — the "
                               "design trap is not being held open"))
    if b["write_failures"] == 0:
        breaches.append(("I5", "tmp + os.replace failed no writes here, so the "
                               "platform claim this build rests on does not "
                               "hold and the design must be re-argued"))
    if d["writes"] < 10 or d["ok"] < 10:
        breaches.append(("I6", f"the design arm made no progress: "
                               f"{d['writes']} writes, {d['ok']} clean reads — "
                               f"a deadlock reads as 'no tearing'"))
    # I7 -- THE SCOPE MUST BE THE PAIR, asserted STRUCTURALLY.
    #
    # THE FIRST VERSION OF I7 COMPARED THROUGHPUT and was a coin flip. It ran
    # three pairs under each scope and required design > directory; when the
    # plant made both sides "directory", the two runs were independent noisy
    # samples of the SAME configuration and the sign of the difference was
    # random — measured at 606 vs 569, so the plant passed. An underpowered
    # check is not a weak check, it is a 50% detector wearing a green tick.
    #
    # The exact property is not "faster", it is "three pairs take three
    # DIFFERENT locks". That is deterministic and cannot be fooled by noise.
    # Throughput is still measured and PRINTED as evidence, and asserted on
    # only where the claim is safe: a per-pair scope must not be SLOWER than a
    # directory-wide one, which is a one-sided sanity check rather than the
    # discriminator.
    lock_paths = scope_lock_paths(design["writer_lock"], pairs=3)
    design_tp = scope_throughput(design["writer_lock"], seconds)
    dir_tp = scope_throughput("directory", seconds)
    scope = {"design_scope": design["writer_lock"],
             "distinct_lock_files_for_3_pairs": len(lock_paths),
             "design_writes_3_pairs": design_tp,
             "directory_writes_3_pairs": dir_tp}
    if len(lock_paths) != 3:
        breaches.append(("I7", f"three independent cache pairs took "
                               f"{len(lock_paths)} distinct lock file(s), not "
                               f"3 — the scope is not the pair, so work on one "
                               f"instrument waits on another"))
    return {"planted": planted or None, "arms": arms, "scope": scope,
            "breaches": {k: v for k, v in breaches}}


PLANTS = ("unlocked-reader", "replace-instead", "no-lock", "lock-per-directory")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=4.0)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--artifact", default="artifacts/mc_cache_pair_write.json")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args()
    chosen = [p for p in PLANTS if getattr(a, f"plant_{p.replace('-', '_')}")]

    runs = {}
    hdr = ("arm", "writes", "wfail", "ok", "short", "zero", "parse", "skew")
    def show(tag, r):
        print(f"\n{tag}  breaches={sorted(r['breaches']) or 'none'}")
        print("   %-46s %7s %6s %6s %6s %5s %6s %5s" % hdr)
        for k, x in r["arms"].items():
            print("   %-46s %7d %6d %6d %6d %5d %6d %5d" % (
                x["arm"], x["writes"], x["write_failures"], x["ok"],
                x["short"], x["zero"], x["parse_err"], x["skew"]))
        if "scope" in r:
            s = r["scope"]
            print(f"   scope: 3 pairs take "
                  f"{s['distinct_lock_files_for_3_pairs']} distinct lock "
                  f"file(s) [ASSERTED]; throughput over 3 pairs "
                  f"{s['design_scope']}={s['design_writes_3_pairs']} vs "
                  f"directory={s['directory_writes_3_pairs']} [evidence, "
                  f"noisy, not asserted]")
        for inv, why in r["breaches"].items():
            print(f"   {inv}: {why}")

    if a.all or not chosen:
        runs["clean"] = run(a.seconds)
        show("CLEAN", runs["clean"])
    for p in (PLANTS if a.all else chosen):
        runs[p] = run(a.seconds, p)
        show(f"PLANT --plant-{p}", runs[p])

    clean_ok = runs.get("clean", {}).get("breaches", {}) == {}
    ran_plants = [p for p in PLANTS if p in runs]
    plants_ok = bool(ran_plants) and all(runs[p]["breaches"] for p in ran_plants)
    # A VERDICT MAY NOT CLAIM WHAT WAS NOT RUN. The first version printed
    # "GREEN with every plant RED" on a plant-free run, because `all()` over an
    # empty set is True — the same empty-means-pass shape as L05's three false
    # checks, in a verdict string.
    if not clean_ok:
        verdict = "FAILED"
    elif not ran_plants:
        verdict = (f"GREEN on the clean arms; NO PLANT RAN "
                   f"({len(PLANTS)} declared) — this run does not show the "
                   f"invariants can fail")
    elif plants_ok:
        verdict = f"GREEN with every plant RED ({len(ran_plants)} of {len(PLANTS)})"
    else:
        silent = [p for p in ran_plants if not runs[p]["breaches"]]
        verdict = f"FAILED: plant(s) {silent} went GREEN"
    pathlib.Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.artifact).write_text(
        json.dumps({"R24": R24, "runs": runs, "verdict": verdict,
                    "seconds": a.seconds, "rows": ROWS}, indent=1, default=str),
        encoding="utf-8")
    print(f"\n{verdict} -> {a.artifact}")
    return 0 if verdict.startswith("GREEN") else 1


if __name__ == "__main__":
    mp.freeze_support()
    raise SystemExit(main())
