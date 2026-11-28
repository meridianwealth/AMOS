"""CL-743 STEP 1, part b: session SHAPE against the M2 measures (session A14, 2026-11-19).

For placebo_early and before (published windows): the M2 skip rates split by whether the session ever ran
close_queue submit (the step a hand-off check precedes), and duration. For after: SHAPE COUNTS ONLY (how many
sessions submitted a close, durations, segments); no M2 value is computed for an after session.
Usage: py -3.14 research/data/R-CL743/step1b_shape.py > research/data/R-CL743/step1b_out.json (it writes nothing itself)
"""
import argparse, collections, json, os, statistics, sys
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, REPO)
from scripts import measure_cutover as MC  # noqa: E402


def hours(s):
    t = [MC.ts(c["t"]) for c in s.calls if c.get("t")]
    t = [x for x in t if x]
    return (max(t) - min(t)).total_seconds() / 3600 if len(t) >= 2 else 0.0


def submitted(s):
    return any(c["name"] in MC.SHELL_TOOLS and MC.SUBMIT_RUN.search(c["raw"]) for c in s.calls)


def main():
    argparse.ArgumentParser().parse_args()
    from adaptive_apex.governance import live_root as LR
    live = str(LR.live_root(REPO))
    sessions = [MC.read_session(p) for p in MC.discover(os.path.join(os.path.expanduser("~"), ".claude", "projects"), "C--dev-AdaptiveApex")]
    closes = MC.closes_from(MC.read_jsonl(os.path.join(live, "data", "governance", "close_queue.jsonl")))
    by = collections.defaultdict(list)
    for s in sessions:
        if s.builder and MC.window_of(s):
            by[MC.window_of(s)].append(s)
    out = {}
    for w in ("placebo_early", "before", "after"):
        ss = by[w]
        shape = {"n": len(ss), "submitted_close": sum(submitted(s) for s in ss),
                 "median_hours": statistics.median([hours(s) for s in ss]) if ss else None,
                 "median_calls": statistics.median([len(s.calls) for s in ss]) if ss else None,
                 "mean_segments": statistics.mean([len(s.segments) for s in ss]) if ss else None}
        if w != "after":
            split = {}
            for key, rx in MC.M2_STEPS.items():
                cell = {}
                for lab, grp in (("submitted", [s for s in ss if submitted(s)]), ("no_submit", [s for s in ss if not submitted(s)])):
                    never = [0 if any(rx.search(c["raw"]) for c in g.calls if c["name"] in MC.SHELL_TOOLS) else 1 for g in grp]
                    cell[lab] = {"n": len(never), "never_rate": (sum(never) / len(never)) if never else None}
                split[key] = cell
            shape["m2_by_submit"] = split
        out[w] = shape
    print(json.dumps(out, indent=1, sort_keys=True))


main()
