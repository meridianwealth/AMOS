"""CL-743 four-step redo: STEP 1 again for the elements step 3 added (session A14, 2026-11-19).

R-B: the never-read after sessions (all after sessions minus the 42 earliest, which the first read of
2026-11-16 read), how many of them submitted a close (a SHAPE count; no M2 value is computed for any after
session), the conditional smallest detectable change against the before window's submitters, and the
width of a trimming (Lee-type, monotonicity assumed) bound on the before rate in the stratum that would
submit under both regimes. Prints JSON; writes nothing itself.
Usage: py -3.14 research/data/R-CL743/step3_breaktest.py > research/data/R-CL743/step3_out.json
"""
import collections, json, math, os, sys
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, REPO)
from scripts import measure_cutover as MC  # noqa: E402

FIRST_READ_N = 42          # addendum 1239: the first read read 42 after sessions
PROJECTED_AFTER = 430      # step 1's projection to the end of 2026-11-27 (derived from data)


def submitted(s):
    return any(c["name"] in MC.SHELL_TOOLS and MC.SUBMIT_RUN.search(c["raw"]) for c in s.calls)


def main():
    sessions = [MC.read_session(p) for p in MC.discover(os.path.join(os.path.expanduser("~"), ".claude", "projects"), "C--dev-AdaptiveApex")]
    by = collections.defaultdict(list)
    for s in sessions:
        if s.builder and MC.window_of(s):
            by[MC.window_of(s)].append(s)
    after = sorted(by["after"], key=lambda s: s.start or "")
    unread = after[FIRST_READ_N:]
    sub_unread = sum(submitted(s) for s in unread)
    before_sub = [s for s in by["before"] if submitted(s)]
    rx = MC.M2_STEPS["m2_never_handoff_check"]
    p = sum(0 if any(rx.search(c["raw"]) for c in s.calls if c["name"] in MC.SHELL_TOOLS) else 1 for s in before_sub) / len(before_sub)
    share_before = len(before_sub) / len(by["before"])
    share_after = sum(submitted(s) for s in after) / len(after)
    n_unread_27 = PROJECTED_AFTER - FIRST_READ_N
    n_sub_27 = round(n_unread_27 * share_after)
    trim = (share_before - share_after) / share_before
    out = {
        "after_n": len(after), "unread_now": len(unread), "unread_submitted_now": sub_unread,
        "first_unread_start": unread[0].start if unread else None,
        "before_submitters": len(before_sub), "p_handoff_skip_before_submitters": p,
        "share_submit_before": share_before, "share_submit_after": share_after,
        "projected_unread_27": n_unread_27, "projected_unread_submitters_27": n_sub_27,
        "mde_conditional_now": MC.MDE_Z * math.sqrt(p * (1 - p) / len(before_sub) + p * (1 - p) / max(sub_unread, 1)),
        "mde_conditional_27": MC.MDE_Z * math.sqrt(p * (1 - p) / len(before_sub) + p * (1 - p) / n_sub_27),
        "floor_conditional": MC.MDE_Z * math.sqrt(p * (1 - p) / len(before_sub)),
        "one_sided_halfwidth_27": 1.645 * math.sqrt(p * (1 - p) / len(before_sub) + p * (1 - p) / n_sub_27),
        "trim_share": trim,
        "bound_before_rate_always_submit": [max(0.0, p - trim) / (1 - trim), min(1.0, p / (1 - trim))],
    }
    print(json.dumps(out, indent=1, sort_keys=True))


main()
