"""One caller under a wedged holder: guard (daemon_manager._store_guard) or accept, with LOCK_TIMEOUT=T."""
import sys, os, time, io, json, contextlib
REPO = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
sys.path.insert(0, REPO)
S = os.path.dirname(os.path.abspath(__file__))
repo = os.path.join(S, "scratchrepo")
what, T = sys.argv[1], float(sys.argv[2])
loops = sys.argv[3].split(",") if len(sys.argv) > 3 else ["creation"]
from adaptive_apex.governance import store_floor as SF
SF.LOCK_TIMEOUT = T
from scripts import daemon_manager as dm
dm.ROOT = repo
out = {"what": what, "T": T, "per_loop": []}
t00 = time.perf_counter()
if what == "guard":
    for lp in loops:
        buf = io.StringIO(); t0 = time.perf_counter()
        with contextlib.redirect_stdout(buf):
            r = dm._store_guard(lp, "start")
        out["per_loop"].append({"loop": lp, "blocked_s": round(time.perf_counter() - t0, 2),
                                "would_start": r is None, "refusal": r, "printed": buf.getvalue()})
elif what == "verdict":
    for lp in loops:
        v = SF.restart_guard(repo, lp, check_snapshot=False)
        out["per_loop"].append({"loop": lp, "ok": v.ok, "reason": v.reason(), "note": v.note})
elif what == "accept":
    t0 = time.perf_counter()
    try:
        SF.Floors(repo).accept("data/loop_state/bg_passes.jsonl", "bt", "2026-10-14"); res = "ok"
    except Exception as exc:
        res = f"{type(exc).__name__}: {str(exc)[:120]}"
    out["per_loop"].append({"blocked_s": round(time.perf_counter() - t0, 2), "result": res})
out["total_s"] = round(time.perf_counter() - t00, 2)
print(json.dumps(out))
