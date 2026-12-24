"""R-CL1468-3 step 1b (F118 / CL-1468, session A4): per-publish LATENCY and LOSS of the
J5 gate's own arms, read on the busy machine, the gate UNCHANGED.

Runs, per repetition, the three arms the gate runs, by import, unedited:
  shared   scripts/mc_cl351_cache_pair_journal.arm_shared (the build under share-delete readers)
  plain    adaptive_apex.runtime.kill_trial.arm_contend_journal(mode="defer")  (the plain way)
  inplace  the same arm, mode="in_place"  (the broken fix: R-F98-2's fallback)
and around them a TIMING WRAPPER only: durable_replace.write_texts and
locked_append.pair_lock are wrapped for the run so each publish records (lock wait,
write time, result). The arms import both names inside their bodies, so the wrapper
is seen; the gate file is read, never written.

A publish's LATENCY here = the writer thread's wait for the pair lock + its
write_texts time: the time from "the writer has a new price" to "a reader can read
it" for a publish that did not defer. A deferred publish is readable only at the
next recover, so it is counted as LOSS (deferred), never as a latency.

Each line printed is one arm's reading (JSON); --out writes the whole record once at
the end through durable_replace.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import statistics
import sys
import tempfile
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.governance import locked_append as L  # noqa: E402
from adaptive_apex.runtime import durable_replace as D  # noqa: E402
from adaptive_apex.runtime import kill_trial as K  # noqa: E402
import mc_cl351_cache_pair_journal as G  # noqa: E402

_REAL_WT, _REAL_LOCK = D.write_texts, L.pair_lock
_tl = threading.local()
_rec: list = []


def _timed_write(pairs, *a, **kw):
    t0 = time.perf_counter()
    r = _REAL_WT(pairs, *a, **kw)
    if kw.get("if_refused") is not None:      # the arms' writer calls; the seeding write passes none
        _rec.append({"wait": getattr(_tl, "wait", 0.0), "write": time.perf_counter() - t0,
                     "result": str(r)})
    return r


@contextlib.contextmanager
def _timed_lock(path, *a, **kw):
    t0 = time.perf_counter()
    with _REAL_LOCK(path, *a, **kw):
        _tl.wait = time.perf_counter() - t0
        yield


def _q(xs, q):
    if not xs:
        return None
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(q * (len(xs) - 1) + 0.5))], 4)


def _summ(rows, counts, secs):
    lat = [r["wait"] + r["write"] for r in rows if r["result"] != str(D.DEFERRED)]
    return {"publishes": counts.get("publishes"), "deferred": counts.get("deferred"),
            "fell_back": counts.get("fell_back"), "per_s": round((counts.get("publishes") or 0) / secs, 3),
            "lat_n": len(lat), "lat_max_s": _q(lat, 1.0), "lat_p99_s": _q(lat, 0.99),
            "lat_p50_s": _q(lat, 0.5), "lat_mean_s": round(statistics.fmean(lat), 4) if lat else None,
            "wait_max_s": _q([r["wait"] for r in rows], 1.0)}


def one(rep, secs, ps):
    out = {"rep": rep}
    d = tempfile.mkdtemp(prefix="cl1468-r3-")
    for name, fn in (("shared", lambda: G.arm_shared(d, secs)),
                     ("plain", lambda: K.arm_contend_journal(d, secs, "defer")),
                     ("inplace", lambda: K.arm_contend_journal(d, secs, "in_place"))):
        _rec.clear()
        if ps is not None:
            ps.cpu_percent(interval=None)
        counts = fn()
        out[name] = _summ(list(_rec), counts, secs)
        out[name]["busy_share"] = round(ps.cpu_percent(interval=None) / 100.0, 3) if ps else None
    out["ratio"] = round(out["shared"]["publishes"] / max(1, out["plain"]["publishes"]), 2)
    return out


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=20)
    ap.add_argument("--secs", type=float, default=15.0)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    try:
        import psutil
    except Exception:                                   # noqa: BLE001
        psutil = None
    D.write_texts, L.pair_lock = _timed_write, _timed_lock
    rows = []
    try:
        for rep in range(a.reps):
            r = one(rep, a.secs, psutil)
            r["at_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            rows.append(r)
            print(json.dumps(r, sort_keys=True), flush=True)
    finally:
        D.write_texts, L.pair_lock = _REAL_WT, _REAL_LOCK
    rec = {"script": "research/cl1468/measure_r3.py", "reps": a.reps, "secs": a.secs, "rows": rows}
    if a.out:   # the 2026-12-24 run's record was written by D.write_text, same bytes; the route asks for this
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
