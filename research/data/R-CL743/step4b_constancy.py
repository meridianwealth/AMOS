"""CL-743 four-step redo: the before window's CONSTANCY, measured for run 2 (session A14, 2026-11-19).

Before-window sessions only (published at addendum 1239), split at the build-method skill's landing
(625a62d3, 2026-11-11T11:19:21Z). Per half: sessions, submission share, and each M2 step's skip rate among
submitters and non-submitters. No after-window session is read. Prints JSON; writes nothing itself.
Usage: py -3.14 research/data/R-CL743/step4b_constancy.py > research/data/R-CL743/step4b_out.json
"""
import collections, json, os, sys
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, REPO)
from scripts import measure_cutover as MC  # noqa: E402

SPLIT = "2026-11-11T11:19:21Z"


def submitted(s):
    return any(c["name"] in MC.SHELL_TOOLS and MC.SUBMIT_RUN.search(c["raw"]) for c in s.calls)


def never(s, key):
    if key == "m2_never_build_method":
        return 0 if ("build-method" in s.skills or "build-method" in s.commands) else 1
    return 0 if any(MC.M2_STEPS[key].search(c["raw"]) for c in s.calls if c["name"] in MC.SHELL_TOOLS) else 1


def main():
    sessions = [MC.read_session(p) for p in MC.discover(os.path.join(os.path.expanduser("~"), ".claude", "projects"), "C--dev-AdaptiveApex")]
    before = [s for s in sessions if s.builder and MC.window_of(s) == "before"]
    out = {}
    for half, grp in (("early", [s for s in before if (s.start or "") < SPLIT]), ("late", [s for s in before if (s.start or "") >= SPLIT])):
        sub = [s for s in grp if submitted(s)]
        nos = [s for s in grp if not submitted(s)]
        row = {"n": len(grp), "submitted": len(sub)}
        for key in list(MC.M2_STEPS) + ["m2_never_build_method"]:
            row[key] = {"submitted": [sum(never(s, key) for s in sub), len(sub)],
                        "not_submitted": [sum(never(s, key) for s in nos), len(nos)],
                        "all": [sum(never(s, key) for s in grp), len(grp)]}
        out[half] = row
    out["split"] = SPLIT
    print(json.dumps(out, indent=1, sort_keys=True))


main()
