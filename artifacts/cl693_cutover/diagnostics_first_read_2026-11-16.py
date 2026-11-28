"""CL-693 first read, 2026-11-16 (session A4): POST-HOC diagnostics, NOT pre-registered.

Written AFTER the first read of scripts/measure_cutover.py was seen, to route two anomalies in it
(R4). Nothing here changes a pre-registered verdict; it describes why some of them read as they do.

  D1  censoring: session duration (first to last record) and how many sessions were still active
      near the read, per window; and cache-read tokens PER CALL, which a session's age does not move.
  D2  the build-method skill landed inside the before window (625a62d3, 2026-11-11T11:19:21Z):
      the M2 build-method rate split at that instant.
  D3  session shape: segments and compactions per session, per window.

Counts only; no transcript text is written. The read time is passed in (--read-at), never read
from the clock (S8). Usage:
  py -3.14 artifacts/cl693_cutover/diagnostics_first_read_2026-11-16.py --read-at 2026-11-16T15:34:42Z
"""
import argparse, json, os, statistics as st, sys
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import measure_cutover as M  # noqa: E402

SKILL_LANDED = "2026-11-11T11:19:21Z"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--read-at", required=True)
    ap.add_argument("--projects", default=os.path.join(os.path.expanduser("~"), ".claude", "projects"))
    ap.add_argument("--prefix", default="C--dev-AdaptiveApex")
    a = ap.parse_args()
    read_at = M.ts(a.read_at)
    rows = {"before": [], "placebo_early": [], "after": []}
    skill = {"before_pre_skill": [0, 0], "before_post_skill": [0, 0], "after": [0, 0]}
    for p in M.discover(a.projects, a.prefix):
        s = M.read_session(p)
        if not s.builder:
            continue
        w = M.window_of(s)
        if w not in rows:
            continue
        last = None
        with open(p, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    r = json.loads(line.strip().strip("\x00"))
                except ValueError:
                    continue
                if isinstance(r, dict) and r.get("timestamp"):
                    last = r["timestamp"]
        t0, t1 = M.ts(s.start), M.ts(last)
        cr = sum(int(u.get("cache_read_input_tokens") or 0) for u in s.usage.values())
        rows[w].append({"hours": (t1 - t0).total_seconds() / 3600, "idle_h": (read_at - t1).total_seconds() / 3600,
                        "segs": len([g for g in s.segments if g.kind != "EMPTY"]), "comp": s.compactions,
                        "calls": len(s.calls), "cr_per_call": cr / max(len(s.usage), 1)})
        never = 0 if ("build-method" in s.skills or "build-method" in s.commands) else 1
        k = "after" if w == "after" else (None if w != "before" else
                                          ("before_post_skill" if (s.start or "") >= SKILL_LANDED else "before_pre_skill"))
        if k:
            skill[k][0] += 1
            skill[k][1] += never
    out = {"read_at": a.read_at, "not_preregistered": True, "windows": {}, "d2_build_method_never": {
        k: {"sessions": v[0], "never_invoked": v[1]} for k, v in skill.items()}}
    for w, v in rows.items():
        h = [r["hours"] for r in v]
        out["windows"][w] = {
            "n": len(v), "d1_hours_median": round(st.median(h), 2), "d1_hours_quartiles": [round(x, 2) for x in st.quantiles(h, n=4)],
            "d1_active_last_2h": sum(r["idle_h"] < 2 for r in v), "d1_active_last_6h": sum(r["idle_h"] < 6 for r in v),
            "d1_cache_read_per_model_call_median": round(st.median([r["cr_per_call"] for r in v])),
            "d3_segments_mean": round(st.mean([r["segs"] for r in v]), 2),
            "d3_compactions_mean": round(st.mean([r["comp"] for r in v]), 2),
            "d3_sessions_with_a_compaction": sum(r["comp"] > 0 for r in v),
            "tool_calls_median": st.median([r["calls"] for r in v])}
    print(json.dumps(out, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
