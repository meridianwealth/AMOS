"""Replay R2 for F233 / CL-987 (pre-registered in research/R-CL987-CL1015-turn-persistence.md): every FOLD gate line
on the close record, re-read by the shipped `handoff_check.attribution_of` and `read_fold_gates`.

For each line the pairs are parsed from its "(FOLD: ...)" note (research/measure_cl987_cl1015.py's parser). Prints
the line's attribution before (the CL-441 rule: any green-to-red pair is FOLD) and after (the shipped rule), and
whether `read_fold_gates` blocks the close both times. Read only.

Usage: py -3.14 research/replay_cl987_attribution.py [CLOSE_RUNS_DIR]
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "research"))

import measure_cl987_cl1015 as M  # noqa: E402
from adaptive_apex.governance import handoff_check as HC  # noqa: E402
from adaptive_apex.governance import release_gates as RG  # noqa: E402


def before(pairs):
    if any(p["at_parent"] not in RG.FAILING and p["at_commit"] in RG.FAILING for p in pairs):
        return HC.FOLD
    if not pairs or any(v in (RG.TIMEOUT, RG.ERROR) for p in pairs for v in (p["at_parent"], p["at_commit"])):
        return HC.UNATTRIBUTED
    return HC.NOT_FOLD


def blocks(verdict, pairs):
    g = "scripts/mc_g.py"
    ok, _, _ = HC.read_fold_gates([g], {g: {"verdict": "RED"}}, {g: {"verdict": "GREEN"}}, {},
                                  attribution={g: {"verdict": verdict, "pairs": pairs}})
    return not ok


def main(argv):
    d = Path(argv[1]) if len(argv) > 1 else M.DEFAULT
    seen, moved, same, verdict_moved = set(), [], 0, 0
    for f in sorted(d.glob("*.txt")):
        for g, note in M.FOLD_NOTE.findall(f.read_text(encoding="utf-8", errors="replace")):
            key = (f.name.split("-run")[0], g)
            if key in seen:
                continue
            pairs = [{"commit": c, "parent": "", "at_parent": p, "at_commit": k} for c, p, k in M.PAIR.findall(note)]
            b, a = before(pairs), HC.attribution_of(pairs)
            if b != HC.FOLD:
                continue
            seen.add(key)
            if blocks(b, pairs) != blocks(a, pairs):
                verdict_moved += 1
            if a != b:
                moved.append((f.name, g, b, a))
            else:
                same += 1
    print(f"FOLD lines replayed: {len(seen)}; unchanged {same}; moved {len(moved)}; close verdicts moved {verdict_moved}")
    for m in moved:
        print("   ", *m)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
