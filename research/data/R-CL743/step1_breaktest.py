"""CL-743 four-step redo, STEP 1: break-test every option on our stores (session A14, 2026-11-19).

Reads with the shipped reader's own functions (scripts/measure_cutover.py). It computes measure VALUES
only for the placebo_early and before windows, which were read and published at addendum 1239. For the
after window it reads COUNTS ONLY: how many sessions, their start dates, model stratum, censoring
(active near the read), overlap with the first read, and how many closes have a first outcome (the M1
denominator, never pass or fail). No after-window outcome is computed, so the pre-registration of step 4
stays blind to the after data beyond what addendum 1239 already published.

Usage: py -3.14 research/data/R-CL743/step1_breaktest.py --on 2026-11-19 > research/data/R-CL743/step1_out.json (it writes nothing itself)
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, REPO)
from scripts import measure_cutover as MC  # noqa: E402

FIRST_READ_ON = "2026-11-16"   # addendum 1239's read date; its 42 after sessions began before 11-16's read
FINAL_READ = "2026-11-27"      # the read A4's options name


def mde(p0, n0, p1, n1):
    return MC.MDE_Z * math.sqrt(p0 * (1 - p0) / n0 + p1 * (1 - p1) / n1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", required=True)
    a = ap.parse_args()
    from adaptive_apex.governance import live_root as LR
    live = str(LR.live_root(REPO))
    projects = os.path.join(os.path.expanduser("~"), ".claude", "projects")
    sessions = [MC.read_session(p) for p in MC.discover(projects, "C--dev-AdaptiveApex")]
    closes = MC.closes_from(MC.read_jsonl(os.path.join(live, "data", "governance", "close_queue.jsonl")))
    refusals = collections.defaultdict(list)
    for r in MC.read_jsonl(os.path.join(live, "data", "governance", "shell_refusals.jsonl")):
        if r.get("kind") == "shell_refusal" and r.get("session_id"):
            refusals[r["session_id"]].append(r)
    by = collections.defaultdict(list)
    for s in sessions:
        if s.builder:
            w = MC.window_of(s)
            if w:
                by[w].append(s)
    out = {"on": a.on, "windows": {w: len(v) for w, v in sorted(by.items())}}

    # --- before and placebo VALUES (already published at addendum 1239) ---
    vals = {w: [MC.measures(s, closes, refusals) for s in by[w]] for w in ("placebo_early", "before")}
    rates = {}
    for w, vs in vals.items():
        rates[w] = {}
        for m in ("m2_never_handoff_check", "m2_never_record_ruling", "m2_never_log_fault", "m2_never_build_method"):
            xs = [v[m] for v in vs]
            rates[w][m] = {"n": len(xs), "rate": sum(xs) / len(xs) if xs else None}
        m1 = [v["m1_first_close_passed"] for v in vs if v["m1_first_close_passed"] is not None]
        rates[w]["m1_first_close_passed"] = {"n": len(m1), "rate": (sum(m1) / len(m1)) if m1 else None}
    out["rates"] = rates
    out["placebo_diff"] = {m: (rates["before"][m]["rate"] - rates["placebo_early"][m]["rate"])
                           for m in rates["before"] if rates["before"][m]["rate"] is not None
                           and rates["placebo_early"][m]["rate"] is not None}

    # --- after window: COUNTS ONLY ---
    after = by["after"]
    days = collections.Counter((s.start or "")[:10] for s in after)
    out["after"] = {
        "n": len(after),
        "by_day": dict(sorted(days.items())),
        "in_first_read": sum((s.start or "")[:10] < FIRST_READ_ON for s in after),
        "opus": sum(MC.stratum(s.model) == "opus" for s in after),
        "models": dict(collections.Counter(s.model for s in after)),
        # M1 denominator only: closes with a first outcome, counted, never scored
        "m1_closes_with_first_outcome": sum(
            len([c for c in MC.session_closes(s, closes) if not c.rerun and c.first_outcome]) for s in after),
        "sessions_with_a_scored_close": sum(
            1 for s in after if any(not c.rerun and c.first_outcome for c in MC.session_closes(s, closes))),
    }
    out["before_models"] = dict(collections.Counter(s.model for s in by["before"]))

    # --- the floor: MDE at the before window's fixed n, and pooled with the placebo window ---
    nb = len(by["before"]); npl = len(by["placebo_early"])
    floors = {}
    for m, r in rates["before"].items():
        p = r["rate"]
        if p is None or m.startswith("m1"):
            continue
        floors[m] = {"p_before": p,
                     "mde_at_n_after": {str(n): mde(p, nb, p, n) for n in (42, len(after), 270, 10**6)},
                     "floor_before_only": MC.MDE_Z * math.sqrt(p * (1 - p) / nb),
                     "floor_pooled_with_placebo": MC.MDE_Z * math.sqrt(p * (1 - p) / (nb + npl))}
    out["floors"] = floors

    # --- drift: commits since the landing touching what the M2 regexes and the skill read ---
    paths = ["tools/handoff_check.py", "tools/log_fault.py", "tools/record_ruling.py",
             ".claude/skills/build-method", "tools/close_queue.py", "tools/hooks", ".claude/settings.json",
             "tools/build_method.py", "FIX_DRILL.md", "CLAUDE.md"]
    drift = {}
    for p in paths:
        r = subprocess.run(["git", "-C", REPO, "log", "--since=2026-11-13T10:17:00Z", "--until=" + a.on + "T23:59:59Z",
                            "--format=%h %cI %s", "--", p], capture_output=True, text=True)
        lines = [ln[:160] for ln in r.stdout.splitlines()]
        drift[p] = {"commits": len(lines), "first": lines[-1] if lines else None, "last": lines[0] if lines else None}
    out["drift"] = drift
    print(json.dumps(out, indent=1, sort_keys=True, default=str))


if __name__ == "__main__":
    main()
