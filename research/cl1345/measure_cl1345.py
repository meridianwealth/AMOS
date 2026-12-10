"""F142 / CL-1345 measurement: the coverage map before and after, on the live stores, read-only.

Runs THIS tree's `theme_coverage` against the live tree's data (argv[1], the live repo root) as of argv[2], and
writes the old reader's parked set, the new one's (with last-progress days), and each theme's state under both
to argv[3] as JSON. Reads two stores and the cache; writes only argv[3]. No clock: the day is an argument.

    py -3.14 research/cl1345/measure_cl1345.py C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod 2026-12-10 out.json
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from adaptive_apex.research import theme_coverage as tc  # noqa: E402


def main(root: str, as_of: str, out: str) -> int:
    sys.path.insert(1, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                                    "tools"))
    import breadth  # this tree's tool: its EFFECTS and theme plan
    breadth.REPO = root
    perm = tc.permissions_from(root)
    effects, plan, paused = breadth._effects(), breadth._plan(), breadth.paused_as_of(as_of)
    old_parked = tc.parked_families(root)
    new_parked = tc.history_parked(root, as_of=as_of)
    old = tc.coverage(perm, effects, plan, old_parked, paused=paused)
    new = tc.coverage(perm, effects, plan, new_parked, paused=paused)
    rec = {"root": root, "as_of": as_of, "old_parked": sorted(old_parked), "new_parked": new_parked,
           "themes": {t: {"old": old[t].state, "new": new[t].state,
                          "old_live": list(old[t].families_live), "new_live": list(new[t].families_live),
                          "new_parked": list(new[t].families_parked)} for t in old},
           "moved": sorted(t for t in old if old[t].state != new[t].state),
           "new_summary": list(tc.summary_lines(new))}
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=1)
    print(json.dumps({k: rec[k] for k in ("old_parked", "new_parked", "moved")}, indent=1))
    for t in rec["moved"]:
        print(t, rec["themes"][t]["old"], "->", rec["themes"][t]["new"])
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
