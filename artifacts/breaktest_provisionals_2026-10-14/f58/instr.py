"""Instrument pair_lock: record (wait_s, hold_s, outcome) per acquisition into a jsonl."""
import sys, time, json, os, contextlib
REPO = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
sys.path.insert(0, REPO)
from adaptive_apex.governance import locked_append as LA
_orig = LA.pair_lock

def install(log_path, tag):
    @contextlib.contextmanager
    def pl(path, *, timeout=30.0, poll=0.002):
        t0 = time.perf_counter()
        try:
            cm = _orig(path, timeout=timeout, poll=poll)
            cm.__enter__()
        except Exception as exc:
            _w(log_path, {"tag": tag, "wait": time.perf_counter() - t0, "hold": None,
                          "out": type(exc).__name__, "timeout": timeout})
            raise
        t1 = time.perf_counter()
        err = None
        try:
            yield
        except BaseException as exc:
            err = type(exc).__name__
            cm.__exit__(type(exc), exc, exc.__traceback__)
            _w(log_path, {"tag": tag, "wait": t1 - t0, "hold": time.perf_counter() - t1,
                          "out": "inner:" + err, "timeout": timeout})
            raise
        cm.__exit__(None, None, None)
        _w(log_path, {"tag": tag, "wait": t1 - t0, "hold": time.perf_counter() - t1,
                      "out": "ok", "timeout": timeout})
    LA.pair_lock = pl

def _w(p, row):
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
